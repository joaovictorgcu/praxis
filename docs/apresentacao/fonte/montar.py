# -*- coding: utf-8 -*-
"""
Monta a apresentacao "Praxis - motor de prazos e geracao de pecas".

    python montar.py            # gera o .pptx, converte para .pdf e escreve falas.md
    python montar.py --previa   # alem disso, renderiza as paginas em _previa/ (conferencia visual)

Precisa de: python-pptx, Pillow, PyMuPDF e LibreOffice (conversao .pptx -> .pdf).
A fonte de tudo e este diretorio: o .pptx e o .pdf sao saidas, e o .pptx continua editavel.
"""
import os
import re
import subprocess
import sys

import fitz  # PyMuPDF

from kit import Deck
import parte0_abertura
import parte1_contexto
import parte2_arquitetura
import parte3_prazos
import parte4_pecas
import parte5_integracao
import parte6_testes
import parte7_conclusao

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.dirname(AQUI)
NOME = "praxis-prazos-e-pecas"
SOFFICE = r"C:\Program Files\LibreOffice\program\soffice.exe"

SECOES = [
    ("contexto", "1 Contexto", "Parte 1 · Contextualização"),
    ("arquitetura", "2 Arquitetura", "Parte 2 · Arquitetura do projeto"),
    ("prazos", "3 Motor de prazos", "Parte 3 · Motor de prazos"),
    ("pecas", "4 Geração de peças", "Parte 4 · Geração de documentos e peças"),
    ("integracao", "5 Integração", "Parte 5 · Integração e fluxo de dados"),
    ("testes", "6 Testes", "Parte 6 · Testes e validação"),
    ("conclusao", "7 Conclusão", "Parte 7 · Conclusão"),
]


def montar():
    d = Deck(SECOES)
    for parte in (parte0_abertura, parte1_contexto, parte2_arquitetura, parte3_prazos, parte4_pecas,
                  parte5_integracao, parte6_testes, parte7_conclusao):
        parte.montar(d)
    d.finalizar()
    return d


def conferir_arquivos(d):
    """Todo chip de arquivo aponta para um arquivo que existe de verdade no repositorio."""
    from kit import REPO
    raiz = os.path.dirname(os.path.dirname(SAIDA))          # .../praxis
    faltando = sorted(set(url[len(REPO):] for _forma, url in d._urls
                          if url.startswith(REPO) and not os.path.isfile(os.path.join(raiz, url[len(REPO):]))))
    if faltando:
        raise SystemExit("links para arquivos que nao existem no repositorio: " + ", ".join(faltando))
    return len(set(url for _forma, url in d._urls))


def escrever_falas(d):
    linhas = ["# Roteiro de fala — slide a slide", "",
              "As mesmas falas estão nas notas do apresentador do `.pptx`. Gerado por `fonte/montar.py`.", ""]
    secao_atual = None
    titulos = dict((c, t) for c, _, t in SECOES)
    for numero, (chave, secao, titulo) in enumerate(d.ordem, start=1):
        if secao != secao_atual and secao in titulos:
            linhas += ["## " + titulos[secao], ""]
            secao_atual = secao
        linhas += ["### %d. %s" % (numero, titulo), "", d.notas.get(chave) or "_(slide de apoio, sem fala)_", ""]
    with open(os.path.join(SAIDA, "falas.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(linhas))


# Sem PDF "tagged": a arvore de estrutura que o LibreOffice gera para este deck sai inconsistente
# (o MuPDF a rejeita com "structure tree broken"). Os marcadores sao gravados depois, por aqui.
FILTRO_PDF = ('pdf:impress_pdf_Export:{"UseTaggedPDF":{"type":"boolean","value":"false"},'
              '"ExportBookmarks":{"type":"boolean","value":"false"}}')


def converter_para_pdf(pptx):
    subprocess.run([SOFFICE, "--headless", "--convert-to", FILTRO_PDF, "--outdir", SAIDA, pptx], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
    return os.path.join(SAIDA, NOME + ".pdf")


def marcadores_e_metadados(d, pdf):
    """Marcadores do PDF em dois niveis (secao > slide) e metadados do documento."""
    titulos = dict((c, t) for c, _, t in SECOES)
    doc = fitz.open(pdf)
    if doc.page_count != len(d.ordem):
        raise SystemExit("PDF com %d paginas para %d slides" % (doc.page_count, len(d.ordem)))
    sumario = []
    secao_atual = None
    for pagina, (chave, secao, titulo) in enumerate(d.ordem, start=1):
        if secao in titulos:
            if secao != secao_atual:
                sumario.append([1, titulos[secao], pagina])
                secao_atual = secao
            sumario.append([2, titulo, pagina])
        else:
            sumario.append([1, titulo, pagina])
    doc.set_toc(sumario)
    doc.set_metadata({
        "title": "Praxis — motor de prazos e geração de peças",
        "author": "João Victor Uchôa",
        "subject": "Apresentação técnica: domínio, arquitetura, fluxos e testes",
        "keywords": "Praxis, DDD, Clean Architecture, motor de prazos, geração de documentos",
    })
    temporario = pdf + ".tmp"
    doc.save(temporario, garbage=3, deflate=True)
    doc.close()
    os.replace(temporario, pdf)


def _pagina_alvo(link):
    """Pagina (indice a partir de 0) de um link interno, nos dois formatos que aparecem no PDF."""
    if link["kind"] == fitz.LINK_GOTO:
        return link["page"]
    if link["kind"] == fitz.LINK_NAMED and str(link.get("page", "")).isdigit():
        return int(link["page"]) - 1          # destino /FitR do LibreOffice: "page" vem contado a partir de 1
    return None


def _mesma_area(a, b):
    intersecao = a & b
    return (not intersecao.is_empty) and intersecao.get_area() >= 0.8 * min(a.get_area(), b.get_area())


def gravar_links(d, pdf):
    """
    Completa no PDF os links do deck (internos e externos), a partir da posicao de cada forma.

    O LibreOffice exporta o "click action" das formas so quando o slide alvo vem DEPOIS do slide
    de origem; links para slides anteriores (o rodape inteiro, por exemplo) somem. Aqui cada link
    registrado no deck e procurado no PDF: se o LibreOffice ja o gravou, fica como esta; se nao,
    e acrescentado. Nada e apagado, para nao invalidar a estrutura de acessibilidade do PDF.
    """
    doc = fitz.open(pdf)
    acrescentados = 0
    for origem, (x0, y0, x1, y1), alvo, url in d.links_para_o_pdf():
        pagina = doc[origem]
        area = fitz.Rect(x0, y0, x1, y1)
        existente = None
        for link in pagina.get_links():
            if _mesma_area(fitz.Rect(link["from"]), area):
                existente = link
                break
        if existente is not None:
            mesmo_destino = (existente.get("uri") == url) if url else (_pagina_alvo(existente) == alvo)
            if mesmo_destino:
                continue
            raise SystemExit("pagina %d: o PDF tem um link diferente do registrado em %r" % (origem + 1, area))
        if url:
            pagina.insert_link({"kind": fitz.LINK_URI, "from": area, "uri": url})
        else:
            pagina.insert_link({"kind": fitz.LINK_GOTO, "from": area, "page": alvo, "to": fitz.Point(0, 0)})
        acrescentados += 1
    temporario = pdf + ".tmp"
    doc.save(temporario, garbage=3, deflate=True)
    doc.close()
    os.replace(temporario, pdf)
    return acrescentados


def conferir_links(d, pdf, acrescentados):
    """Relê o PDF gravado: cada link registrado no deck existe e aponta para o destino certo."""
    doc = fitz.open(pdf)
    esperados = d.links_para_o_pdf()
    internos = externos = 0
    for origem, (x0, y0, x1, y1), alvo, url in esperados:
        area = fitz.Rect(x0, y0, x1, y1)
        achado = [l for l in doc[origem].get_links() if _mesma_area(fitz.Rect(l["from"]), area)]
        if len(achado) != 1:
            raise SystemExit("pagina %d: esperava 1 link em %r, achei %d" % (origem + 1, area, len(achado)))
        if url:
            if achado[0].get("uri") != url:
                raise SystemExit("pagina %d: link externo errado: %r" % (origem + 1, achado[0].get("uri")))
            externos += 1
        else:
            if _pagina_alvo(achado[0]) != alvo:
                raise SystemExit("pagina %d: link interno leva a pagina %r, deveria ser %d"
                                 % (origem + 1, _pagina_alvo(achado[0]), alvo + 1))
            internos += 1
    total_no_pdf = sum(len(pagina.get_links()) for pagina in doc)
    if total_no_pdf != len(esperados):
        raise SystemExit("o PDF tem %d links e o deck registrou %d" % (total_no_pdf, len(esperados)))
    print("PDF: %d paginas | %d links internos e %d externos conferidos (%d gravados aqui, %d pelo LibreOffice) | %d marcadores"
          % (doc.page_count, internos, externos, acrescentados, total_no_pdf - acrescentados, len(doc.get_toc())))
    doc.close()


def previa(pdf, largura=1500):
    pasta = os.path.join(AQUI, "_previa")
    os.makedirs(pasta, exist_ok=True)
    for antigo in os.listdir(pasta):
        os.remove(os.path.join(pasta, antigo))
    doc = fitz.open(pdf)
    for pagina in doc:
        escala = largura / pagina.rect.width
        pagina.get_pixmap(matrix=fitz.Matrix(escala, escala)).save(os.path.join(pasta, "p%02d.png" % (pagina.number + 1)))
    doc.close()
    print("previa em", pasta)


if __name__ == "__main__":
    deck = montar()
    for chave, texto, precisa, altura in deck.avisos():
        print("AVISO texto nao cabe na caixa: %s | precisa %.2f pol., tem %.2f | %s" % (chave, precisa, altura, texto))
    print("arquivos do repositorio citados em links: %d, todos existentes" % conferir_arquivos(deck))
    pptx = os.path.join(SAIDA, NOME + ".pptx")
    deck.salvar(pptx)
    escrever_falas(deck)
    print("pptx: %d slides" % len(deck.ordem))
    pdf = converter_para_pdf(pptx)
    acrescentados = gravar_links(deck, pdf)
    marcadores_e_metadados(deck, pdf)
    conferir_links(deck, pdf, acrescentados)
    if "--previa" in sys.argv:
        previa(pdf)
