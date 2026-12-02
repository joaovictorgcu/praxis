# -*- coding: utf-8 -*-
"""Parte 5 - Integracao e fluxo de dados."""
from kit import (AMBAR, AMBAR_FUNDO, AZUL, AZUL_FUNDO, BORDA, BRANCO, CINZA, CINZA_CLARO, JAVA, PAPEL, TINTA,
                 TINTA_CLARA, VERDE, VERDE_FUNDO, VERMELHO, VERMELHO_FUNDO, ajustar_pt)

S = "integracao"
DOMINIO = "DCE3F0"


def montar(d):
    mapa(d)
    fluxo_prazo(d)
    fluxo_peca(d)


# ----------------------------------------------------------------------------- mapa de integracoes
def mapa(d):
    s = d.slide("p5-mapa", S, "Como a minha parte conversa com o resto do sistema",
                fala="Agora a integração. No centro, as duas funcionalidades. À esquerda, o que elas consomem "
                     "dos outros módulos. Do cadastro de processos vêm o responsável, o cliente, a comarca e o "
                     "sigilo. Do cadastro de feriados vêm os dias sem expediente. Do controle de acesso vêm a "
                     "checagem de acesso ao processo e a auditoria. E o fluxo de aprovação decide se o texto "
                     "da peça ainda pode mudar. À direita, o que elas publicam e quem as consome: os eventos "
                     "vão para as notificações, que alimentam o painel e a fila de e-mail; a ficha do processo "
                     "lista prazos e peças; e a administração enxerga tudo. Toda seta desta figura é uma "
                     "interface: nenhum módulo importa classe concreta do outro.")

    def modulo(x, y, nome, contrato, o_que, cor_faixa):
        d.caixa(s, x, y, 3.75, 0.98, preenchimento=BRANCO, borda=BORDA, raio=0.05)
        d.caixa(s, x, y + 0.1, 0.07, 0.78, preenchimento=cor_faixa, borda=None, raio=0)
        d.texto(s, x + 0.2, y + 0.05, 3.45, 0.27, nome, pt=11, negrito=True, cor_texto=cor_faixa)
        d.texto(s, x + 0.2, y + 0.32, 3.45, 0.26, contrato, pt=8.6, cor_texto=TINTA, minimo=6.8)
        d.texto(s, x + 0.2, y + 0.59, 3.45, 0.36, o_que, pt=8.8, cor_texto=CINZA, minimo=7.2)

    d.texto(s, 0.55, 1.5, 3.75, 0.26, "O QUE EU CONSUMO", pt=9.5, negrito=True, cor_texto=TINTA_CLARA, espacado=True)
    d.texto(s, 4.72, 1.5, 3.89, 0.26, "MINHA FATIA", pt=9.5, negrito=True, cor_texto=TINTA_CLARA, espacado=True,
            alinhamento="centro")
    d.texto(s, 9.03, 1.5, 3.75, 0.26, "O QUE EU PUBLICO · QUEM ME CONSOME", pt=9.5, negrito=True, cor_texto=TINTA_CLARA,
            espacado=True)

    ys = [1.82, 2.91, 4.0, 5.09]
    modulo(0.55, ys[0], "Feriados", "`FonteDeFeriados` → `FeriadosDoForo`", "os dias sem expediente do foro do escritório", VERDE)
    modulo(0.55, ys[1], "Processos", "`ProcessoRepositorio.porNumero`", "responsável, cliente, comarca e segredo de justiça", VERDE)
    modulo(0.55, ys[2], "Controle de acesso", "`VerificadorDeAcessoAoProcesso` · `RegistradorDeAuditoria`",
           "acesso ativo ao processo; trilha de auditoria", VERDE)
    modulo(0.55, ys[3], "Fluxo de aprovação", "`StatusDocumento` (State)", "o estado decide se o texto muda e se o rascunho sai", VERDE)

    modulo(9.03, ys[0], "Administração e painel", "`ListarTodosOsPrazos` · `MuralDeAvisos`", "visão geral dos prazos e os avisos do motor", AZUL)
    modulo(9.03, ys[1], "Notificações", "`ObservadorProcesso` → `Notificador`", "`PrazoEmRisco`, `PrazoVencido`, `DocumentoGerado`", AZUL)
    modulo(9.03, ys[2], "Mensageria (Entrega 2)", "`notificacao_outbox` → worker → RabbitMQ", "e-mail assíncrono; o envio em si é simulado", AZUL)
    modulo(9.03, ys[3], "Ficha do processo", "`ConsultarPrazosDoProcesso` · `ListarDocumentos`", "os prazos e as peças de cada processo", AZUL)

    # centro
    centro = [
        (1.82, "Motor de prazos", "`Prazo` · `MotorDePrazos` · `VarrerPrazosService`",
         "tabelas: `prazo`, `prazo_suspensao`, `prazo_evento`, `varredura_execucao`", "p3-abertura"),
        (4.0, "Geração de peças", "`GeradorDocumento` · `DocumentoGerado` · `GerarDocumentoService`",
         "tabelas: `documento`, `documento_versao`, `modelo_documento`", "p4-abertura"),
    ]
    for y, nome, classes, tabelas, alvo in centro:
        d.caixa(s, 4.72, y, 3.89, 2.07, preenchimento=TINTA, borda=None, raio=0.08)
        d.texto(s, 4.9, y + 0.16, 3.53, 0.38, nome, pt=16, negrito=True, cor_texto=BRANCO, alinhamento="centro")
        d.caixa(s, 4.9, y + 0.66, 3.53, 0.52, classes, pt=8.8, preenchimento="24365E", borda=None, cor_texto="DCE6F7",
                minimo=7, raio=0.05)
        d.caixa(s, 4.9, y + 1.26, 3.53, 0.52, tabelas, pt=8.6, preenchimento="24365E", borda=None, cor_texto="FFE2A8",
                minimo=7, raio=0.05)
        d.area_de_link(s, 4.72, y, 3.89, 2.07, alvo)

    # setas: consumo (esquerda -> centro)
    for y in ys:
        d.seta(s, 4.31, y + 0.49, 4.71, y + 0.49, cor_linha=VERDE, espessura=1.8)
    d.seta(s, 4.31, ys[1] + 0.8, 4.71, 4.2, cor_linha=VERDE, espessura=1.4, tracejada=True)   # processos -> pecas
    # setas: publicacao (centro -> direita)
    for y in (ys[0], ys[1], ys[3]):
        d.seta(s, 8.62, y + 0.49, 9.02, y + 0.49, cor_linha=AZUL, espessura=1.8)
    d.seta(s, 8.62, 4.2, 9.02, ys[1] + 0.8, cor_linha=AZUL, espessura=1.4, tracejada=True)    # pecas -> notificacoes
    d.seta(s, 10.9, ys[1] + 0.98, 10.9, ys[2], cor_linha=AZUL, espessura=1.8)                 # notificacoes -> mensageria

    d.caixa(s, 0.55, 6.16, 12.23, 0.32,
            "Toda seta é uma interface do domínio ou uma porta da aplicação: nenhum módulo importa classe concreta do outro.",
            pt=9.8, preenchimento=AZUL_FUNDO, borda=None, cor_texto=TINTA, minimo=8.3)
    d.arquivo(s, 0.55, 6.57, JAVA + "infrastructure/config/DominioConfig.java")
    x = 8.3
    x += d.ver(s, x, 6.57, "fluxo do prazo", "p5-prazo") + 0.1
    d.ver(s, x, 6.57, "fluxo da peça", "p5-peca")


# ----------------------------------------------------------------------------- raias origem / processamento / destino
def _raias(d, s, etapas, topo=1.5):
    """Quadro com uma coluna por etapa e tres raias: origem, processamento, destino."""
    x0, rotulo_w, gap = 0.55, 1.3, 0.1
    w = (12.23 - rotulo_w - gap * len(etapas)) / len(etapas)
    raias = [("ORIGEM", AZUL, AZUL_FUNDO, 1.3), ("PROCESSAMENTO", TINTA, DOMINIO, 1.1), ("DESTINO", AMBAR, AMBAR_FUNDO, 1.14)]
    # cabecalhos das etapas
    for i, (titulo, gatilho, _o, _p, _d) in enumerate(etapas):
        x = x0 + rotulo_w + gap + i * (w + gap)
        d.caixa(s, x, topo, w, 0.6, preenchimento=TINTA, borda=None, raio=0.05)
        d.texto(s, x + 0.1, topo + 0.03, w - 0.2, 0.3, titulo, pt=11, negrito=True, cor_texto=BRANCO, minimo=9)
        d.texto(s, x + 0.1, topo + 0.31, w - 0.2, 0.26, gatilho, pt=8.4, cor_texto="C9D6EC", minimo=7)
        if i < len(etapas) - 1:
            d.seta(s, x + w + 0.005, topo + 0.3, x + w + gap - 0.005, topo + 0.3, cor_linha=TINTA, espessura=1.6)
    y = topo + 0.7
    # um corpo so para o quadro inteiro: o menor entre os que cabem em cada celula
    corpo = min(ajustar_pt(etapa[2 + indice], w - 0.26, h - 0.16, 10.2, 7.6)
                for etapa in etapas for indice, (_n, _c, _f, h) in enumerate(raias))
    for indice, (nome, cor_nome, fundo, h) in enumerate(raias):
        d.caixa(s, x0, y, rotulo_w, h, nome, pt=8.6, preenchimento=cor_nome, borda=None, cor_texto=BRANCO, negrito=True,
                raio=0.05, minimo=7)
        for i, etapa in enumerate(etapas):
            x = x0 + rotulo_w + gap + i * (w + gap)
            d.caixa(s, x, y, w, h, preenchimento=fundo, borda=None, raio=0.05)
            d.texto(s, x + 0.1, y + 0.07, w - 0.2, h - 0.14, etapa[2 + indice], pt=corpo, cor_texto=TINTA, entre=0.26,
                    minimo=7.6)
        y += h + 0.08
    return y


def fluxo_prazo(d):
    s = d.slide("p5-prazo", S, "Fluxo de dados 1: da intimação ao aviso no painel",
                fala="O primeiro fluxo de dados, de ponta a ponta, lido em colunas. Em cada etapa: de onde o "
                     "dado vem, quem processa e para onde ele vai. Primeiro o advogado abre o prazo: o "
                     "formulário e o processo entram, o vencimento é calculado, e saem uma linha em prazo e o "
                     "primeiro evento da trilha. Depois a varredura lê os prazos em aberto, o motor decide o "
                     "nível de alerta e grava o que foi emitido. O alerta vira um evento de domínio, que o "
                     "observador transforma em notificação, entregue ao painel, à fila de e-mail e à trilha. "
                     "Por fim o advogado vê o prazo na agenda e o cumpre, e o prazo sai da varredura.")
    etapas = [
        ("1 · Abrir o prazo", "advogado, na ficha do processo",
         ["Formulário: descrição, intimação, dias, regime, fatal", "Responsável: do `Processo`", "Autor: da sessão"],
         ["`AbrirPrazoService`", "`new Prazo(…)`: `ContagemDiasUteis` e `CalendarioForense` calculam o vencimento"],
         ["`prazo`: EM_ABERTO, vencimento original = vigente", "`prazo_evento`: ABERTURA", "Tela: \"vence em 21/01/2027\""]),
        ("2 · Varredura", "agendador às 7h, botão ou API",
         ["`PrazoRepositorio.emAberto()`", "Data de referência: `Relogio` ou a data simulada"],
         ["`MotorDePrazos.avaliarTodos`", "dias restantes → `PoliticaDeAlerta` → `Prazo.registrarAlerta`"],
         ["`prazo.alertas_emitidos`", "`prazo_evento`: ALERTA", "`varredura_execucao`: sempre, mesmo sem alerta"]),
        ("3 · Aviso ao responsável", "evento de domínio",
         ["`EventoProcesso.PrazoEmRisco` ou `PrazoVencido`, publicado pelo motor"],
         ["`AdvogadoResponsavel` (Observer) monta a `Notificacao`", "cadeia de `Notificador` (Decorator)"],
         ["Avisos do painel (memória)", "`notificacao_outbox` → worker → RabbitMQ", "`notificacao`: trilha durável"]),
        ("4 · O advogado age", "agenda e ficha do prazo",
         ["`ConsultarAgenda`: em aberto até hoje + 30 dias", "Ficha: `ConsultarPrazo`, com a trilha"],
         ["`CumprirPrazoService` → `Prazo.cumprir`", "ou suspender, dilatar, cancelar"],
         ["`prazo.situacao` = CUMPRIDO e `cumprido_em`", "`prazo_evento`: CUMPRIMENTO", "Sai da varredura"]),
    ]
    fim = _raias(d, s, etapas)
    d.caixa(s, 0.55, fim + 0.02, 12.23, 6.46 - fim - 0.02,
            "Cada etapa é uma transação: o que aparece em **destino** é gravado junto, ou não é gravado.",
            pt=9.8, preenchimento=VERDE_FUNDO, borda=None, cor_texto=VERDE, minimo=8.3)
    x = 0.55
    x += d.ver(s, x, 6.57, "abrir prazo", "p3-abrir") + 0.1
    x += d.ver(s, x, 6.57, "varredura", "p3-varredura") + 0.1
    x += d.ver(s, x, 6.57, "régua de alertas", "p3-regua") + 0.1
    d.ver(s, x, 6.57, "agenda", "p3-agenda")
    d.ver(s, 10.95, 6.57, "fluxo da peça", "p5-peca")


def fluxo_peca(d):
    s = d.slide("p5-peca", S, "Fluxo de dados 2: da geração da peça ao download",
                fala="O segundo fluxo é o da peça. Na geração entram o processo, os campos do formulário, o "
                     "modelo se houver, e a identidade da sessão; saem a peça em rascunho, a versão um e o "
                     "aviso. No ajuste do texto entra o texto novo ou os campos corrigidos, e sai uma versão "
                     "nova. A terceira etapa é o fluxo de aprovação, que é de outro integrante: ele muda o "
                     "estado e o histórico, e é esse estado que trava o texto a partir da revisão. A quarta é "
                     "a leitura, sempre pelo Proxy, com uma linha de auditoria por tentativa. Uma observação "
                     "honesta: protocolar a peça e cumprir o prazo são duas ações separadas do advogado. O "
                     "sistema não liga uma à outra automaticamente.")
    etapas = [
        ("1 · Gerar", "advogado, na tela ou na API",
         ["`Processo`: cliente, comarca, responsável, sigilo", "Formulário: os campos; cadastro: o modelo",
          "OAB e nome: da sessão"],
         ["`GerarDocumentoService`", "confere o sigilo → escolhe o gerador → `gerar` devolve o texto"],
         ["`documento`: RASCUNHO, versão 1", "`documento_versao`: GERACAO", "Aviso \"Documento gerado\""]),
        ("2 · Ajustar o texto", "advogado, na ficha da peça",
         ["Texto novo (edição)", "Campos corrigidos (regeneração)", "Número da versão (restauração)"],
         ["`EdicaoDocumentoService` ou `GerarDocumentoService`", "`StatusDocumento.editar` decide se cabe"],
         ["`documento.conteudo` e `versao_atual` + 1", "Linha nova em `documento_versao`"]),
        ("3 · Revisão e aprovação", "fluxo de outro integrante",
         ["A peça em rascunho", "A decisão do chefe"],
         ["`FluxoAprovacaoDocumentoService` (State)", "rascunho → em revisão → aprovada → protocolada"],
         ["`documento.status` e `documento.historico`", "Da revisão em diante, o texto não muda"]),
        ("4 · Ler e baixar", "usuário identificado por OAB",
         ["Id da peça", "OAB e nome: da sessão"],
         ["`BaixarDocumentoService`", "`DocumentoProxy` → `PoliticaDeLeituraDosAutos`"],
         ["Texto na tela ou anexo `.txt`", "`auditoria_acesso`: uma linha por tentativa"]),
    ]
    fim = _raias(d, s, etapas)
    d.caixa(s, 0.55, fim + 0.02, 12.23, 6.46 - fim - 0.02,
            "As duas funcionalidades se encontram no `Processo` (referenciado pelo `NumeroCnj`) e na ficha do "
            "processo. **Não há ligação automática** entre protocolar a peça e cumprir o prazo.",
            pt=9.6, preenchimento=AMBAR_FUNDO, borda=None, cor_texto=TINTA, minimo=8)
    x = 0.55
    x += d.ver(s, x, 6.57, "gerar", "p4-fluxo") + 0.1
    x += d.ver(s, x, 6.57, "texto versionado", "p4-versoes") + 0.1
    d.ver(s, x, 6.57, "sigilo", "p4-sigilo")
    d.ver(s, 10.6, 6.57, "testes e validação", "p6-estrategia")
