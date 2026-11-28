# Entrega 2 - Sistema Distribuido

## Arquitetura

```text
Browser
  |
  v
Praxis app (:8080) ---- PostgreSQL
  |                         ^  |
  | outbox gravado junto    |  | resultado visivel
  v                         |  v
Praxis worker (sem HTTP) -> RabbitMQ -> consumidor
                                  |
                                  v
                         dead-letter queue
```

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

Prazos usam consistência forte no estado principal: marcos alertados e execução
da varredura são persistidos na mesma transação. O relatório do alerta é
assíncrono por outbox, que é entregue com eventual consistency sem perda nem
duplicação lógica.

## Falha

Comandos de demonstração:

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

Metodologia em `BenchmarkPrazosTest`:

- 5.000 prazos;
- 100 próximos do alerta e 4.900 distantes;
- 2 aquecimentos e 5 repetições medindo cada versão;
- mediana usada como resultado;
- Java 21.0.7 e 4 processadores disponíveis;
- apenas tempo de cálculo de domínio, sem banco/broker.

Última execução local:

| Versão | Mediana |
|---|---:|
| Sequencial | 952,130 ms |
| Paralela, 4 threads | 494,997 ms |
| Speedup | 1,92x |

O benchmark confirma ganho real, mas também mostra que o overhead pode dominar
em lotes pequenos. Por isso o threshold existe no motor. Nos dados maiores, o
custo fica na avaliação CPU-bound dos prazos; banco, rede e RabbitMQ podem ser
o gargalo em um cenário distribuído completo e devem ser medidos com carga HTTP
na apresentação.
