# -*- coding: utf-8 -*-
"""Parte 1 - Contextualizacao."""
import os

from kit import (AMBAR, AMBAR_FUNDO, AZUL, AZUL_FUNDO, BORDA, BRANCO, CINZA, CINZA_CLARO, PAPEL, TINTA, TINTA_CLARA,
                 VERDE, VERDE_FUNDO, VERMELHO, VERMELHO_FUNDO)

PRINTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "prints")
S = "contexto"


def montar(d):
    problema(d)
    sistema(d)
    visao(d)
    requisitos(d)


def problema(d):
    s = d.slide("p1-problema", S, "O problema: escritório perde causa por prazo e tempo por retrabalho",
                fala="O Praxis é um sistema de gestão para escritórios de advocacia. Ele nasceu de dois problemas "
                     "bem concretos. O primeiro é o prazo perdido: a intimação chega, alguém precisa contar o prazo "
                     "em dias úteis, considerar feriado e recesso, e avisar o responsável. Errar essa conta é "
                     "preclusão. O segundo é a peça redigida do zero: petição, contestação e procuração têm "
                     "estrutura fixa, e copiar peça antiga gera erro. As duas funcionalidades que eu desenvolvi "
                     "atacam exatamente esses dois pontos.")
    d.cartao(s, 0.55, 1.55, 5.95, 2.35, faixa=VERMELHO)
    d.texto(s, 0.85, 1.7, 5.4, 0.4, "1 · Prazo perdido", pt=18, negrito=True, cor_texto=VERMELHO)
    d.texto(s, 0.85, 2.15, 5.45, 1.65,
            ["A intimação chega e alguém precisa **contar o prazo** (dias úteis, feriado do foro, recesso forense), "
             "**lembrar o responsável** e registrar o cumprimento.",
             "Errar a conta ou esquecer o aviso é **preclusão** — e responsabilidade civil do escritório."],
            pt=12.5, cor_texto=TINTA, minimo=10)

    d.cartao(s, 0.55, 4.1, 5.95, 2.35, faixa=AMBAR)
    d.texto(s, 0.85, 4.25, 5.4, 0.4, "2 · Peça redigida do zero", pt=18, negrito=True, cor_texto=AMBAR)
    d.texto(s, 0.85, 4.7, 5.45, 1.65,
            ["Petição inicial, contestação e procuração têm **estrutura fixa e obrigatória**; o que muda é o miolo.",
             "Copiar peça antiga e editar à mão gera erro de endereçamento, cliente trocado e cláusula esquecida."],
            pt=12.5, cor_texto=TINTA, minimo=10)

    d.seta(s, 6.6, 2.72, 7.25, 2.72, cor_linha=TINTA_CLARA, espessura=2.2)
    d.seta(s, 6.6, 5.27, 7.25, 5.27, cor_linha=TINTA_CLARA, espessura=2.2)

    d.caixa(s, 7.35, 1.55, 5.43, 2.35, preenchimento=TINTA, borda=None, raio=0.07)
    d.texto(s, 7.65, 1.72, 4.9, 0.3, "FUNCIONALIDADE 1", pt=10, cor_texto="8FB4EC", negrito=True, espacado=True)
    d.texto(s, 7.65, 2.02, 4.9, 0.5, "Motor de prazos com alertas", pt=20, cor_texto=BRANCO, negrito=True)
    d.texto(s, 7.65, 2.6, 4.9, 1.2,
            "Calcula o vencimento pela regra do CPC, congela a data e avisa o responsável de forma "
            "escalonada: 5, 3, 1 e 0 dias antes — e de novo se o prazo for perdido.", pt=12.5, cor_texto="CDD8EA",
            minimo=10)
    d.area_de_link(s, 7.35, 1.55, 5.43, 2.35, "p3-abertura")

    d.caixa(s, 7.35, 4.1, 5.43, 2.35, preenchimento=TINTA, borda=None, raio=0.07)
    d.texto(s, 7.65, 4.27, 4.9, 0.3, "FUNCIONALIDADE 2", pt=10, cor_texto="8FB4EC", negrito=True, espacado=True)
    d.texto(s, 7.65, 4.57, 4.9, 0.5, "Geração de documentos por template", pt=20, cor_texto=BRANCO, negrito=True)
    d.texto(s, 7.65, 5.15, 4.9, 1.2,
            "A peça nasce de um esqueleto fixo (ou de um modelo cadastrado), fica nos autos, respeita o "
            "segredo de justiça e guarda cada versão do texto.", pt=12.5, cor_texto="CDD8EA", minimo=10)
    d.area_de_link(s, 7.35, 4.1, 5.43, 2.35, "p4-abertura")

    d.texto(s, 0.55, 6.6, 12.2, 0.3, "Fonte: docs/dominio.md, seção 1 — \"o problema\".", pt=9.5, cor_texto=CINZA)


def sistema(d):
    s = d.slide("p1-sistema", S, "Onde a minha parte se encaixa no sistema",
                fala="Este é o mapa do sistema. Em azul escuro estão as duas funcionalidades que são minha "
                     "responsabilidade. Elas não vivem sozinhas: o processo fornece o responsável, o cliente, a "
                     "comarca e a marca de segredo de justiça; o cadastro de feriados alimenta o calendário; e os "
                     "avisos saem pela cadeia de notificações. Do lado das peças, o controle de acesso diz quem "
                     "pode ler autos sigilosos, e o fluxo de aprovação, que é de outro integrante, decide se o "
                     "texto ainda pode mudar. Eu preservei essas integrações sem assumir o que é dos outros.")
    # centro: as duas funcionalidades
    d.caixa(s, 4.9, 1.75, 3.55, 1.75, preenchimento=TINTA, borda=None, raio=0.08)
    d.texto(s, 5.1, 1.9, 3.15, 0.4, "Motor de prazos", pt=18, cor_texto=BRANCO, negrito=True)
    d.texto(s, 5.1, 2.33, 3.15, 1.1,
            "contagem · ciclo de vida · varredura · régua de alertas · agenda · trilha",
            pt=11.5, cor_texto="CDD8EA")
    d.area_de_link(s, 4.9, 1.75, 3.55, 1.75, "p3-abertura")
    d.caixa(s, 4.9, 4.35, 3.55, 1.75, preenchimento=TINTA, borda=None, raio=0.08)
    d.texto(s, 5.1, 4.5, 3.15, 0.4, "Geração de peças", pt=18, cor_texto=BRANCO, negrito=True)
    d.texto(s, 5.1, 4.93, 3.15, 1.1,
            "peças compiladas · modelos cadastrados · segredo de justiça · texto versionado · download",
            pt=11.5, cor_texto="CDD8EA")
    d.area_de_link(s, 4.9, 4.35, 3.55, 1.75, "p4-abertura")
    d.texto(s, 4.9, 6.15, 3.55, 0.3, "minha responsabilidade", pt=10, cor_texto=TINTA_CLARA, negrito=True,
            alinhamento="centro")

    def modulo(x, y, titulo, detalhe, w=2.95, h=1.1, cor_borda=BORDA):
        d.caixa(s, x, y, w, h, preenchimento=BRANCO, borda=cor_borda, raio=0.07)
        d.texto(s, x + 0.16, y + 0.1, w - 0.3, 0.32, titulo, pt=13, negrito=True)
        d.texto(s, x + 0.16, y + 0.43, w - 0.3, h - 0.5, detalhe, pt=10, cor_texto=CINZA, minimo=8.5)

    # esquerda: quem fornece
    modulo(0.55, 1.55, "Processos", "responsável, cliente, comarca e a marca de segredo de justiça")
    modulo(0.55, 2.9, "Feriados", "calendário do foro: nacional, estadual e da comarca")
    modulo(0.55, 4.25, "Controle de acesso", "quem tem acesso ativo a processo sigiloso; auditoria de leitura")
    modulo(0.55, 5.6, "Fluxo de aprovação", "estado da peça: rascunho, em revisão, aprovada, protocolada")
    d.seta(s, 3.5, 2.1, 4.9, 2.35, rotulo="dados dos autos", desloc=(0, -0.24), largura_rotulo=1.35)
    d.seta(s, 3.5, 3.45, 4.9, 2.95, rotulo="dias sem expediente", desloc=(0, 0.3), largura_rotulo=1.4)
    d.seta(s, 3.5, 4.8, 4.9, 4.95, rotulo="pode ler os autos?", desloc=(0, -0.24), largura_rotulo=1.35)
    d.seta(s, 3.5, 6.15, 4.9, 5.7, rotulo="o texto ainda muda?", desloc=(0, 0.3), largura_rotulo=1.4)
    d.linha(s, 3.5, 2.45, 4.9, 4.6, cor_linha=BORDA, espessura=1.0, seta=True)

    # direita: quem consome
    modulo(9.83, 1.55, "Notificações", "painel do dia, e-mail (outbox → RabbitMQ) e trilha em banco")
    modulo(9.83, 2.9, "Agenda e painel", "o que vence, o que está crítico e o que é meu")
    modulo(9.83, 4.25, "Ficha do processo", "prazos e peças dos autos, lado a lado")
    modulo(9.83, 5.6, "Administração", "panorama do escritório, com tudo que já foi aberto e gerado")
    d.seta(s, 8.45, 2.35, 9.83, 2.1, rotulo="alerta de prazo", desloc=(0, -0.24), largura_rotulo=1.3)
    d.seta(s, 8.45, 2.95, 9.83, 3.45, rotulo="itens da agenda", desloc=(0, 0.3), largura_rotulo=1.3)
    d.seta(s, 8.45, 4.95, 9.83, 4.8, rotulo="peças e prazos", desloc=(0, -0.24), largura_rotulo=1.3)
    d.seta(s, 8.45, 5.7, 9.83, 6.15, rotulo="aviso de peça", desloc=(0, 0.3), largura_rotulo=1.3)
    d.linha(s, 8.45, 4.6, 9.83, 2.45, cor_linha=BORDA, espessura=1.0, seta=True)

    d.ver(s, 5.55, 6.56, "integração em detalhe", "p5-mapa")


def visao(d):
    s = d.slide("p1-visao", S, "O que cada funcionalidade entrega",
                fala="Em resumo, o motor de prazos abre o prazo a partir da intimação, conta o vencimento, acompanha "
                     "o ciclo de vida, que inclui suspender, retomar, dilatar, cumprir, cancelar e reabrir, e roda "
                     "uma varredura diária que emite alertas. A geração de peças produz petição inicial, "
                     "contestação e procuração a partir de um esqueleto fixo, aceita modelos cadastrados pelo "
                     "escritório, protege peça sigilosa e guarda todas as versões do texto.")
    colunas = [
        (0.55, VERDE, "Motor de prazos", [
            "**Abrir prazo** a partir da intimação: dias úteis ou corridos, prazo simples ou em dobro",
            "**Contar o vencimento** pelo calendário forense e **congelar** a data",
            "**Ciclo de vida**: suspender, retomar, dilatar, cumprir, cancelar, reabrir",
            "**Trilha** de tudo que aconteceu com o prazo, com autor e vencimento de antes e de depois",
            "**Varredura** diária às 7h (ou manual, com data simulada)",
            "**Régua de alertas** 5 · 3 · 1 · 0 dias e aviso de perda, sem repetir aviso",
            "**Agenda** do escritório e ficha do prazo",
        ], "p3-abertura", "01-painel-agenda.png", (0.185, 0.085, 1.0, 0.262)),
        (6.77, AMBAR, "Geração de peças", [
            "**Três peças compiladas**: petição inicial, contestação, procuração",
            "**Modelos cadastrados** pelo escritório, com marcadores `{{campo}}`",
            "Esqueleto fixo: cabeçalho, endereçamento, qualificação, corpo, pedidos, assinatura",
            "**Segredo de justiça**: só lê e só gera quem pode ler os autos",
            "**Texto versionado**: editar, regenerar, comparar, restaurar",
            "**Download** da peça em texto, com leitura auditada",
            "Aviso ao responsável a cada peça gerada",
        ], "p4-abertura", "08-gerar-peca-formulario.png", (0.2, 0.02, 1.0, 0.36)),
    ]
    for x, cor_faixa, titulo, itens, alvo, print_nome, recorte in colunas:
        d.cartao(s, x, 1.5, 6.0, 5.3, faixa=cor_faixa)
        d.texto(s, x + 0.28, 1.62, 3.6, 0.42, titulo, pt=19, negrito=True, cor_texto=cor_faixa)
        d.ver(s, x + 4.05, 1.68, "ir para a parte", alvo)
        d.texto(s, x + 0.28, 2.15, 5.5, 3.05, itens, pt=11.8, marcador=True, entre=0.24, minimo=9.5)
        d.imagem(s, os.path.join(PRINTS, print_nome), x + 0.3, 5.32, 5.4, 1.3, recorte=recorte, alinhar="topo")


def requisitos(d):
    s = d.slide("p1-requisitos", S, "De onde vêm os requisitos: histórias e critérios de aceitação",
                fala="Os requisitos não foram inventados para esta apresentação. Eles estão no mapa de histórias "
                     "do projeto, com critérios de aceitação objetivos. Para o motor de prazos são sete critérios; "
                     "para a geração de peças, cinco. Todos estão automatizados em cenários BDD escritos em "
                     "português, que exercitam os casos de uso reais contra o banco. Exportar em PDF ou DOCX "
                     "aparece no mapa como Release 2, então ficou de fora de propósito.")
    blocos = [
        (0.55, VERDE, "Motor de prazos processuais com alertas",
         "“Como advogado responsável, quero ser avisado com antecedência dos prazos que estão vencendo, "
         "para não sofrer preclusão.”",
         ["5 dias úteis da intimação de 04/09/2026 vencem em 14/09/2026",
          "Faltando 3 dias úteis, alerta **URGENTE** com os dias restantes",
          "Varredura duas vezes no dia não repete notificação",
          "O alerta escalona: URGENTE → CRÍTICO",
          "Prazo cumprido sai da varredura",
          "Prazo comum não alerta na política padrão",
          "Fatal vencido e em aberto gera aviso de perda"],
         "motor_de_prazos.feature · ciclo_de_vida_do_prazo.feature"),
        (6.77, AMBAR, "Geração de documentos por template",
         "“Como advogado, quero gerar petição inicial, contestação e procuração a partir de template, "
         "para não redigir a estrutura da peça na mão a cada processo.”",
         ["Petição inicial com endereçamento, fatos, direito, pedidos e assinatura com OAB",
          "Procuração não se endereça ao juízo e traz os poderes especiais",
          "Contestação traz preliminares e mérito",
          "A peça fica registrada nos autos e o responsável é avisado",
          "Peça sigilosa só é lida por OAB habilitada nos autos"],
         "geracao_de_documentos.feature · cadastro_de_modelos.feature · versoes_da_peca.feature"),
    ]
    for x, cor_faixa, titulo, historia, criterios, arquivos in blocos:
        d.cartao(s, x, 1.5, 6.0, 4.75, faixa=cor_faixa)
        d.texto(s, x + 0.28, 1.62, 5.5, 0.4, titulo, pt=15.5, negrito=True, cor_texto=cor_faixa)
        d.texto(s, x + 0.28, 2.05, 5.5, 0.72, historia, pt=11, cor_texto=CINZA, italico=True, minimo=9.5)
        d.texto(s, x + 0.28, 2.85, 5.5, 0.28, "CRITÉRIOS DE ACEITAÇÃO", pt=9, negrito=True, cor_texto=TINTA_CLARA,
                espacado=True)
        d.texto(s, x + 0.28, 3.14, 5.5, 2.5, criterios, pt=11, marcador=True, entre=0.2, minimo=9.5)
        d.texto(s, x + 0.28, 5.78, 5.5, 0.36, "Automatizados em: `" + arquivos + "`", pt=9, cor_texto=CINZA, minimo=7.5)

    d.caixa(s, 0.55, 6.38, 8.85, 0.5,
            "Fora do escopo, por decisão do mapa de histórias (Release 2): exportar em .docx/.pdf, assinatura "
            "digital e Google Calendar. A peça é texto puro.",
            pt=10.5, preenchimento=AZUL_FUNDO, borda=None, cor_texto=TINTA, alinhamento="esquerda", margem=0.18)
    d.ver(s, 9.62, 6.48, "matriz requisito × teste", "p6-matriz")
