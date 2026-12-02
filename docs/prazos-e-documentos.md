# Motor de prazos e geração de peças — documentação técnica

Documentação das duas funcionalidades de alta complexidade descritas em
[`mapa-historia-usuario.md`](mapa-historia-usuario.md): **motor de prazos processuais com
alertas** e **geração de documentos por template**. Cada afirmação aponta para o arquivo,
a classe, o método, o endpoint ou a tabela reais. Onde algo não pôde ser comprovado no
código, está dito.

- Arquitetura geral do projeto: [`arquitetura.md`](arquitetura.md)
- Contrato HTTP completo: [`api-rest.md`](api-rest.md)
- O que foi testado e com que resultado: [`relatorio-validacao-prazos-documentos.md`](relatorio-validacao-prazos-documentos.md)
- Slides: [`apresentacao/`](apresentacao/)

Todos os caminhos de código abaixo são relativos a `src/main/java/school/cesar/praxis/`.

---

## 1. Escopo e origem dos requisitos

| Funcionalidade | História | Critérios de aceitação |
|---|---|---|
| Motor de prazos com alertas | "Como advogado responsável, quero ser avisado com antecedência dos prazos que estão vencendo, para não sofrer preclusão." | 7 critérios em `mapa-historia-usuario.md`, automatizados em `motor_de_prazos.feature` e `ciclo_de_vida_do_prazo.feature` |
| Geração de documentos por template | "Como advogado, quero gerar petição inicial, contestação e procuração a partir de template, para não redigir a estrutura da peça na mão a cada processo." | 5 critérios em `mapa-historia-usuario.md`, automatizados em `geracao_de_documentos.feature`, `cadastro_de_modelos.feature` e `versoes_da_peca.feature` |

Fora do escopo (Release 2 no mapa de histórias, **não implementado**): exportar a peça em
`.docx`/`.pdf`, assinatura digital, sincronização com Google Calendar. A peça é **texto puro**.

O fluxo de aprovação da peça (rascunho → revisão → aprovada → protocolada, padrão State) é de
outro integrante; aqui ele aparece só onde toca a geração: o estado decide se o texto ainda
pode mudar.

## 2. Onde cada responsabilidade mora

A regra de dependência é a da arquitetura limpa: **`presentation` → `application` → `domain`**,
e `infrastructure` implementa as portas de saída. Nada em `domain` importa Spring ou JPA.

```mermaid
flowchart TB
    subgraph P["presentation — só traduz HTTP"]
        REST["rest/ PrazoRestController · DocumentoRestController · ModeloRestController · TratadorDeErrosRest"]
        WEB["web/ AgendaWebController · PrazoWebController · ProcessoWebController · DocumentoWebController · ModeloWebController"]
    end
    subgraph A["application — orquestra"]
        IN["port/in  PrazosUseCases · DocumentosUseCases · ModelosUseCases"]
        UC["usecase/prazo · usecase/documento"]
        OUT["port/out  PrazoRepositorio · HistoricoDePrazoRepositorio · ExecucaoVarreduraRepositorio · DocumentoRepositorio · VersaoDocumentoRepositorio · ModeloRepositorio"]
    end
    subgraph D["domain — regra, Java puro"]
        DP["prazo/ Prazo · MotorDePrazos · ContagemPrazoStrategy · CalendarioForense · PoliticaDeAlerta"]
        DD["documento/ GeradorDocumento · CampoDaPeca · DocumentoGerado · DocumentoProxy · ComparadorDeVersoes"]
        DM["modelo/ ModeloDocumento · TextoModelo · GeradorPorModelo"]
        DC["compartilhado/ PoliticaDeLeituraDosAutos · ProxyDeAcesso · Relogio"]
    end
    subgraph I["infrastructure — tecnologia"]
        AD["persistence/adapter *RepositorioJpa"]
        MP["persistence/mapper PrazoMapper · DocumentoMapper"]
        EN["persistence/entity *Entity"]
        JOB["scheduler/ VarreduraDePrazosJob"]
        NOT["notificacao/ NotificadorPainel · NotificadorEmail · NotificadorAuditoria"]
        CFG["config/ DominioConfig · ModelosIniciais · FeriadosIniciais"]
    end
    REST --> IN
    WEB --> IN
    JOB --> IN
    IN -.implementado por.-> UC
    UC --> D
    UC --> OUT
    AD -.implementa.-> OUT
    AD --> MP --> EN
    NOT -.implementa.-> D
```

| Camada | Pacote | Classes desta fatia | Responsabilidade |
|---|---|---|---|
| Domínio | `domain/prazo` | `Prazo`, `MotorDePrazos`, `ContagemPrazoStrategy` (`ContagemDiasUteis`, `ContagemDiasCorridos`), `CalendarioForense`, `RegraDiaNaoUtil` (`FimDeSemana`, `RecessoForense`, `FeriadosDoForo`, `FeriadosFixos`), `PoliticaDeAlerta`, `NivelAlerta`, `AlertaPrazo`, `PeriodoSuspensao`, `PrerrogativaPrazo`, `RegimeContagem`, `SituacaoPrazo`, `EventoPrazo`, `TipoEventoPrazo`, `ExecucaoVarredura`, `OrigemVarredura` | Contagem legal, ciclo de vida, régua de alertas |
| Domínio | `domain/documento` | `GeradorDocumento`, `PeticaoInicial`, `Contestacao`, `Procuracao`, `CampoDaPeca`, `DadosDocumento`, `TipoDocumento`, `DocumentoGerado`, `DocumentoProxy`, `VersaoDocumento`, `OrigemVersao`, `ComparadorDeVersoes`, `LinhaComparada` | Esqueleto da peça, peça materializada, versões |
| Domínio | `domain/modelo` | `ModeloDocumento`, `CodigoModelo`, `TextoModelo`, `ExpressaoTexto` (`Literal`, `ReferenciaCampo`), `ContextoTexto`, `GeradorPorModelo` | Modelo cadastrável e a linguagem `{{campo}}` |
| Domínio | `domain/compartilhado` | `PoliticaDeLeituraDosAutos`, `ProxyDeAcesso`, `ConteudoRestrito`, `VerificadorDeAcessoAoProcesso`, `RegistradorDeAuditoria`, `Relogio` | Segredo de justiça e tempo |
| Aplicação | `application/port/in` | `PrazosUseCases`, `DocumentosUseCases`, `ModelosUseCases` | Contratos dos casos de uso |
| Aplicação | `application/usecase/prazo` | `AbrirPrazoService`, `CicloDeVidaPrazoService`, `CumprirPrazoService`, `ConsultarAgendaService`, `VarrerPrazosService`, `TextoDaTrilhaDePrazo` | Orquestração e transação dos prazos |
| Aplicação | `application/usecase/documento` | `GerarDocumentoService`, `BaixarDocumentoService`, `ListarDocumentosService`, `EdicaoDocumentoService`, `VersoesDocumentoService`, `PermissaoDocumentoService`, `ModeloAppService` (e `FluxoAprovacaoDocumentoService`, do fluxo de aprovação) | Orquestração e transação das peças |
| Aplicação | `application/port/out` | `PrazoRepositorio`, `HistoricoDePrazoRepositorio`, `ExecucaoVarreduraRepositorio`, `DocumentoRepositorio`, `VersaoDocumentoRepositorio`, `ModeloRepositorio` | O que os casos de uso pedem ao mundo externo |
| Infraestrutura | `infrastructure/persistence` | `adapter/*RepositorioJpa`, `mapper/PrazoMapper`, `mapper/DocumentoMapper`, `entity/*Entity`, `repository/*JpaRepository` | JPA; nada disso é visto pelo domínio |
| Infraestrutura | `infrastructure/scheduler` | `VarreduraDePrazosJob` | Varredura diária (cron `0 0 7 * * MON-FRI`) |
| Apresentação | `presentation/rest`, `presentation/web` | controllers listados no diagrama | HTTP → comando de caso de uso → resposta |

## 3. Motor de prazos

### 3.1 Modelo de domínio

- **`Prazo`** (`domain/prazo/Prazo.java`) é raiz de agregado. Referencia o processo por identidade
  (`NumeroCnj`) e copia o `Advogado` responsável na abertura — não navega para o agregado `Processo`.
- **Vencimento original** é calculado no construtor e nunca muda. **Vencimento vigente** só muda por
  fato registrado no próprio prazo: suspensão/retomada, dilação.
- **`MotorDePrazos`** (serviço de domínio) escolhe a `ContagemPrazoStrategy` pelo `RegimeContagem`,
  deriva o `NivelAlerta` pela `PoliticaDeAlerta`, marca o nível no agregado e publica o evento aos
  `ObservadorProcesso` (Observer).
- **`CalendarioForense`** combina regras `RegraDiaNaoUtil` (Composite): `FimDeSemana`, `RecessoForense`
  (20/12 a 20/01, regra de lei, no código) e `FeriadosDoForo` (cadastro, filtrado pelo foro do escritório:
  `praxis.foro.uf` / `praxis.foro.comarca`).

### 3.2 Regras de negócio — onde estão e o que as prova

| Regra | Onde | Teste |
|---|---|---|
| Dias úteis: conta a partir do dia seguinte à intimação e só dia útil (CPC arts. 219 e 224) | `ContagemDiasUteis.calcularVencimento` | `MotorDePrazosTest.contagemEmDiasUteis`; BDD "contagem em dias uteis ignora fim de semana e feriado" |
| Dias corridos: todo dia conta; vencimento em dia sem expediente prorroga para o próximo dia útil | `ContagemDiasCorridos.calcularVencimento` | `MotorDePrazosTest.diasCorridosProrrogaVencimento` |
| Recesso forense de 20/12 a 20/01 não conta (CPC art. 220) | `RecessoForense.suspende` | `CalendarioDeFeriadosTest.regrasDeLeiIndependemDoCadastro` |
| Feriado cadastrado só vale no foro a que se aplica (nacional, UF, comarca) | `FeriadosDoForo`, `Feriado.suspendeExpediente` | `CalendarioDeFeriadosTest` |
| Vencimento congelado: feriado cadastrado depois não move prazo já lançado | construtor de `Prazo`; `PrazoMapper.paraDominio` não recalcula | BDD de feriados "o vencimento do prazo ja lancado deve continuar"; `PrazoMapperTest.prazoIdaEVolta` |
| Prazo em dobro (CPC arts. 180, 183, 186, 229) | `PrerrogativaPrazo.multiplicador`, `Prazo.diasEfetivos` | `CicloDeVidaDoPrazoTest.prazoEmDobro`; BDD "prazo em dobro para a Fazenda Publica" |
| Suspensão congela o saldo; retomada restitui exatamente o que faltava (CPC art. 221) | `Prazo.suspender`, `Prazo.retomar`, `Prazo.saldoNaSuspensao` | `CicloDeVidaDoPrazoTest.suspensaoERetomada` |
| Suspensão: exige motivo; não pode ser futura, anterior à intimação, posterior ao vencimento nem sobreposta | `Prazo.suspender` | `CicloDeVidaDoPrazoTest.regrasDaSuspensao`, `duasSuspensoes` |
| Dilação soma dias e só cabe antes de encerrado o prazo regular (CPC art. 139, VI e parágrafo único); máximo de 365 dias | `Prazo.dilatar` | `CicloDeVidaDoPrazoTest.dilacao`; `PrazoHttpTest.dilacaoTardia` (409) |
| Prazo suspenso não pode ser cumprido (CPC art. 314) nem entra na varredura | `Prazo.cumprir`, `Prazo.estaEmAberto` | `CicloDeVidaDoPrazoTest.suspensoForaDaVarredura` |
| Cancelar e reabrir: só o responsável pelo prazo ou o chefe | `Prazo.podeSerEncerradoPor`, `Prazo.exigirPermissaoParaEncerrar` | `CicloDeVidaDoPrazoTest.quemPodeEncerrar`; BDD "so o responsavel ou o chefe cancelam e reabrem o prazo" |
| Régua de alertas: 5, 3, 1 e 0 dias contáveis; sempre o nível mais severo aplicável | `NivelAlerta`, `PoliticaDeAlerta.nivelPara` | `MotorDePrazosTest.alertaEscalonaENaoRepete` |
| Cada nível é emitido uma única vez por prazo (idempotência por marco) | `Prazo.registrarAlerta`, `MotorDePrazos.calcularAlerta` | BDD "o mesmo nivel de alerta nao e reenviado no mesmo dia" |
| Vencido em aberto tem marco próprio (`VENCIDO`), distinto de "vence hoje" | `PoliticaDeAlerta.nivelVencido` | `AvisoDePerdaTest` |
| Prazo comum (não fatal) não alerta na política padrão | `PoliticaDeAlerta.padrao` | `MotorDePrazosTest.prazoComumNaoAlerta` |
| Mudança de vencimento reinicia a régua | `Prazo.recalcular` (limpa `alertasEmitidos`) | `CicloDeVidaDoPrazoTest.reguaReiniciada` |
| Contagem que não converge para em 3.650 dias, em vez de travar | `ContagemPrazoStrategy.exigirDentroDoLimite` | `CicloDeVidaDoPrazoTest.tetoDeSeguranca` |

Nenhuma regra de contagem foi criada nesta revisão: todas já estavam no domínio e nos critérios
de aceitação.

### 3.3 Fluxo: abrir prazo

**Origem → processamento → destino**

```
Formulário "Abrir Prazo" da ficha do processo (templates/processo.html)
  → POST /painel/processos/{numero}/prazos        ProcessoWebController.abrirPrazo
     (ou POST /api/prazos                         PrazoRestController.abrir)
  → PrazosUseCases.AbrirPrazo.Comando             numeroProcesso, descricao, intimacao, quantidadeDias,
                                                  fatal, regime, prerrogativa, autor (da sessão)
  → AbrirPrazoService.executar  (@Transactional)
      ProcessoRepositorio.porNumero               → responsável pelo processo (vira o responsável do prazo)
      MotorDePrazos.estrategiaPara(regime)        → ContagemDiasUteis | ContagemDiasCorridos
      new Prazo(...)                              → vencimento = contagem.calcularVencimento(intimacao, diasEfetivos)
      PrazoRepositorio.salvar                     → PrazoRepositorioJpa → PrazoMapper → tabela prazo
      HistoricoDePrazoRepositorio.registrar       → tabela prazo_evento (evento ABERTURA)
  → resposta: mensagem "Prazo aberto: vence em dd/MM/yyyy" (tela) ou JSON com vencimento (API)
```

| Informação | De onde vem |
|---|---|
| Processo, descrição, intimação, dias, regime, prerrogativa, fatal | Formulário ou corpo JSON (`PrazoRestController.NovoPrazo`, validado com `@NotBlank`/`@NotNull`/`@Positive`) |
| Advogado responsável | `Processo.getResponsavel()` — nunca do formulário |
| Quem abriu (autor do evento) | `UsuarioLogado` da sessão HTTP |
| Feriados | Tabela `feriado`, pelo cache de `FeriadoRepositorioJpa`, filtrados pelo foro do escritório |
| Data de hoje | `Relogio` (bean `relogio` em `DominioConfig`) |

**Exemplo real** (executado no sistema em 02/12/2026): intimação em **27/11/2026**, 15 dias úteis.
Contam 30/11, 01–04/12, 07/12, 09–11/12 e 14–18/12 (14 dias); 08/12 é feriado da comarca de Recife
e de 20/12 a 20/01 é recesso. O 15º dia é **21/01/2027**. Suspenso em 01/12 e retomado em 02/12, o
vencimento vai para **22/01/2027**; com dilação de 2 dias, para **26/01/2027**. O vencimento original
continua 21/01/2027 na ficha.

### 3.4 Fluxo: ciclo de vida (suspender, retomar, dilatar, cumprir, cancelar, reabrir)

Todas as operações seguem o mesmo roteiro, numa transação só:

```
POST /painel/prazos/{id}/{acao}   (PrazoWebController)   ou   POST /api/prazos/{id}/{acao}   (PrazoRestController)
  → CicloDeVidaPrazoService | CumprirPrazoService
      PrazoRepositorio.porId            → agregado Prazo
      prazo.suspender|retomar|dilatar|cumprir|cancelar|reabrir(...)   ← o domínio valida e recalcula
      PrazoRepositorio.salvar           → prazo, prazo_suspensao
      HistoricoDePrazoRepositorio.registrar → prazo_evento (vencimento de antes e de depois, autor, detalhe)
```

O texto do campo `detalhe` de cada evento é montado em um lugar só: `TextoDaTrilhaDePrazo`.
A ficha (`GET /painel/prazos/{id}`, `GET /api/prazos/{id}`) vem de
`PrazosUseCases.ConsultarPrazo` e traz `podeEncerrar`, calculado pelo agregado para quem consulta.

### 3.5 Fluxo: varredura e alertas

```
Disparo: VarreduraDePrazosJob (07h, seg–sex)  → VarrerPrazos.executarHoje()
         POST /painel/varredura [hoje=data]    → AgendaWebController.varrer
         POST /api/prazos/varredura [?hoje=]   → PrazoRestController.varrer
  → VarrerPrazosService.executar  (@Transactional)
      PrazoRepositorio.emAberto()                       → só situacao = EM_ABERTO
      MotorDePrazos.avaliarTodos(prazos, dataReferencia)
          para cada prazo: dias restantes (Strategy) → nível (PoliticaDeAlerta) → Prazo.registrarAlerta
          publica PrazoEmRisco | PrazoVencido → AdvogadoResponsavel (Observer)
              → Notificador (Decorator): painel → e-mail (notificacao_outbox) → auditoria (notificacao)
      PrazoRepositorio.salvar(prazos alertados)         → prazo.alertas_emitidos
      HistoricoDePrazoRepositorio.registrar             → prazo_evento (ALERTA)
      ExecucaoVarreduraRepositorio.registrar            → varredura_execucao (mesmo sem alerta)
  → resultado: quantos prazos avaliados e quais alertas
```

- Com 256 prazos ou mais, `avaliarTodos` divide o lote entre 4 threads (Entrega 2; ver
  [`entrega2-distribuida.md`](entrega2-distribuida.md)). Os eventos são publicados depois, na thread
  que chamou, dentro da transação.
- O e-mail não sai na hora: `NotificadorEmail` grava em `notificacao_outbox` e o worker entrega.
- O log `varredura: prazos=… carregar_ms=… avaliar_ms=… gravar_ms=…` mostra o tempo de cada fase.

### 3.6 Agenda e painel

`GET /painel` (`AgendaWebController.agenda`) e `GET /api/prazos/agenda` usam
`PrazosUseCases.ConsultarAgenda` → `ConsultarAgendaService` → `PrazoRepositorio.agendaAte(limite)`
(prazos em aberto com vencimento até o limite; padrão: hoje + 30 dias, pelo `Relogio`).
"Crítico" e "sob minha responsabilidade" são perguntas do item (`ItemAgenda.critico()`,
`ItemAgenda.sobResponsabilidadeDe(oab)`), usadas pelo controller e pelo `painel.html`.

### 3.7 Persistência

| Tabela | Conteúdo | Migração |
|---|---|---|
| `prazo` | Agregado: processo, descrição, intimação, dias, regime, prerrogativa, vencimento original e vigente, dias acrescidos, fatal, responsável (nome, e-mail, OAB), `alertas_emitidos` (níveis separados por vírgula), situação, cumprido em | V1, V7 |
| `prazo_suspensao` | Períodos de suspensão do prazo (`inicio`, `fim` nulo enquanto aberta, `motivo`) | V7 |
| `prazo_evento` | Trilha: tipo, momento, vencimento anterior e novo, detalhe, autor. Só acrescenta | V7 |
| `varredura_execucao` | Cada execução: origem, data de referência, início, fim, avaliados, alertas, solicitante | V7 |

Tradução domínio ↔ JPA: `infrastructure/persistence/mapper/PrazoMapper.java`.

### 3.8 Erros

| Situação | Exceção de domínio | API | Tela |
|---|---|---|---|
| Dado inválido (data ausente, dias ≤ 0, motivo em branco) | `IllegalArgumentException` | 400 `{"erro": ...}` | mensagem na página |
| Corpo que falha na validação declarada (`@NotBlank`, `@NotNull`, `@Positive`), inclusive campo obrigatório ausente | `MethodArgumentNotValidException` | 400 `{"erro":"campo inválido: descricao é obrigatória; ..."}` | — |
| Operação que não cabe no estado (cumprir suspenso, dilatar vencido, cancelar sem permissão) | `IllegalStateException` | 409 | mensagem na página |
| Prazo ou processo inexistente | `NoSuchElementException` | 404 | mensagem na página |

Tradução centralizada em `presentation/rest/TratadorDeErrosRest.java`; as telas usam
POST-redirect-GET e mostram a recusa como mensagem, nunca erro 500.

## 4. Geração de peças

### 4.1 O que é a peça, onde nasce, onde fica e como sai

| Pergunta | Resposta | Onde |
|---|---|---|
| O que é gerado? | Um **texto** (`String`) com a peça inteira | `GeradorDocumento.gerar(DadosDocumento)` |
| Em que formato? | Texto puro (`text/plain`, UTF-8). Não há PDF nem DOCX (Release 2) | — |
| Onde o conteúdo é criado? | **Em memória**, dentro da transação do caso de uso | `GerarDocumentoService.executar` |
| Existe arquivo em disco? | **Não.** Nenhum arquivo é gravado em pasta nenhuma | — |
| Onde fica armazenado? | Coluna `documento.conteudo` (texto atual) e uma linha por versão em `documento_versao.conteudo` | `DocumentoRepositorioJpa`, `VersaoDocumentoRepositorioJpa`, `DocumentoMapper` |
| Como é registrado? | Linha em `documento` (processo, tipo, autor, sigilo, OABs, estado, modelo, campos, versão) + versão 1 em `documento_versao` + aviso ao responsável | mesma transação |
| Como se chama o "arquivo"? | `<tipo em minúsculas>-<CNJ com pontos trocados por hífen>.txt`, montado na hora do download | `DocumentoGerado.nomeArquivo()` |
| Como o usuário acessa depois? | Tela `GET /painel/documentos/{id}` (texto na página) ou `GET /api/documentos/{id}` (download como anexo `.txt`) | `DocumentoWebController.verDocumento`, `DocumentoRestController.baixar` |
| A leitura é livre? | Não: sempre pelo `DocumentoProxy`, com a OAB da sessão, e toda tentativa vai para `auditoria_acesso` | `BaixarDocumentoService` |

### 4.2 Como o texto é produzido

- **Template Method** — `GeradorDocumento.gerar` é `final`: cabeçalho → endereçamento → qualificação →
  corpo → pedidos → assinatura. A ordem é regra do domínio; cada peça preenche `corpo` e `pedidos` e
  pode sobrescrever os outros passos (a `Procuracao` não se endereça ao juízo).
- **Peças compiladas** — `PeticaoInicial`, `Contestacao`, `Procuracao`, registradas como beans em
  `infrastructure/config/DominioConfig.java`. Não há arquivo de template: o texto fixo está na classe.
- **Modelos cadastrados** — `ModeloDocumento` guarda `corpo` e `pedidos` com marcadores `{{campo}}`
  na tabela `modelo_documento`. `TextoModelo` analisa o texto uma vez (padrão **Interpreter**:
  `Literal` e `ReferenciaCampo`) e `GeradorPorModelo` é mais uma subclasse do Template Method.
  Os nomes `processo`, `cliente`, `comarca`, `advogado` e `oab` são reservados e vêm dos autos.
- **Campos livres** — cada gerador declara os seus em `GeradorDocumento.camposEsperados()`, como
  `CampoDaPeca(nome, rotulo, orientacao, padrao)`. É a única declaração: o texto, a tela de geração,
  `GET /api/documentos/pecas` e o formulário de regeneração leem dali.

| Peça | Campos livres (`CampoDaPeca.nome`) | Texto quando o campo não vem |
|---|---|---|
| Petição inicial | `fatos`, `fundamentos`, `valorCausa`, `pedidoPrincipal` | `(fatos a preencher)`, `(fundamentos a preencher)`, `R$ 0,00`, `a condenação da ré na obrigação discutida` |
| Contestação | `preliminares`, `merito` | `(preliminares a preencher)`, `(mérito a preencher)` |
| Procuração | `qualificacaoOutorgante`, `poderesEspeciais` | `qualificação a preencher`, `nenhum poder especial outorgado` |
| Modelo cadastrado | os marcadores do modelo, menos os reservados | `(<campo> a preencher)` |

### 4.3 Fluxo completo de geração

```mermaid
sequenceDiagram
    actor Adv as Advogada (sessão)
    participant C as DocumentoWebController<br/>POST /painel/documentos
    participant S as GerarDocumentoService
    participant PR as ProcessoRepositorio
    participant POL as PoliticaDeLeituraDosAutos
    participant G as GeradorDocumento<br/>(PeticaoInicial | GeradorPorModelo)
    participant DR as DocumentoRepositorio
    participant VR as VersaoDocumentoRepositorio
    participant O as ObservadorProcesso

    Adv->>C: processo, tipo, [modelo], campo_fatos, campo_valorCausa…
    C->>S: GerarDocumento.Comando(numero, tipo, campos, OAB e nome da sessão, modelo)
    S->>PR: porNumero(numero)
    PR-->>S: Processo (cliente, comarca, responsável, segredoJustica)
    S->>POL: podeLerProcesso(processo, OAB)?
    alt processo sigiloso e OAB sem acesso
        S-->>C: AcessoNegadoException (+ evento GERACAO_NEGADA em auditoria_acesso)
        C-->>Adv: mensagem de erro na página (API: 403)
    else pode gerar
        S->>S: escolherGerador(modelo, tipo)
        S->>G: gerar(DadosDocumento)
        G-->>S: texto da peça
        S->>DR: salvar(DocumentoGerado) → tabela documento
        S->>VR: registrar(versão 1, origem GERACAO) → tabela documento_versao
        S->>O: DocumentoGerado → aviso ao responsável (painel, outbox de e-mail, notificacao)
        S-->>C: DocumentoGerado
        C-->>Adv: prévia do texto + "Peça #id gerada como rascunho"
    end
```

| Informação usada na peça | De onde vem |
|---|---|
| Número do processo, cliente, comarca | `Processo` (tabela `processo`), carregado por `ProcessoRepositorio.porNumero` |
| Advogado que assina (nome e OAB) | `Processo.getResponsavel()` |
| Segredo de justiça | `Processo.isSegredoJustica()` — a peça herda |
| OABs habilitadas na peça | o responsável pelo processo + a OAB de quem gerou |
| Campos livres | formulário (`campo_<nome>`) ou JSON (`campos`) |
| Corpo e pedidos (com modelo) | `ModeloDocumento`, tabela `modelo_documento`, por `ModeloRepositorio.porCodigo` |
| Quem gerou | `UsuarioLogado` da sessão: OAB e nome — nunca do corpo da requisição |
| Data de geração | `Relogio.hoje()` |

**Exemplo concreto** (dados da carga de exemplo): Ana (OAB PE12345) gera uma petição inicial no processo
`0001234-56.2026.8.17.0001` (cliente Construtora Alfa Ltda., comarca de Recife) informando `fatos`,
`fundamentos`, `valorCausa = R$ 50.000,00` e `pedidoPrincipal`. Resultado: linha nova em `documento`
com `tipo = PETICAO_INICIAL`, `status = RASCUNHO`, `gerado_por_oab = PE12345`, `versao_atual = 1`,
`campos_geracao` com os quatro campos; linha em `documento_versao` com `numero = 1`, `origem = GERACAO`;
aviso "Documento gerado" para `ana.souza@praxis.adv.br`. O download sai como
`peticao_inicial-0001234-56-2026-8-17-0001.txt`.

### 4.4 Segredo de justiça

- **Leitura** — `BaixarDocumentoService` nunca lê direto: embrulha o repositório no `DocumentoProxy`
  (`ProxyDeAcesso.carregar` é `final`). Decide a `PoliticaDeLeituraDosAutos.podeLer`: OAB habilitada
  na peça **ou** acesso ativo ao processo. Toda tentativa, permitida ou negada, vai para `auditoria_acesso`.
- **Mudança de texto** (editar, regenerar, restaurar, excluir) — exige poder ler:
  `PoliticaDeLeituraDosAutos.exigirLeitura`. O chefe sem OAB habilitada também é barrado.
- **Geração** — em processo sigiloso só gera quem pode ler os autos do processo
  (`PoliticaDeLeituraDosAutos.podeLerProcesso`): o responsável ou a OAB com acesso ativo concedido pelo
  chefe. A recusa é `AcessoNegadoException` (403 na API, mensagem na tela) e fica na auditoria como
  `GERACAO_NEGADA`. Antes desta revisão qualquer OAB gerava peça em processo sigiloso e, por ter
  gerado, entrava na lista de OABs habilitadas — contrariando a regra documentada em
  `visita-guiada.md` ("qualquer outra precisa ser habilitada pelo chefe").

### 4.5 Texto versionado

| Operação | Caso de uso | Efeito |
|---|---|---|
| Editar | `EdicaoDocumentoService` (`EditarDocumento`) | `DocumentoGerado.editar` → nova versão, origem `EDICAO` |
| Regenerar | `GerarDocumentoService` (`RegenerarDocumento`) | mesmo gerador da geração, campos novos mesclados sobre os guardados → origem `REGENERACAO` |
| Restaurar | `EdicaoDocumentoService` (`RestaurarVersao`) | texto de versão anterior vira versão nova → origem `RESTAURACAO` (o histórico só cresce) |
| Comparar | `VersoesDocumentoService.comparar` | `ComparadorDeVersoes` (LCS linha a linha) |
| Excluir | `EdicaoDocumentoService` (`ExcluirDocumento`) | só rascunho nunca revisado, por quem gerou ou pelo chefe; registro `EXCLUSAO_PECA` na auditoria |

O estado da peça decide se o texto muda: `StatusDocumento.editar` (rascunho e rejeitada, sim; em
revisão, aprovada e protocolada, não). A tela pergunta ao agregado: `DocumentoGerado.admiteEdicao()`
e `DocumentoGerado.podeSerExcluidoPor(oab, chefe)`.

### 4.6 Persistência

| Tabela | Conteúdo | Migração |
|---|---|---|
| `documento` | Peça: processo, tipo, `conteudo`, gerado em, gerado por (OAB), segredo, `oabs_habilitadas`, `status`, `historico`, `modelo_codigo`, `campos_geracao`, `versao_atual` | V1, V8 |
| `documento_versao` | Texto inteiro de cada versão: número, origem, autor, momento, resumo | V8 |
| `modelo_documento` | Modelo: código, nome, tipo, título, `corpo`, `pedidos`, endereça ao juízo | V1 |
| `auditoria_acesso` | Leituras (permitidas e negadas), exclusão de rascunho, geração negada | V6 |

Três colunas guardam estruturas em texto, com formato definido em
`infrastructure/persistence/mapper/DocumentoMapper.java`: `oabs_habilitadas` (separadas por vírgula),
`historico` (campos separados por `|`, registros por `;`, cada campo percent-encoded) e
`campos_geracao` (`chave=valor` percent-encoded, separados por `&`, ordem preservada).

### 4.7 Endpoints e telas

| Rota | Controller | Caso de uso |
|---|---|---|
| `GET /api/documentos/pecas` | `DocumentoRestController.pecasCompiladas` | `ListarPecasCompiladas` |
| `POST /api/documentos` · `POST /painel/documentos` | `DocumentoRestController.gerar` · `DocumentoWebController.gerarDocumento` | `GerarDocumento` |
| `GET /api/documentos?processo=` · `GET /painel/documentos` | `listar` · `documentos` | `ListarDocumentos` |
| `GET /api/documentos/{id}` · `GET /painel/documentos/{id}` | `baixar` · `verDocumento` | `BaixarDocumento` (Proxy) |
| `PUT /api/documentos/{id}/conteudo` · `POST /painel/documentos/{id}/editar` | `editar` · `editarTexto` | `EditarDocumento` |
| `POST …/{id}/regenerar` | `regenerar` · `regenerarTexto` | `RegenerarDocumento` |
| `GET …/{id}/versoes`, `GET …/{id}/versoes/{n}`, `GET …/{id}/comparar` | `versoes`, `versao`, `comparar` | `ConsultarVersoes` |
| `POST …/{id}/versoes/{n}/restaurar` | `restaurar` · `restaurarVersao` | `RestaurarVersao` |
| `DELETE /api/documentos/{id}` · `POST /painel/documentos/{id}/excluir` | `excluir` · `excluirRascunho` | `ExcluirDocumento` |
| `GET/POST /api/modelos`, `DELETE /api/modelos/{id}` · `/painel/modelos` | `ModeloRestController` · `ModeloWebController` | `ModelosUseCases` |

### 4.8 Quando a geração falha

| Falha | Resposta | Fica algo gravado? |
|---|---|---|
| Processo inexistente | 404 `processo não encontrado` | não |
| Tipo ausente e sem modelo | 400 `informe o tipo da peça ou o código de um modelo cadastrado` | não |
| Tipo sem gerador compilado (`PECA_AVULSA`) e sem modelo | 400 | não |
| Modelo inexistente | 404 `modelo não encontrado` | não |
| Processo sigiloso e OAB sem acesso | 403 | só o evento `GERACAO_NEGADA` na auditoria (transação própria) |
| Campo livre não informado | **não é falha**: a peça sai com a lacuna visível | sim, a peça |

A transação é uma só: se qualquer passo falha, não fica peça sem versão nem versão sem peça.

## 5. Integração com o restante do sistema

| Módulo | Como se liga | Direção |
|---|---|---|
| Processos | `ProcessoRepositorio.porNumero`: responsável, cliente, comarca, sigilo. Ficha do processo lista prazos e peças (`ConsultarPrazosDoProcesso`, `ListarDocumentos`) | prazos/peças consomem |
| Feriados | `FonteDeFeriados` → `FeriadosDoForo` → `CalendarioForense` | prazos consomem |
| Notificações | `ObservadorProcesso` (`AdvogadoResponsavel`) → `Notificador` (painel, outbox de e-mail, auditoria) | prazos/peças publicam |
| Mensageria (Entrega 2) | `NotificadorEmail` grava `notificacao_outbox`; o worker publica no RabbitMQ | prazos/peças publicam |
| Controle de acesso | `VerificadorDeAcessoAoProcesso` (acesso ativo ao processo), `RegistradorDeAuditoria` | peças consomem |
| Fluxo de aprovação | `StatusDocumento` decide `editar` e `admiteExclusao` | peças consomem |
| Administração | `ListarTodosOsPrazos`, `MuralDeAvisos` | admin consome |

## 6. O que mudou nesta revisão

A estrutura em camadas já existia. A revisão procurou regra fora do lugar, duplicação e
funcionalidade incompleta — e só mexeu onde havia um motivo concreto.

| # | Problema encontrado | Antes | Depois |
|---|---|---|---|
| 1 | Geração em processo sigiloso sem checar acesso | Qualquer OAB gerava e se auto-habilitava | `PoliticaDeLeituraDosAutos.podeLerProcesso` em `GerarDocumentoService`; recusa auditada |
| 2 | Campos das peças compiladas escritos em três lugares (template HTML, parâmetros do controller, mapa `CAMPOS_DA_PECA_COMPILADA`) e incompletos | A tela não oferecia `valorCausa`, `pedidoPrincipal` nem `qualificacaoOutorgante` | `CampoDaPeca` + `GeradorDocumento.camposEsperados()`; tela, API e regeneração leem do domínio |
| 3 | Texto das peças sem acento ("a presenca de Vossa Excelencia", "Da-se a causa") | Peça jurídica com erro de ortografia | Texto corrigido nas peças compiladas e nos modelos iniciais |
| 4 | Regra "responsável ou chefe" no serviço de aplicação e repetida no controller | Duas cópias fora do domínio | `Prazo.podeSerEncerradoPor` / `exigirPermissaoParaEncerrar`; a ficha traz `podeEncerrar` |
| 5 | "Editável" e "excluível" recalculados no controller | Lista de estados repetida na apresentação | `DocumentoGerado.admiteEdicao()` e `podeSerExcluidoPor()` |
| 6 | Exigência de leitura duplicada em dois serviços | Dois métodos privados iguais | `PoliticaDeLeituraDosAutos.exigirLeitura` |
| 7 | Controllers dependiam de `NotificadorPainel` (classe de infraestrutura) | `presentation → infrastructure` | contrato de domínio `MuralDeAvisos` |
| 8 | Controllers usavam `LocalDate.now()`; o motor usa `Relogio` | Tela e motor podiam discordar da data | `Relogio` em `AgendaWebController`, `PrazoWebController`, `PrazoRestController` |
| 9 | "Sob sua responsabilidade" contava por **nome**; "crítico" era `<= 3` escrito três vezes | Regra na tela, identidade pelo nome | `ItemAgenda.sobResponsabilidadeDe(oab)` e `ItemAgenda.critico()` |
| 10 | `PainelWebController` (486 linhas) misturava agenda, peças e aprovação | Uma classe, três assuntos | `AgendaWebController` + `DocumentoWebController` (mesmas URLs) |
| 11 | `PersistenciaMapper` (844 linhas) traduzia todos os agregados | Mexer em prazo tocava o arquivo de todos | `PrazoMapper` e `DocumentoMapper`; o geral caiu para 515 linhas |
| 12 | 36 casos de uso soltos em `application/usecase` | Sem fatia visível | `usecase/prazo` e `usecase/documento` |
| 13 | Download `text/plain` sem charset | Cliente podia ler acento como lixo | `text/plain;charset=UTF-8` |
| 14 | Corpo inválido em `POST /api/prazos` devolvia o JSON genérico do Spring; campo ausente (`fatal`, `quantidadeDias`, `dias` da dilação) devolvia o erro interno do leitor de JSON | Sem `erro`, ou com texto técnico | `{"erro":"campo inválido: <campo> <motivo>"}`, com mensagens fixas |
| 15 | Geração sem tipo respondia "a peça null não tem gerador" | Mensagem inútil | "informe o tipo da peça ou o código de um modelo cadastrado" |
| 16 | Painel mostrava os 4 avisos mais **antigos** | Alerta recém-emitido ficava escondido | Mais recentes primeiro |
| 17 | Asserções negativas que nunca falhavam (`"EXCELENTISSIMO"` sem acento) | Teste verde sem testar nada | Asserções corrigidas |
| 18 | Geração negada aparecia na tela de auditoria sem resultado | Coluna "Resultado" mostrava "—"; o resumo dizia só "leitura barrada pelo Proxy" | Etiqueta "Negado" na linha; resumo "leitura ou geração de peça barrada" (`auditoria.html`) |
| 19 | Tela de modelos escrevia "serao pedidos ao gerar a peca" | Texto de interface sem acento, vindo do JavaScript | Texto corrigido em `praxis.js` |

### Decisões de não mexer

- **Paralelismo dentro de `MotorDePrazos`** — o `ExecutorService` no serviço de domínio é a parte
  mais discutível do desenho, mas é `java.util.concurrent` (não é framework), é injetado, e a Entrega 2
  aponta para esse trecho. Movê-lo não mudaria comportamento.
- **Casos de uso devolvem o agregado** (`Prazo`, `DocumentoGerado`) à apresentação, em vez de DTO.
  Trocar exigiria reescrever telas e testes sem ganho funcional; ficou registrado como ponto de atenção.
- **Exceções do JDK** (`IllegalArgumentException`, `IllegalStateException`, `NoSuchElementException`)
  como exceções de domínio: o mapeamento para 400/409/404 é consistente no projeto inteiro.
- **`ProxyDeAcesso` e `DocumentoGerado.transicionar`** ainda carimbam o momento com `LocalDateTime.now()`
  em vez do `Relogio`. Só afeta o horário gravado na auditoria e no histórico de aprovação.
- **JSON malformado e enum desconhecido** continuam respondendo com a mensagem do leitor de JSON
  (`"parâmetro inválido: JSON parse error..."`). O tratador (`TratadorDeErrosRest.parametroInvalido`)
  é comum a todos os módulos; mudar o texto atingiria endpoints de outros integrantes. Nos endpoints
  de prazo, o caso mais comum - campo obrigatório ausente - passou a ter mensagem própria (item 14).
- **Nenhuma migração nova**: nada mudou no banco.

## 7. Matriz de rastreabilidade

### Motor de prazos

| Critério de aceitação | Implementação | Teste automatizado |
|---|---|---|
| 1. 5 dias úteis da intimação de 04/09/2026 vencem em 14/09/2026 | `ContagemDiasUteis`, `CalendarioForense` | BDD `motor_de_prazos` cenário 2; `MotorDePrazosTest`; `PrazoHttpTest.fichaDoPrazo`; E2E |
| 2. Faltando 3 dias úteis, alerta `URGENTE` com os dias restantes | `PoliticaDeAlerta`, `MotorDePrazos`, `AdvogadoResponsavel` | BDD cenário 1; `PrazoHttpTest.agendaEVarreduraUsamORelogio` |
| 3. Varredura duas vezes no dia não repete notificação | `Prazo.registrarAlerta` | BDD cenário 3; E2E |
| 4. Alerta escalona (`URGENTE` → `CRITICO`) | `PoliticaDeAlerta.nivelPara` | BDD cenário 4; `MotorDePrazosTest.alertaEscalonaENaoRepete` |
| 5. Prazo cumprido sai da varredura | `Prazo.estaEmAberto`, `PrazoRepositorio.emAberto` | BDD cenário 5; E2E |
| 6. Prazo comum não alerta na política padrão | `PoliticaDeAlerta.padrao` | BDD cenário 6; E2E |
| 7. Fatal vencido em aberto gera aviso de perda | `PoliticaDeAlerta.nivelVencido` | BDD cenário 7; `AvisoDePerdaTest` |
| Ciclo de vida (suspender, retomar, dilatar, cancelar, reabrir, dobro) | `Prazo`, `CicloDeVidaPrazoService` | `ciclo_de_vida_do_prazo.feature` (6 cenários); `CicloDeVidaDoPrazoTest` (13); `PrazoHttpTest` (12) |
| Persistência do agregado | `PrazoMapper`, `PrazoRepositorioJpa` | `PrazoMapperTest` (5); `MigracaoFlywayTest`; `MigracaoDeDadosV7V8Test` |

### Geração de peças

| Critério de aceitação | Implementação | Teste automatizado |
|---|---|---|
| 1. Petição inicial com endereçamento, fatos, direito, pedidos e assinatura com OAB | `GeradorDocumento`, `PeticaoInicial` | BDD `geracao_de_documentos` cenário 1; `GeracaoDeDocumentosTest`; `GeracaoDePecasHttpTest.gerarEBaixar` |
| 2. Procuração não se endereça ao juízo e traz os poderes especiais | `Procuracao` | BDD cenário 2; `GeracaoDeDocumentosTest.procuracaoSobrescreveHooks` |
| 3. Contestação traz preliminares e mérito | `Contestacao` | BDD cenário 3 |
| 4. Peça registrada nos autos e responsável avisado | `GerarDocumentoService`, `ObservadorProcesso` | BDD cenários 1 e 6 |
| 5. Peça sigilosa só é lida por OAB habilitada | `DocumentoProxy`, `PoliticaDeLeituraDosAutos` | BDD cenário 7; `SegurancaApiHttpTest.sigilosoComOabDeOutro` |
| Sigilo na geração | `PoliticaDeLeituraDosAutos.podeLerProcesso` | BDD cenários 8 e 9; `LeituraDosAutosDoProcessoTest` (5); `GeracaoDePecasHttpTest.sigiloNaGeracao`, `sigiloPelaTela` |
| Campos de cada peça | `CampoDaPeca`, `camposEsperados()` | `CamposDasPecasTest` (7); BDD cenários 4 e 5; `GeracaoDePecasHttpTest.catalogoDasPecas`, `telaDeGeracao` |
| Modelos cadastrados | `ModeloDocumento`, `TextoModelo`, `GeradorPorModelo` | `cadastro_de_modelos.feature` (8); `ModeloDeDocumentoTest` (11); `ModeloHttpTest` |
| Texto versionado | `DocumentoGerado`, `EdicaoDocumentoService`, `ComparadorDeVersoes` | `versoes_da_peca.feature` (6); `VersoesDaPecaTest` (7); `VersoesDocumentoHttpTest` |
| Persistência | `DocumentoMapper` | `DocumentoMapperTest` (5) |

## 8. Pontos de atenção para manutenção

- **Peça nova compilada**: criar a subclasse de `GeradorDocumento`, declarar os `CampoDaPeca`,
  acrescentar o valor em `TipoDocumento` e o bean em `DominioConfig`. A tela e a API passam a
  oferecer os campos sem outra alteração. `CamposDasPecasTest` acusa campo declarado e não usado.
- **Regra nova de dia não útil**: nova implementação de `RegraDiaNaoUtil`, acrescentada em
  `CalendarioForense.regrasPadrao`.
- **Nível novo de alerta**: `NivelAlerta` + `PoliticaDeAlerta.nivelPara`. O que é "crítico" no painel
  segue `NivelAlerta.URGENTE` (`ItemAgenda.critico()`).
- **Coluna nova no prazo ou na peça**: entidade + `PrazoMapper`/`DocumentoMapper` + migração Flyway
  (o Hibernate só valida em produção). `MigracaoFlywayTest` confere.
- **Os modelos iniciais** (`ModelosIniciais`) só são gravados em banco vazio: base que já existe
  continua com o texto antigo dos dois modelos de exemplo.
