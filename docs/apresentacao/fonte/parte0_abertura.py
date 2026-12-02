# -*- coding: utf-8 -*-
"""Capa e sumario navegavel."""
import os

from kit import (AMBAR, AZUL, AZUL_FUNDO, BORDA, BRANCO, CINZA, PAPEL, TINTA, TINTA_CLARA, VERDE, VERMELHO, cor)

PRINTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "prints")


def montar(d):
    capa(d)
    sumario(d)


def capa(d):
    s = d.slide("capa", "capa", "Praxis — motor de prazos e geração de peças", moldura=False,
                fala="Vou apresentar a minha parte no Praxis: o motor de prazos processuais e a geração de peças. "
                     "A ideia é mostrar não só o que cada uma faz, mas como funciona por dentro: de onde vem cada "
                     "dado, por quais classes ele passa e onde termina gravado.")
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = cor(TINTA)

    # marca do sistema, recortada de uma captura real
    d.caixa(s, 0.75, 0.7, 2.25, 0.86, preenchimento=BRANCO, borda=None, raio=0.1)
    d.imagem(s, os.path.join(PRINTS, "14-sigilo-geracao-negada.png"), 0.85, 0.76, 2.05, 0.74,
             recorte=(0.0156, 0.035, 0.111, 0.125), borda=False)

    d.texto(s, 0.75, 2.0, 6.4, 0.35, "APRESENTAÇÃO TÉCNICA", pt=12, cor_texto="8FB4EC", negrito=True, espacado=True)
    d.texto(s, 0.75, 2.4, 6.6, 1.9, ["Motor de prazos", "e geração de peças"], pt=42, cor_texto=BRANCO,
            negrito=True, entre=0.0, minimo=30)
    d.texto(s, 0.75, 4.35, 6.2, 0.95,
            "Como funciona por dentro: domínio, arquitetura em camadas, o caminho de cada dado e os testes "
            "que comprovam.", pt=16, cor_texto="CDD8EA")
    d.caixa(s, 0.75, 5.55, 0.9, 0.05, preenchimento="8FB4EC", borda=None, raio=0)
    d.texto(s, 0.75, 5.75, 6.4, 0.34, "João Victor Uchôa", pt=15, cor_texto=BRANCO, negrito=True)
    d.texto(s, 0.75, 6.1, 6.4, 0.3, "CESAR School · Requisitos e Fundamentos de Software · dezembro de 2026",
            pt=11.5, cor_texto="9FB8DE")

    # o proprio sistema, em captura real
    d.caixa(s, 7.45, 0.95, 5.3, 5.6, preenchimento=BRANCO, borda=None, raio=0.08)
    d.imagem(s, os.path.join(PRINTS, "07-varredura-alertas.png"), 7.57, 1.07, 5.06, 5.36,
             recorte=(0.185, 0.0, 1.0, 0.884), borda=False, alinhar="topo")
    d.texto(s, 7.45, 6.65, 5.3, 0.3, "Painel do dia, logo depois de uma varredura do motor de prazos (captura real)",
            pt=9.5, cor_texto="9FB8DE", alinhamento="centro")

    entrar = d.caixa(s, 0.75, 6.72, 2.1, 0.36, "Ir para o sumário  →", pt=11, preenchimento="1C2D52", borda="3A5A8C",
                     cor_texto=BRANCO, negrito=True, raio=0.5)
    d.link(entrar, "sumario")


def sumario(d):
    s = d.slide("sumario", "capa", "Sumário", moldura=False,
                fala="São sete partes. Começo pelo contexto e pela arquitetura, entro no motor de prazos e na "
                     "geração de peças, que são o centro da apresentação, e fecho com integração, testes e "
                     "conclusão. No PDF, cada bloco é clicável, e o rodapé de todos os slides tem as mesmas abas.")
    d.texto(s, 0.55, 0.42, 8, 0.6, "Sumário", pt=30, negrito=True)
    d.caixa(s, 0.55, 1.08, 0.9, 0.05, preenchimento=AZUL, borda=None, raio=0)
    d.texto(s, 6.2, 0.52, 6.6, 0.5,
            "Clique em um bloco para ir à parte. O rodapé de cada slide repete estas abas, e o painel de "
            "marcadores do leitor de PDF lista todos os slides.", pt=10.5, cor_texto=CINZA, alinhamento="direita")

    blocos = [
        ("contexto", "1", "Contextualização", TINTA_CLARA,
         ["O problema que o Praxis resolve", "Onde a minha parte se encaixa", "Requisitos de origem"], "p1-problema"),
        ("arquitetura", "2", "Arquitetura do projeto", AZUL,
         ["Camadas e regra de dependência", "DDD e padrões de projeto", "Como estava e como ficou"], "p2-camadas"),
        ("prazos", "3", "Motor de prazos", VERDE,
         ["Contagem legal e calendário forense", "Ciclo de vida e trilha", "Varredura e régua de alertas"], "p3-abertura"),
        ("pecas", "4", "Geração de peças", AMBAR,
         ["Do pedido ao texto: o fluxo completo", "Campos, modelos e Template Method", "Sigilo, versões e download"], "p4-abertura"),
        ("integracao", "5", "Integração e fluxo de dados", TINTA_CLARA,
         ["Quem fornece e quem consome", "Da intimação ao aviso", "Da geração ao download"], "p5-mapa"),
        ("testes", "6", "Testes e validação", AZUL,
         ["Estratégia em camadas", "Matriz requisito → teste", "Problemas encontrados e corrigidos"], "p6-estrategia"),
        ("conclusao", "7", "Conclusão", VERDE,
         ["O que foi entregue", "Manutenção futura", "Demonstração e perguntas"], "p7-entregue"),
    ]
    w, h, gx, gy = 2.92, 2.5, 0.2, 0.26
    for i, (_chave, numero, titulo, cor_faixa, itens, alvo) in enumerate(blocos):
        linha, coluna = divmod(i, 4)
        x = 0.55 + coluna * (w + gx) + (0 if linha == 0 else (w + gx) / 2)
        y = 1.45 + linha * (h + gy)
        d.caixa(s, x, y, w, h, preenchimento=BRANCO, borda=BORDA, raio=0.07)
        d.caixa(s, x, y, w, 0.09, preenchimento=cor_faixa, borda=None, raio=0)
        d.caixa(s, x + 0.2, y + 0.3, 0.52, 0.52, numero, pt=18, preenchimento=cor_faixa, borda=None,
                cor_texto=BRANCO, negrito=True, raio=0.5)
        d.texto(s, x + 0.85, y + 0.28, w - 1.0, 0.6, titulo, pt=15, negrito=True, ancora="meio", minimo=11)
        d.texto(s, x + 0.22, y + 1.02, w - 0.4, 1.3, itens, pt=11, cor_texto=CINZA, marcador=True, entre=0.25, minimo=9)
        d.area_de_link(s, x, y, w, h, alvo)
