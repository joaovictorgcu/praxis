# Entrega 2 - Sistema distribuído

Relatório da Parte 2: arquitetura distribuída, comunicação assíncrona,
paralelismo, benchmark, consistência e tolerância a falhas. Cada seção diz
**onde está no código**, **como se reproduz** e **o que foi medido**.

| Requisito | Onde | Como provar |
|---|---|---|
| 1. Arquitetura distribuída | `compose.yaml`, [diagrama](arquitetura-distribuida.svg) | `docker compose up --build -d` e `docker compose ps` |
| 2. Comunicação assíncrona | `infrastructure/messaging`, `NotificadorEmail` | `OutboxResilienciaTest`, `scripts/demo-falha.ps1` |
| 3. Paralelismo | `MotorDePrazos.avaliarTodos` | `BenchmarkPrazosTest`, `BenchmarkVarreduraTest` |
| 4. Benchmark | esta página, [evidências](evidencias/) | os dois testes acima e `scripts/benchmark-distribuido.ps1` |
| 5. Consistência | `AgendaDeAudienciasAppService`, `FeriadoRepositorioJpa` | `scripts/concorrencia-duas-instancias.ps1`, `scripts/feriado-entre-instancias.ps1` |
| 6. Tolerância a falhas | outbox + RabbitMQ + worker | `scripts/demo-falha.ps1` (grava o log em `docs/evidencias/`) |

## Arquitetura

![Arquitetura distribuída do Praxis](arquitetura-distribuida.svg)

| Serviço | Responsabilidade | Por que separado |
|---|---|---|
| **app** e **app2** | Telas, API REST e regras de negócio | Duas JVMs da mesma aplicação: a consistência tem de vir do banco, não da memória de um processo. |
| **worker** | Publica o outbox no RabbitMQ, consome a fila, roda a varredura agendada | Ciclo de vida diferente do HTTP: pode cair ou reiniciar sem o usuário perceber. Mesmo artefato, perfil `prod,worker`, sem servidor HTTP. |
| **postgres** | Fonte da verdade: entidades, `agenda_lock`, outbox e entregas | Estado durável e transacional; outbox e lock dependem das transações dele. |
| **rabbitmq** | Fila durável, retry e dead-letter | Desacopla quem gera o alerta de quem o entrega. |

Não viramos microsserviços: as regras de negócio continuam em um único
artefato, e só a entrega de notificações ganhou um processo próprio. Separar
mais (prazos, documentos, agenda) trocaria transações locais por coordenação
distribuída sem ganho para o volume de um escritório.

## Comunicação assíncrona

Caminho de um alerta: a varredura decide o alerta → `NotificadorEmail` grava
uma linha em `notificacao_outbox` **na mesma transação** do negócio → o worker
publica no RabbitMQ → o consumidor grava em `notificacao_entrega`.

Por que nenhuma mensagem se perde:

| Ponto de falha | Garantia | Código |
|---|---|---|
| App grava o alerta mas o broker está fora | O app nunca fala com o broker: o evento fica no outbox, no PostgreSQL, na mesma transação do alerta | `NotificadorEmail` |
| Worker publica mas o broker não confirma | Publisher confirm: a linha só é marcada depois do `ack`; `nack`, timeout ou mensagem sem rota (`mandatory` + `basic.return`) mantêm a linha pendente | `PublicadorNotificacoesOutbox.publicar` |
| Broker reinicia com mensagens na fila | Exchange e fila duráveis, mensagem `PERSISTENT` | `RabbitMessagingConfiguration` |
| Worker cai no meio da publicação | Uma transação **por evento**: só aquele evento volta a pendente | `publicarPendentes` (TransactionTemplate) |
| Worker cai no meio do consumo | `acknowledge-mode=auto`: o ack sai só depois que o listener e a transação terminam; senão a mensagem volta para a fila | `application-worker.properties` |
| Mensagem entregue duas vezes | Consumidor idempotente: `notificacao_entrega` tem `evento_id` como chave primária | `ConsumidorNotificacoesEmail` |
| Consumidor falha sempre (mensagem venenosa) | Retry 3x com backoff (1 s, 2 s, 4 s) e depois dead-letter `praxis.notifications.email.dead` | `application-worker.properties`, DLX na fila |
| Um evento problemático no outbox | Ordem `tentativas, criado_em`: o que falhou vai para o fim e não segura os demais; `tentativas` e `ultimo_erro` ficam visíveis na linha | migração `V11`, `reservarProximoPendente` |
| Mais de um worker | `SELECT ... FOR UPDATE SKIP LOCKED`: cada worker reserva linhas diferentes; nenhum evento é publicado duas vezes em paralelo | `NotificacaoOutboxJpaRepository` |

Com o broker fora, o publicador para o ciclo na primeira falha (em vez de
somar um timeout por evento) e tenta de novo no ciclo seguinte, a cada 1 s.

Teste automatizado, sem Docker (broker substituído por um dublê que cai,
recusa ou confirma; banco real): `OutboxResilienciaTest`, 6 cenários - broker
fora, broker volta e drena, nack, evento com falha não trava a fila, dois
workers sem publicação duplicada, redelivery com entrega única.

## Consistência

### Audiências: consistência forte

Duas audiências na mesma sala e horário não podem coexistir, nem por um
instante. Toda gravação de audiência (`criar/editar/excluir/reativar`) faz
`SELECT ... FOR UPDATE` na linha `agenda_lock` antes do check-then-act; a regra
`garantirSemConflito` continua no domínio e o commit torna a reserva visível
atomicamente. Como são JVMs diferentes, `synchronized` não resolveria: quem
coordena é o PostgreSQL.

```powershell
docker compose up --build -d
powershell -ExecutionPolicy Bypass -File scripts\concorrencia-duas-instancias.ps1
```

20 reservas simultâneas para a mesma sala e horário, alternadas entre `app` e
`app2`. Validação de 28/11/2026 (PostgreSQL 16): **1 aceita (201) e 19
conflitos (409)** - 10 rejeitados na 8080, 9 na 8081 - em 379 ms, e as duas
instâncias listaram a mesma audiência. `AgendaConsistenciaDistribuidaTest`
cobre o mesmo cenário dentro de uma JVM (16 threads, 1 aceita).

O preço é a vazão de escrita: o lock é global, então reservas de salas
diferentes também se enfileiram. O `scripts/benchmark-distribuido.ps1` mede
isso (ver [Benchmark](#benchmark)). Lock por sala é a evolução natural.

### Prazos: forte no estado, eventual na notificação

Marcos alertados e o registro da varredura são gravados na mesma transação: a
varredura repetida não repete aviso. A notificação sai pelo outbox, com
consistência eventual - chega segundos depois, sem perda nem duplicação.

### Calendário de feriados: eventual com atraso limitado (≤ 1 s)

Cada instância guarda os feriados em cache, porque o calendário pergunta dia a
dia ao contar um prazo. Na versão anterior o cache só era limpo na instância
que gravou: um feriado cadastrado na 8080 **nunca** chegava à 8081 nem ao
worker, e o mesmo prazo aberto nas duas instâncias vencia em datas
diferentes. Corrigido em `FeriadoRepositorioJpa`: o cache guarda a assinatura
da tabela (`count(*)`, `max(id)`) e a confere no banco no máximo a cada
`praxis.feriados.cache-verificacao-ms` (1 s). Na instância que grava, vale na
hora; nas outras, em até 1 s.

Por que não forte aqui: ir ao banco a cada dia contado multiplicaria as
consultas por dias × prazos em toda varredura, e feriado é cadastro raro, feito
com antecedência. Um segundo de atraso não muda nenhum prazo real.

- `FeriadoCacheEntreInstanciasTest`: duas instâncias do adaptador sobre o mesmo
  banco - cadastro e remoção propagam; o intervalo limita o atraso.
- `scripts/feriado-entre-instancias.ps1`: cadastra na 8080 e mede quanto a
  8081 demora a enxergar (e a remoção).

## Tolerância a falhas

### Automatizado, com evidência gravada

```powershell
docker compose up --build -d
powershell -ExecutionPolicy Bypass -File scripts\demo-falha.ps1            # worker e broker
powershell -ExecutionPolicy Bypass -File scripts\demo-falha.ps1 -Cenario rabbitmq
```

Para cada cenário o script derruba o serviço (`docker compose stop`), confirma
que o app responde, gera alertas com datas simuladas, mostra os eventos
parados no outbox (com o broker fora, também `tentativas` e `ultimo_erro`),
religa, mede o tempo até o outbox drenar e confere `publicados = entregas`,
sem entrega duplicada e sem publicado órfão. Tudo o que aparece na tela, mais
os logs do worker, vai para `docs/evidencias/demo-falha-<data>.log`.

### Validação realizada (28/11/2026)

Ambiente: Docker Desktop 4.100, Engine 29.9.3 sobre WSL 2, 12 CPUs e 3,9 GB
para o Docker. Alertas gerados pelo botão **Rodar Varredura** do painel, com
datas simuladas.

| Cenário | Outbox durante a falha | Depois de religar | App durante a falha |
|---|---|---|---|
| Fluxo normal | 14 de 14 publicados | 14 entregas | HTTP 200 |
| Worker parado, 3 varreduras | 20 eventos: 14 publicados, **6 pendentes** | 20 publicados, 20 entregas, 0 pendentes | HTTP 200 |
| RabbitMQ parado, 4 varreduras | 27 eventos: 20 publicados, **7 pendentes**; log: `falha ao publicar; evento permanece no outbox para nova tentativa` | drenado cerca de 9 s após o broker ficar saudável: 27 publicados, 27 entregas | HTTP 200 |

Nenhum evento perdido, nenhum entregue duas vezes.

O passo a passo manual (para mostrar ao vivo) está em
[roteiro-demonstracao.md](roteiro-demonstracao.md).

## Paralelismo

`MotorDePrazos.avaliarTodos` divide lotes de 256 prazos ou mais entre 4
threads (`praxis.prazos.parallelism`). A tarefa pesada real é recalcular os
dias restantes de cada prazo no calendário forense e avaliar os marcos de
alerta. Cada lote é independente; o mesmo agregado nunca é dividido (com
agregado repetido o motor volta ao caminho sequencial, para manter a mutação
segura). Abaixo de 256 prazos o custo de coordenar as threads supera o ganho.

O escritório de exemplo tem poucos prazos, então a varredura da demonstração
roda sequencial; o ganho aparece nos benchmarks abaixo, com milhares de prazos.

## Benchmark

O JaCoCo precisa estar desligado: com o agente de cobertura ativo as threads
disputam os mesmos contadores e a versão paralela fica de 2 a 4 vezes *mais
lenta*.

### 1. Só a CPU: `BenchmarkPrazosTest`

```powershell
.\mvnw.cmd "-Djacoco.skip=true" "-Dtest=BenchmarkPrazosTest" test
```

- 20.000 prazos (100 próximos do alerta), 5 aquecimentos, mediana de 9
  repetições, lote novo a cada rodada, conferência de que as duas versões
  geram os mesmos alertas; limiar 1 para forçar o caminho paralelo.
- Ajustável: `-Dbenchmark.prazos`, `-Dbenchmark.aquecimento`,
  `-Dbenchmark.repeticoes`, `-Dbenchmark.threads`.

Escalabilidade por número de threads (29/11/2026; Intel Core i5-1335U, 2
núcleos de desempenho + 8 de eficiência, 12 threads, 7,7 GB, Windows 11,
Java 24, na bateria; 2 execuções por linha):

![Speedup por número de threads](benchmark-threads.svg)

| Threads | Sequencial (ms) | Paralela (ms) | Speedup | Eficiência |
|---:|---:|---:|---:|---:|
| 1 | 742,3 / 697,8 | 755,6 / 715,1 | 0,98x / 0,98x | 98% |
| 2 | 723,6 / 700,1 | 452,5 / 449,9 | 1,60x / 1,56x | 79% |
| 4 | 702,8 / 633,5 | 302,0 / 297,9 | 2,33x / 2,13x | 56% |
| 8 | 721,3 / 664,6 | 243,1 / 263,9 | 2,97x / 2,52x | 34% |

Reprodução em outra máquina (30/11/2026; 16 processadores lógicos, Java 17,
na tomada), 4 threads: **327,7 ms → 100,0 ms, 3,28x**
([log](evidencias/benchmark-local-20261130.log)).

### 2. Varredura de ponta a ponta, com banco: `BenchmarkVarreduraTest`

```powershell
.\mvnw.cmd "-Djacoco.skip=true" "-Dtest=BenchmarkVarreduraTest" test
```

Roda o caso de uso `VarrerPrazosService` inteiro: carregar os prazos em
aberto, avaliar, gravar marcos, trilha, notificações (outbox) e a execução.
5.000 prazos (100 alertam), feriados reais do calendário, 3 aquecimentos,
mediana de 7 repetições; cada rodada numa transação desfeita no fim, para todas
partirem do mesmo estado. Banco H2 no mesmo processo.

Resultado (30/11/2026; 16 processadores lógicos, Java 17):

| Versão | Mediana | Carregar | Avaliar | Gravar |
|---|---:|---:|---:|---:|
| Sequencial | 504,5 ms | ~10-20 ms | ~485 ms | ~3 ms |
| Paralela (4 threads) | 201,9 ms | ~20-40 ms | ~155 ms | ~3 ms |
| **Speedup** | **2,50x** | | | |

As fases vêm da linha `varredura: prazos=... carregar_ms=... avaliar_ms=...
gravar_ms=...` que o `VarrerPrazosService` registra a cada execução
([log completo](evidencias/benchmark-local-20261130.log)).

### 3. Sistema distribuído: `scripts/benchmark-distribuido.ps1`

```powershell
docker compose up --build -d
powershell -ExecutionPolicy Bypass -File scripts\benchmark-distribuido.ps1
```

Mede, com 1 instância (8080) e com 2 (8080 + 8081), mesma concorrência (16) e
mesmo volume (400 pedidos, 3 repetições, mediana, 50 pedidos de aquecimento
descartados):

- **leitura** - `GET /api/prazos/agenda`;
- **escrita** - `POST /api/audiencias`, cada pedido numa sala diferente (sem
  conflito de regra, mas passando pelo `agenda_lock`);
- **caminho assíncrono** - p50/p95/máximo entre `criado_em` no outbox e
  `entregue_em`, medido no banco.

Grava vazão, p50 e p95 em `docs/evidencias/benchmark-distribuido-<data>.log`.
Na validação local do script contra uma instância (H2, fora do Docker), a
leitura ficou em ~2.300 req/s (p50 3 ms) e a escrita em ~780 req/s (p50 11 ms);
os números do compose saem do script, no ambiente da apresentação.

### Interpretação: onde está o gargalo

- **Na varredura, a CPU no calendário - não o banco.** Com banco na conta,
  *avaliar* é ~95% do tempo sequencial; carregar 5.000 prazos custa ~12% da
  versão paralela e gravar 100 alertas no outbox, ~1%. Por isso o paralelismo
  rende 2,5x mesmo de ponta a ponta. O ponto quente exato é
  `FeriadosDoForo.suspende`: para cada dia contado, percorre a lista de
  feriados. Por isso a varredura com feriados reais (benchmark 2) é mais cara
  por prazo que a do benchmark 1, com calendário vazio. A próxima otimização
  seria pré-calcular os dias não úteis por ano no cache de feriados.
- **O ganho é sublinear.** 2 threads dão 79% de eficiência e 8 dão 34%: o
  i5-1335U tem só 2 núcleos de desempenho, e a contagem aloca muitos
  `LocalDate` (alocação e GC são compartilhados). Ficamos em 4 threads: de 4
  para 8 rende só ~0,5x a mais com o dobro de núcleos, e o app também atende
  HTTP.
- **No PostgreSQL de verdade, carregar cresce** (rede e serialização entre
  containers), e a parte sequencial da varredura aumenta - a lei de Amdahl diz
  que o speedup de ponta a ponta cai junto. A linha `varredura:` no log do
  `app` e do `worker` mostra essa divisão no ambiente distribuído.
- **Na escrita de audiência, o gargalo é o lock global, por decisão.** A
  segunda instância não deve aumentar a vazão de reservas, porque todas passam
  pelo mesmo `agenda_lock`; é o custo explícito da consistência forte. Leitura
  não pega lock e deve escalar até o PostgreSQL virar o limite.
- **No caminho assíncrono, o piso é o polling.** O outbox é lido a cada 1 s
  (`praxis.outbox.poll-interval-ms`), então a latência criado → entregue fica
  na casa de 1 s. Dá para baixar o intervalo, trocando latência por consultas.

## Testes da Entrega 2

```powershell
.\mvnw.cmd "-Djacoco.skip=true" "-Dtest=MotorDePrazosParaleloTest,BenchmarkPrazosTest,BenchmarkVarreduraTest,AgendaConsistenciaDistribuidaTest,OutboxResilienciaTest,FeriadoCacheEntreInstanciasTest,MigracaoFlywayTest" test
```

| Teste | Prova |
|---|---|
| `MotorDePrazosParaleloTest` | paralelo e sequencial geram os mesmos alertas |
| `BenchmarkPrazosTest` | ganho do paralelismo só na CPU |
| `BenchmarkVarreduraTest` | ganho de ponta a ponta, com banco, e a divisão por fase |
| `AgendaConsistenciaDistribuidaTest` | 16 reservas simultâneas, 1 aceita |
| `OutboxResilienciaTest` | broker fora/volta, nack, fila não trava, 2 workers sem duplicar, redelivery idempotente |
| `FeriadoCacheEntreInstanciasTest` | feriado gravado numa instância vale na outra |
| `MigracaoFlywayTest` | migrações V1-V11 aplicadas e validadas pelo Hibernate |
