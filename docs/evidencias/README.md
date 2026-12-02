# Evidências

Saídas reais de execução, para anexar aos relatórios. Nada aqui é escrito à mão:
cada arquivo é gerado por um teste ou script.

## Motor de prazos e geração de peças

| Arquivo | Gerado por | Precisa de Docker |
|---|---|---|
| `e2e-prazos-documentos-<data>.log` | `scripts/e2e-prazos-documentos.sh` - 58 verificações por HTTP contra a aplicação no ar: contagem, ciclo de vida, varredura, geração, download, sigilo, versões e telas | não |

Para refazer: suba a aplicação (`./mvnw spring-boot:run`) e rode
`bash scripts/e2e-prazos-documentos.sh | tee docs/evidencias/e2e-prazos-documentos-<data>.log`.
Os `.log` desta pasta não são versionados (`*.log` está no `.gitignore`); a saída de referência
desse roteiro está no apêndice de
[`../relatorio-validacao-prazos-documentos.md`](../relatorio-validacao-prazos-documentos.md).
As capturas de tela usadas na apresentação
estão em [`../apresentacao/prints`](../apresentacao/prints) e são regeradas por
[`../apresentacao/capturas.mjs`](../apresentacao/capturas.mjs).

## Entrega 2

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
