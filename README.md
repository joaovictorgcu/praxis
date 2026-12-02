# praxis

Sistema web de gestão para escritórios de advocacia — **processos, prazos e peças**.

Projeto acadêmico da disciplina de Requisitos e Fundamentos de Software (CESAR School), feito com DDD, arquitetura limpa, padrões de projeto GoF, persistência relacional com ORM e cenários BDD automatizados com Cucumber.

![Dashboard: carteira do escritório, próximos prazos, situação da carteira e os avisos do motor de prazos](docs/prototipos/painel-agenda.png)

---

## O problema

Escritório perde causa por **prazo** e perde tempo por **retrabalho**.

- **Nenhum prazo passa em silêncio.** O advogado lança a intimação; o sistema calcula o vencimento pela regra do CPC (dias úteis, feriados do foro, recesso forense), congela a data e avisa o responsável de forma escalonada — 5, 3, 1 e 0 dias antes, e de novo se o prazo for perdido, sem repetir o mesmo aviso.
- **Nenhuma peça sai sem estrutura nem revisão.** Petição, contestação e procuração nascem de um esqueleto fixo (ou de um modelo cadastrado pelo escritório), ficam nos autos, respeitam o segredo de justiça e só são protocoladas depois da revisão do chefe.
- **Nenhum processo novo fica sem dono.** A distribuição procura primeiro um advogado da área do processo, cai para quem está disponível e, no limite, para quem tem menos processos ativos — sempre avisando o escolhido.
- Em volta: processos com linha do tempo, anexos, feriados, modelos, honorários, audiências, clientes, partes contrárias — e o controle de quem pode o quê (advogado × chefe).

## Como rodar

Só é preciso um **JDK 17 ou mais novo** no `PATH` (confira com `java -version`). O Maven vem no wrapper e o banco é H2 em memória: não há mais nada para instalar nem configurar.

Este é o modo de **desenvolvimento**, num processo só. A versão distribuída (PostgreSQL, RabbitMQ, duas instâncias e worker) sobe com `docker compose`: veja [Entrega 2](#entrega-2---execução-distribuída).

```bash
# Linux, macOS ou Git Bash
./mvnw spring-boot:run
```

```powershell
# Windows (PowerShell ou cmd)
.\mvnw.cmd spring-boot:run
```

A primeira execução baixa o Maven e as dependências e demora alguns minutos; as seguintes sobem em segundos. Quando o log mostrar `Started PraxisApplication`, abra <http://localhost:8080/painel> — o painel inteiro é autenticado. `Ctrl+C` encerra. Como o banco é em memória, cada subida começa do zero.

A aplicação sobe com um escritório de mentira montado (processos, prazos em estados diferentes, peça em revisão, clientes, audiência, honorários e anexo), suficiente para percorrer o sistema sem cadastrar nada.

| Papel | Usuário | Senha | OAB |
|---|---|---|---|
| Chefe (admin) | `admin@praxis.adv.br` | `123` | ADMIN |
| Chefe | `carla.mendes@praxis.adv.br` | `praxis123` | PE00001 |
| Advogada | `ana.souza@praxis.adv.br` | `praxis123` | PE12345 |
| Advogado | `bruno.carvalho@praxis.adv.br` | `praxis123` | PE54321 |

Digite o e-mail completo: o campo de login é do tipo e-mail. Ana responde pelo processo público; Bruno, pelo que corre em segredo de justiça. Entre como admin para ver tudo e depois como Ana para sentir o que um advogado *não* pode fazer.

Console do banco em `/h2-console` (JDBC `jdbc:h2:mem:praxis`, usuário `sa`, sem senha).

**Porta 8080 ocupada** (`Port 8080 was already in use` no log): suba em outra porta.

```bash
./mvnw spring-boot:run -Dspring-boot.run.arguments=--server.port=8081
```

```powershell
.\mvnw.cmd spring-boot:run "-Dspring-boot.run.arguments=--server.port=8081"
```

No PowerShell as aspas são obrigatórias. O mesmo `-Dspring-boot.run.arguments=` aceita outras propriedades — `--praxis.dados-exemplo=false` sobe sem o escritório de exemplo.

Para rodar os testes: `./mvnw test` (ou `.\mvnw.cmd test`), detalhes em [Testes](#testes).

## Entrega 2 - execução distribuída

A implementação distribuída usa containers separados para a interface, o banco,
o broker e o processamento assíncrono:

![Arquitetura distribuída: clientes chamam app e app2, que gravam no PostgreSQL; o worker lê o outbox, publica no RabbitMQ, consome a fila e grava a entrega](docs/arquitetura-distribuida.svg)

Por que cada serviço existe separado:

| Serviço | Responsabilidade | Por que separado |
|---|---|---|
| **app** e **app2** | Telas, API REST e regras de negócio | Duas instâncias da mesma aplicação, para provar que a consistência vem do banco e não da memória de uma JVM. |
| **worker** | Publicar o outbox no RabbitMQ e consumir as notificações | Tem outro ciclo de vida que o atendimento HTTP: pode cair ou reiniciar sem que o usuário perceba. É o mesmo artefato, com `SPRING_PROFILES_ACTIVE=prod,worker` e sem servidor HTTP. |
| **postgres** | Fonte da verdade: entidades, `agenda_lock`, outbox e entregas | Estado durável e transacional; o outbox e o lock dependem das transações dele. |
| **rabbitmq** | Fila durável, retry e dead-letter | Desacopla quem gera o alerta de quem o entrega. |

Não transformamos o sistema em microsserviços: as regras de negócio continuam
em um único artefato, e só a entrega de notificações ganhou um processo próprio.

### Banco de dados por modo de execução

| Como sobe | Banco | Esquema |
|---|---|---|
| `mvnw spring-boot:run` / `java -jar` (sem perfil) | H2 em memória, zera a cada subida | Hibernate (`ddl-auto=update`) |
| `docker compose up` (perfil `prod`) | PostgreSQL 16 do container `postgres`, volume `postgres-data` | Flyway, migrações V1 a V12; Hibernate só valida |
| CI (GitHub Actions) | PostgreSQL 16 de serviço | Flyway, como no compose |
| Render (`render.yaml`) | PostgreSQL gerenciado, via `PRAXIS_DB_*` | Flyway |

No perfil `prod` a conexão vem de `PRAXIS_DB_URL` (ou `PRAXIS_DB_HOST`/`PORT`/`NAME`),
`PRAXIS_DB_USER` e `PRAXIS_DB_PASSWORD`. Para consultar o banco do compose:

```powershell
docker compose exec postgres psql -U praxis -d praxis
```

### O papel do RabbitMQ

O RabbitMQ é o broker de mensagens: recebe mensagens de quem produz, guarda em
filas e entrega a quem consome, sem que os dois precisem estar no ar ao mesmo
tempo. No praxis ele carrega os avisos de prazo:

1. A varredura decide que um prazo está em risco e o app grava o aviso em
   `notificacao_outbox`, na mesma transação do alerta. **O app não fala com o
   RabbitMQ**, então broker fora não derruba nem atrasa a tela.
2. O worker lê o outbox e publica no exchange `praxis.notifications` (routing
   key `email.requested`). A mensagem leva só o `evento_id`.
3. O RabbitMQ guarda a mensagem na fila durável `praxis.notifications.email`,
   em disco, e confirma ao worker (publisher confirm). Só então a linha do
   outbox é marcada como publicada.
4. O consumidor do worker pega a mensagem, grava a entrega em
   `notificacao_entrega` (o e-mail é simulado) e só depois dá o ack.
5. Se o consumo falhar 3 vezes, a mensagem vai pela dead-letter exchange
   `praxis.notifications.dead` para a fila `praxis.notifications.email.dead`,
   para inspeção.

O que o broker resolve: **desacopla** quem gera o alerta de quem o entrega,
serve de **buffer** quando a entrega fica lenta ou cai, dá **entrega
confiável** (fila durável, ack, retry, dead-letter) e permite **escalar**
consumidores na mesma fila, cada mensagem indo para um só. Publicação e
consumo estão hoje no mesmo processo (`worker`), mas a fila já separa as duas
pontas: o consumo pode virar outro serviço sem mudar quem publica.

Painel do broker em <http://localhost:15672> (`praxis` / `praxis-local-only`),
aba **Queues and Streams**.

### Rodar

Docker Desktop ou Docker Engine com Compose:

```powershell
docker compose up --build
```

Abra `http://localhost:8080/painel` (login `admin@admin` / `praxis123`), a
segunda instância em `http://localhost:8081/painel` e o RabbitMQ em
`http://localhost:15672` (`praxis` / `praxis-local-only`). O worker reinicia
com `unless-stopped`.

Os testes que acompanham a implementação são:

```powershell
.\mvnw.cmd "-Djacoco.skip=true" "-Dtest=MotorDePrazosParaleloTest,BenchmarkPrazosTest,BenchmarkVarreduraTest,AgendaConsistenciaDistribuidaTest,OutboxResilienciaTest,FeriadoCacheEntreInstanciasTest" test
```

### Notificações confiáveis

Ao gerar um alerta, o sistema grava a trilha de auditoria e uma linha na tabela
`notificacao_outbox` na mesma transação PostgreSQL. O publicador confirma o
envio com publisher confirm, publica com entrega persistente e só então marca
`publicado_em`. Mensagem sem confirmação ou rota continua no outbox e é
tentada novamente.

A fila `praxis.notifications.email` é durável e tem DLX
`praxis.notifications.dead`. O consumidor grava a entrega por `evento_id`;
redelivery com a mesma chave não cria entrega duplicada. Falhas do consumidor
são reprocessadas pelo retry do Spring AMQP e, depois do limite, vão para a
dead-letter queue.

O publicador usa uma transação curta **por evento** e reserva a linha com
`FOR UPDATE SKIP LOCKED`: dá para escalar o `worker` sem publicar o mesmo
evento duas vezes. Cada falha fica registrada na linha (`tentativas`,
`ultimo_erro`), o evento que falhou vai para o fim da fila e, com o broker fora,
o ciclo para na primeira falha em vez de somar timeouts. Tudo coberto por
`OutboxResilienciaTest`, que roda sem Docker. Tabela completa de garantias em
[Entrega 2](docs/entrega2-distribuida.md#comunicação-assíncrona).

### Demonstração de falha

Automatizada, com o log da execução gravado em `docs/evidencias/`:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\demo-falha.ps1
```

O script derruba o worker e depois o RabbitMQ, gera alertas durante cada queda,
mostra os eventos parados no outbox, religa, mede o tempo até drenar e confere
`publicados = entregas` sem duplicata. Passo a passo manual:

1. Suba o ambiente e gere um alerta no fluxo do motor de prazos.
2. Confirme as linhas pendentes com a tabela `notificacao_outbox`.
3. Derrube só o worker:

```powershell
docker compose stop worker
```

4. Gere ou aguarde novos alertas. O app continua funcionando; os eventos
   permanecem no outbox do PostgreSQL.
5. Reinicie:

```powershell
docker compose start worker
docker compose logs --since=30s worker
```

O log deve mostrar a publicação pendente e a entrega. As linhas em
`notificacao_entrega` garantem que um redelivery não duplica a entrega.

Para derrubar o broker em vez do worker:

```powershell
docker compose stop rabbitmq
docker compose start rabbitmq
docker compose logs --since=30s worker
```

### Consistência da agenda

Foram escolhidas consistência forte e transações PostgreSQL para audiências,
porque duas reservas sobrepostas na mesma sala não podem coexistir. A operação
`criar/editar/excluir/reativar` adquire o lock pessimista da linha global
`agenda_lock` antes do `check-then-act`; o `garantirSemConflito` continua sendo
a regra do domínio e o commit torna a reserva visível atomicamente.

A prova principal usa **duas instâncias da aplicação**: os serviços `app`
(porta 8080) e `app2` (porta 8081) do compose, em containers e JVMs separados
e com o mesmo PostgreSQL. Com o ambiente de pé:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\concorrencia-duas-instancias.ps1
```

O script dispara 20 reservas ao mesmo tempo, alternando entre as duas
instâncias, para a mesma sala e o mesmo horário. Resultado esperado: 1 aceita
(201), 19 conflitos (409), e as duas instâncias listam a mesma reserva.
Como são JVMs diferentes, a coordenação só pode vir do banco.

O teste automatizado `AgendaConsistenciaDistribuidaTest` cobre o mesmo cenário
dentro de uma JVM: 16 threads, 1 aceita e 15 rejeitadas.

O calendário de feriados é cacheado em cada instância e tem consistência
eventual com atraso limitado: o cache confere a assinatura da tabela no banco a
cada 1 s, então um feriado cadastrado na 8080 passa a valer na 8081 e no worker
em até 1 s (`FeriadoCacheEntreInstanciasTest` e
`scripts\feriado-entre-instancias.ps1`).

O roteiro completo da apresentação, com a queda do worker e do broker, está em
[docs/roteiro-demonstracao.md](docs/roteiro-demonstracao.md).

### Paralelismo e benchmark

O trecho paralelo avalia lotes independentes de prazos em
[MotorDePrazos.java](src/main/java/school/cesar/praxis/domain/prazo/MotorDePrazos.java).
O executor usa 4 threads; abaixo de 256 prazos ou com o mesmo agregado repetido,
o motor mantém o caminho sequencial para evitar overhead e mutação concorrente.

O benchmark precisa rodar com o JaCoCo desligado. Com o agente de cobertura
ativo, as threads disputam os mesmos contadores e a versão paralela parece
mais lenta que a sequencial.

```powershell
.\mvnw.cmd "-Djacoco.skip=true" "-Dtest=BenchmarkPrazosTest" test
```

Metodologia: 20.000 prazos (100 próximos do alerta), 5 aquecimentos, mediana de
9 repetições e conferência de que as duas versões geram os mesmos alertas. Mede
só o cálculo de domínio, sem banco nem broker, com limiar 1 para forçar o
caminho paralelo.

Ambiente: Intel Core i5-1335U (2 núcleos de desempenho + 8 de eficiência,
12 threads), 7,7 GB de RAM, Windows 11 Home 10.0.26200, Java 24.0.2 HotSpot,
fora de container.

![Speedup por número de threads: 0,98x com 1, 1,6x com 2, 2,2x com 4 e 2,7x com 8](docs/benchmark-threads.svg)

O ganho cresce com as threads, mas cada vez menos: 4 threads dão 2,2x e 8 dão
2,7x. Detalhes, tabela completa e interpretação em
[Entrega 2](docs/entrega2-distribuida.md#benchmark).

De ponta a ponta, com banco (carregar, avaliar e gravar marcos e outbox), a
varredura de 5.000 prazos cai de 504,5 ms para 201,9 ms: **2,50x**. Avaliar é
~95% do tempo sequencial; carregar e gravar somam pouco. Para o sistema
distribuído, `scripts\benchmark-distribuido.ps1` mede vazão e latência com 1 e
2 instâncias e a latência do caminho outbox → entrega.

```powershell
.\mvnw.cmd "-Djacoco.skip=true" "-Dtest=BenchmarkVarreduraTest" test
```

O gargalo é a CPU na contagem de prazos (`diasRestantes` e o calendário), não o
broker. Com lotes pequenos o ganho não compensa o custo das threads, por isso o
motor só paraleliza a partir de 256 prazos.

Detalhes completos em [Entrega 2](docs/entrega2-distribuida.md).

### Evidências

Saídas reais de testes e scripts ficam em [`docs/evidencias/`](docs/evidencias/).
Com o compose de pé e o banco novo (`docker compose down -v; docker compose up --build -d`),
gere as que dependem do Docker nesta ordem:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\demo-falha.ps1
powershell -ExecutionPolicy Bypass -File scripts\feriado-entre-instancias.ps1
powershell -ExecutionPolicy Bypass -File scripts\benchmark-distribuido.ps1
```

### Limites conhecidos da versão distribuída

- **PostgreSQL é ponto único de falha.** Priorizamos consistência a
  disponibilidade: sem o banco, app e worker param de gravar. Réplica com
  failover seria o passo seguinte.
- **Sessão HTTP por instância e sem balanceador.** Se o `app` cair, o `app2`
  continua atendendo, mas quem estava logado no `app` entra de novo.
- **Lock global da agenda.** Reservas de salas diferentes também se
  enfileiram: é o custo da consistência forte, medido no benchmark distribuído.
  Lock por sala é a evolução.
- **Freio de força bruta do login por instância.** Alternando `app` e `app2`,
  quem ataca ganha o dobro de tentativas.

Lista completa em [`docs/limitacoes.md`](docs/limitacoes.md).

## As telas

| | |
|---|---|
| ![Entrar](docs/prototipos/login.png) | **Entrar** — usuário curto ou e-mail. E-mail desconhecido e senha errada dão a mesma mensagem, e o freio de força bruta segura a sexta tentativa. |
| ![Ficha do processo](docs/prototipos/processo-ficha.png) | **Ficha do processo** — linha do tempo, prazos, peças e anexos dos autos. É daqui que se registra andamento e se abre prazo. |
| ![Gerar peça](docs/prototipos/documentos-gerar.png) | **Gerar peça** — escolhido o modelo, a tela pergunta exatamente os campos que o texto usa (`{{marcadores}}`). |
| ![Revisão da peça](docs/prototipos/documento-aprovacao.png) | **Revisão** — peça em revisão só o chefe aprova ou rejeita; o histórico guarda cada transição, e Desfazer volta a última. |
| ![Administração](docs/prototipos/admin-panorama.png) | **Administração** — o escritório inteiro em uma tela: volume de cada cadastro e os avisos emitidos. |

O percurso completo, tela a tela, com as regras que o domínio faz cumprir: [`docs/visita-guiada.md`](docs/visita-guiada.md).

## Como é construído

**Stack:** Java 17 · Spring Boot 4.1.1 (WebMVC, Data JPA, Validation, Thymeleaf) · H2 (dev/test) · PostgreSQL + Flyway (prod) · RabbitMQ (Spring AMQP) · Docker Compose · JUnit 5 · Cucumber 7 · JaCoCo · Maven Wrapper.

![Arquitetura do praxis: as camadas presentation, application, domain e infrastructure, com as setas de dependência apontando para dentro](docs/arquitetura.svg)

Leia o desenho de cima para baixo. O navegador entra sempre pelo `presentation`, que só traduz HTTP — quem decide se a requisição prossegue é a faixa de guardas (sessão, `@SomenteChefe`, CSRF, cabeçalhos de segurança). O `application` não tem regra própria: publica os contratos em `port/in`, orquestra o caso de uso e pede o que precisa do mundo externo por `port/out`. No centro, o `domain` é Java puro — agregados, os serviços que aplicam a lei (`MotorDePrazos`, `CalendarioForense`, distribuição) e os nove padrões de projeto.

A camada de baixo é a única que conhece tecnologia, e a seta pontilhada da direita diz por quê: `infrastructure` **implementa** as portas de saída, em vez de o núcleo depender dela. Trocar H2 por PostgreSQL, ou o e-mail por outro canal, é escrever outro adaptador — nenhuma linha de regra de negócio muda. A única entrada que não vem do navegador é o agendador, que dispara a varredura diária direto no caso de uso.

```
presentation/   REST (/api/**) e web Thymeleaf (/painel/**) — só traduz HTTP em caso de uso
application/    port/in (casos de uso), port/out (repositórios), usecase (orquestração)
domain/         processo, prazo, documento, modelo, anexo, feriado, notificacao,
                honorario, agenda, cliente, partecontraria, distribuicao, usuario — Java puro
infrastructure/ persistence (entity + repository JPA + mapper + adapter de port/out),
                notificacao, scheduler, seguranca (PBKDF2), config
```

A regra de dependência é fácil de enunciar e de verificar: **nada no `domain` importa Spring ou JPA**. As entidades JPA vivem só na infraestrutura (`persistence/entity`) e um mapper as converte para os agregados do domínio, então trocar o ORM não toca em regra de negócio. Na prática, a regra do art. 219 do CPC é testável sem subir Spring, sem banco e sem HTTP.

Nove padrões de projeto, cada um por um problema real — Strategy (regimes de contagem e de honorário), Composite (dias não úteis), Template Method (esqueleto da peça), Interpreter (texto do modelo), Observer (andamento e prazo em risco), Decorator (canais de notificação), Proxy (segredo de justiça), Iterator (linha do tempo) e Chain of Responsibility (distribuição: especialidade → disponibilidade → menor carga). Quem faz o quê, e por quê: [`docs/arquitetura.md`](docs/arquitetura.md).

O front não tem framework nem build: uma folha de estilo, um arquivo de comportamento e Thymeleaf. Sem JavaScript inline, porque a CSP não permite — o comportamento mora em `/js/praxis.js` e é ligado por atributos `data-*`.

## Testes

Três camadas, todas em `./mvnw test`:

| Camada | Onde | O que prova |
|---|---|---|
| Domínio | `src/test/java/.../domain` | Regra pura, sem Spring, banco ou HTTP |
| Contrato HTTP | `src/test/java/.../*HttpTest.java` (MockMvc) | Corpo, status de erro e garantias de front e de sessão |
| BDD | 14 `.feature` com 94 cenários em [`src/test/resources/features`](src/test/resources/features) | Os casos de uso reais contra o banco, não dublês |

Os cenários são escritos em português e cobrem acesso ao painel, motor de prazos, geração de documentos, aprovação, feriados, modelos, anexos, agenda, honorários, distribuição e controle de acesso aos autos sigilosos.

```bash
./mvnw test -Dtest=MotorDePrazosTest    # um teste
./mvnw verify                           # suíte + cobertura JaCoCo
```

O [workflow de CI](.github/workflows/build.yml) roda `verify` com piso de cobertura no JaCoCo e ainda sobe a aplicação no perfil `prod` contra um PostgreSQL de verdade, para provar que a migração do Flyway e as entidades concordam.

## Documentação

| Arquivo | O que tem |
|---|---|
| [`docs/visita-guiada.md`](docs/visita-guiada.md) | As telas em uso e as regras que o domínio faz cumprir |
| [`docs/arquitetura.md`](docs/arquitetura.md) | Arquitetura limpa, DDD nos 4 níveis, padrões, front, segurança e testes |
| [`docs/api-rest.md`](docs/api-rest.md) | Contrato HTTP, com exemplos que mostram as regras funcionando |
| [`docs/entrega2-distribuida.md`](docs/entrega2-distribuida.md) | Relatório da Entrega 2: arquitetura, mensageria, paralelismo, benchmark, consistência e falhas |
| [`docs/roteiro-demonstracao.md`](docs/roteiro-demonstracao.md) | Roteiro da apresentação ao vivo da Entrega 2 |
| [`docs/evidencias/`](docs/evidencias/) | Logs reais dos benchmarks e das demonstrações |
| [`docs/limitacoes.md`](docs/limitacoes.md) | O que esta entrega ainda não faz, e onde trocar |
| [`docs/dominio.md`](docs/dominio.md) | Descrição do domínio e linguagem onipresente |
| [`docs/mapa-historia-usuario.md`](docs/mapa-historia-usuario.md) | Mapa da história do usuário |
| [`docs/praxis.cml`](docs/praxis.cml) | Subdomínios em Context Mapper |
| [`docs/prototipos/`](docs/prototipos/) | As capturas usadas aqui, e o script que as regera |
| [`docs/prazos-e-documentos.md`](docs/prazos-e-documentos.md) | Motor de prazos e geração de peças por dentro: onde cada regra mora, o caminho de cada dado, matriz requisito → código → teste |
| [`docs/relatorio-validacao-prazos-documentos.md`](docs/relatorio-validacao-prazos-documentos.md) | O que foi testado nessas duas funcionalidades, com que resultado, e o que foi corrigido |
| [`docs/apresentacao/`](docs/apresentacao/) | Slides (PDF e PPTX), roteiro de fala, roteiro da demonstração e perguntas prováveis |
| [`docs/declaracao-uso-ia.md`](docs/declaracao-uso-ia.md) | Declaração de uso de IA por participante |
