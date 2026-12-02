# -*- coding: utf-8 -*-
"""Parte 3 - Motor de prazos."""
import datetime
import os

from kit import (AMBAR, AMBAR_FUNDO, AZUL, AZUL_FUNDO, BORDA, BRANCO, CINZA, CINZA_CLARO, JAVA, PAPEL, TINTA,
                 TINTA_CLARA, VERDE, VERDE_FUNDO, VERMELHO, VERMELHO_FUNDO)

PRINTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "prints")
S = "prazos"


def montar(d):
    abertura(d)
    modelo(d)
    contagem(d)
    codigo_contagem(d)
    abrir(d)
    ciclo(d)
    suspensao(d)
    varredura(d)
    regua(d)
    agenda(d)
    persistencia(d)
    erros(d)


# ----------------------------------------------------------------------------- abertura
def abertura(d):
    s = d.slide("p3-abertura", S, "Motor de prazos: o que ele faz, função por função",
                fala="Entrando no motor de prazos. Ele tem seis funções, e eu vou passar por cada uma. A contagem "
                     "do vencimento, que é a regra legal. A abertura do prazo, que é o fluxo de entrada. O ciclo "
                     "de vida, com suspensão, retomada e dilação. A varredura, que emite os alertas. A agenda e "
                     "a ficha, que é o que o advogado vê. E a persistência. No PDF, cada bloco leva ao slide "
                     "que detalha a função.")
    funcoes = [
        ("1", "Contar o vencimento", "Dias úteis ou corridos, pelo calendário forense: fim de semana, feriado do foro e recesso.",
         "regra de domínio", "p3-contagem", VERDE),
        ("2", "Abrir prazo", "A partir da intimação, na ficha do processo ou pela API. O vencimento é calculado e congelado.",
         "inicia: advogado", "p3-abrir", VERDE),
        ("3", "Ciclo de vida", "Suspender, retomar, dilatar, cumprir, cancelar e reabrir — cada fato na trilha do prazo.",
         "inicia: advogado", "p3-ciclo", VERDE),
        ("4", "Varredura e alertas", "Avalia os prazos em aberto e avisa o responsável: 5, 3, 1 e 0 dias, e perda.",
         "inicia: agendador (7h) ou usuário", "p3-varredura", AZUL),
        ("5", "Agenda e ficha", "O que vence no período, o que está crítico, o que é meu; e a ficha com a trilha.",
         "inicia: tela ou API", "p3-agenda", AZUL),
        ("6", "Persistência", "Quatro tabelas: o prazo, as suspensões, a trilha de eventos e as execuções da varredura.",
         "infraestrutura", "p3-persistencia", AMBAR),
    ]
    w, h = 3.93, 2.3
    for i, (numero, titulo, texto, quem, alvo, cor_faixa) in enumerate(funcoes):
        linha, coluna = divmod(i, 3)
        x = 0.55 + coluna * (w + 0.22)
        y = 1.5 + linha * (h + 0.22)
        d.caixa(s, x, y, w, h, preenchimento=BRANCO, borda=BORDA, raio=0.07)
        d.caixa(s, x + 0.2, y + 0.2, 0.46, 0.46, numero, pt=15, preenchimento=cor_faixa, borda=None, cor_texto=BRANCO,
                negrito=True, raio=0.5)
        d.texto(s, x + 0.8, y + 0.2, w - 0.95, 0.46, titulo, pt=15.5, negrito=True, ancora="meio")
        d.texto(s, x + 0.22, y + 0.82, w - 0.44, 0.95, texto, pt=11.2, cor_texto=TINTA, minimo=9.5)
        d.chip(s, x + 0.22, y + h - 0.45, quem, pt=8.8, preenchimento=CINZA_CLARO, cor_texto=CINZA, mono=False)
        d.area_de_link(s, x, y, w, h, alvo)
    d.texto(s, 0.55, 6.6, 8.6, 0.3,
            "Classes centrais: `Prazo` (agregado), `MotorDePrazos` (serviço de domínio), `VarrerPrazosService` (caso de uso).",
            pt=10, cor_texto=CINZA)
    d.ver(s, 9.6, 6.57, "erros e exceções", "p3-erros")
    d.ver(s, 11.3, 6.57, "modelo", "p3-modelo")


# ----------------------------------------------------------------------------- modelo de dominio
def modelo(d):
    s = d.slide("p3-modelo", S, "O modelo de domínio do prazo",
                fala="Este é o desenho das classes. No centro, o agregado Prazo: ele guarda a intimação, os dias, "
                     "o regime, o vencimento original e o vigente, as suspensões e os alertas já emitidos. Ele "
                     "não sabe contar dias: recebe uma estratégia de contagem. As estratégias consultam o "
                     "calendário forense, que por sua vez combina regras independentes de dia não útil. O motor "
                     "escolhe a estratégia pelo regime, pergunta o nível de alerta à política e publica o evento.")

    def classe(x, y, w, h, nome, linhas, cor_topo=TINTA, tipo=None):
        d.caixa(s, x, y, w, h, preenchimento=BRANCO, borda=BORDA, raio=0.05)
        d.caixa(s, x, y, w, 0.34, nome, pt=10.5, preenchimento=cor_topo, borda=None, cor_texto=BRANCO, negrito=True,
                raio=0, fonte="Consolas")
        if tipo:
            d.texto(s, x, y - 0.22, w, 0.2, tipo, pt=8, cor_texto=CINZA, alinhamento="centro")
        d.texto(s, x + 0.1, y + 0.4, w - 0.2, h - 0.45, linhas, pt=9, cor_texto=TINTA, entre=0.12, minimo=7.5,
                fonte="Consolas")

    # agregado
    classe(0.55, 1.75, 3.25, 3.55, "Prazo", [
        "numeroProcesso : NumeroCnj", "intimacao · quantidadeDias", "regime · prerrogativa · fatal",
        "vencimentoOriginal  (congelado)", "vencimento  (vigente)", "suspensoes : PeriodoSuspensao*",
        "alertasEmitidos : NivelAlerta*", "situacao : SituacaoPrazo", "responsavel : Advogado",
        "──────────────", "suspender() retomar() dilatar()", "cumprir() cancelar() reabrir()",
        "registrarAlerta() diasRestantes()", "podeSerEncerradoPor()"], tipo="«agregado»")

    # estrategias
    classe(4.55, 1.75, 3.3, 1.05, "ContagemPrazoStrategy", ["calcularVencimento(intimacao, dias, suspenso)",
                                                              "diasRestantes(hoje, vencimento, suspenso)"],
           cor_topo=AZUL, tipo="«interface» Strategy")
    classe(4.55, 3.25, 1.6, 0.75, "ContagemDiasUteis", ["CPC arts. 219 e 224"], cor_topo=TINTA_CLARA)
    classe(6.25, 3.25, 1.6, 0.75, "ContagemDiasCorridos", ["prorroga p/ dia útil"], cor_topo=TINTA_CLARA)
    d.linha(s, 5.35, 3.25, 5.75, 2.8, cor_linha=CINZA, seta=True, tracejada=True)
    d.linha(s, 7.05, 3.25, 6.65, 2.8, cor_linha=CINZA, seta=True, tracejada=True)

    # calendario (composite)
    classe(8.6, 1.75, 4.18, 1.05, "CalendarioForense", ["isDiaUtil(data)   proximoDiaUtil(data)", "combina regras: RegraDiaNaoUtil*"],
           cor_topo=VERDE, tipo="«serviço de domínio» Composite")
    classe(8.6, 3.25, 1.3, 0.75, "FimDeSemana", ["sáb. e dom."], cor_topo="4E8A68")
    classe(10.04, 3.25, 1.3, 0.75, "RecessoForense", ["20/12 a 20/01"], cor_topo="4E8A68")
    classe(11.48, 3.25, 1.3, 0.75, "FeriadosDoForo", ["cadastro"], cor_topo="4E8A68")
    for x in (9.25, 10.69, 12.13):
        d.linha(s, x, 3.25, x if x != 9.25 else 9.6, 2.8, cor_linha=CINZA, seta=True, tracejada=True)
    d.seta(s, 7.85, 3.62, 8.6, 2.5, cor_linha=TINTA_CLARA)
    d.texto(s, 7.78, 2.6, 0.85, 0.22, "consulta", pt=9, cor_texto=CINZA, alinhamento="centro")
    d.seta(s, 3.8, 2.3, 4.55, 2.3, cor_linha=TINTA_CLARA, rotulo="recebe", desloc=(0, -0.18), largura_rotulo=0.8)

    # motor
    classe(4.55, 4.55, 3.3, 1.5, "MotorDePrazos", ["estrategiaPara(regime)", "avaliar(prazo, hoje)", "avaliarTodos(prazos, hoje)",
                                                    "publica EventoProcesso → Observer"],
           cor_topo=TINTA, tipo="«serviço de domínio»")
    classe(8.6, 4.55, 2.0, 1.5, "PoliticaDeAlerta", ["nivelPara(dias, fatal)", "nivelVencido(fatal)", "padrao(): só fatais"],
           cor_topo=AMBAR, tipo="«política»")
    classe(10.78, 4.55, 2.0, 1.5, "NivelAlerta", ["ATENCAO  ≤ 5", "URGENTE  ≤ 3", "CRITICO  ≤ 1", "VENCE_HOJE · VENCIDO"],
           cor_topo=AMBAR, tipo="«enum»")
    d.seta(s, 4.55, 5.1, 3.8, 4.6, cor_linha=TINTA_CLARA, rotulo="avalia e marca", desloc=(0.05, 0.3), largura_rotulo=1.2)
    d.seta(s, 7.85, 5.3, 8.6, 5.3, cor_linha=TINTA_CLARA, rotulo="pergunta", desloc=(0, -0.18), largura_rotulo=0.9)
    d.seta(s, 6.2, 4.55, 6.2, 4.0, cor_linha=TINTA_CLARA, rotulo="escolhe", desloc=(0.5, 0.02), largura_rotulo=0.8)

    d.texto(s, 0.55, 5.5, 3.3, 0.9,
            "Referencia o processo por **identidade** (`NumeroCnj`) e copia o responsável na abertura: agregado "
            "pequeno, transação curta.", pt=9.5, cor_texto=CINZA, minimo=8.5)
    d.texto(s, 0.55, 6.5, 9.0, 0.3, "Tudo em `domain/prazo/` — nenhum import de Spring ou JPA.", pt=10, cor_texto=CINZA)
    d.arquivo(s, 9.7, 6.5, JAVA + "domain/prazo/Prazo.java")
    d.arquivo(s, 10.75, 6.5, JAVA + "domain/prazo/MotorDePrazos.java")


# ----------------------------------------------------------------------------- contagem
def _dia_util(dia):
    """As mesmas regras do CalendarioForense para o foro PE/Recife, so para desenhar o exemplo."""
    if dia.weekday() >= 5:
        return False, "fim de semana"
    if (dia.month == 12 and dia.day >= 20) or (dia.month == 1 and dia.day <= 20):
        return False, "recesso"
    if (dia.month, dia.day) in ((12, 8),):
        return False, "feriado"
    return True, "util"


def contagem(d):
    s = d.slide("p3-contagem", S, "Contagem do vencimento: a regra e um caso real",
                fala="A contagem em dias úteis começa no dia seguinte à intimação e só conta dia útil. O que não "
                     "é dia útil vem de três regras independentes: fim de semana, recesso forense de 20 de "
                     "dezembro a 20 de janeiro, e os feriados cadastrados para o foro do escritório. À direita, "
                     "um prazo que eu abri de verdade no sistema: intimação em 27 de novembro, 15 dias úteis. "
                     "Contam os dias em verde; 8 de dezembro é feriado em Recife; e do dia 20 em diante é "
                     "recesso. O décimo quinto dia só chega em 21 de janeiro. Depois de calculado, o vencimento "
                     "original é congelado: cadastrar um feriado depois não move prazo já lançado.")
    d.cartao(s, 0.55, 1.5, 5.0, 4.95)
    d.texto(s, 0.78, 1.62, 4.6, 0.3, "AS REGRAS", pt=10, negrito=True, cor_texto=TINTA_CLARA, espacado=True)
    d.texto(s, 0.78, 1.95, 4.55, 4.4, [
        "**Dias úteis** (CPC arts. 219 e 224): conta a partir do dia seguinte à intimação, e só dia útil.",
        "**Dias corridos**: todo dia conta; se o vencimento cai em dia sem expediente, prorroga para o próximo dia útil.",
        "**Dia não útil** = fim de semana **ou** recesso forense (20/12 a 20/01, CPC art. 220) **ou** feriado "
        "cadastrado que valha no foro (nacional, da UF ou da comarca).",
        "**Prazo em dobro** (CPC arts. 180, 183, 186 e 229): multiplica os dias informados na abertura.",
        "**Vencimento congelado**: calculado uma vez, no construtor do `Prazo`. Feriado cadastrado depois "
        "só vale para prazo novo.",
    ], pt=11.2, marcador=True, entre=0.4, minimo=9.5)

    # calendario do exemplo
    intimacao = datetime.date(2026, 11, 27)
    inicio = datetime.date(2026, 11, 23)       # segunda-feira
    contados = {}
    cursor, n = intimacao, 0
    while n < 15:
        cursor += datetime.timedelta(days=1)
        if _dia_util(cursor)[0]:
            n += 1
            contados[cursor] = n
    vencimento = cursor
    assert vencimento == datetime.date(2027, 1, 21), vencimento

    x0, y0, cw, ch = 5.95, 2.2, 0.95, 0.435
    d.texto(s, x0, 1.5, 6.8, 0.34, "Caso real: intimação em 27/11/2026, 15 dias úteis, foro PE/Recife", pt=13.5,
            negrito=True)
    for i, nome in enumerate(("seg", "ter", "qua", "qui", "sex", "sáb", "dom")):
        d.texto(s, x0 + i * cw, 1.9, cw - 0.06, 0.26, nome, pt=9.5, cor_texto=CINZA, negrito=True, alinhamento="centro")
    estilos = {
        "util": (VERDE_FUNDO, VERDE), "fim de semana": (CINZA_CLARO, CINZA), "recesso": (AZUL_FUNDO, AZUL),
        "feriado": (AMBAR_FUNDO, AMBAR), "fora": (BRANCO, "B6BCC6"),
    }
    for semana in range(9):
        for dia_semana in range(7):
            dia = inicio + datetime.timedelta(days=semana * 7 + dia_semana)
            _util, tipo = _dia_util(dia)
            x, y = x0 + dia_semana * cw, y0 + semana * ch
            rotulo = "%02d/%02d" % (dia.day, dia.month)
            if dia == intimacao:
                d.caixa(s, x, y, cw - 0.06, ch - 0.05, rotulo + "  intimação", pt=8, preenchimento=BRANCO, borda=TINTA,
                        cor_texto=TINTA, negrito=True, raio=0.05, espessura=1.6, margem=0.03, minimo=6.5)
            elif dia == vencimento:
                d.caixa(s, x, y, cw - 0.06, ch - 0.05, rotulo + "  15º vence", pt=8, preenchimento=TINTA, borda=None,
                        cor_texto=BRANCO, negrito=True, raio=0.05, margem=0.03, minimo=6.5)
            elif dia in contados:
                d.caixa(s, x, y, cw - 0.06, ch - 0.05, "%s  ·  %dº" % (rotulo, contados[dia]), pt=8.5,
                        preenchimento=VERDE_FUNDO, borda=None, cor_texto=VERDE, negrito=True, raio=0.05, margem=0.03)
            else:
                chave = tipo if (intimacao < dia < vencimento and tipo != "util") else "fora"
                fundo, texto_cor = estilos[chave]
                d.caixa(s, x, y, cw - 0.06, ch - 0.05, rotulo, pt=8.5, preenchimento=fundo,
                        borda=BORDA if chave == "fora" else None, cor_texto=texto_cor, raio=0.05, margem=0.03,
                        espessura=0.5)
    # legenda
    legenda = [(VERDE_FUNDO, VERDE, "dia contado"), (CINZA_CLARO, CINZA, "fim de semana"),
               (AMBAR_FUNDO, AMBAR, "feriado da comarca (08/12)"), (AZUL_FUNDO, AZUL, "recesso forense")]
    lx = x0
    for fundo, texto_cor, nome in legenda:
        d.caixa(s, lx, 6.2, 0.26, 0.2, preenchimento=fundo, borda=None, raio=0.04)
        largura = d.texto(s, lx + 0.32, 6.16, 2.2, 0.28, nome, pt=9.5, cor_texto=texto_cor, negrito=True)
        lx += 0.4 + max(1.0, len(nome) * 0.078)
    d.texto(s, 0.55, 6.6, 6.5, 0.3,
            "O cálculo acima é o que a tela mostrou ao abrir o prazo: \"vence em 21/01/2027\".", pt=10, cor_texto=CINZA)
    d.ver(s, 9.05, 6.57, "o código da contagem", "p3-codigo")
    d.ver(s, 11.25, 6.57, "na tela", "p3-abrir")


def codigo_contagem(d):
    s = d.slide("p3-codigo", S, "A contagem no código: Strategy, Composite e o vencimento congelado",
                fala="Em código, a contagem em dias úteis é este laço: avança um dia por vez e só conta se o dia "
                     "for útil no calendário e o prazo não estiver suspenso nele. O calendário não tem lista de "
                     "feriados: ele pergunta a cada regra se ela suspende o expediente. E o construtor do Prazo "
                     "chama a estratégia uma única vez e guarda o resultado como vencimento original. É por "
                     "isso que, na reconstituição a partir do banco, o vencimento não é recalculado.")
    d.codigo(s, 0.55, 1.5, 6.25, 3.0, """
// domain/prazo/ContagemDiasUteis.java
public LocalDate calcularVencimento(LocalDate intimacao,
        int quantidadeDias, Predicate<LocalDate> suspenso) {
    LocalDate cursor = intimacao;
    int contados = 0;
    while (contados < quantidadeDias) {
        cursor = cursor.plusDays(1);          // começa no dia seguinte
        if (calendario.isDiaUtil(cursor) && !suspenso.test(cursor)) {
            contados++;
        }
    }
    return cursor;
}
""", titulo="Strategy · o regime de dias úteis", pt=11.5, destaque=("isDiaUtil", "suspenso.test"))
    d.codigo(s, 0.55, 4.65, 6.25, 1.75, """
// domain/prazo/CalendarioForense.java
public boolean isDiaUtil(LocalDate data) {
    for (RegraDiaNaoUtil regra : regras) {   // FimDeSemana, RecessoForense, FeriadosDoForo
        if (regra.suspende(data)) return false;
    }
    return true;
}
""", titulo="Composite · cada motivo de dia não útil é uma regra", pt=11, destaque=("regra.suspende",))
    d.codigo(s, 7.0, 1.5, 5.78, 2.35, """
// domain/prazo/Prazo.java — construtor de prazo novo
this.regime = contagem.regime();
this.situacao = SituacaoPrazo.EM_ABERTO;
this.vencimento =
    contagem.calcularVencimento(intimacao, diasEfetivos());
this.vencimentoOriginal = this.vencimento;   // nunca mais muda
""", titulo="O agregado calcula uma vez e congela", pt=11, destaque=("vencimentoOriginal",))
    d.cartao(s, 7.0, 4.0, 5.78, 2.4, faixa=VERDE)
    d.texto(s, 7.25, 4.1, 5.4, 0.32, "Por que assim", pt=12.5, negrito=True, cor_texto=VERDE)
    d.texto(s, 7.25, 4.45, 5.4, 1.9, [
        "O `Prazo` não sabe qual regime está em vigor: recebe a estratégia.",
        "Trocar a origem dos feriados (constante em teste, cadastro em banco em produção) não toca no calendário.",
        "`suspenso` é um predicado: a mesma contagem serve à abertura (ninguém suspenso) e à retomada.",
        "Um teto de 3.650 dias percorridos interrompe contagem que não converge, em vez de travar a requisição.",
    ], pt=10.3, marcador=True, entre=0.3, minimo=8.8)
    d.arquivo(s, 0.55, 6.55, JAVA + "domain/prazo/ContagemDiasUteis.java")
    d.arquivo(s, 2.5, 6.55, JAVA + "domain/prazo/CalendarioForense.java")
    d.texto(s, 4.6, 6.53, 8.2, 0.3,
            "Testes: `MotorDePrazosTest`, `CalendarioDeFeriadosTest`, `PrazoMapperTest.prazoIdaEVolta`.", pt=10,
            cor_texto=CINZA)


# ----------------------------------------------------------------------------- abrir prazo
def abrir(d):
    s = d.slide("p3-abrir", S, "Abrir prazo: do formulário à tabela",
                fala="Abrir um prazo começa na ficha do processo. O advogado informa a descrição, a data da "
                     "intimação, a quantidade de dias, o regime e se é fatal. Repare na origem de cada dado: o "
                     "responsável pelo prazo não vem do formulário, vem do processo. Quem abriu vem da sessão. "
                     "A data de hoje vem do relógio do domínio. O serviço grava o prazo e, na mesma transação, "
                     "o primeiro evento da trilha, a abertura. A tela devolve o vencimento calculado para o "
                     "advogado conferir na hora.")
    # fluxo
    passos = [
        ("ProcessoWebController\n.abrirPrazo", "POST /painel/processos/\n{numero}/prazos", AZUL_FUNDO, AZUL),
        ("AbrirPrazoService\n.executar", "@Transactional", VERDE_FUNDO, VERDE),
        ("ProcessoRepositorio\n.porNumero", "responsável do processo", VERDE_FUNDO, VERDE),
        ("MotorDePrazos\n.estrategiaPara", "ContagemDiasUteis", "DCE3F0", TINTA),
        ("new Prazo(…)", "valida e calcula\no vencimento", "DCE3F0", TINTA),
        ("PrazoRepositorio.salvar\nHistorico….registrar", "prazo · prazo_evento\n(ABERTURA)", AMBAR_FUNDO, AMBAR),
    ]
    x = 0.55
    w, gap = 1.9, 0.166
    for i, (nome, detalhe, fundo, cor_nome) in enumerate(passos):
        d.caixa(s, x, 1.5, w, 1.25, preenchimento=fundo, borda=None, raio=0.06)
        d.caixa(s, x + 0.08, 1.57, w - 0.16, 0.6, nome, pt=9.3, preenchimento=BRANCO, borda=None, cor_texto=TINTA,
                negrito=True, fonte="Consolas", minimo=7)
        d.texto(s, x + 0.08, 2.2, w - 0.16, 0.5, detalhe, pt=8.6, cor_texto=cor_nome, alinhamento="centro", minimo=7,
                negrito=True)
        if i < len(passos) - 1:
            d.seta(s, x + w + 0.005, 2.12, x + w + gap - 0.005, 2.12, cor_linha=TINTA, espessura=1.8)
        x += w + gap

    # origem dos dados
    linhas = [
        ["Informação", "De onde vem"],
        ["descrição, intimação, dias, regime, prerrogativa, fatal", "formulário da ficha do processo (ou JSON de `POST /api/prazos`)"],
        ["advogado responsável pelo prazo", "`Processo.getResponsavel()` — nunca do formulário"],
        ["quem abriu (autor do evento)", "`UsuarioLogado`, da sessão HTTP"],
        ["feriados", "tabela `feriado`, filtrados pelo foro do escritório"],
        ["data e hora do evento", "`Relogio` do domínio"],
    ]
    d.tabela(s, 0.55, 2.98, [2.95, 3.5], linhas, pt=10.3, altura_max=2.85)

    # tela
    d.imagem(s, os.path.join(PRINTS, "02-abrir-prazo-formulario.png"), 7.25, 2.98, 2.85, 2.72,
             recorte=(0.598, 0.025, 0.988, 0.98), alinhar="topo")
    d.texto(s, 10.3, 2.98, 2.48, 0.3, "O que a tela pede", pt=11, negrito=True, cor_texto=TINTA_CLARA)
    d.texto(s, 10.3, 3.3, 2.48, 2.4, [
        "**Regime**: dias úteis ou corridos",
        "**Contagem em dobro**: prazo simples, Ministério Público, Fazenda, Defensoria, litisconsortes",
        "**Prazo fatal**: é o que entra na régua de alertas",
    ], pt=9.6, marcador=True, entre=0.3, minimo=8.3)
    d.imagem(s, os.path.join(PRINTS, "03-prazo-aberto-mensagem.png"), 7.25, 5.84, 5.53, 0.5,
             recorte=(0.2, 0.166, 0.636, 0.276), alinhar="topo")
    d.texto(s, 0.55, 5.95, 6.5, 0.5,
            "Resultado: uma linha em `prazo` (EM_ABERTO, vencimento original = vigente) e uma em `prazo_evento` "
            "(ABERTURA), na mesma transação.", pt=10, cor_texto=VERDE, negrito=True, minimo=8.5)
    d.arquivo(s, 0.55, 6.57, JAVA + "application/usecase/prazo/AbrirPrazoService.java")
    d.arquivo(s, 2.55, 6.57, JAVA + "presentation/web/ProcessoWebController.java")
    d.ver(s, 10.6, 6.57, "persistência", "p3-persistencia")


# ----------------------------------------------------------------------------- ciclo de vida
def ciclo(d):
    s = d.slide("p3-ciclo", S, "Ciclo de vida: quatro situações e as regras de cada transição",
                fala="Depois de aberto, o prazo tem quatro situações. Em aberto é a única que corre e entra na "
                     "varredura. Suspenso está congelado e guarda o saldo. Cumprido e cancelado são "
                     "encerramentos, e os dois admitem reabertura justificada. Cada seta tem regra. Suspender "
                     "exige motivo e não pode ser no futuro. Dilatar só cabe antes do vencimento, pelo artigo "
                     "139. Prazo suspenso não pode ser cumprido, pelo artigo 314. E cancelar ou reabrir é só "
                     "do responsável ou do chefe. Todas essas regras estão dentro do agregado.")

    def estado(x, y, nome, detalhe, fundo, cor_nome, w=2.5, h=1.05):
        d.caixa(s, x, y, w, h, preenchimento=fundo, borda=cor_nome, raio=0.14, espessura=1.6)
        d.texto(s, x + 0.1, y + 0.1, w - 0.2, 0.36, nome, pt=13, negrito=True, cor_texto=cor_nome, alinhamento="centro",
                fonte="Consolas")
        d.texto(s, x + 0.1, y + 0.5, w - 0.2, h - 0.55, detalhe, pt=9.2, cor_texto=TINTA, alinhamento="centro", minimo=8)

    estado(0.75, 3.1, "EM_ABERTO", "corre · entra na varredura", VERDE_FUNDO, VERDE)
    estado(4.65, 1.6, "SUSPENSO", "congelado · guarda o saldo", AZUL_FUNDO, AZUL)
    estado(4.65, 3.1, "CUMPRIDO", "peça protocolada", CINZA_CLARO, TINTA_CLARA)
    estado(4.65, 4.6, "CANCELADO", "lançado por engano", VERMELHO_FUNDO, VERMELHO)

    # EM_ABERTO <-> SUSPENSO
    d.seta(s, 3.25, 3.25, 4.65, 2.2, cor_linha=AZUL, rotulo="suspender", desloc=(-0.4, -0.2), largura_rotulo=1.0,
           cor_rotulo=AZUL)
    d.seta(s, 4.65, 2.45, 3.25, 3.5, cor_linha=AZUL, tracejada=True, rotulo="retomar", desloc=(0.45, 0.2),
           largura_rotulo=0.9, cor_rotulo=AZUL)
    # EM_ABERTO <-> CUMPRIDO
    d.seta(s, 3.25, 3.55, 4.65, 3.55, cor_linha=TINTA_CLARA, rotulo="cumprir", desloc=(0, -0.15), largura_rotulo=0.9)
    d.linha(s, 4.65, 3.8, 3.25, 3.8, cor_linha=CINZA, espessura=1.2, seta=True, tracejada=True)
    d.texto(s, 3.45, 3.83, 1.0, 0.22, "reabrir", pt=8.5, cor_texto=CINZA, alinhamento="centro")
    # EM_ABERTO <-> CANCELADO
    d.seta(s, 3.25, 3.95, 4.65, 4.95, cor_linha=VERMELHO, rotulo="cancelar", desloc=(0.42, -0.14), largura_rotulo=0.9,
           cor_rotulo=VERMELHO)
    d.linha(s, 4.65, 5.25, 2.9, 4.15, cor_linha=CINZA, espessura=1.2, seta=True, tracejada=True)
    d.texto(s, 3.0, 4.82, 1.0, 0.22, "reabrir", pt=8.5, cor_texto=CINZA, alinhamento="centro")
    # SUSPENSO -> CANCELADO, contornando CUMPRIDO
    d.linha(s, 7.15, 2.1, 7.6, 2.1, cor_linha=VERMELHO, espessura=1.2)
    d.linha(s, 7.6, 2.1, 7.6, 5.1, cor_linha=VERMELHO, espessura=1.2)
    d.linha(s, 7.6, 5.1, 7.15, 5.1, cor_linha=VERMELHO, espessura=1.2, seta=True)
    d.texto(s, 7.2, 1.82, 0.9, 0.22, "cancelar", pt=8.5, cor_texto=VERMELHO, alinhamento="centro")
    # dilatar: continua em aberto
    d.caixa(s, 0.75, 4.45, 2.5, 0.62, ["dilatar (+dias)", "continua EM_ABERTO, vencimento recalculado"], pt=8.8,
            preenchimento=BRANCO, borda=VERDE, cor_texto=VERDE, raio=0.1, tracejada=True, minimo=7.5)
    d.linha(s, 2.0, 4.15, 2.0, 4.45, cor_linha=VERDE, espessura=1.2, seta=True, tracejada=True)

    linhas = [
        ["Operação", "Regra (no agregado `Prazo`)", "Base"],
        ["suspender", "exige motivo; não pode ser futura, anterior à intimação, posterior ao vencimento nem sobreposta", "CPC art. 221"],
        ["retomar", "posterior ao início da suspensão; reconta desde a intimação pulando os dias suspensos", "CPC art. 221"],
        ["dilatar", "de 1 a 365 dias, com fundamento; só antes de encerrado o prazo regular", "CPC art. 139, VI e p. único"],
        ["cumprir", "só prazo em aberto: suspenso não admite ato processual", "CPC art. 314"],
        ["cancelar · reabrir", "exigem motivo; só o responsável pelo prazo ou o chefe", "regra do escritório"],
    ]
    d.tabela(s, 8.05, 1.5, [1.3, 2.5, 0.93], linhas, pt=9, altura_max=4.3, minimo=7.5)
    d.caixa(s, 0.55, 5.95, 12.23, 0.5,
            "Toda operação: carrega o agregado → o domínio valida e recalcula → grava o prazo → acrescenta o evento à trilha (`prazo_evento`), numa transação só.",
            pt=10.3, preenchimento=AZUL_FUNDO, borda=None, cor_texto=TINTA, alinhamento="esquerda", margem=0.18, minimo=8.5)
    d.arquivo(s, 0.55, 6.57, JAVA + "application/usecase/prazo/CicloDeVidaPrazoService.java")
    d.arquivo(s, 2.95, 6.57, JAVA + "domain/prazo/SituacaoPrazo.java")
    d.ver(s, 9.6, 6.57, "um caso real, passo a passo", "p3-suspensao")


def suspensao(d):
    s = d.slide("p3-suspensao", S, "Suspender, retomar e dilatar: o que acontece com o vencimento",
                fala="Voltando ao prazo real. Ele vencia em 21 de janeiro. Eu suspendi a partir de 1º de dezembro: "
                     "o saldo congelado era de 14 dias úteis. Retomei no dia 2: o sistema reconta desde a "
                     "intimação, pulando o dia suspenso, e o vencimento vai para 22 de janeiro. Isso restitui "
                     "exatamente o saldo, como manda o artigo 221. Depois dilatei em 2 dias: 26 de janeiro. O "
                     "vencimento original continua na ficha, e cada fato está na trilha, com autor e com o "
                     "vencimento de antes e de depois. Essa trilha só cresce: nada é alterado nem apagado.")
    etapas = [
        ("Abertura", "27/11 · 15 dias úteis", "21/01/2027", VERDE, "vencimento original"),
        ("Suspensão", "desde 01/12 · saldo: 14 dias", "21/01/2027", AZUL, "congelado: não corre"),
        ("Retomada", "em 02/12 · 1 dia parado", "22/01/2027", AZUL, "saldo restituído"),
        ("Dilação", "+2 dias úteis (art. 139, VI)", "26/01/2027", AMBAR, "17 dias efetivos"),
    ]
    x = 0.55
    for i, (titulo, detalhe, data, cor_faixa, nota) in enumerate(etapas):
        d.caixa(s, x, 1.5, 2.9, 1.42, preenchimento=BRANCO, borda=BORDA, raio=0.06)
        d.caixa(s, x, 1.5, 2.9, 0.08, preenchimento=cor_faixa, borda=None, raio=0)
        d.texto(s, x + 0.15, 1.64, 2.6, 0.3, titulo, pt=12.5, negrito=True, cor_texto=cor_faixa)
        d.texto(s, x + 0.15, 1.93, 2.6, 0.28, detalhe, pt=9.5, cor_texto=CINZA)
        d.texto(s, x + 0.15, 2.2, 2.6, 0.38, data, pt=17, negrito=True)
        d.texto(s, x + 0.15, 2.6, 2.6, 0.26, nota, pt=9, cor_texto=CINZA)
        if i < 3:
            d.seta(s, x + 2.92, 2.2, x + 3.19, 2.2, cor_linha=TINTA_CLARA, espessura=2)
        x += 3.11

    d.imagem(s, os.path.join(PRINTS, "06-ficha-prazo-trilha.png"), 0.55, 3.1, 7.2, 3.3,
             recorte=(0.2, 0.735, 0.985, 0.992), alinhar="topo")
    d.cartao(s, 8.0, 3.1, 4.78, 3.3, faixa=AZUL)
    d.texto(s, 8.25, 3.2, 4.4, 0.32, "Como a retomada recalcula", pt=12.5, negrito=True, cor_texto=AZUL)
    d.texto(s, 8.25, 3.55, 4.4, 2.8, [
        "A suspensão fecha na véspera da retomada (01/12 a 01/12).",
        "`Prazo.recalcular` chama a mesma `calcularVencimento`, agora com o predicado `diaSuspenso`: dia "
        "suspenso não conta.",
        "Recontar desde a intimação pulando os dias suspensos devolve **exatamente** o saldo que faltava.",
        "Se o vencimento mudou, `alertasEmitidos` é limpo: a régua de alertas recomeça para a nova data.",
    ], pt=10.3, marcador=True, entre=0.32, minimo=8.8)
    d.texto(s, 0.55, 6.55, 7.2, 0.3, "Captura real da trilha do prazo #16 (tabela `prazo_evento`).", pt=9.5, cor_texto=CINZA)
    d.ver(s, 10.3, 6.57, "varredura e alertas", "p3-varredura")


# ----------------------------------------------------------------------------- varredura
def varredura(d):
    s = d.slide("p3-varredura", S, "Varredura: quem dispara, o que avalia e o que grava",
                fala="A varredura é o coração do motor. Três coisas podem dispará-la: o agendador, todo dia "
                     "útil às sete da manhã; o botão do painel; ou a API. As três chamam o mesmo caso de uso, "
                     "então o comportamento não depende de quem aciona. O serviço carrega só os prazos em "
                     "aberto e entrega ao motor. O motor calcula os dias restantes, pergunta o nível à política "
                     "e marca o nível no prazo. O evento vai ao observador, que monta a notificação e a entrega "
                     "pela cadeia de decoradores: painel, e-mail pelo outbox, e trilha em banco. No fim, tudo "
                     "é gravado numa transação só, inclusive a própria execução, mesmo quando não há alerta.")
    # gatilhos
    d.texto(s, 0.55, 1.5, 2.6, 0.26, "QUEM DISPARA", pt=9.5, negrito=True, cor_texto=TINTA_CLARA, espacado=True)
    gatilhos = [("VarreduraDePrazosJob", "cron: 0 0 7 * * MON-FRI\norigem AUTOMATICA"),
                ("POST /painel/varredura", "AgendaWebController\n\"Simular Data\" opcional"),
                ("POST /api/prazos/varredura", "PrazoRestController\n?hoje=AAAA-MM-DD opcional")]
    for i, (nome, detalhe) in enumerate(gatilhos):
        y = 1.82 + i * 1.12
        d.caixa(s, 0.55, y, 2.75, 0.98, preenchimento=AZUL_FUNDO, borda=None, raio=0.06)
        d.texto(s, 0.67, y + 0.07, 2.55, 0.3, nome, pt=9.8, negrito=True, cor_texto=AZUL, fonte="Consolas", minimo=7.5)
        d.texto(s, 0.67, y + 0.4, 2.55, 0.52, detalhe, pt=8.8, cor_texto=TINTA, minimo=7.5)
        d.seta(s, 3.3, y + 0.49, 3.75, 3.2 if i != 1 else y + 0.49, cor_linha=TINTA_CLARA)

    # caso de uso
    d.caixa(s, 3.75, 1.82, 4.1, 3.5, preenchimento=VERDE_FUNDO, borda=None, raio=0.06)
    d.texto(s, 3.9, 1.9, 3.8, 0.3, "VarrerPrazosService.executar", pt=11, negrito=True, cor_texto=VERDE, fonte="Consolas")
    d.texto(s, 3.9, 2.2, 3.8, 0.24, "@Transactional — uma transação só", pt=8.8, cor_texto=CINZA)
    passos = ["`PrazoRepositorio.emAberto()` — só situação EM_ABERTO",
              "`MotorDePrazos.avaliarTodos(prazos, data)`",
              "salva os prazos alertados → `prazo.alertas_emitidos`",
              "um evento **ALERTA** por aviso → `prazo_evento`",
              "registra a execução → `varredura_execucao`"]
    for i, passo in enumerate(passos):
        y = 2.52 + i * 0.55
        d.caixa(s, 3.9, y, 0.3, 0.3, str(i + 1), pt=9.5, preenchimento=VERDE, borda=None, cor_texto=BRANCO, negrito=True, raio=0.5)
        d.texto(s, 4.3, y - 0.05, 3.45, 0.46, passo, pt=9.4, cor_texto=TINTA, ancora="meio", minimo=7.8)

    # dominio + notificacao
    d.seta(s, 7.85, 3.2, 8.3, 2.4, cor_linha=TINTA)
    d.caixa(s, 8.3, 1.82, 4.48, 1.3, preenchimento="DCE3F0", borda=None, raio=0.06)
    d.texto(s, 8.45, 1.9, 4.2, 0.3, "MotorDePrazos (domínio)", pt=11, negrito=True, cor_texto=TINTA, fonte="Consolas")
    d.texto(s, 8.45, 2.22, 4.2, 0.85,
            ["dias restantes (Strategy) → nível (`PoliticaDeAlerta`) → `Prazo.registrarAlerta`",
             "publica `PrazoEmRisco` ou `PrazoVencido`"], pt=9.3, cor_texto=TINTA, entre=0.2, minimo=7.8)
    d.seta(s, 10.54, 3.12, 10.54, 3.42, cor_linha=TINTA)
    d.caixa(s, 8.3, 3.42, 4.48, 0.62, ["`AdvogadoResponsavel` (Observer) monta a `Notificacao`"], pt=9.5,
            preenchimento=BRANCO, borda=BORDA, cor_texto=TINTA, minimo=8)
    d.seta(s, 10.54, 4.04, 10.54, 4.32, cor_linha=TINTA)
    canais = [("NotificadorPainel", "avisos do painel\n(memória, 200 últimos)"),
              ("NotificadorEmail", "`notificacao_outbox`\n→ worker → RabbitMQ"),
              ("NotificadorAuditoria", "tabela `notificacao`\n(trilha durável)")]
    for i, (nome, destino) in enumerate(canais):
        x = 8.3 + i * 1.52
        d.caixa(s, x, 4.32, 1.44, 1.0, preenchimento=AMBAR_FUNDO, borda=None, raio=0.06)
        d.texto(s, x + 0.05, 4.37, 1.34, 0.28, nome, pt=7.9, negrito=True, cor_texto=AMBAR, fonte="Consolas",
                alinhamento="centro", minimo=6.5)
        d.texto(s, x + 0.05, 4.66, 1.34, 0.62, destino, pt=8, cor_texto=TINTA, alinhamento="centro", minimo=6.8)
    d.texto(s, 8.3, 5.36, 4.48, 0.26, "Decorator: cada canal embrulha o anterior", pt=8.8, cor_texto=CINZA, alinhamento="centro")

    d.caixa(s, 0.55, 5.82, 12.23, 0.6,
            ["**Com 256 prazos ou mais**, `avaliarTodos` divide o lote entre 4 threads; os eventos são publicados depois, na thread que chamou, dentro da transação. "
             "O log `varredura: carregar_ms / avaliar_ms / gravar_ms` mostra o tempo de cada fase."],
            pt=9.6, preenchimento=BRANCO, borda=BORDA, cor_texto=TINTA, alinhamento="esquerda", margem=0.18, minimo=8.2)
    d.arquivo(s, 0.55, 6.57, JAVA + "application/usecase/prazo/VarrerPrazosService.java")
    d.arquivo(s, 2.75, 6.57, JAVA + "infrastructure/scheduler/VarreduraDePrazosJob.java")
    d.ver(s, 10.15, 6.57, "régua e idempotência", "p3-regua")


def regua(d):
    s = d.slide("p3-regua", S, "Régua de alertas: escalona e nunca repete o mesmo aviso",
                fala="A régua tem cinco marcos, medidos em dias contáveis restantes: atenção com cinco, urgente "
                     "com três, crítico com um, vence hoje com zero, e vencido depois da data. Vale sempre o "
                     "mais severo aplicável. O ponto mais importante é a idempotência: cada marco é emitido uma "
                     "única vez por prazo. O agregado guarda os níveis já alertados; se o nível já está lá, "
                     "registrar alerta devolve falso e o motor não avisa de novo. Por isso rodar a varredura "
                     "duas vezes no mesmo dia não gera notificação repetida. E, na política padrão, só prazo "
                     "fatal alerta.")
    marcos = [("ATENÇÃO", "5 dias ou menos", AZUL_FUNDO, AZUL), ("URGENTE", "3 dias ou menos", AMBAR_FUNDO, AMBAR),
              ("CRÍTICO", "1 dia", "FCE1C6", "9A4A00"), ("VENCE HOJE", "0 dias", VERMELHO_FUNDO, VERMELHO),
              ("VENCIDO", "em aberto após a data", VERMELHO, BRANCO)]
    x = 0.55
    d.linha(s, 0.55, 2.52, 12.78, 2.52, cor_linha=BORDA, espessura=2, seta=True)
    for i, (nome, quando, fundo, cor_nome) in enumerate(marcos):
        d.caixa(s, x, 1.6, 2.32, 0.78, preenchimento=fundo, borda=None, raio=0.08)
        d.texto(s, x + 0.08, 1.64, 2.16, 0.36, nome, pt=13, negrito=True, cor_texto=cor_nome, alinhamento="centro")
        d.texto(s, x + 0.08, 1.99, 2.16, 0.32, quando, pt=9.5, cor_texto=cor_nome if fundo == VERMELHO else TINTA,
                alinhamento="centro")
        d.caixa(s, x + 1.08, 2.44, 0.16, 0.16, preenchimento=cor_nome if fundo != VERMELHO else VERMELHO, borda=None, raio=0.5)
        x += 2.478
    d.texto(s, 0.55, 2.66, 12.2, 0.28, "dias contáveis restantes diminuem  →  o alerta escalona; vale sempre o nível mais severo aplicável",
            pt=9.5, cor_texto=CINZA, alinhamento="centro")

    d.codigo(s, 0.55, 3.1, 6.6, 3.3, """
// domain/prazo/MotorDePrazos.java — calcularAlerta (trecho)
if (!prazo.estaEmAberto()) return Optional.empty();

boolean vencido = prazo.venceu(hoje);
int restantes = vencido ? 0 : prazo.diasRestantes(hoje, contagem);
Optional<NivelAlerta> nivel = vencido
        ? politica.nivelVencido(prazo.isFatal())
        : politica.nivelPara(restantes, prazo.isFatal());
if (nivel.isEmpty()) return Optional.empty();

if (!prazo.registrarAlerta(nivel.get())) {   // já emitido: não repete
    return Optional.empty();
}
""", titulo="Uma vez por marco", pt=11.5, destaque=("registrarAlerta", "estaEmAberto"))
    d.cartao(s, 7.35, 3.1, 5.43, 3.3, faixa=VERDE)
    d.texto(s, 7.6, 3.2, 5.0, 0.32, "O que isso garante", pt=12.5, negrito=True, cor_texto=VERDE)
    d.texto(s, 7.6, 3.55, 5.05, 2.8, [
        "**Sem repetição**: `Prazo.registrarAlerta` devolve `false` se o nível já foi emitido. O conjunto "
        "fica em `prazo.alertas_emitidos`.",
        "**Escalonamento**: faltando 3 dias sai URGENTE; faltando 1, CRÍTICO — níveis diferentes, avisos diferentes.",
        "**Aviso de perda**: VENCIDO é marco próprio; sai mesmo que \"vence hoje\" já tenha sido emitido.",
        "**Política padrão**: só prazo fatal alerta (`PoliticaDeAlerta.padrao()`).",
        "**Régua reinicia** quando o vencimento muda (retomada, dilação).",
    ], pt=10, marcador=True, entre=0.28, minimo=8.6)
    d.arquivo(s, 0.55, 6.57, JAVA + "domain/prazo/PoliticaDeAlerta.java")
    d.texto(s, 2.4, 6.55, 7.0, 0.3, "Testes: `MotorDePrazosTest.alertaEscalonaENaoRepete`, `AvisoDePerdaTest`, BDD cenários 3 e 4.",
            pt=10, cor_texto=CINZA)
    d.ver(s, 10.75, 6.57, "na tela", "p3-agenda")


# ----------------------------------------------------------------------------- agenda
def agenda(d):
    s = d.slide("p3-agenda", S, "Agenda e painel do dia: o que o advogado vê",
                fala="Esta é a tela depois de uma varredura com data simulada. A mensagem diz quantos prazos "
                     "foram avaliados e quantos alertas saíram. Os cartões do topo resumem o dia. À direita "
                     "aparecem os avisos que o motor acabou de emitir e as últimas execuções da varredura. "
                     "Dois detalhes de arquitetura: o que é crítico e o que é meu não é conta feita na tela, é "
                     "pergunta feita ao item da agenda. E a data de hoje vem do mesmo relógio que o motor usa.")
    d.imagem(s, os.path.join(PRINTS, "07-varredura-alertas.png"), 0.55, 1.5, 7.35, 5.0,
             recorte=(0.185, 0.045, 1.0, 0.612), alinhar="topo")
    notas = [
        (VERDE, "Mensagem da varredura", "`AgendaWebController.varrer` → `VarrerPrazos`; POST-redirect-GET."),
        (VERMELHO, "Prazos vencidos / em até 3 dias", "`ItemAgenda.vencido()` e `ItemAgenda.critico()` — o limite é o da régua (`NivelAlerta.URGENTE`), não um número da tela."),
        (AMBAR, "\"sob sua responsabilidade\"", "`ItemAgenda.sobResponsabilidadeDe(oab)`: a identidade do advogado é a OAB, não o nome."),
        (AZUL, "Próximos prazos", "`ConsultarAgenda` → `PrazoRepositorio.agendaAte(limite)`; padrão: hoje + 30 dias, pelo `Relogio`."),
        (TINTA_CLARA, "Avisos do motor", "contrato de domínio `MuralDeAvisos` (o painel não importa classe de infraestrutura); mais recentes primeiro."),
        (CINZA, "Últimas varreduras", "tabela `varredura_execucao`: origem, data simulada, quem pediu."),
    ]
    y = 1.5
    for cor_faixa, titulo, detalhe in notas:
        d.caixa(s, 8.1, y, 4.68, 0.78, preenchimento=BRANCO, borda=BORDA, raio=0.05)
        d.caixa(s, 8.1, y + 0.08, 0.06, 0.62, preenchimento=cor_faixa, borda=None, raio=0)
        d.texto(s, 8.28, y + 0.05, 4.4, 0.26, titulo, pt=10.3, negrito=True)
        d.texto(s, 8.28, y + 0.3, 4.4, 0.46, detalhe, pt=8.7, cor_texto=CINZA, minimo=7.3)
        y += 0.845
    d.arquivo(s, 0.55, 6.6, JAVA + "presentation/web/AgendaWebController.java")
    d.texto(s, 2.75, 6.58, 5.2, 0.3, "Captura real: varredura simulando 11/12/2026.", pt=9.5, cor_texto=CINZA)


# ----------------------------------------------------------------------------- persistencia
def persistencia(d):
    s = d.slide("p3-persistencia", S, "Onde os dados do prazo ficam: quatro tabelas",
                fala="Na persistência são quatro tabelas. A tabela prazo guarda o agregado, inclusive os dois "
                     "vencimentos e os níveis já alertados. As suspensões ficam numa tabela filha. A trilha de "
                     "eventos só acrescenta: o adaptador recusa regravar evento. E cada execução da varredura "
                     "fica registrada. O domínio não vê nada disso: quem traduz o agregado para a entidade JPA "
                     "é o PrazoMapper, que agora é só de prazos.")
    tabelas = [
        ("prazo", "V1 · V7", TINTA,
         ["numero_processo · descricao · intimacao", "quantidade_dias · regime · prerrogativa", "vencimento_original · vencimento",
          "dias_acrescidos · fatal · situacao", "responsavel_nome / _email / _oab", "alertas_emitidos  (\"ATENCAO,URGENTE\")", "cumprido_em"]),
        ("prazo_suspensao", "V7", AZUL,
         ["prazo_id", "inicio", "fim  (nulo enquanto aberta)", "motivo"]),
        ("prazo_evento", "V7", VERDE,
         ["prazo_id · tipo · ocorrido_em", "vencimento_anterior", "vencimento_novo", "detalhe  (texto da trilha)", "autor_oab · autor_nome"]),
        ("varredura_execucao", "V7", AMBAR,
         ["origem  (AUTOMATICA | MANUAL)", "data_referencia", "iniciada_em · concluida_em", "prazos_avaliados", "alertas_emitidos · solicitante"]),
    ]
    x = 0.55
    for nome, migracao, cor_topo, colunas in tabelas:
        d.caixa(s, x, 1.5, 2.9, 3.05, preenchimento=BRANCO, borda=BORDA, raio=0.05)
        d.caixa(s, x, 1.5, 2.9, 0.4, nome, pt=11.5, preenchimento=cor_topo, borda=None, cor_texto=BRANCO, negrito=True,
                raio=0, fonte="Consolas")
        d.texto(s, x + 0.12, 2.0, 2.66, 2.2, colunas, pt=9, cor_texto=TINTA, fonte="Consolas", entre=0.3, minimo=7.3)
        d.chip(s, x + 0.12, 4.2, "migração " + migracao, pt=8, preenchimento=CINZA_CLARO, cor_texto=CINZA, mono=False)
        x += 3.11

    etapas = [("Prazo", "agregado (domínio)", "DCE3F0", TINTA), ("PrazoRepositorio", "porta de saída", VERDE_FUNDO, VERDE),
              ("PrazoRepositorioJpa", "adaptador", AMBAR_FUNDO, AMBAR), ("PrazoMapper", "domínio ⇄ JPA", AMBAR_FUNDO, AMBAR),
              ("PrazoEntity", "@Entity", AMBAR_FUNDO, AMBAR)]
    x = 0.55
    for i, (nome, papel, fundo, cor_nome) in enumerate(etapas):
        d.caixa(s, x, 4.8, 2.28, 0.78, preenchimento=fundo, borda=None, raio=0.06)
        d.texto(s, x + 0.06, 4.84, 2.16, 0.36, nome, pt=10.5, negrito=True, cor_texto=cor_nome, alinhamento="centro",
                fonte="Consolas", minimo=8)
        d.texto(s, x + 0.06, 5.2, 2.16, 0.3, papel, pt=9, cor_texto=TINTA, alinhamento="centro")
        if i < len(etapas) - 1:
            d.seta(s, x + 2.29, 5.19, x + 2.48, 5.19, cor_linha=TINTA, espessura=1.8)
        x += 2.4875
    d.texto(s, 0.55, 5.75, 12.2, 0.7, [
        "O mapeador **não recalcula** o vencimento na volta: ele lê o que foi congelado (`PrazoMapperTest.prazoIdaEVolta`).",
        "A trilha **só acrescenta**: `HistoricoDePrazoRepositorioJpa.registrar` recusa evento que já tenha id.",
    ], pt=10.2, cor_texto=TINTA, marcador=True, entre=0.2, minimo=8.8)
    d.arquivo(s, 0.55, 6.57, JAVA + "infrastructure/persistence/mapper/PrazoMapper.java")
    d.arquivo(s, 2.0, 6.57, JAVA + "infrastructure/persistence/entity/PrazoEntity.java")
    d.arquivo(s, 3.45, 6.57, "src/main/resources/db/migration/V7__ciclo_de_vida_dos_prazos.sql")


# ----------------------------------------------------------------------------- erros
def erros(d):
    s = d.slide("p3-erros", S, "Quando algo dá errado: a recusa vem do domínio e vira mensagem",
                fala="Sobre erros. A regra é: quem recusa é o domínio, e a recusa nunca vira erro 500. Dado "
                     "inválido é quatrocentos. Operação que não cabe no estado atual, como cumprir um prazo "
                     "suspenso, é quatrocentos e nove. Coisa que não existe é quatrocentos e quatro. Na API, "
                     "um tradutor central devolve sempre o mesmo formato, com o campo erro. Nas telas, a recusa "
                     "aparece como mensagem na página, depois de um redirect. Os exemplos à direita são "
                     "respostas reais do sistema.")
    linhas = [
        ["Situação", "Exceção de domínio", "API", "Tela"],
        ["Dado inválido: intimação ausente, dias ≤ 0, motivo em branco", "IllegalArgumentException", "400", "mensagem"],
        ["Corpo reprovado na validação declarada (`@NotBlank`, `@NotNull`, `@Positive`), inclusive campo ausente", "MethodArgumentNotValidException", "400", "—"],
        ["Operação que não cabe no estado: cumprir suspenso, dilatar vencido, cancelar sem permissão", "IllegalStateException", "409", "mensagem"],
        ["Prazo ou processo inexistente", "NoSuchElementException", "404", "mensagem"],
        ["Mutação sem sessão · sem token CSRF", "(interceptor da API)", "401 · 403", "login"],
    ]
    d.tabela(s, 0.55, 1.5, [3.25, 2.3, 0.75, 0.8], linhas, pt=9.6, altura_max=3.3, mono=(1,))
    d.cartao(s, 0.55, 4.95, 7.1, 1.45, faixa=AZUL)
    d.texto(s, 0.8, 5.03, 6.7, 0.3, "Onde a tradução acontece", pt=12, negrito=True, cor_texto=AZUL)
    d.texto(s, 0.8, 5.36, 6.75, 1.0, [
        "API: `TratadorDeErrosRest` (`@RestControllerAdvice`) → sempre `{\"erro\": \"...\"}`.",
        "Telas: POST-redirect-GET; a exceção vira mensagem na página que chamou (atributo flash).",
        "Transação única: se o domínio recusa, nem o prazo nem o evento da trilha ficam gravados.",
    ], pt=9.8, marcador=True, entre=0.2, minimo=8.5)

    d.codigo(s, 7.9, 1.5, 4.88, 4.9, """
POST /api/prazos/17/cumprir        (prazo suspenso)
409  {"erro":"prazo suspenso: retome-o antes
      de cumprir (CPC art. 314 veda ato
      durante a suspensão)"}

POST /api/prazos/17/cancelar       (outro advogado)
409  {"erro":"só o responsável pelo prazo
      (Ana Beatriz Souza) ou o chefe do
      escritório podem cancelar o prazo"}

POST /api/prazos  {"descricao":" ","quantidadeDias":0,…}
400  {"erro":"campo inválido: descricao é
      obrigatória; quantidadeDias deve ser
      maior que zero"}

GET  /api/prazos/999999
404  {"erro":"prazo não encontrado: 999999"}
""", titulo="Respostas reais (validação por HTTP, 02/12/2026)", pt=10.5)
    d.arquivo(s, 0.55, 6.57, JAVA + "presentation/rest/TratadorDeErrosRest.java")
    d.ver(s, 10.6, 6.57, "testes do motor", "p6-matriz")
