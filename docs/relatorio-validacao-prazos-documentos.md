# Relatório de validação — motor de prazos e geração de peças

O que foi executado para afirmar que as duas funcionalidades funcionam de ponta a ponta,
com que resultado, o que foi encontrado e corrigido, e o que continua limitado.
Descrição técnica do que está sendo validado: [`prazos-e-documentos.md`](prazos-e-documentos.md).

## 1. Resumo

| Verificação | Resultado |
|---|---|
| Compilação (Java 17) | sucesso, sem aviso de API depreciada |
| Testes de unidade, HTTP (MockMvc) e BDD | **384 executados, 382 passam**. As 2 falhas são de audiências e já estavam na `main` (ver abaixo). Os 41 testes desta revisão passam todos; sem eles a suíte tinha 343 |
| Testes de integração (`*IT`) | 13 executados, 0 falhas |
| Piso de cobertura (JaCoCo) | atendido |
| Cenários BDD | 94 (eram 90); 4 novos na geração de peças. 93 passam; o que falha é de audiências |
| Validação por HTTP na aplicação no ar | **58 verificações, 0 falhas** ([saída completa no apêndice](#apêndice--saída-do-roteiro-de-ponta-a-ponta)) |
| Capturas de tela reais | 17, em [`apresentacao/prints`](apresentacao/prints) |

Ambiente: Windows 11, OpenJDK 17.0.19 (Microsoft), Maven Wrapper 3.9.16, H2 em memória
(perfil padrão), 02/12/2026. O perfil `prod` (PostgreSQL + Flyway) **não foi executado nesta
máquina**, que não tem Docker; como esta revisão não mudou nenhuma migração nem entidade, o que
cobre esse perfil é o `MigracaoFlywayTest` (Flyway + `ddl-auto=validate` em H2 modo PostgreSQL).

### Estado da `main` na integração

Antes do push, o trabalho foi rebaseado sobre a `main` (commit `2269d6f`, de 30/11), que trouxe
audiências com cliente e parte contrária obrigatórios e a migração V12. A suíte e o roteiro por HTTP
foram executados de novo **depois** da integração; os números acima são desse código.

A `main` já chegou com o CI vermelho — `Tests run: 343, Failures: 2` — por dois testes do módulo de
audiências que não acompanharam a regra nova:

| Teste | O que acontece |
|---|---|
| `CadastrosRelacionadosHttpTest.criaPartesEAudienciasPelaTela` | envia o formulário de audiência sem `clienteId` e `parteContrariaId`; a tela agora responde 400 |
| BDD "Editar uma audiência válida" (`agenda_de_audiencias.feature`) | espera que a edição troque o nome da parte autora; o nome agora vem do cliente cadastrado |

Eles **não foram alterados aqui**: decidir se o teste está desatualizado ou se a regra nova tem um
defeito é de quem mantém o módulo. Com esta revisão a suíte tem 384 testes e as mesmas 2 falhas;
nenhum teste de prazos ou de peças falha. Enquanto os dois não forem corrigidos, o `verify` para na
fase de testes (use `-Dmaven.test.failure.ignore=true` para seguir até a cobertura) e o CI do
repositório continua vermelho.

## 2. Como reproduzir

```powershell
.\mvnw.cmd verify "-Dmaven.test.failure.ignore=true"   # suíte inteira + cobertura (segue apesar das 2 falhas de audiências)
.\mvnw.cmd "-Djacoco.skip=true" "-Dtest=CamposDasPecasTest,LeituraDosAutosDoProcessoTest,PrazoMapperTest,DocumentoMapperTest,GeracaoDePecasHttpTest,PrazoHttpTest" test
```

```bash
./mvnw spring-boot:run                              # em um terminal
bash scripts/e2e-prazos-documentos.sh               # em outro (Linux, macOS ou Git Bash)
```

## 3. Testes automatizados desta fatia

| Camada | Classe / arquivo | Casos | O que prova |
|---|---|---:|---|
| Domínio | `MotorDePrazosTest` | 9 | contagem em dias úteis e corridos, régua de alertas, política |
| Domínio | `CicloDeVidaDoPrazoTest` | 13 | suspensão, retomada, dilação, dobro, cancelar/reabrir, quem pode encerrar, teto de segurança |
| Domínio | `AvisoDePerdaTest`, `MotorDePrazosParaleloTest` | 4 | marco `VENCIDO`; varredura paralela gera os mesmos alertas |
| Domínio | `CalendarioDeFeriadosTest` | 11 | recorrência, abrangência, recesso, feriado na contagem |
| Domínio | `GeracaoDeDocumentosTest` | 10 | Template Method, Proxy, habilitar/revogar OAB |
| Domínio | **`CamposDasPecasTest`** (novo) | 7 | campo declarado ⇄ campo usado no texto, padrões, ortografia, campos do modelo |
| Domínio | `ModeloDeDocumentoTest` | 11 | Interpreter, reservados, esqueleto por modelo |
| Domínio | `VersoesDaPecaTest` | 7 | edição por estado, regenerar/restaurar, exclusão, LCS, perguntas da tela |
| Domínio | **`LeituraDosAutosDoProcessoTest`** (novo) | 5 | quem lê os autos do processo sigiloso; exigência compartilhada |
| Infraestrutura | **`PrazoMapperTest`** (novo) | 5 | prazo, trilha e varredura vão e voltam do JPA sem perda; vencimento não é recalculado |
| Infraestrutura | **`DocumentoMapperTest`** (novo) | 5 | peça, histórico, campos (com `&`, `=`, `;`, acento), versão e modelo vão e voltam |
| HTTP | `PrazoHttpTest` | 12 | ficha, ações pela tela, API do ciclo de vida, validação, `podeEncerrar`, relógio, painel |
| HTTP | **`GeracaoDePecasHttpTest`** (novo) | 8 | catálogo de campos, gerar e baixar, sigilo na geração, tela, regeneração |
| HTTP | `VersoesDocumentoHttpTest`, `ModeloHttpTest` | 7 | versões pela tela e pela API; modelo pela API |
| BDD | `motor_de_prazos.feature` | 7 | os 7 critérios de aceitação do motor |
| BDD | `ciclo_de_vida_do_prazo.feature` | 6 | ciclo de vida com a trilha gravada |
| BDD | `geracao_de_documentos.feature` | 9 | os 5 critérios de aceitação + campos + sigilo na geração |
| BDD | `cadastro_de_modelos.feature`, `versoes_da_peca.feature` | 14 | modelos e texto versionado |

Casos de erro cobertos: dado inválido (400), estado que não admite a operação (409),
inexistente (404), segredo de justiça (403), sem sessão (401), corpo que falha na validação (400).

## 4. Validação de ponta a ponta na aplicação no ar

`scripts/e2e-prazos-documentos.sh` não sobe nada: usa a aplicação já no ar, faz login como advogada
(Ana, OAB PE12345), outro advogado (Bruno, PE54321) e chefe, e confere 58 respostas reais.

| Bloco | Verificações | Destaques |
|---|---:|---|
| Motor de prazos | 26 | 5 dias úteis de 04/09/2026 → 14/09; dobro → 21/09; dias corridos com prorrogação; suspender → retomar → dilatar com os vencimentos esperados; trilha; permissão de cancelar; varredura com data simulada, idempotência, escalonamento, prazo cumprido fora da varredura |
| Geração de peças | 16 | catálogo de campos; download com `charset=UTF-8` e nome de arquivo; texto com ortografia correta, valor da causa e pedido principal; peça por modelo com marcador, dado dos autos e lacuna visível |
| Segredo de justiça na geração | 6 | 403 para OAB sem acesso; responsável gera; Proxy barra a leitura; auditoria registra a geração negada, com a etiqueta "Negado" |
| Texto versionado | 5 | editar, regenerar, comparar (LCS), restaurar, bloqueio em revisão |
| Telas | 5 | campos novos no formulário, painel, ficha do prazo |

### Conferência manual de um cálculo

Prazo aberto pela tela em 02/12/2026: intimação **27/11/2026**, 15 dias úteis, foro PE/Recife.

| Dias contados | Observação |
|---|---|
| 30/11, 01, 02, 03, 04/12 | 5 |
| 07/12 | 6 |
| 08/12 | não conta: Nossa Senhora da Conceição, feriado da comarca de Recife |
| 09, 10, 11/12 | 9 |
| 14, 15, 16, 17, 18/12 | 14 |
| 19/12 a 20/01 | não contam: fim de semana e recesso forense (20/12 a 20/01) |
| **21/01/2027** | 15 → vencimento original |

Suspensão em 01/12 (saldo congelado: 14 dias úteis) e retomada em 02/12 → **22/01/2027**.
Dilação de 2 dias → **26/01/2027**. Os três valores são os que a ficha do prazo mostrou
([captura](apresentacao/prints/06-ficha-prazo-trilha.png)).

## 5. Problemas encontrados e corrigidos

| # | Problema | Como foi encontrado | Correção | Teste que impede a volta |
|---|---|---|---|---|
| 1 | Advogada sem acesso gerava peça em processo sigiloso e passava a constar como habilitada nela | Teste por HTTP na aplicação no ar | Geração exige poder ler os autos do processo; recusa auditada | `GeracaoDePecasHttpTest.sigiloNaGeracao`, BDD "quem nao pode ler os autos sigilosos…" |
| 2 | Tela de geração não oferecia valor da causa, pedido principal nem qualificação do outorgante | Comparação entre os campos lidos pelo gerador e os inputs do template | Campos declarados no domínio; tela gerada a partir deles | `CamposDasPecasTest`, `GeracaoDePecasHttpTest.telaDeGeracao` |
| 3 | Peças e modelos de exemplo com palavras sem acento | Leitura do texto baixado | Texto corrigido | `CamposDasPecasTest.ortografiaDasPecas` |
| 4 | Download `text/plain` sem charset | Cabeçalhos da resposta | `text/plain;charset=UTF-8` | `GeracaoDePecasHttpTest.gerarEBaixar` |
| 5 | `POST /api/prazos` inválido devolvia corpo sem `erro`; com campo obrigatório ausente (`fatal`, `quantidadeDias`), devolvia a mensagem interna do leitor de JSON | Teste por HTTP | Handler de validação no `TratadorDeErrosRest`; campos do corpo validados com mensagem fixa (`PrazoRestController.NovoPrazo`, `Dilacao`) | `PrazoHttpTest.corpoInvalido` |
| 6 | Geração sem tipo respondia "a peça null não tem gerador compilado" | Teste por HTTP | Mensagem própria | `GeracaoDePecasHttpTest.semTipoNemModelo` |
| 7 | "Sob sua responsabilidade" do painel contava pelo nome do usuário | Leitura do controller | Conta pela OAB (`ItemAgenda.sobResponsabilidadeDe`) | `PrazoHttpTest.meusPrazosPelaOab` |
| 8 | Painel mostrava os avisos mais antigos; o alerta recém-emitido ficava fora | Captura de tela após a varredura | Mais recentes primeiro | `PrazoHttpTest.avisosMaisRecentesPrimeiro` |
| 9 | Agenda e varredura sem data usavam o relógio do sistema, não o do domínio | Leitura dos controllers | `Relogio` injetado | `PrazoHttpTest.agendaEVarreduraUsamORelogio` |
| 10 | Escritório logado (sem OAB) gravava a peça com autor em branco | Leitura do caso de uso | Sai em nome do responsável | `GeracaoDePecasHttpTest.escritorioGeraEmNomeDoResponsavel` |
| 11 | Asserções "não deve conter" com texto sem acento, que a peça nunca teve | Revisão dos testes | Texto das asserções corrigido | os próprios testes |
| 12 | Regras de permissão repetidas em controller e serviço | Leitura do código | Movidas para os agregados | `CicloDeVidaDoPrazoTest.quemPodeEncerrar`, `VersoesDaPecaTest.perguntasDaTela` |
| 13 | A geração negada aparecia na tela de auditoria sem a etiqueta de resultado ("—"), e o resumo dizia só "leitura barrada pelo Proxy" | Captura de tela | `auditoria.html` mostra "Negado" para qualquer evento negado | `GeracaoDePecasHttpTest.sigiloPelaTela` |
| 14 | A tela de modelos escrevia "serao pedidos ao gerar a peca" (texto vindo do JavaScript) | Captura de tela | Texto corrigido em `praxis.js` | — (texto de interface; conferido na captura `17-modelos.png`) |

Durante a escrita dos testes novos, um deles falhou por depender da ordem de execução (o acesso
concedido em um teste valia no seguinte). Foi corrigido no próprio teste, usando uma OAB sem acesso.

O próprio roteiro `scripts/e2e-prazos-documentos.sh` também teve um defeito: na forma em que foi
gravado no repositório (com `set -u`), a função `api()` lia um quarto parâmetro que nem sempre é
passado, e 15 verificações falharam por erro do script, não da aplicação. Corrigido (`${4:-}`) e
reexecutado contra uma instância recém-subida: 58 de 58. A saída reproduzida no apêndice é a da
execução feita depois da integração com a `main`.

## 6. Regressão

A refatoração (mapeadores, pacotes de casos de uso, controllers do painel) foi validada pela suíte
existente antes de qualquer teste novo: os **339 testes que existiam naquele momento passaram sem
alteração de expectativa**, exceto as asserções negativas listadas no item 11. Depois da integração
com a `main`, a suíte tem 384 testes; falham só os dois de audiências descritos na seção 1. As URLs, os nomes de campos do formulário antigo (`fatos`, `fundamentos`…) e os corpos JSON
continuam aceitos. Acréscimos compatíveis: campo `podeEncerrar` em `GET /api/prazos/{id}` e
endpoint `GET /api/documentos/pecas`.

Mudança de comportamento intencional: `POST /api/documentos` em processo sigiloso agora responde
403 para OAB sem acesso aos autos (antes 200).

## 7. Validação do PDF da apresentação

Registrada em [`apresentacao/README.md`](apresentacao/README.md): número de páginas, links
internos conferidos e inspeção visual das páginas.

## 8. Limitações

- A `main` está com 2 testes de audiências falhando (herdados, de outro módulo): o CI do repositório
  fica vermelho até serem corrigidos por quem mantém o módulo.
- Perfil `prod` (PostgreSQL) e a pilha do `docker compose` não foram executados nesta máquina.
- A varredura agendada (cron das 7h) não foi esperada em relógio real: o job chama o mesmo caso de
  uso da varredura manual, que foi exercitado; o `VarreduraDePrazosJob` em si não tem teste próprio.
- O envio de e-mail é simulado (ver [`limitacoes.md`](limitacoes.md)); o que se validou foi a
  gravação do aviso no painel, na tabela `notificacao` e no outbox.
- A interface foi validada por requisição HTTP e por captura de tela em Chrome headless; não houve
  teste em outros navegadores.

## Apêndice — saída do roteiro de ponta a ponta

Saída completa de `bash scripts/e2e-prazos-documentos.sh`, executado contra a aplicação no ar com o
`.jar` do código já integrado com a `main`. Os arquivos `.log` de `docs/evidencias/` não são
versionados, por isso a saída fica aqui.

```text
# E2E Praxis - motor de prazos e geracao de pecas - 2026-12-02 12:56:28 -0300
# base: http://localhost:8080 | java: openjdk version "17.0.19" 2026-04-21 LTS

## 1. Motor de prazos
  [OK]    criterio 1: 5 dias uteis da intimacao de 04/09/2026 vencem em 14/09/2026 (07/09 e fim de semana nao contam)
  [OK]    prazo em dobro (art. 183): 10 dias uteis, vence 21/09/2026
  [OK]    dias corridos: 8 dias da intimacao de 04/09 caem em 12/09 (sabado) e prorrogam para 14/09
  [OK]    abre prazo de 10 dias uteis (intimacao 27/11): vence 14/12 (08/12 nao conta)
  [OK]    suspender desde 01/12: situacao SUSPENSO
  [OK]    cumprir prazo suspenso e recusado (409, art. 314)
  [OK]    retomar em 02/12: saldo restituido, vence 15/12 (art. 221)
  [OK]    dilatar +3: vence 18/12, original continua 14/12
  [OK]    ficha: trilha com ABERTURA, SUSPENSAO, RETOMADA e DILACAO
  [OK]    ficha (responsavel logada): podeEncerrar = true
  [OK]    ficha (outro advogado): podeEncerrar = false
  [OK]    cancelar por quem nao e responsavel nem chefe: 409 com a regra
  [OK]    responsavel cancela
  [OK]    chefe reabre
  [OK]    varredura simulando 11/12: E2E Replica (vence 18/12) alerta ATENCAO com 5 dias
  [OK]    varredura: prazo fatal vencido em aberto gera VENCIDO (aviso de perda)
  [OK]    varredura: prazo comum (nao fatal) nao alerta na politica padrao
  [OK]    mesma varredura de novo: nenhum alerta repetido (idempotencia por marco)
  [OK]    varredura em 15/12: o mesmo prazo escalona para URGENTE (3 dias)
  [OK]    alerta emitido fica na trilha do prazo (evento ALERTA)
  [OK]    cumprir: situacao CUMPRIDO
  [OK]    prazo cumprido sai da varredura
  [OK]    execucao da varredura gravada com quem pediu e a data simulada
  [OK]    corpo invalido: 400 no formato {erro} dizendo os campos
  [OK]    campo ausente: 400 citando o campo, sem erro interno do leitor de JSON
  [OK]    prazo inexistente: 404

## 2. Geracao de pecas
  [OK]    catalogo: peticao inicial pede fatos, fundamentos, valorCausa e pedidoPrincipal
  [OK]    gera peticao inicial (rascunho)
  [OK]    download: Content-Type text/plain com charset UTF-8 declarado
  [OK]    download: anexo com nome de arquivo
  [OK]    peca: enderecamento a comarca do processo
  [OK]    peca: ortografia (crase e acento)
  [OK]    peca: valor da causa informado
  [OK]    peca: pedido principal informado
  [OK]    peca: assinatura com a OAB do responsavel
  [OK]    download sem login: 401
  [OK]    sem tipo e sem modelo: mensagem clara
  [OK]    peca avulsa sem modelo: 400
  [OK]    peca por modelo: marcador trocado pelo valor
  [OK]    peca por modelo: dado dos autos sem digitar ({{cliente}})
  [OK]    peca por modelo: campo nao informado vira lacuna visivel
  [OK]    peca por modelo: mantem o esqueleto (assinatura)

## 3. Segredo de justica na geracao
  [OK]    OAB sem acesso aos autos nao gera peca em processo sigiloso: 403
  [OK]    a recusa explica o motivo
  [OK]    o responsavel pelo processo gera normalmente
  [OK]    OAB nao habilitada nao le a peca sigilosa: 403 (Proxy)
  [OK]    auditoria de acesso registra a geracao negada
  [OK]    auditoria mostra a geracao negada com a etiqueta Negado

## 4. Texto versionado
  [OK]    editar: versao 2
  [OK]    regenerar com campo novo: versao 3
  [OK]    comparar v1 x v3: 1 linha incluida e 1 removida (LCS)
  [OK]    restaurar v1: vira a versao 4 (historico so cresce)
  [OK]    em revisao o texto nao muda: 409 (State)

## 5. Telas
  [OK]    tela de geracao: campo Valor da Causa (antes inexistente)
  [OK]    tela de geracao: campo Pedido Principal
  [OK]    tela de geracao: campo Qualificacao do Outorgante
  [OK]    painel: resumo do dia
  [OK]    ficha do prazo: trilha

## Resultado: 58 verificacoes OK, 0 falha(s)
```
