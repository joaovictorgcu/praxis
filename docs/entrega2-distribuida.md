# Entrega 2 - Sistema Distribuido

## Arquitetura

![Arquitetura distribuída do Praxis](arquitetura-distribuida.svg)

O app trata HTTP, regras e persistencia. O worker publica o outbox e processa
notificacoes. PostgreSQL guarda o estado de negocio e o estado transacional do
outbox. RabbitMQ desacopla a gravação da entrega. Os serviços são separados
porque a publicação/entrega tem ciclo de vida diferente do navegador e pode
continuar ou reiniciar sem bloquear o app.

## Comunicação assíncrona

- outbox transacional em `notificacao_outbox`;
- mensagens persistentes no broker;
- publisher confirm antes de marcar a linha como publicada;
- fila durável e retry;
- DLX para mensagens que esgotam o retry;
- tabela `notificacao_entrega` com chave `evento_id` para consumir exatamente
  uma vez pela lógica de aplicação em caso de redelivery.

Se o broker cair, o app continua gravando o outbox. Se o worker cair, as linhas
pendentes continuam no PostgreSQL. Se o consumidor falhar, retry/DLX preserva
a mensagem ou a encaminha para inspeção.

## Consistência

Audiências usam consistência forte. O app adquire o bloqueio pessimista da linha
`agenda_lock` dentro da transação antes de verificar conflito e salvar. Assim,
duas instâncias não podem executar simultaneamente o mesmo
check-then-act. Conflitos são rejeitados pela regra de domínio e o único
resultado visível é o da transação vencedora.

Demonstração com duas instâncias reais (`app` na 8080 e `app2` na 8081, dois
containers e duas JVMs com o mesmo PostgreSQL):

```powershell
docker compose up --build -d
powershell -ExecutionPolicy Bypass -File scripts\concorrencia-duas-instancias.ps1
```

O script faz login nas duas instâncias e dispara 20 reservas simultâneas,
alternadas entre elas, para a mesma sala e horário. Saída esperada: 1 aceita
(201), 19 conflitos (409), e as duas instâncias listam a mesma reserva.

Validação feita em 28/11/2026 com `docker compose` (PostgreSQL 16): 1 aceita
na 8081 e 19 conflitos (10 rejeitados na 8080, 9 na 8081), em 379 ms. As duas
instâncias listaram a mesma audiência.

Prazos usam consistência forte no estado principal: marcos alertados e execução
da varredura são persistidos na mesma transação. O relatório do alerta é
assíncrono por outbox, que é entregue com eventual consistency sem perda nem
duplicação lógica.

## Falha

O passo a passo completo, com as consultas ao outbox, está em
[roteiro-demonstracao.md](roteiro-demonstracao.md). Resumo dos comandos:

```powershell
docker compose up --build
docker compose stop worker
# continuar usando o app e observar o outbox; gerar ou aguardar alertas
docker compose start worker
docker compose logs --since=30s worker

# alternativa:
docker compose stop rabbitmq
# o outbox não é marcado como publicado
docker compose start rabbitmq
docker compose logs --since=30s worker
```

### Validação realizada (28/11/2026)

Ambiente: Docker Desktop 4.100 com Engine 29.9.3 sobre WSL 2, 12 CPUs e 3,9 GB
de memória para o Docker. Serviços `app`, `app2`, `worker`, `postgres` e
`rabbitmq`. Os alertas foram gerados pelo botão **Rodar Varredura** do painel,
com datas simuladas.

| Cenário | Outbox durante a falha | Depois de religar | App durante a falha |
|---|---|---|---|
| Fluxo normal | 14 de 14 publicados | 14 entregas | HTTP 200 |
| Worker parado (`docker compose stop worker`), 3 varreduras | 20 eventos: 14 publicados, **6 pendentes** | 20 publicados, 20 entregas, 0 pendentes | HTTP 200 |
| RabbitMQ parado (`docker compose stop rabbitmq`), 4 varreduras | 27 eventos: 20 publicados, **7 pendentes**; log do worker: `falha ao publicar; evento permanece no outbox para nova tentativa` | outbox drenado cerca de 9 s após o broker ficar saudável: 27 publicados, 27 entregas | HTTP 200 |

Nenhum evento foi perdido e nenhum foi entregue duas vezes: ao final, o número
de linhas em `notificacao_entrega` é igual ao número de eventos publicados.

Evidência esperada:

- o app permanece acessível;
- `publicado_em` continua vazio enquanto o worker/broker estiver fora;
- ao reiniciar, o worker publica as linhas pendentes;
- redelivery não cria segunda linha em `notificacao_entrega`;
- mensagens realmente impossíveis de processar aparecem na DLX.

## Paralelismo

`MotorDePrazos.avaliarTodos` divide lotes acima do limiar de 256 prazos entre 4
threads. Ação pesada real: recalcular dias restantes e avaliar os marcos do
calendário processual. O mesmo agregado não é dividido; a implementação volta
ao caminho sequencial para manter a mutação segura.

## Benchmark

Comando (o JaCoCo precisa estar desligado, ver abaixo):

```powershell
.\mvnw.cmd "-Djacoco.skip=true" "-Dtest=BenchmarkPrazosTest" test
```

Metodologia em `BenchmarkPrazosTest`:

- 20.000 prazos, sendo 100 próximos do alerta e 19.900 distantes;
- 5 rodadas de aquecimento e 9 repetições medidas para cada versão;
- lote novo criado antes de cada rodada, com o mesmo conteúdo para as duas versões;
- mediana das 9 repetições como resultado;
- o teste confere que as duas versões geram os mesmos alertas;
- mede só o cálculo de domínio, sem banco nem broker;
- o motor paralelo do benchmark usa limiar 1, para forçar o caminho paralelo.
  Em produção o limiar é 256 (`praxis.prazos.parallel-threshold`).

O tamanho e as repetições podem ser ajustados com `-Dbenchmark.prazos`,
`-Dbenchmark.aquecimento`, `-Dbenchmark.repeticoes` e `-Dbenchmark.threads`.
O teste imprime uma linha `BENCHMARK ambiente` com Java, sistema operacional,
processadores, heap e se o JaCoCo estava ativo.

Ambiente:

| Item | Valor |
|---|---|
| CPU | Intel Core i5-1335U (13ª geração): 10 núcleos (2 de desempenho + 8 de eficiência), 12 threads |
| RAM | 7,7 GB |
| Sistema | Windows 11 Home 10.0.26200 |
| Java | 24.0.2, Java HotSpot 64-Bit Server VM, heap máximo de 1.972 MB |
| Execução | direto na JVM, fora de container, sem o Docker rodando |

### Escalabilidade por número de threads (29/11/2026)

Cada número de threads foi medido em 2 execuções separadas do comando acima,
com `-Dbenchmark.threads=1`, `2`, `4` e `8`. Cada execução já é a mediana de 9
repetições.

![Speedup por número de threads](benchmark-threads.svg)

| Threads | Sequencial (ms) | Paralela (ms) | Speedup | Eficiência (speedup ÷ threads) |
|---:|---:|---:|---:|---:|
| 1 | 742,3 / 697,8 | 755,6 / 715,1 | 0,98x / 0,98x | 98% |
| 2 | 723,6 / 700,1 | 452,5 / 449,9 | 1,60x / 1,56x | 79% |
| 4 | 702,8 / 633,5 | 302,0 / 297,9 | 2,33x / 2,13x | 56% |
| 8 | 721,3 / 664,6 | 243,1 / 263,9 | 2,97x / 2,52x | 34% |

Valores na forma "execução 1 / execução 2". Nestas execuções o notebook estava
**na bateria**, por isso os tempos absolutos são mais altos que os de 28/11,
medidos na tomada (cerca de 270 ms sequencial e 130 ms com 4 threads, de 1,96x a
2,19x em 3 execuções). O speedup, que compara as duas versões na mesma
execução, ficou consistente entre os dois dias.

**Interpretação:**

- **Com 1 thread o custo da paralelização é cerca de 2%** (0,98x): dividir o lote
  e juntar os resultados é barato; o que pesa é a contagem de dias.
- **O ganho é real, mas sublinear.** Com 2 threads a eficiência já cai para 79%,
  e com 8 para 34%. O i5-1335U tem só 2 núcleos de desempenho; a partir da
  terceira thread o trabalho vai para núcleos de eficiência, mais lentos. Além
  disso, a contagem cria muitos `LocalDate`, e alocação e coleta de lixo são
  compartilhadas entre as threads.
- **Por que o padrão é 4 threads.** Passar de 4 para 8 threads rende só mais
  cerca de 0,5x, com o dobro de núcleos ocupados. A varredura roda no worker
  (agendada) ou no app (manual), que também atende HTTP; 4 threads deixam CPU
  livre para o resto. O valor é ajustável em `PRAXIS_PRAZOS_PARALLELISM`.
- **Onde está o gargalo.** Na varredura, é a CPU na contagem de dias úteis. No
  sistema distribuído completo, o tempo de uma varredura real também inclui
  carregar os prazos do PostgreSQL e gravar alertas e outbox; essa parte não foi
  medida e tende a dominar com poucos prazos.

**Cuidado com o JaCoCo.** Com o agente de cobertura ativo (um `mvnw test` comum),
a versão paralela fica de 2 a 4 vezes *mais lenta* que a sequencial. O agente
grava contadores de cobertura compartilhados por todas as threads, e essa
disputa domina o tempo. Por isso o benchmark sempre roda com
`-Djacoco.skip=true`.

Com lotes pequenos, o custo de criar e coordenar as tarefas supera o ganho. Por
isso o motor só paraleliza a partir de 256 prazos. O gargalo medido aqui é a CPU
na contagem de prazos (`diasRestantes` e o calendário). Em um cenário distribuído
completo, banco, rede e RabbitMQ podem passar a ser o gargalo.
