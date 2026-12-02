# -*- coding: utf-8 -*-
"""
Kit de montagem dos slides (python-pptx).

Tudo o que aparece no deck e forma nativa do PowerPoint (caixas, setas, texto, tabelas),
entao o .pptx gerado continua editavel. O kit cuida de tres coisas que o python-pptx
nao faz sozinho:

  * medir o texto (com as fontes do Windows) e reduzir o corpo ate caber na caixa;
  * links internos entre slides (click action na forma), que sobrevivem na conversao
    para PDF feita pelo LibreOffice;
  * rodape de navegacao por secao em todos os slides.
"""
import os
import re

from lxml import etree
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

# ----------------------------------------------------------------------------- identidade
LARGURA, ALTURA = 13.333, 7.5

# A paleta e a do proprio Praxis (src/main/resources/static/css/praxis.css).
TINTA = "14213D"
TINTA_CLARA = "3A5A8C"
PAPEL = "F4F5F7"
BRANCO = "FFFFFF"
BORDA = "D8DCE3"
CINZA = "6B7280"
CINZA_CLARO = "EEF0F3"
AZUL = "245AA6"
AZUL_FUNDO = "E6EEFB"
VERDE = "1E7F4F"
VERDE_FUNDO = "E8F5EE"
AMBAR = "9A6400"
AMBAR_FUNDO = "FFF3D6"
VERMELHO = "B3261E"
VERMELHO_FUNDO = "FDECEB"

FONTE = "Segoe UI"
MONO = "Consolas"
_TTF = {
    (FONTE, False): r"C:\Windows\Fonts\segoeui.ttf",
    (FONTE, True): r"C:\Windows\Fonts\segoeuib.ttf",
    (MONO, False): r"C:\Windows\Fonts\consola.ttf",
    (MONO, True): r"C:\Windows\Fonts\consolab.ttf",
}
_ALTURA_LINHA = {FONTE: 1.36, MONO: 1.22}
_cache_fontes = {}

REPO = "https://github.com/joaovictorgcu/praxis/blob/main/"
JAVA = "src/main/java/school/cesar/praxis/"


def cor(hexa):
    return RGBColor.from_string(hexa)


# ----------------------------------------------------------------------------- medida de texto
def _fonte(nome, negrito, pt):
    chave = (nome, negrito, int(round(pt * 8)))
    if chave not in _cache_fontes:
        caminho = _TTF.get((nome, negrito)) or _TTF[(nome, False)]
        _cache_fontes[chave] = ImageFont.truetype(caminho, size=int(round(pt * 8)))
    return _cache_fontes[chave]


# O LibreOffice e o PowerPoint desenham o texto um pouco mais largo do que a soma dos avancos da
# fonte (arredondamento por glifo). A folga evita quebra de linha inesperada bem no limite da caixa.
_FOLGA = {FONTE: 1.03, MONO: 1.045}


def largura_pt(texto, pt, nome=FONTE, negrito=False):
    """Largura do texto em pontos tipograficos (com a folga de renderizacao)."""
    return _fonte(nome, negrito, pt).getlength(texto) / 8.0 * _FOLGA.get(nome, 1.03)


_NEGRITO = re.compile(r"(\*\*.+?\*\*)")
_CODIGO = re.compile(r"(`.+?`)")


def _trechos(texto):
    """
    'a **b** `c`' -> [('a ', {}), ('b', {negrito}), (' ', {}), ('c', {mono})]
    O codigo pode vir dentro do negrito: '**regra `Prazo`**' -> [('regra ', {negrito}), ('Prazo', {negrito, mono})]
    """
    partes = []
    for bloco in _NEGRITO.split(texto):
        if not bloco:
            continue
        negrito = bloco.startswith("**") and bloco.endswith("**") and len(bloco) > 4
        for pedaco in _CODIGO.split(bloco[2:-2] if negrito else bloco):
            if not pedaco:
                continue
            estilo = {"negrito": True} if negrito else {}
            if pedaco.startswith("`") and pedaco.endswith("`") and len(pedaco) > 2:
                estilo["mono"] = True
                pedaco = pedaco[1:-1]
            partes.append((pedaco, estilo))
    return partes


def _sem_marcas(texto):
    return "".join(t for t, _ in _trechos(texto))


def linhas_necessarias(texto, largura_in, pt, nome=FONTE, negrito=False):
    """Quantas linhas o paragrafo ocupa na largura dada (quebra por palavra)."""
    limite = largura_in * 72.0
    total = 0
    for paragrafo in _sem_marcas(texto).split("\n"):
        palavras = paragrafo.split(" ")
        atual = ""
        linhas = 1
        for palavra in palavras:
            tentativa = palavra if not atual else atual + " " + palavra
            if largura_pt(tentativa, pt, nome, negrito) <= limite or not atual:
                atual = tentativa
            else:
                linhas += 1
                atual = palavra
        total += linhas
    return total


def altura_texto(paragrafos, largura_in, pt, nome=FONTE, negrito=False, entre=0.35, recuo=0.0):
    """Altura (pol.) de uma lista de paragrafos, com espaco 'entre' (em linhas) entre eles."""
    linha = pt * _ALTURA_LINHA.get(nome, 1.3) / 72.0
    total = 0.0
    for i, paragrafo in enumerate(paragrafos):
        total += linhas_necessarias(paragrafo, largura_in - recuo, pt, nome, negrito) * linha
        if i:
            total += entre * linha
    return total


def _maior_palavra_pt(paragrafos, pt, nome, negrito):
    palavras = [p for paragrafo in paragrafos for p in _sem_marcas(paragrafo).replace("\n", " ").split(" ") if p]
    return max((largura_pt(p, pt, nome, negrito) for p in palavras), default=0.0)


def ajustar_pt(paragrafos, largura_in, altura_in, pt, minimo, nome=FONTE, negrito=False, recuo=0.0):
    """
    Maior corpo (de pt ate minimo, de meio em meio ponto) em que o texto cabe na caixa - na altura
    e tambem na largura: palavra que nao cabe inteira numa linha seria quebrada no meio.
    """
    tamanho = pt
    limite = (largura_in - recuo) * 72.0
    while tamanho > minimo and (
            altura_texto(paragrafos, largura_in, tamanho, nome, negrito, recuo=recuo) > altura_in
            or _maior_palavra_pt(paragrafos, tamanho, nome, negrito) > limite):
        tamanho -= 0.5
    return tamanho


# ----------------------------------------------------------------------------- deck
class Deck:
    def __init__(self, secoes):
        """secoes: lista de (chave, rotulo curto do rodape, titulo completo)."""
        self.prs = Presentation()
        self.prs.slide_width = Inches(LARGURA)
        self.prs.slide_height = Inches(ALTURA)
        self._branco = self.prs.slide_layouts[6]
        self.secoes = secoes
        self.slides = {}            # chave -> slide
        self.ordem = []             # [(chave, secao, titulo)]
        self.notas = {}             # chave -> fala
        self._links = []            # (forma, chave do slide alvo)
        self._urls = []             # (forma, endereco externo)
        self._avisos = []           # (slide, inicio do texto, altura necessaria, altura disponivel)
        self._imagens = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_cache")
        os.makedirs(self._imagens, exist_ok=True)

    # --------------------------------------------------------------- slides
    def slide(self, chave, secao, titulo, fala="", rotulo_secao=None, moldura=True):
        s = self.prs.slides.add_slide(self._branco)
        # Sem nome proprio no slide: o LibreOffice resolve link para slide ANTERIOR pelo nome padrao
        # ("Slide N"); com nome personalizado, esses links somem do PDF. Os marcadores do PDF sao
        # reescritos depois, em montar.py, com os titulos de verdade.
        fundo = s.background.fill
        fundo.solid()
        fundo.fore_color.rgb = cor(PAPEL)
        if chave in self.slides:
            raise ValueError("slide repetido: " + chave)
        self.slides[chave] = s
        self.ordem.append((chave, secao, titulo))
        self.notas[chave] = fala
        if fala:
            s.notes_slide.notes_text_frame.text = fala
        if moldura:
            self._cabecalho(s, secao, titulo, rotulo_secao)
        return s

    def _cabecalho(self, s, secao, titulo, rotulo_secao):
        rotulo = rotulo_secao or next((t for c, _, t in self.secoes if c == secao), "")
        self.texto(s, 0.55, 0.30, 9.5, 0.30, rotulo.upper(), pt=10.5, cor_texto=TINTA_CLARA, negrito=True, espacado=True)
        self.texto(s, 0.55, 0.56, 11.6, 0.62, titulo, pt=26, cor_texto=TINTA, negrito=True, minimo=18)
        self.caixa(s, 0.55, 1.24, 0.9, 0.05, preenchimento=AZUL, borda=None, raio=0)
        self.texto(s, 11.2, 0.30, 1.6, 0.3, "Praxis", pt=11, cor_texto=CINZA, negrito=True, alinhamento="direita")

    def finalizar(self):
        """Rodape de navegacao e links internos: so depois de todos os slides existirem."""
        primeiro = {}
        for chave, secao, _ in self.ordem:
            primeiro.setdefault(secao, chave)
        total = len(self.ordem)
        for numero, (chave, secao, _) in enumerate(self.ordem, start=1):
            if secao == "capa":
                continue
            s = self.slides[chave]
            x = 0.55
            aba = self.caixa(s, x, 7.05, 0.92, 0.27, "Sumário", pt=8.5, preenchimento=BRANCO, borda=BORDA,
                             cor_texto=TINTA_CLARA, negrito=True, raio=0.5)
            self.link(aba, "sumario")
            x += 1.0
            for c, curto, _t in self.secoes:
                if c not in primeiro:
                    continue
                atual = c == secao
                largura = max(0.95, largura_pt(curto, 8.5, negrito=True) / 72.0 + 0.3)
                aba = self.caixa(s, x, 7.05, largura, 0.27, curto, pt=8.5,
                                 preenchimento=TINTA if atual else BRANCO, borda=None if atual else BORDA,
                                 cor_texto=BRANCO if atual else CINZA, negrito=atual, raio=0.5)
                self.link(aba, primeiro[c])
                x += largura + 0.08
            self.texto(s, 11.6, 7.05, 1.2, 0.27, "%d / %d" % (numero, total), pt=9, cor_texto=CINZA,
                       alinhamento="direita", ancora="meio")
        for forma, alvo in self._links:
            if alvo not in self.slides:
                raise KeyError("link para slide inexistente: " + alvo)
            forma.click_action.target_slide = self.slides[alvo]

    def salvar(self, caminho):
        self.prs.save(caminho)

    def _conferir(self, s, paragrafos, largura, altura, pt, fonte, negrito, recuo=0.0, entre=0.35):
        """Anota o texto que, mesmo no corpo minimo, nao cabe na caixa (vazaria no slide)."""
        precisa = altura_texto(paragrafos, largura, pt, fonte, negrito, entre=entre, recuo=recuo)
        larga = _maior_palavra_pt(paragrafos, pt, fonte, negrito) > (largura - recuo) * 72.0
        if precisa > altura + 0.03 or larga:
            self._avisos.append((s, _sem_marcas(paragrafos[0])[:60], precisa, altura))

    def avisos(self):
        """[(chave do slide, inicio do texto, altura necessaria, altura disponivel)] dos textos que nao cabem."""
        chave_de = dict((id(slide), chave) for chave, slide in self.slides.items())
        return [(chave_de.get(id(s), "?"), texto, precisa, altura) for s, texto, precisa, altura in self._avisos]

    @staticmethod
    def _sem_estilo_do_tema(forma):
        """Tira o <p:style> que o python-pptx copia do tema: e ele que aplica sombra e cores padrao."""
        estilo = forma._element.find(qn("p:style"))
        if estilo is not None:
            forma._element.remove(estilo)

    @staticmethod
    def proporcao(caminho, recorte=None):
        """Largura / altura da imagem (ou do recorte), para desenhar a moldura do tamanho certo."""
        with Image.open(caminho) as img:
            L, T, R, B = recorte or (0, 0, 1, 1)
            return ((R - L) * img.width) / ((B - T) * img.height)

    # --------------------------------------------------------------- formas basicas
    def caixa(self, s, x, y, w, h, texto=None, pt=13, preenchimento=BRANCO, borda=BORDA, cor_texto=TINTA,
              negrito=False, raio=0.08, alinhamento="centro", ancora="meio", espessura=0.9, minimo=8,
              margem=0.08, fonte=FONTE, tracejada=False):
        forma = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if raio else MSO_SHAPE.RECTANGLE,
                                   Inches(x), Inches(y), Inches(w), Inches(h))
        if raio:
            try:
                # raio >= 0.5: "pilula"; senao, raio absoluto em polegadas (igual em caixas de qualquer tamanho)
                forma.adjustments[0] = 0.5 if raio >= 0.5 else min(0.5, raio / max(min(w, h), 0.01))
            except Exception:
                pass
        self._sem_estilo_do_tema(forma)
        if preenchimento is None:
            forma.fill.background()
        else:
            forma.fill.solid()
            forma.fill.fore_color.rgb = cor(preenchimento)
        if borda is None:
            forma.line.fill.background()
        else:
            forma.line.color.rgb = cor(borda)
            forma.line.width = Pt(espessura)
            if tracejada:
                self._tracejar(forma.line)
        tf = forma.text_frame
        tf.margin_left = tf.margin_right = Inches(margem)
        tf.margin_top = tf.margin_bottom = Inches(0.03)
        tf.word_wrap = True
        tf.vertical_anchor = {"topo": MSO_ANCHOR.TOP, "meio": MSO_ANCHOR.MIDDLE, "base": MSO_ANCHOR.BOTTOM}[ancora]
        if texto is not None:
            paragrafos = texto if isinstance(texto, list) else [texto]
            tamanho = ajustar_pt(paragrafos, w - 2 * margem, h - 0.06, pt, minimo, fonte, negrito)
            self._conferir(s, paragrafos, w - 2 * margem, h - 0.06, tamanho, fonte, negrito)
            self._escrever(tf, paragrafos, tamanho, cor_texto, negrito, alinhamento, fonte=fonte)
        return forma

    def texto(self, s, x, y, w, h, texto, pt=14, cor_texto=TINTA, negrito=False, alinhamento="esquerda",
              ancora="topo", minimo=9, marcador=False, fonte=FONTE, espacado=False, entre=0.35, italico=False):
        """Caixa de texto. 'texto' pode ser str ou lista de paragrafos; **negrito** e `codigo` valem dentro dele."""
        tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.margin_left = tf.margin_right = Inches(0.02)
        tf.margin_top = tf.margin_bottom = Inches(0.01)
        tf.word_wrap = True
        tf.vertical_anchor = {"topo": MSO_ANCHOR.TOP, "meio": MSO_ANCHOR.MIDDLE, "base": MSO_ANCHOR.BOTTOM}[ancora]
        paragrafos = texto if isinstance(texto, list) else [texto]
        recuo = 0.24 if marcador else 0.0
        tamanho = ajustar_pt(paragrafos, w - 0.06, h - 0.02, pt, minimo, fonte, negrito, recuo=recuo)
        self._conferir(s, paragrafos, w - 0.06, h - 0.02, tamanho, fonte, negrito, recuo=recuo, entre=entre)
        self._escrever(tf, paragrafos, tamanho, cor_texto, negrito, alinhamento, marcador=marcador, fonte=fonte,
                       espacado=espacado, entre=entre, italico=italico)
        return tb

    def _escrever(self, tf, paragrafos, pt, cor_texto, negrito, alinhamento, marcador=False, fonte=FONTE,
                  espacado=False, entre=0.35, italico=False):
        alinhar = {"esquerda": PP_ALIGN.LEFT, "centro": PP_ALIGN.CENTER, "direita": PP_ALIGN.RIGHT}[alinhamento]
        for i, paragrafo in enumerate(paragrafos):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = alinhar
            if i:
                p.space_before = Pt(pt * entre * _ALTURA_LINHA.get(fonte, 1.3))
            if marcador:
                pPr = p._p.get_or_add_pPr()
                pPr.set("marL", str(int(Inches(0.24))))
                pPr.set("indent", str(-int(Inches(0.2))))
                bu_cor = etree.SubElement(pPr, qn("a:buClr"))
                srgb = etree.SubElement(bu_cor, qn("a:srgbClr"))
                srgb.set("val", AZUL)
                bu_fonte = etree.SubElement(pPr, qn("a:buFont"))
                bu_fonte.set("typeface", "Arial")
                bu = etree.SubElement(pPr, qn("a:buChar"))
                bu.set("char", "•")
            for trecho, estilo in _trechos(paragrafo):
                linhas = trecho.split("\n")
                for j, linha in enumerate(linhas):
                    if j:
                        p.add_line_break()
                    if not linha:
                        continue
                    r = p.add_run()
                    r.text = linha
                    f = r.font
                    f.size = Pt(pt if not estilo.get("mono") else pt * 0.92)
                    f.name = MONO if estilo.get("mono") else fonte
                    f.bold = bool(negrito or estilo.get("negrito"))
                    f.italic = italico
                    f.color.rgb = cor(TINTA_CLARA if estilo.get("mono") and cor_texto == TINTA else cor_texto)
                    if espacado:
                        r._r.get_or_add_rPr().set("spc", "120")

    def cartao(self, s, x, y, w, h, titulo=None, faixa=None, pt_titulo=13, preenchimento=BRANCO, borda=BORDA):
        """Cartao branco, como os do aplicativo; 'faixa' pinta uma barra de cor a esquerda."""
        self.caixa(s, x, y, w, h, preenchimento=preenchimento, borda=borda, raio=0.05)
        if faixa:
            self.caixa(s, x, y + 0.12, 0.07, h - 0.24, preenchimento=faixa, borda=None, raio=0)
        if titulo:
            self.texto(s, x + 0.2, y + 0.11, w - 0.35, 0.34, titulo, pt=pt_titulo, negrito=True,
                       cor_texto=faixa if faixa in (VERMELHO, VERDE, AMBAR, AZUL) else TINTA, minimo=9.5)

    def chip(self, s, x, y, texto, pt=9.5, preenchimento=CINZA_CLARO, cor_texto=TINTA_CLARA, link=None, url=None,
             largura=None, mono=True):
        """Etiqueta curta (nome de classe, tabela, endpoint). Devolve a largura usada."""
        w = largura or largura_pt(texto, pt, MONO if mono else FONTE) / 72.0 + 0.24
        forma = self.caixa(s, x, y, w, 0.27, texto, pt=pt, preenchimento=preenchimento, borda=None,
                           cor_texto=cor_texto, raio=0.5, fonte=MONO if mono else FONTE, margem=0.05)
        if link:
            self.link(forma, link)
        if url:
            self.link_externo(forma, url)
        return w

    def arquivo(self, s, x, y, caminho, rotulo=None, pt=9):
        """Chip clicavel que abre o arquivo no repositorio."""
        nome = rotulo or caminho.split("/")[-1]
        return self.chip(s, x, y, nome, pt=pt, preenchimento=AZUL_FUNDO, cor_texto=AZUL, url=REPO + caminho)

    # --------------------------------------------------------------- linhas e setas
    def _tracejar(self, linha, estilo="dash"):
        ln = linha._get_or_add_ln()
        for antigo in ln.findall(qn("a:prstDash")):
            ln.remove(antigo)
        dash = etree.SubElement(ln, qn("a:prstDash"))
        dash.set("val", estilo)

    def linha(self, s, x1, y1, x2, y2, cor_linha=CINZA, espessura=1.25, seta=False, tracejada=False, seta_inicio=False):
        con = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        self._sem_estilo_do_tema(con)
        con.line.color.rgb = cor(cor_linha)
        con.line.width = Pt(espessura)
        ln = con.line._get_or_add_ln()
        if tracejada:
            self._tracejar(con.line)
        if seta_inicio:
            cabeca = etree.SubElement(ln, qn("a:headEnd"))
            cabeca.set("type", "triangle")
        if seta:
            ponta = etree.SubElement(ln, qn("a:tailEnd"))
            ponta.set("type", "triangle")
            ponta.set("w", "med")
            ponta.set("len", "med")
        return con

    def seta(self, s, x1, y1, x2, y2, cor_linha=TINTA_CLARA, espessura=1.5, tracejada=False, rotulo=None, pt=9,
             cor_rotulo=CINZA, desloc=(0, -0.2), largura_rotulo=2.2):
        self.linha(s, x1, y1, x2, y2, cor_linha, espessura, seta=True, tracejada=tracejada)
        if rotulo:
            mx, my = (x1 + x2) / 2 + desloc[0], (y1 + y2) / 2 + desloc[1]
            self.texto(s, mx - largura_rotulo / 2, my - 0.11, largura_rotulo, 0.24, rotulo, pt=pt,
                       cor_texto=cor_rotulo, alinhamento="centro", minimo=7.5)

    # --------------------------------------------------------------- codigo
    _PALAVRAS = ("public|private|protected|final|static|class|interface|record|extends|implements|return|new|if|else|"
                 "for|while|throw|throws|try|catch|void|int|boolean|long|this|super|abstract|default|null|true|false|"
                 "import|package|enum")
    _TOKEN = re.compile(r"(//[^\n]*|/\*.*?\*/|\"(?:\\.|[^\"\\])*\"|@\w+|\b(?:%s)\b)" % _PALAVRAS, re.S)

    def codigo(self, s, x, y, w, h, fonte, pt=10.5, titulo=None, destaque=(), minimo=7.5):
        """Painel de codigo com realce simples. 'destaque': trechos que saem em negrito ambar."""
        topo = y
        if titulo:
            self.caixa(s, x, y, w, 0.3, titulo, pt=9.5, preenchimento=TINTA, borda=None, cor_texto="CDD8EA",
                       alinhamento="esquerda", raio=0, fonte=MONO, margem=0.14)
            topo = y + 0.3
            h -= 0.3
        self.caixa(s, x, topo, w, h, preenchimento="1B2540", borda=None, raio=0)
        linhas = fonte.strip("\n").split("\n")
        maior = max(linhas, key=len)
        tamanho = pt
        while tamanho > minimo and (largura_pt(maior, tamanho, MONO) / 72.0 > w - 0.32
                                    or len(linhas) * tamanho * 1.24 / 72.0 > h - 0.22):
            tamanho -= 0.25
        if largura_pt(maior, tamanho, MONO) / 72.0 > w - 0.32 or len(linhas) * tamanho * 1.24 / 72.0 > h - 0.22:
            self._avisos.append((s, "codigo: " + linhas[0][:50], len(linhas) * tamanho * 1.24 / 72.0, h - 0.22))
        tb = s.shapes.add_textbox(Inches(x + 0.14), Inches(topo + 0.1), Inches(w - 0.28), Inches(h - 0.2))
        tf = tb.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.01)
        tf.word_wrap = False
        for i, linha in enumerate(linhas):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.line_spacing = 1.0
            pedacos = [t for t in self._TOKEN.split(linha) if t != ""] or [" "]
            for pedaco in pedacos:
                for sub, forte in self._marcar(pedaco, destaque):
                    r = p.add_run()
                    r.text = sub
                    f = r.font
                    f.name = MONO
                    f.size = Pt(tamanho)
                    f.bold = forte
                    if forte:
                        f.color.rgb = cor("FFD27A")
                    elif pedaco.startswith("//") or pedaco.startswith("/*"):
                        f.color.rgb = cor("8FA3C4")
                    elif pedaco.startswith('"'):
                        f.color.rgb = cor("9BE0B4")
                    elif pedaco.startswith("@") or re.fullmatch(self._PALAVRAS, pedaco):
                        f.color.rgb = cor("8FB4EC")
                    else:
                        f.color.rgb = cor("E8ECF5")
        return tb

    @staticmethod
    def _marcar(texto, destaque):
        """Divide o texto em (trecho, destacado?) conforme os termos de 'destaque'."""
        if not destaque:
            return [(texto, False)]
        padrao = re.compile("(" + "|".join(re.escape(d) for d in sorted(destaque, key=len, reverse=True)) + ")")
        return [(t, t in destaque) for t in padrao.split(texto) if t != ""]

    # --------------------------------------------------------------- imagens
    def imagem(self, s, caminho, x, y, w, h, recorte=None, borda=True, max_px=1900, alinhar="centro"):
        """Encaixa a imagem (ou um recorte dela, em fracoes l,t,r,b) na area w x h, sem distorcer."""
        img = Image.open(caminho)
        if recorte:
            L, T, R, B = recorte
            img = img.crop((int(L * img.width), int(T * img.height), int(R * img.width), int(B * img.height)))
        if img.width > max_px:
            img = img.resize((max_px, int(img.height * max_px / img.width)), Image.LANCZOS)
        nome = "%s-%s.png" % (os.path.splitext(os.path.basename(caminho))[0],
                              "x".join("%03d" % int(v * 1000) for v in (recorte or (0, 0, 1, 1))))
        destino = os.path.join(self._imagens, nome)
        img.convert("RGB").save(destino, optimize=True)
        proporcao = img.width / img.height
        if w / h > proporcao:
            lw, lh = h * proporcao, h
        else:
            lw, lh = w, w / proporcao
        lx = x + (w - lw) / 2 if alinhar == "centro" else x
        ly = y if alinhar != "centro" else y + (h - lh) / 2
        if alinhar == "topo":
            lx, ly = x + (w - lw) / 2, y
        if borda:
            self.caixa(s, lx - 0.03, ly - 0.03, lw + 0.06, lh + 0.06, preenchimento=BRANCO, borda=BORDA, raio=0)
        s.shapes.add_picture(destino, Inches(lx), Inches(ly), Inches(lw), Inches(lh))
        return lx, ly, lw, lh

    # --------------------------------------------------------------- tabela
    def tabela(self, s, x, y, larguras, linhas, pt=10.5, altura_linha=None, cabecalho=True, zebra=True,
               altura_max=None, minimo=8, mono=()):
        """
        Tabela desenhada com formas (controle total do tamanho). 'linhas' e uma lista de listas de str;
        a primeira linha e o cabecalho. 'mono': indices de colunas em fonte monoespacada.
        A altura de cada linha vem do texto medido; se 'altura_max' for dada, o corpo diminui ate caber.
        """
        def alturas(tamanho):
            resultado = []
            for i, linha in enumerate(linhas):
                maior = 0.0
                for j, celula in enumerate(linha):
                    fonte = MONO if j in mono and i > 0 else FONTE
                    negrito = cabecalho and i == 0
                    alt = altura_texto([celula], larguras[j] - 0.2, tamanho if fonte == FONTE else tamanho * 0.94,
                                       fonte, negrito)
                    maior = max(maior, alt)
                resultado.append(max(maior + 0.14, altura_linha or 0.3))
            return resultado

        tamanho = pt
        medidas = alturas(tamanho)
        while altura_max and sum(medidas) > altura_max and tamanho > minimo:
            tamanho -= 0.5
            medidas = alturas(tamanho)
        cy = y
        for i, linha in enumerate(linhas):
            cx = x
            eh_cabecalho = cabecalho and i == 0
            fundo = TINTA if eh_cabecalho else (PAPEL if zebra and i % 2 == 0 else BRANCO)
            for j, celula in enumerate(linha):
                fonte = MONO if j in mono and not eh_cabecalho else FONTE
                self.caixa(s, cx, cy, larguras[j], medidas[i], celula,
                           pt=tamanho if fonte == FONTE else tamanho * 0.94,
                           preenchimento=fundo, borda=BORDA, cor_texto=BRANCO if eh_cabecalho else TINTA,
                           negrito=eh_cabecalho, raio=0, alinhamento="esquerda", ancora="meio", espessura=0.5,
                           minimo=6.5, margem=0.1, fonte=fonte)
                cx += larguras[j]
            cy += medidas[i]
        return cy  # y final

    # --------------------------------------------------------------- links
    def link(self, forma, chave_do_slide):
        self._links.append((forma, chave_do_slide))
        return forma

    def link_externo(self, forma, url):
        forma.click_action.hyperlink.address = url
        self._urls.append((forma, url))
        return forma

    def links_para_o_pdf(self):
        """
        [(indice do slide, (x0, y0, x1, y1) em pontos, indice do slide alvo ou None, url ou None)].
        Usado por montar.py para gravar os links no PDF: o LibreOffice nao exporta de forma confiavel
        o click action de formas (perde os que apontam para slide anterior).
        """
        indice = dict((id(self.slides[chave]), n) for n, (chave, _, _) in enumerate(self.ordem))
        alvo_de = dict((chave, n) for n, (chave, _, _) in enumerate(self.ordem))

        def area(forma):
            pt = 72.0 / 914400.0
            return (forma.left * pt, forma.top * pt, (forma.left + forma.width) * pt, (forma.top + forma.height) * pt)

        saida = []
        for forma, alvo in self._links:
            saida.append((indice[id(forma.part.slide)], area(forma), alvo_de[alvo], None))
        for forma, url in self._urls:
            saida.append((indice[id(forma.part.slide)], area(forma), None, url))
        return saida

    def area_de_link(self, s, x, y, w, h, chave_do_slide):
        """Retangulo invisivel sobre uma regiao: clicar leva ao slide."""
        forma = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        self._sem_estilo_do_tema(forma)
        forma.fill.background()
        forma.line.fill.background()
        return self.link(forma, chave_do_slide)

    def ver(self, s, x, y, rotulo, chave_do_slide, largura=None):
        """Botao pequeno 'ver ...' que leva a outro slide."""
        texto = rotulo + "  →"
        w = largura or largura_pt(texto, 9.5, negrito=True) / 72.0 + 0.42
        forma = self.caixa(s, x, y, w, 0.3, texto, pt=9.5, preenchimento=AZUL_FUNDO, borda=None,
                           cor_texto=AZUL, negrito=True, raio=0.5)
        self.link(forma, chave_do_slide)
        return w
