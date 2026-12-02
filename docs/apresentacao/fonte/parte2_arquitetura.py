# -*- coding: utf-8 -*-
"""Parte 2 - Arquitetura do projeto."""
import os

from kit import (AMBAR, AMBAR_FUNDO, AZUL, AZUL_FUNDO, BORDA, BRANCO, CINZA, CINZA_CLARO, JAVA, PAPEL, TINTA,
                 TINTA_CLARA, VERDE, VERDE_FUNDO, VERMELHO, VERMELHO_FUNDO)

PRINTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "prints")
S = "arquitetura"


def montar(d):
    camadas(d)
    mapa(d)
    ddd(d)
    padroes(d)
    antes(d)
    depois(d)
    estrutura(d)
    regra_no_dominio(d)
    campos(d)
    requisicao(d)


def camadas(d):
    s = d.slide("p2-camadas", S, "Quatro camadas, uma regra: a dependência aponta para dentro",
                fala="A arquitetura é a limpa, em quatro camadas. A apresentação só traduz HTTP: recebe a "
                     "requisição e chama um caso de uso. A aplicação orquestra e define as portas: o que entra e "
                     "o que ela precisa do mundo externo. O domínio é Java puro e concentra as regras; nenhuma "
                     "classe dele importa Spring ou JPA. A infraestrutura é a única que conhece tecnologia, e "
                     "ela implementa as portas de saída. Quem instancia e liga as classes de domínio é a "
                     "DominioConfig, na borda.")
    faixas = [
        (1.5, "presentation", "só traduz HTTP em caso de uso", AZUL_FUNDO, AZUL,
         "`rest/` PrazoRestController · DocumentoRestController · ModeloRestController · TratadorDeErrosRest\n"
         "`web/` AgendaWebController · PrazoWebController · ProcessoWebController · DocumentoWebController · ModeloWebController"),
        (2.78, "application", "orquestra, abre a transação, define as portas", VERDE_FUNDO, VERDE,
         "`port/in` PrazosUseCases · DocumentosUseCases · ModelosUseCases      `usecase/prazo` · `usecase/documento`\n"
         "`port/out` PrazoRepositorio · HistoricoDePrazoRepositorio · ExecucaoVarreduraRepositorio · DocumentoRepositorio · VersaoDocumentoRepositorio · ModeloRepositorio"),
        (4.06, "domain", "as regras — Java puro, sem Spring nem JPA", "DCE3F0", TINTA,
         "`prazo/` Prazo · MotorDePrazos · ContagemPrazoStrategy · CalendarioForense · PoliticaDeAlerta\n"
         "`documento/` GeradorDocumento · CampoDaPeca · DocumentoGerado · DocumentoProxy      `modelo/` ModeloDocumento · TextoModelo      `compartilhado/` PoliticaDeLeituraDosAutos · Relogio"),
        (5.34, "infrastructure", "tecnologia: implementa as portas de saída", AMBAR_FUNDO, AMBAR,
         "`persistence/` adapter (*RepositorioJpa) · mapper (PrazoMapper, DocumentoMapper) · entity · repository\n"
         "`scheduler/` VarreduraDePrazosJob      `notificacao/` painel · e-mail · auditoria      `config/` DominioConfig"),
    ]
    for y, nome, papel, fundo, cor_nome, conteudo in faixas:
        d.caixa(s, 0.55, y, 9.55, 1.13, preenchimento=fundo, borda=None, raio=0.06)
        d.texto(s, 0.75, y + 0.1, 2.0, 0.36, nome, pt=15, negrito=True, cor_texto=cor_nome, fonte="Consolas")
        d.texto(s, 0.75, y + 0.47, 2.0, 0.6, papel, pt=9.5, cor_texto=CINZA, minimo=8)
        d.texto(s, 2.85, y + 0.1, 7.1, 0.96, conteudo.split("\n"), pt=10.6, cor_texto=TINTA, entre=0.25, minimo=7.5)

    # dependencias
    d.seta(s, 5.3, 2.63, 5.3, 2.78, cor_linha=TINTA, espessura=2)
    d.seta(s, 5.3, 3.91, 5.3, 4.06, cor_linha=TINTA, espessura=2)
    d.seta(s, 5.3, 5.34, 5.3, 5.19, cor_linha=AMBAR, espessura=2, tracejada=True)

    d.cartao(s, 10.35, 1.5, 2.43, 4.97)
    d.texto(s, 10.52, 1.62, 2.1, 0.3, "A REGRA", pt=10, negrito=True, cor_texto=TINTA_CLARA, espacado=True)
    d.texto(s, 10.52, 1.95, 2.1, 4.4, [
        "**presentation → application → domain**",
        "A infraestrutura **implementa** as portas de saída: o núcleo não depende dela.",
        "Trocar H2 por PostgreSQL, ou o canal do aviso, é escrever outro adaptador.",
        "A regra do art. 219 do CPC é testável **sem Spring, sem banco e sem HTTP**.",
    ], pt=10.8, entre=0.5, minimo=9)
    d.texto(s, 0.55, 6.58, 9.6, 0.3,
            "Seta cheia: \"depende de\". Seta tracejada: \"implementa as portas de\".", pt=9.5, cor_texto=CINZA)
    d.ver(s, 10.35, 6.55, "pacote por pacote", "p2-mapa")


def mapa(d):
    s = d.slide("p2-mapa", S, "Onde está cada responsabilidade da minha fatia",
                fala="Esta tabela é o mapa para quem nunca viu o código. Em cada camada, o pacote, as classes "
                     "principais e o que elas fazem. Repare que, na aplicação e na infraestrutura, prazos e "
                     "peças têm pacotes próprios: quem vai mexer em prazo sabe exatamente onde olhar.")
    linhas = [
        ["Camada", "Pacote", "Classes principais", "Responsabilidade"],
        ["domain", "domain/prazo", "Prazo · MotorDePrazos · ContagemDiasUteis · ContagemDiasCorridos · CalendarioForense · PoliticaDeAlerta · NivelAlerta · PeriodoSuspensao · EventoPrazo",
         "Contagem legal, ciclo de vida, régua de alertas"],
        ["domain", "domain/documento\ndomain/modelo", "GeradorDocumento · PeticaoInicial · Contestacao · Procuracao · CampoDaPeca · DocumentoGerado · DocumentoProxy · ComparadorDeVersoes · ModeloDocumento · TextoModelo · GeradorPorModelo",
         "Esqueleto e campos da peça, modelo cadastrável, peça materializada e versões"],
        ["domain", "domain/compartilhado", "PoliticaDeLeituraDosAutos · ProxyDeAcesso · Relogio", "Segredo de justiça e tempo"],
        ["application", "application/port/in", "PrazosUseCases · DocumentosUseCases · ModelosUseCases", "Contratos dos casos de uso (o que a tela e a API podem pedir)"],
        ["application", "application/usecase/prazo", "AbrirPrazoService · CicloDeVidaPrazoService · CumprirPrazoService · ConsultarAgendaService · VarrerPrazosService",
         "Orquestração e transação dos prazos"],
        ["application", "application/usecase/documento", "GerarDocumentoService · BaixarDocumentoService · EdicaoDocumentoService · VersoesDocumentoService · ModeloAppService",
         "Orquestração e transação das peças"],
        ["infrastructure", "infrastructure/persistence", "adapter/*RepositorioJpa · mapper/PrazoMapper · mapper/DocumentoMapper · entity/*Entity",
         "JPA: o domínio nunca vê anotação de framework"],
        ["infrastructure", "infrastructure/scheduler", "VarreduraDePrazosJob", "Varredura diária, 7h, de segunda a sexta"],
        ["presentation", "presentation/rest · web", "PrazoRestController · DocumentoRestController · AgendaWebController · PrazoWebController · DocumentoWebController",
         "HTTP → comando do caso de uso → resposta"],
    ]
    d.tabela(s, 0.55, 1.5, [1.45, 2.55, 5.35, 2.88], linhas, pt=11, altura_max=5.1, mono=(1,))
    d.texto(s, 0.55, 6.72, 9.5, 0.25, "Caminhos relativos a src/main/java/school/cesar/praxis/. Detalhe em docs/prazos-e-documentos.md.",
            pt=9, cor_texto=CINZA)


def ddd(d):
    s = d.slide("p2-ddd", S, "DDD no código: os blocos táticos e a linguagem do advogado",
                fala="No nível tático do DDD, a minha fatia tem três agregados: o Prazo, o DocumentoGerado e o "
                     "ModeloDocumento. Cada um protege as próprias invariantes no construtor e nos métodos. Os "
                     "objetos de valor são imutáveis e autovalidados. Regra que não pertence a um agregado só "
                     "virou serviço de domínio ou política. E os nomes são os do advogado: intimação, prazo "
                     "fatal, recesso forense, peça, endereçamento. O prazo referencia o processo por identidade, "
                     "pelo número CNJ, e não por objeto: agregado pequeno, transação curta.")
    blocos = [
        ("Agregados", TINTA, ["`Prazo` — vencimento, suspensões, alertas emitidos, situação",
                              "`DocumentoGerado` — texto, sigilo, OABs, estado, versão",
                              "`ModeloDocumento` — corpo e pedidos com `{{campo}}`"]),
        ("Objetos de valor", AZUL, ["`NumeroCnj` · `Advogado` · `PeriodoSuspensao`",
                                   "`CampoDaPeca` · `DadosDocumento` · `AlertaPrazo`",
                                   "`CodigoModelo` · `TextoModelo` · `VersaoDocumento`"]),
        ("Serviços de domínio", VERDE, ["`MotorDePrazos` — avalia, escalona, publica",
                                       "`CalendarioForense` — dias sem expediente",
                                       "`ComparadorDeVersoes` — LCS linha a linha"]),
        ("Políticas", AMBAR, ["`PoliticaDeAlerta` — a régua 5 · 3 · 1 · 0",
                              "`PoliticaDeLeituraDosAutos` — quem lê autos sigilosos",
                              "`ContagemPrazoStrategy` — o regime de contagem"]),
        ("Eventos de domínio", TINTA_CLARA, ["`EventoProcesso.PrazoEmRisco`",
                                            "`EventoProcesso.PrazoVencido`",
                                            "`EventoProcesso.DocumentoGerado`"]),
        ("Portas do domínio", VERMELHO, ["`Relogio` · `FonteDeFeriados` · `MuralDeAvisos`",
                                        "`VerificadorDeAcessoAoProcesso`",
                                        "`RegistradorDeAuditoria` · `Notificador`"]),
    ]
    w, h = 3.93, 1.72
    for i, (titulo, cor_faixa, itens) in enumerate(blocos):
        linha, coluna = divmod(i, 3)
        x = 0.55 + coluna * (w + 0.22)
        y = 1.5 + linha * (h + 0.2)
        d.cartao(s, x, y, w, h, faixa=cor_faixa)
        d.texto(s, x + 0.25, y + 0.1, w - 0.4, 0.34, titulo, pt=13.5, negrito=True, cor_texto=cor_faixa)
        d.texto(s, x + 0.25, y + 0.5, w - 0.4, h - 0.6, itens, pt=11, entre=0.28, minimo=8.5)

    d.caixa(s, 0.55, 5.36, 12.23, 0.72, preenchimento=AZUL_FUNDO, borda=None, raio=0.06)
    d.texto(s, 0.75, 5.43, 2.3, 0.6, "Linguagem onipresente", pt=12, negrito=True, cor_texto=AZUL, ancora="meio")
    d.texto(s, 3.0, 5.43, 9.6, 0.6,
            "intimação · prazo fatal · termo inicial · dias úteis · recesso forense · cumprir · suspender · dilatar · peça · "
            "endereçamento · qualificação · procuração ad judicia · segredo de justiça · OAB habilitada",
            pt=10.5, cor_texto=TINTA, ancora="meio", minimo=9)
    d.caixa(s, 0.55, 6.18, 12.23, 0.66, preenchimento=BRANCO, borda=BORDA, raio=0.06)
    d.texto(s, 0.75, 6.22, 2.3, 0.58, "Nível estratégico", pt=12, negrito=True, cor_texto=TINTA_CLARA, ancora="meio")
    d.texto(s, 3.0, 6.22, 9.6, 0.58,
            "`PrazosEAgenda` e `Documentos` são clientes de `GestaoDeProcessos` (Customer/Supplier): referenciam o processo "
            "por identidade (`NumeroCnj`) e copiam o responsável na abertura — não navegam para o agregado alheio.",
            pt=10, cor_texto=TINTA, ancora="meio", minimo=8.5)


def padroes(d):
    s = d.slide("p2-padroes", S, "Padrões de projeto: cada um entrou por um problema real",
                fala="Nenhum padrão foi encaixado depois para cumprir tabela. O Strategy existe porque a lei "
                     "define dois regimes de contagem. O Composite, porque cada motivo de dia não útil é "
                     "independente. O Template Method, porque a ordem das seções da peça é regra, não escolha. "
                     "O Interpreter, porque o texto do modelo é uma pequena linguagem. Observer e Decorator "
                     "tiram do domínio o conhecimento de e-mail e banco. E o Proxy garante que ninguém leia "
                     "peça sigilosa sem passar pela checagem.")
    linhas = [
        ["Padrão", "Onde está", "Problema real que resolve"],
        ["Strategy", "ContagemPrazoStrategy → ContagemDiasUteis · ContagemDiasCorridos",
         "A lei define regimes distintos de contagem; o agregado Prazo não deve saber qual está em vigor"],
        ["Composite", "RegraDiaNaoUtil → FimDeSemana · RecessoForense · FeriadosDoForo, combinadas por CalendarioForense",
         "Cada motivo de suspensão do expediente é independente; a origem dos feriados troca sem tocar no calendário"],
        ["Template Method", "GeradorDocumento.gerar() final → PeticaoInicial · Contestacao · Procuracao · GeradorPorModelo",
         "A ordem das seções da peça é regra do domínio; só corpo e pedidos mudam"],
        ["Interpreter", "ExpressaoTexto → Literal · ReferenciaCampo, montadas por TextoModelo",
         "O texto do modelo é uma linguagem mínima: trecho fixo + referência a {{campo}}"],
        ["Observer", "MotorDePrazos publica EventoProcesso; AdvogadoResponsavel observa",
         "Prazo em risco avisa o responsável sem o motor conhecer e-mail nem banco"],
        ["Decorator", "NotificadorPainel ← NotificadorEmail ← NotificadorAuditoria",
         "Canais de aviso empilháveis, sem `if` de canal"],
        ["Proxy", "ProxyDeAcesso → DocumentoProxy, sobre DocumentoRepositorio",
         "Segredo de justiça conferido antes de o conteúdo sair; impossível esquecer a checagem"],
        ["State (consumido)", "StatusDocumento → Rascunho · EmRevisao · Aprovado · Rejeitado · Protocolado",
         "O estado decide se o texto da peça ainda muda (fluxo de aprovação, de outro integrante)"],
    ]
    d.tabela(s, 0.55, 1.5, [1.75, 5.2, 5.28], linhas, pt=11, altura_max=5.1, mono=(1,))
    d.texto(s, 0.55, 6.72, 12.2, 0.25, "Fonte: docs/arquitetura.md — os seis padrões da lista do enunciado, mais Composite e Interpreter.",
            pt=9, cor_texto=CINZA)


def antes(d):
    s = d.slide("p2-antes", S, "Como estava: a estrutura existia, mas havia regra fora do lugar",
                fala="Quando fui revisar a minha parte, a estrutura em camadas já estava lá. O que eu procurei "
                     "foi regra fora do lugar, duplicação e funcionalidade incompleta. Encontrei sete tipos de "
                     "problema. O mais sério não era de organização: era de comportamento. A tela de geração "
                     "repetia os campos das peças em três lugares e, por isso mesmo, esquecia três deles; e uma "
                     "advogada sem acesso conseguia gerar peça em processo sigiloso.")
    achados = [
        (VERMELHO, "Regra de negócio na tela",
         "`podeEncerrar` no PrazoWebController; `editavel` e `excluivel` no PainelWebController; \"crítico\" como `<= 3` escrito três vezes"),
        (VERMELHO, "A mesma regra em dois lugares",
         "\"responsável ou chefe\" no serviço **e** no controller; `exigirAcesso` copiado em dois serviços"),
        (VERMELHO, "Conhecimento do domínio copiado — e incompleto",
         "Campos das peças no template HTML, nos parâmetros do controller e num mapa: a tela não oferecia valor da causa, pedido principal nem qualificação do outorgante"),
        (AMBAR, "Apresentação dependendo de infraestrutura",
         "Controllers importavam `infrastructure.notificacao.NotificadorPainel`"),
        (AMBAR, "Classes com assuntos demais",
         "`PersistenciaMapper`: 844 linhas, todos os agregados. `PainelWebController`: 486 linhas — agenda, peças e aprovação"),
        (AMBAR, "Casos de uso sem fatia",
         "36 classes soltas em `application/usecase`: prazo, peça, honorário, kanban, tudo junto"),
        (AMBAR, "Dois relógios",
         "Controllers com `LocalDate.now()`; o motor de prazos com o `Relogio` do domínio"),
    ]
    y = 1.5
    for i, (cor_faixa, titulo, detalhe) in enumerate(achados):
        coluna = i % 2 if i < 6 else 0
        linha = i // 2
        w = 6.0 if i < 6 else 12.23
        x = 0.55 + coluna * 6.23
        cy = 1.5 + linha * 1.25
        h = 1.1 if i < 6 else 0.7
        d.cartao(s, x, cy, w, h, faixa=cor_faixa)
        d.caixa(s, x + 0.2, cy + 0.14, 0.36, 0.36, str(i + 1), pt=12, preenchimento=cor_faixa, borda=None,
                cor_texto=BRANCO, negrito=True, raio=0.5)
        if i < 6:
            d.texto(s, x + 0.68, cy + 0.1, w - 0.85, 0.34, titulo, pt=12.5, negrito=True)
            d.texto(s, x + 0.68, cy + 0.44, w - 0.85, h - 0.5, detalhe, pt=9.8, cor_texto=CINZA, minimo=8)
        else:
            d.texto(s, x + 0.68, cy + 0.1, 2.2, 0.5, titulo, pt=12.5, negrito=True, ancora="meio")
            d.texto(s, x + 2.9, cy + 0.1, w - 3.1, 0.5, detalhe, pt=10.2, cor_texto=CINZA, ancora="meio")
    d.texto(s, 0.55, 6.12, 6.5, 0.3,
            "Vermelho: muda comportamento ou esconde defeito. Âmbar: dificulta manutenção.", pt=9.5, cor_texto=CINZA)
    w1 = d.ver(s, 7.2, 6.1, "como ficou", "p2-depois")
    d.ver(s, 7.2 + w1 + 0.15, 6.1, "os defeitos e os testes que os prendem", "p6-problemas")


def depois(d):
    s = d.slide("p2-depois", S, "Como ficou: antes × depois",
                fala="Este é o resumo da refatoração. A regra de quem encerra o prazo, de quando a peça aceita "
                     "edição e de quem pode excluir rascunho foram para os agregados. Os campos da peça passaram "
                     "a ser declarados uma vez, pelo próprio gerador. O painel deixou de importar classe de "
                     "infraestrutura. O mapeador e o controller grandes foram divididos por assunto, e os casos "
                     "de uso ganharam pacote por fatia. As URLs e os contratos ficaram os mesmos.")
    linhas = [
        ["", "Antes", "Depois"],
        ["Quem encerra o prazo", "`exigirResponsavelOuChefe` no serviço + cópia no controller",
         "`Prazo.podeSerEncerradoPor` e `exigirPermissaoParaEncerrar`; a ficha traz `podeEncerrar`"],
        ["Peça editável / excluível", "Lista de estados repetida no PainelWebController",
         "`DocumentoGerado.admiteEdicao()` e `podeSerExcluidoPor(oab, chefe)`"],
        ["Campos da peça", "Template + `@RequestParam` + mapa no controller (3 cópias, incompletas)",
         "`CampoDaPeca` em `GeradorDocumento.camposEsperados()`; tela, API e regeneração leem dali"],
        ["Sigilo na geração", "Qualquer OAB gerava em processo sigiloso e se habilitava",
         "`PoliticaDeLeituraDosAutos.podeLerProcesso`; recusa auditada"],
        ["Avisos do painel", "`presentation → infrastructure` (NotificadorPainel)",
         "Contrato de domínio `MuralDeAvisos`"],
        ["Data de hoje", "`LocalDate.now()` nos controllers", "`Relogio`, o mesmo do motor"],
        ["Mapeamento JPA", "`PersistenciaMapper`, 844 linhas", "`PrazoMapper` + `DocumentoMapper`; o geral caiu para 515"],
        ["Controller do painel", "`PainelWebController`, 486 linhas, três assuntos",
         "`AgendaWebController` + `DocumentoWebController` — mesmas URLs"],
        ["Casos de uso", "36 classes em `application/usecase`", "`usecase/prazo` e `usecase/documento`"],
    ]
    d.tabela(s, 0.55, 1.5, [2.35, 4.6, 5.28], linhas, pt=11, altura_max=5.1)
    d.texto(s, 0.55, 6.72, 12.2, 0.25,
            "Sem migração nova e sem mudar contrato: campos de formulário, corpos JSON e rotas continuam aceitos.",
            pt=9.5, cor_texto=CINZA)


def estrutura(d):
    s = d.slide("p2-estrutura", S, "A nova organização dos pacotes",
                fala="Em termos de pastas, a mudança é esta. Na aplicação, os casos de uso de prazo e de peça "
                     "saíram da pasta comum para dois pacotes, espelhando o que o domínio já fazia. Na "
                     "infraestrutura, cada um ganhou o seu tradutor para o JPA. Na apresentação, o controller do "
                     "painel virou dois. E no domínio entraram dois tipos novos: o CampoDaPeca e o MuralDeAvisos. "
                     "Não foi reorganização por estética: cada movimento resolve um dos problemas do slide "
                     "anterior.")
    d.codigo(s, 0.55, 1.5, 5.6, 5.0, """
application/usecase/              (36 classes soltas)
    AbrirPrazoService
    CicloDeVidaPrazoService
    VarrerPrazosService
    GerarDocumentoService
    EdicaoDocumentoService
    KanbanAppService  ContratoHonorarioAppService  ...

infrastructure/persistence/mapper/
    PersistenciaMapper            (844 linhas)

presentation/web/
    PainelWebController           (486 linhas)
        agenda + varredura
        geracao + versoes + aprovacao

domain/documento/
    PeticaoInicial   // campo("fatos", ...) solto
""", titulo="ANTES", pt=12.5)
    d.seta(s, 6.25, 4.0, 6.75, 4.0, cor_linha=TINTA_CLARA, espessura=2.5)
    d.codigo(s, 6.85, 1.5, 5.93, 5.0, """
application/usecase/
    prazo/        AbrirPrazoService  CicloDeVidaPrazoService
                  CumprirPrazoService  ConsultarAgendaService
                  VarrerPrazosService  TextoDaTrilhaDePrazo
    documento/    GerarDocumentoService  BaixarDocumentoService
                  EdicaoDocumentoService  VersoesDocumentoService
                  ModeloAppService  ...

infrastructure/persistence/mapper/
    PrazoMapper   DocumentoMapper   ColunaDeTexto
    PersistenciaMapper            (515 linhas)

presentation/web/
    AgendaWebController           // GET /painel, varredura
    DocumentoWebController        // /painel/documentos/**

domain/documento/CampoDaPeca      // novo
domain/notificacao/MuralDeAvisos  // novo
""", titulo="DEPOIS", pt=12.5,
             destaque=("prazo/", "documento/", "PrazoMapper", "DocumentoMapper", "AgendaWebController",
                       "DocumentoWebController", "CampoDaPeca", "MuralDeAvisos"))
    d.texto(s, 0.55, 6.6, 12.2, 0.3,
            "As 14 classes de caso de uso foram movidas com `git mv`: o histórico de cada arquivo foi preservado.",
            pt=9.5, cor_texto=CINZA)


def regra_no_dominio(d):
    s = d.slide("p2-regra", S, "Exemplo 1: a regra de quem encerra o prazo voltou para o agregado",
                fala="Um exemplo concreto. Cancelar e reabrir um prazo só pode ser feito pelo responsável ou "
                     "pelo chefe. Antes, essa regra estava no serviço de aplicação, e o controller repetia a "
                     "mesma conta para decidir se mostrava o botão. Agora a pergunta e a exigência são métodos "
                     "do agregado Prazo. O serviço só garante que há alguém agindo, e a ficha recebe a resposta "
                     "pronta. Uma regra, um lugar, testável sem subir o Spring.")
    d.codigo(s, 0.55, 1.5, 5.95, 2.35, """
// CicloDeVidaPrazoService (aplicacao)
boolean responsavel = autor.oab() != null
    && autor.oab().equalsIgnoreCase(prazo.getResponsavel().oab());
if (!responsavel && !autor.chefe()) {
    throw new IllegalStateException("só o responsável ...");
}
""", titulo="ANTES · a regra no serviço de aplicação", pt=11.5)
    d.codigo(s, 0.55, 4.0, 5.95, 2.05, """
// PrazoWebController (apresentacao): a mesma conta, de novo
model.addAttribute("podeEncerrar", usuario.chefe()
    || (usuario.oab() != null
        && usuario.oab().equalsIgnoreCase(prazo.responsavelOab())));
""", titulo="ANTES · e repetida no controller", pt=11.5)
    d.seta(s, 6.58, 3.75, 6.98, 3.75, cor_linha=TINTA_CLARA, espessura=2.5)
    d.codigo(s, 7.05, 1.5, 5.73, 3.05, """
// domain/prazo/Prazo.java
public boolean podeSerEncerradoPor(String oab, boolean chefe) {
    return chefe || (oab != null && !oab.isBlank()
            && oab.equalsIgnoreCase(responsavel.oab()));
}

public void exigirPermissaoParaEncerrar(String oab,
        boolean chefe, String operacao) {
    if (!podeSerEncerradoPor(oab, chefe)) {
        throw new IllegalStateException("só o responsável ...");
    }
}
""", titulo="DEPOIS · no agregado", pt=11.5, destaque=("podeSerEncerradoPor", "exigirPermissaoParaEncerrar"))
    d.codigo(s, 7.05, 4.7, 5.73, 1.35, """
// serviço:  prazo.exigirPermissaoParaEncerrar(oab, chefe, "cancelar");
// ficha:    model.addAttribute("podeEncerrar", prazo.podeEncerrar());
""", titulo="quem usa", pt=10.5)
    d.arquivo(s, 0.55, 6.25, JAVA + "domain/prazo/Prazo.java")
    d.arquivo(s, 1.75, 6.25, JAVA + "application/usecase/prazo/CicloDeVidaPrazoService.java")
    d.texto(s, 5.2, 6.24, 7.6, 0.3, "Teste: `CicloDeVidaDoPrazoTest.quemPodeEncerrar` — domínio puro, sem Spring.",
            pt=10, cor_texto=CINZA)


def campos(d):
    s = d.slide("p2-campos", S, "Exemplo 2: os campos da peça, de três cópias para uma declaração",
                fala="O segundo exemplo é o que mais mudou na tela. Os nomes dos campos de cada peça estavam "
                     "escritos em três lugares: no HTML, nos parâmetros do controller e num mapa usado na "
                     "regeneração. E as três cópias estavam incompletas: o gerador da petição lê quatro campos, "
                     "a tela oferecia dois. Agora cada gerador declara os seus campos, com rótulo, orientação "
                     "e o texto padrão. A tela, a API e a regeneração leem dessa declaração. Peça nova com "
                     "campo novo aparece na tela sem tocar no controller.")
    d.cartao(s, 0.55, 1.5, 4.25, 3.05, titulo="ANTES · três cópias, todas incompletas", faixa=VERMELHO)
    d.texto(s, 0.8, 1.98, 3.85, 2.5, [
        "**documentos.html** — cinco `<textarea>` fixos",
        "**PainelWebController** — cinco `@RequestParam`: fatos, fundamentos, preliminares, merito, poderesEspeciais",
        "**CAMPOS_DA_PECA_COMPILADA** — mapa no controller, para a regeneração",
        "Fora das três: `valorCausa`, `pedidoPrincipal`, `qualificacaoOutorgante` — que o gerador **usa**",
    ], pt=10.2, marcador=True, entre=0.3, minimo=8.5)
    d.codigo(s, 5.0, 1.5, 7.78, 3.05, """
// domain/documento/PeticaoInicial.java
static final CampoDaPeca VALOR_CAUSA = new CampoDaPeca(
        "valorCausa", "Valor da Causa", "R$ 50.000,00", "R$ 0,00");
//       nome           rótulo            orientação      padrão

protected String corpo(DadosDocumento dados) {
    return ... "Dá-se à causa o valor de " + dados.campo(VALOR_CAUSA) + ".";
}

public List<CampoDaPeca> camposEsperados() {
    return List.of(FATOS, FUNDAMENTOS, VALOR_CAUSA, PEDIDO_PRINCIPAL);
}
""", titulo="DEPOIS · uma declaração, no gerador", pt=11.5, destaque=("CampoDaPeca", "camposEsperados"))

    # quem le a declaracao
    leitores = [("Texto da peça", "`dados.campo(VALOR_CAUSA)`:\nvalor informado ou o padrão"),
                ("Tela de geração", "um `<textarea name=\"campo_…\">`\npor campo declarado"),
                ("API", "`GET /api/documentos/pecas`\npublica a mesma lista"),
                ("Regeneração", "`ConsultarCamposDeGeracao`\nreapresenta os campos")]
    x = 0.55
    for titulo, detalhe in leitores:
        d.caixa(s, x, 4.75, 2.92, 1.02, preenchimento=AZUL_FUNDO, borda=None, raio=0.06)
        d.texto(s, x + 0.15, 4.8, 2.65, 0.3, titulo, pt=11, negrito=True, cor_texto=AZUL)
        d.texto(s, x + 0.15, 5.1, 2.65, 0.62, detalhe, pt=9.3, cor_texto=TINTA, minimo=7.5)
        x += 3.1
    d.arquivo(s, 0.55, 6.0, JAVA + "domain/documento/CampoDaPeca.java")
    d.arquivo(s, 2.2, 6.0, JAVA + "domain/documento/GeradorDocumento.java")
    d.texto(s, 4.55, 5.98, 5.5, 0.3, "Teste: `CamposDasPecasTest` — campo declarado ⇄ campo usado no texto.",
            pt=10, cor_texto=CINZA)
    d.ver(s, 10.4, 5.97, "a tela resultante", "p4-campos")
    d.caixa(s, 0.55, 6.4, 12.23, 0.42,
            "Resultado funcional: a tela ganhou os três campos que faltavam, sem nenhuma linha nova no controller para cada um.",
            pt=10.5, preenchimento=VERDE_FUNDO, borda=None, cor_texto=VERDE, negrito=True, alinhamento="esquerda",
            margem=0.18)


def requisicao(d):
    s = d.slide("p2-requisicao", S, "Como as camadas conversam: uma requisição de ponta a ponta",
                fala="Para fechar a arquitetura, o caminho completo de uma requisição: abrir um prazo. O "
                     "navegador envia o formulário; o controller só monta o comando; a porta de entrada é uma "
                     "interface; o serviço de aplicação abre a transação, carrega o processo e pede ao domínio "
                     "que calcule; o domínio devolve o prazo com o vencimento; e o adaptador, com o mapeador, "
                     "grava nas tabelas. Esse mesmo desenho se repete em todas as funcionalidades que eu vou "
                     "mostrar agora.")
    etapas = [
        ("presentation", AZUL_FUNDO, AZUL, "ProcessoWebController\n.abrirPrazo", "monta o Comando;\no autor vem da sessão"),
        ("application · porta", VERDE_FUNDO, VERDE, "PrazosUseCases\n.AbrirPrazo", "interface: é tudo que a\napresentação conhece"),
        ("application · caso de uso", VERDE_FUNDO, VERDE, "AbrirPrazoService\n.executar", "@Transactional\ncarrega o Processo, orquestra"),
        ("domain", "DCE3F0", TINTA, "new Prazo(…)\nContagemDiasUteis", "valida e calcula o vencimento\npelo CalendarioForense"),
        ("application · porta", VERDE_FUNDO, VERDE, "PrazoRepositorio\nHistoricoDePrazo…", "o que o caso de uso pede\nao mundo externo"),
        ("infrastructure", AMBAR_FUNDO, AMBAR, "PrazoRepositorioJpa\nPrazoMapper", "traduz o agregado em\nentidade JPA e grava"),
    ]
    w, gap = 1.88, 0.19
    x = 0.55
    for i, (camada, fundo, cor_nome, nome, detalhe) in enumerate(etapas):
        d.caixa(s, x, 2.25, w, 2.35, preenchimento=fundo, borda=None, raio=0.06)
        d.texto(s, x + 0.1, 2.32, w - 0.2, 0.28, camada, pt=8.3, negrito=True, cor_texto=cor_nome, alinhamento="centro")
        d.caixa(s, x + 0.1, 2.68, w - 0.2, 0.85, nome, pt=10, preenchimento=BRANCO, borda=None, cor_texto=TINTA,
                negrito=True, fonte="Consolas", minimo=7.5)
        d.texto(s, x + 0.1, 3.62, w - 0.2, 0.92, detalhe, pt=8.8, cor_texto=TINTA, alinhamento="centro", minimo=7.5)
        if i < len(etapas) - 1:
            d.seta(s, x + w + 0.01, 3.42, x + w + gap - 0.01, 3.42, cor_linha=TINTA, espessura=2)
        x += w + gap

    d.caixa(s, 0.55, 1.5, 5.0, 0.52,
            "Formulário \"Abrir Prazo\" da ficha do processo  ·  `POST /painel/processos/{numero}/prazos`",
            pt=10, preenchimento=BRANCO, borda=BORDA, cor_texto=TINTA, minimo=8)
    d.seta(s, 1.5, 2.02, 1.5, 2.25, cor_linha=TINTA_CLARA)
    d.texto(s, 5.75, 1.56, 7.0, 0.4,
            "descricao · intimacao · quantidadeDias · regime · prerrogativa · fatal", pt=10.5, cor_texto=CINZA,
            fonte="Consolas", ancora="meio")

    d.caixa(s, 9.9, 4.95, 2.88, 0.9, ["tabelas", "`prazo` · `prazo_evento`"], pt=11, preenchimento=TINTA, borda=None,
            cor_texto=BRANCO, negrito=True)
    d.seta(s, 11.83, 4.6, 11.83, 4.95, cor_linha=TINTA, espessura=2)

    d.caixa(s, 0.55, 4.95, 6.9, 0.9,
            ["Resposta ao usuário (POST-redirect-GET):",
             "**\"Prazo aberto: vence em 21/01/2027 (15 dias úteis, calculado pelo motor de prazos).\"**"],
            pt=10.5, preenchimento=VERDE_FUNDO, borda=None, cor_texto=VERDE, alinhamento="esquerda", margem=0.18)
    d.linha(s, 9.9, 5.4, 7.45, 5.4, cor_linha=VERDE, espessura=1.5, seta=True, tracejada=True)

    d.texto(s, 0.55, 6.1, 9.0, 0.6,
            ["O domínio não sabe que existe HTTP nem banco. A apresentação não sabe que existe JPA.",
             "Trocar a tela por API (`POST /api/prazos`) muda só a primeira caixa."], pt=10.5, cor_texto=CINZA,
            entre=0.15)
    d.ver(s, 10.3, 6.25, "este fluxo em detalhe", "p3-abrir")
