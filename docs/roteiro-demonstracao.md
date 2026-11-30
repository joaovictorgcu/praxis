# Roteiro da demonstração - Entrega 2

Roteiro para apresentar ao vivo a execução distribuída do Praxis. Cada passo
traz o comando, o que mostrar e o que deve aparecer na tela. Todos os comandos
são em PowerShell, rodados na raiz do repositório.

Tempo estimado: 15 a 20 minutos.

## 0. Antes da apresentação

- Docker Desktop aberto e em execução (ícone da baleia sem aviso).
- Portas 8080, 8081 e 15672 livres.
- Subir tudo uma vez antes, para a imagem já estar construída e o build não
  consumir tempo da apresentação:

```powershell
docker compose up --build -d
docker compose ps
```

Todos os serviços devem aparecer como `running`, e `postgres` e `rabbitmq` como
`healthy`. Para começar a demo com o banco limpo:

```powershell
docker compose down -v
docker compose up -d
```

Abas para deixar abertas no navegador:

| Aba | Endereço | Login |
|---|---|---|
| Praxis, instância 1 | http://localhost:8080/painel | `admin@admin` / `praxis123` |
| Praxis, instância 2 | http://localhost:8081/painel | `admin@admin` / `praxis123` |
| RabbitMQ | http://localhost:15672 | `praxis` / `praxis-local-only` |

Atalho para consultar o banco, usado várias vezes abaixo:

```powershell
function Sql($q) { docker compose exec -T postgres psql -U praxis -d praxis -c $q }
```

## 1. Arquitetura em execução (2 min)

```powershell
docker compose ps
```

Mostrar os 5 serviços: `app` e `app2` (duas instâncias da aplicação, cada uma
em seu container e sua JVM), `worker` (o mesmo artefato, sem HTTP),
`postgres` e `rabbitmq`.

No RabbitMQ, em **Queues and Streams**, mostrar a fila
`praxis.notifications.email` (durável) e a fila de dead-letter.

## 2. Fluxo normal: alerta → outbox → broker → entrega (3 min)

1. Na instância 1, abrir o painel e ir até **Todos os Prazos do Período**.
2. Em **Simular Data**, escolher uma data alguns dias à frente e clicar em
   **Rodar Varredura**. A varredura gera os alertas dos prazos que entram na
   régua (5, 3, 1 e 0 dias).
3. Mostrar o outbox:

```powershell
Sql "select id, destinatario, left(assunto, 50) as assunto, criado_em, publicado_em from notificacao_outbox order by criado_em desc limit 10;"
```

4. Mostrar o worker publicando e entregando:

```powershell
docker compose logs --since=1m worker
```

O log deve ter linhas `notificacao publicada no RabbitMQ: evento=...` e
`[e-mail simulado] entregue: evento=...`.

```powershell
Sql "select count(*) as total, count(publicado_em) as publicados, count(*) - count(publicado_em) as pendentes from notificacao_outbox;"
Sql "select count(*) as entregas from notificacao_entrega;"
```

Com o worker de pé, `pendentes` fica em 0 depois de alguns segundos.

## 3. Queda do worker (4 min)

```powershell
docker compose stop worker
```

1. Mostrar que o app continua respondendo: recarregar http://localhost:8080/painel.
2. Rodar de novo a varredura, com **Simular Data** num dia **diferente** do
   passo 2 (cada marco só alerta uma vez; uma data nova gera alertas novos).
3. Mostrar que os eventos ficaram pendentes no PostgreSQL:

```powershell
Sql "select count(*) - count(publicado_em) as pendentes from notificacao_outbox;"
```

`pendentes` maior que 0: nada foi perdido, só ficou guardado.

4. Religar o worker:

```powershell
docker compose start worker
docker compose logs -f worker
```

O log mostra a publicação dos eventos pendentes e as entregas. `Ctrl+C` sai do
log. Conferir:

```powershell
Sql "select count(*) - count(publicado_em) as pendentes from notificacao_outbox;"
```

`pendentes` volta a 0.

## 4. Queda do broker (3 min)

```powershell
docker compose stop rabbitmq
```

1. O app continua no ar. Rodar a varredura com outra data simulada.
2. O worker não consegue publicar, então os eventos ficam no outbox:

```powershell
docker compose logs --since=1m worker
Sql "select count(*) - count(publicado_em) as pendentes from notificacao_outbox;"
```

O log mostra `falha ao publicar; evento permanece no outbox para nova tentativa`.

3. Religar o broker:

```powershell
docker compose start rabbitmq
docker compose logs -f worker
```

Depois de o RabbitMQ ficar `healthy`, o worker reconecta, publica os pendentes
e `pendentes` volta a 0.

4. Sem duplicação: o número de entregas é igual ao número de eventos publicados,
   mesmo com redelivery (a chave é `evento_id`):

```powershell
Sql "select (select count(*) from notificacao_outbox where publicado_em is not null) as publicados, (select count(*) from notificacao_entrega) as entregas;"
```

## 5. Atualização simultânea entre duas instâncias (3 min)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\concorrencia-duas-instancias.ps1
```

O script entra nas duas instâncias (`app` na 8080 e `app2` na 8081) e dispara 20
reservas ao mesmo tempo, alternando entre elas, todas para a mesma sala e o
mesmo horário. Resultado esperado:

```text
Aceitas (201):    1
Conflitos (409):  19
...
  http://localhost:8080: 1 audiencia(s) -> DEMO-xxxx-N
  http://localhost:8081: 1 audiencia(s) -> DEMO-xxxx-N
RESULTADO: OK - 1 reserva aceita e 19 conflitos rejeitados entre 2 instancias.
```

O que explicar: são duas JVMs diferentes, então nenhum `synchronized` ou lock
em memória resolveria. Quem coordena é o PostgreSQL: cada gravação faz
`SELECT ... FOR UPDATE` na linha `agenda_lock` antes de verificar conflito, e a
regra do domínio (`garantirSemConflito`) rejeita as demais. As duas instâncias
leem a mesma reserva.

Para reforçar no banco:

```powershell
Sql "select sala, numero_processo, data_hora_inicio from audiencias where sala like 'Sala Demo%' order by id desc limit 5;"
```

Para mais carga: `-Tentativas 50`.

### 5b. Calendário consistente entre instâncias (1 min)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\feriado-entre-instancias.ps1
```

Cadastra um feriado na 8080 e mede quanto a 8081 demora a enxergá-lo, e
depois a remoção. Esperado: menos de 1 s nos dois sentidos. O que explicar:
cada instância tem cache de feriados (o calendário pergunta dia a dia); o cache
confere a assinatura da tabela no banco a cada 1 s. É consistência eventual com
atraso limitado, escolhida porque feriado é cadastro raro e ir ao banco a cada
dia contado custaria caro em toda varredura.

### Plano B: tudo automatizado

Se faltar tempo ou algo travar ao vivo, os passos 2 a 4 rodam sozinhos e
deixam o log em `docs/evidencias/`:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\demo-falha.ps1
```

Rode antes da apresentação também, para já ter a evidência no repositório.
Use um banco novo (`docker compose down -v; docker compose up -d`): cada marco
de prazo alerta uma vez só, e o script precisa de datas que ainda geram alerta.

## 6. Paralelismo e benchmark (2 min)

Rodar fora do Docker, com o JaCoCo desligado:

```powershell
.\mvnw.cmd "-Djacoco.skip=true" "-Dtest=BenchmarkPrazosTest" test
```

Procurar no log as duas linhas `BENCHMARK ambiente` e `BENCHMARK prazos`.
Comparar com a tabela de [entrega2-distribuida.md](entrega2-distribuida.md#benchmark).
Explicar por que o ganho fica perto de 2x com 4 threads e por que o JaCoCo
precisa estar desligado.

Gargalo com banco: mostrar a tabela do `BenchmarkVarreduraTest` (2,50x de
ponta a ponta; avaliar ~95% do tempo) e, no ambiente de pé, as linhas
`varredura: ... carregar_ms=... avaliar_ms=... gravar_ms=...`:

```powershell
docker compose logs app | Select-String "varredura: prazos="
```

Sistema distribuído (rodar antes, leva ~1 min; mostrar o log gerado):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\benchmark-distribuido.ps1
```

O que explicar: leitura ganha com a segunda instância; escrita de audiência
não, porque todas passam pelo mesmo `agenda_lock` - o custo da consistência
forte, escolhido de propósito.

## 7. Encerrar

```powershell
docker compose down
```

`docker compose down -v` apaga também o volume do banco.

## Se algo der errado

| Sintoma | O que fazer |
|---|---|
| `docker` não é reconhecido | Docker Desktop não está instalado ou não foi aberto. |
| `port is already allocated` | Outro programa usa 8080/8081/15672. Feche-o ou troque a porta no `compose.yaml`. |
| Login falha no script | Confira `-Usuario` e `-Senha`. No compose o padrão é `admin@admin` / `praxis123`. |
| `app2` reinicia em loop | `docker compose logs app2`. Normalmente o `app` ainda estava migrando o banco; espere e ele sobe sozinho. |
| Varredura não gera alerta novo | Use uma **Simular Data** que ainda não foi usada; cada marco alerta uma vez só. |
| Worker não publica depois de voltar o broker | Espere o RabbitMQ ficar `healthy` (`docker compose ps`) e veja `docker compose logs worker`. |
