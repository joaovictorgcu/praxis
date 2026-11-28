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
| Chefe (admin) | `admin` | `123` | ADMIN |
| Chefe | `carla.mendes` | `praxis123` | PE00001 |
| Advogada | `ana.souza` | `praxis123` | PE12345 |
| Advogado | `bruno.carvalho` | `praxis123` | PE54321 |

Sem `@`, o sistema completa o domínio. Ana responde pelo processo público; Bruno, pelo que corre em segredo de justiça. Entre como `admin` para ver tudo e depois como `ana.souza` para sentir o que um advogado *não* pode fazer.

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

A implementação distribuída usa containers separados para a interface, banco,
broker e processamento assíncrono:

```text
Navegador -> app:8080 -> PostgreSQL
                    \-> outbox no PostgreSQL -> worker -> RabbitMQ -> consumidor
PostgreSQL e RabbitMQ têm volumes/estado durável; o worker pode reiniciar.
```

- **app**: Spring Boot, HTTP e persistência.
- **worker**: o mesmo artefato com `SPRING_PROFILES_ACTIVE=prod,worker`, sem
  servidor HTTP. Publica o outbox no RabbitMQ e entrega notificações.
- **postgres**: fonte forte de consistência das entidades e das tabelas de
  outbox/entrega.
- **rabbitmq**: desacoplamento, fila durável e dead-letter queue.

### Rodar

Docker Desktop ou Docker Engine com Compose:

```powershell
docker compose up --build
```

Abra `http://localhost:8080/painel` e `http://localhost:15672` (RabbitMQ:
`praxis` / `praxis-local-only`). O worker reinicia com `unless-stopped`.

Os testes que acompanham a implementação são:

```powershell
.\mvnw.cmd "-Dtest=MotorDePrazosParaleloTest,BenchmarkPrazosTest,AgendaConsistenciaDistribuidaTest" test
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

### Demonstração de falha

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

O teste `AgendaConsistenciaDistribuidaTest` lançou 16 gravações simultâneas
para uma mesma sala e horário. O resultado esperado e reproduzido pelo teste é
1 audiência aceita e 15 conflitos rejeitados.

### Paralelismo e benchmark

O trecho paralelo avalia lotes independentes de prazos em
[MotorDePrazos.java](src/main/java/school/cesar/praxis/domain/prazo/MotorDePrazos.java).
O executor usa 4 threads; abaixo de 256 prazos ou com o mesmo agregado repetido,
o motor mantém o caminho sequencial para evitar overhead e mutação concorrente.

Metodologia registrada em `BenchmarkPrazosTest`:

- 5.000 prazos de entrada;
- 100 prazos próximos do alerta e 4.900 distantes;
- calendário em memória, sem I/O de banco/broker;
- 2 rodadas de aquecimento e 5 repetições medidas;
- mediana das 5 repetições;
- Java 21.0.7, máquina deste desenvolvimento, 4 processadores disponíveis;
- compara o mesmo lote criado antes de cada rodada.

Resultado registrado pela última execução localizada:

| Versão | Mediana |
|---|---:|
| Sequencial | 952.130 ms |
| Paralelo, 4 threads | 494.997 ms |
| Speedup | 1,92x |

O gargalo desta execução é o custo de CPU na contagem de prazos
(`diasRestantes`/calendário), não o broker. Com lotes pequenos o ganho não
compensa o overhead de threads; por isso existe o limiar de 256 prazos. O
resultado é um benchmark local pontual e deve ser repetido em ambiente final
para a apresentação.

Detalhes completos em [Entrega 2](docs/entrega2-distribuida.md).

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

**Stack:** Java 17 · Spring Boot 4.1.1 (WebMVC, Data JPA, Validation, Thymeleaf) · H2 (dev/test) · PostgreSQL + Flyway (prod) · JUnit 5 · Cucumber 7 · JaCoCo · Maven Wrapper.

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
| BDD | 12 `.feature` com 78 cenários em [`src/test/resources/features`](src/test/resources/features) | Os casos de uso reais contra o banco, não dublês |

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
| [`docs/limitacoes.md`](docs/limitacoes.md) | O que esta entrega ainda não faz, e onde trocar |
| [`docs/dominio.md`](docs/dominio.md) | Descrição do domínio e linguagem onipresente |
| [`docs/mapa-historia-usuario.md`](docs/mapa-historia-usuario.md) | Mapa da história do usuário |
| [`docs/praxis.cml`](docs/praxis.cml) | Subdomínios em Context Mapper |
| [`docs/prototipos/`](docs/prototipos/) | As capturas usadas aqui, e o script que as regera |
| [`docs/declaracao-uso-ia.md`](docs/declaracao-uso-ia.md) | Declaração de uso de IA por participante |
