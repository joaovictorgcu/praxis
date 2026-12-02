# -*- coding: utf-8 -*-
"""
Confere o PDF da apresentacao sem precisar remonta-lo.

    python validar_pdf.py            # resumo + falha (codigo 1) se algo estiver errado

O que e conferido, pagina por pagina:
  * o PDF tem uma pagina por slide do .pptx;
  * nenhum texto fica fora da area da pagina (texto cortado);
  * todo link interno aponta para uma pagina que existe e todo link externo e do repositorio;
  * o rodape de navegacao esta em todas as paginas de conteudo (sumario + 7 partes);
  * os marcadores (painel lateral do leitor) tem dois niveis e cobrem todas as paginas;
  * as fontes estao embutidas (o PDF abre igual em qualquer maquina).

Os links em si (cada forma clicavel -> destino certo) sao conferidos por montar.py, que os grava.
"""
import os
import sys

import fitz  # PyMuPDF
from pptx import Presentation

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.dirname(AQUI)
NOME = "praxis-prazos-e-pecas"
REPO = "https://github.com/joaovictorgcu/praxis/blob/main/"


def validar():
    erros = []
    doc = fitz.open(os.path.join(SAIDA, NOME + ".pdf"))
    slides = len(Presentation(os.path.join(SAIDA, NOME + ".pptx")).slides)
    if doc.page_count != slides:
        erros.append("o PDF tem %d paginas e o .pptx tem %d slides" % (doc.page_count, slides))

    internos = externos = 0
    sem_rodape = []
    fontes_nao_embutidas = set()
    for pagina in doc:
        n = pagina.number + 1
        area = pagina.rect + (-1, -1, 1, 1)
        for bloco in pagina.get_text("dict")["blocks"]:
            for linha in bloco.get("lines", []):
                for trecho in linha["spans"]:
                    if trecho["text"].strip() and not area.contains(fitz.Rect(trecho["bbox"])):
                        erros.append("pagina %d: texto fora da pagina: %r" % (n, trecho["text"][:40]))
        links = pagina.get_links()
        destinos = set()
        for link in links:
            if link["kind"] == fitz.LINK_URI:
                externos += 1
                if not link["uri"].startswith(REPO):
                    erros.append("pagina %d: link externo fora do repositorio: %s" % (n, link["uri"]))
            else:
                internos += 1
                alvo = link.get("page", -1)
                if link["kind"] == fitz.LINK_NAMED and str(alvo).isdigit():
                    alvo = int(alvo) - 1
                if not isinstance(alvo, int) or not 0 <= alvo < doc.page_count:
                    erros.append("pagina %d: link interno para pagina inexistente (%r)" % (n, alvo))
                else:
                    destinos.add(alvo)
        # rodape: links na faixa de baixo da pagina, para o sumario e para o inicio das partes
        rodape = [l for l in links if l["kind"] != fitz.LINK_URI and fitz.Rect(l["from"]).y0 > pagina.rect.height * 0.92]
        if n > 2 and len(rodape) < 8:
            sem_rodape.append(n)
        for fonte in pagina.get_fonts(full=True):
            if fonte[1] == "n/a":
                fontes_nao_embutidas.add(fonte[3])

    if sem_rodape:
        erros.append("paginas sem o rodape de navegacao completo: %s" % sem_rodape)
    if fontes_nao_embutidas:
        erros.append("fontes nao embutidas: %s" % sorted(fontes_nao_embutidas))

    marcadores = doc.get_toc()
    niveis = sorted(set(nivel for nivel, _titulo, _pagina in marcadores))
    paginas_marcadas = set(pagina for _nivel, _titulo, pagina in marcadores)
    faltando = [n for n in range(1, doc.page_count + 1) if n not in paginas_marcadas]
    if niveis != [1, 2]:
        erros.append("marcadores deveriam ter 2 niveis, tem %s" % niveis)
    if faltando:
        erros.append("paginas sem marcador: %s" % faltando)

    print("paginas: %d (slides no .pptx: %d)" % (doc.page_count, slides))
    print("links: %d internos, %d externos" % (internos, externos))
    print("marcadores: %d, em %d niveis; partes: %d" % (len(marcadores), len(niveis),
                                                       sum(1 for nivel, _t, _p in marcadores if nivel == 1)))
    print("fontes: %s" % ("todas embutidas" if not fontes_nao_embutidas else "ha fontes nao embutidas"))
    print("titulo: %s" % doc.metadata.get("title"))
    print("tamanho: %.1f MB" % (os.path.getsize(os.path.join(SAIDA, NOME + ".pdf")) / 1e6))
    for erro in erros:
        print("ERRO:", erro)
    print("resultado: %s" % ("OK" if not erros else "%d problema(s)" % len(erros)))
    return not erros


if __name__ == "__main__":
    sys.exit(0 if validar() else 1)
