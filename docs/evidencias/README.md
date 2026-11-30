# Evidências da Entrega 2

Saídas reais de execução, para anexar ao relatório. Nada aqui é escrito à mão:
cada arquivo é gerado por um teste ou script.

| Arquivo | Gerado por | Precisa de Docker |
|---|---|---|
| `benchmark-local-<data>.log` | `BenchmarkPrazosTest` e `BenchmarkVarreduraTest` (linhas `BENCHMARK` e `varredura:`) | não |
| `demo-falha-<data>.log` | `scripts/demo-falha.ps1` - queda do worker e do RabbitMQ, outbox antes/durante/depois e log do worker | sim |
| `benchmark-distribuido-<data>.log` | `scripts/benchmark-distribuido.ps1` - vazão e latência com 1 e 2 instâncias, latência outbox → entrega | sim |
| `feriado-entre-instancias-<data>.log` | `scripts/feriado-entre-instancias.ps1` - atraso do calendário entre a 8080 e a 8081 | sim |

Antes da apresentação, com o compose de pé e o banco novo
(`docker compose down -v; docker compose up --build -d`):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\demo-falha.ps1
powershell -ExecutionPolicy Bypass -File scripts\feriado-entre-instancias.ps1
powershell -ExecutionPolicy Bypass -File scripts\benchmark-distribuido.ps1
```

Rode a `demo-falha` primeiro: ela precisa de datas simuladas que ainda geram
alerta, e o benchmark consome algumas.
