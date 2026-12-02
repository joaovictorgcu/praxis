# -*- coding: utf-8 -*-
"""Parte 7 - Conclusao."""
from kit import (AMBAR, AMBAR_FUNDO, AZUL, AZUL_FUNDO, BORDA, BRANCO, CINZA, CINZA_CLARO, JAVA, PAPEL, TINTA,
                 TINTA_CLARA, VERDE, VERDE_FUNDO, VERMELHO, VERMELHO_FUNDO)

S = "conclusao"


def montar(d):
    entregue(d)
    ganhos(d)
    demo(d)
    fim(d)


# ----------------------------------------------------------------------------- o que foi entregue
def entregue(d):
    s = d.slide("p7-entregue", S, "O que foi entregue: completado, corrigido e reorganizado",
                fala="Para concluir, o que foi entregue, em três grupos. Completado: a tela de geração ganhou "
                     "os campos que o gerador já usava e ela não oferecia, e a API passou a publicar esses "
                     "campos. Corrigido: o sigilo na geração, a ortografia das peças, o charset do download, o "
                     "painel e as mensagens de erro. Reorganizado: as regras de permissão voltaram para os "
                     "agregados, os campos das peças têm uma declaração só, e os mapeadores, os casos de uso e "
                     "os controllers do painel foram separados por assunto. Tudo isso sem migração nova e sem "
                     "mudar uma URL ou um corpo JSON que já existia.")
    grupos = [
        ("Completado", VERDE, VERDE_FUNDO, [
            "Tela de geração com os campos que faltavam: valor da causa, pedido principal e qualificação do outorgante",
            "Catálogo de campos pela API: `GET /api/documentos/pecas`",
            "A ficha do prazo informa `podeEncerrar` a quem consulta",
            "Corpo inválido em `POST /api/prazos` responde dizendo o campo",
            "Geração negada visível na auditoria, com a etiqueta \"Negado\"",
        ], "p4-campos"),
        ("Corrigido", VERMELHO, VERMELHO_FUNDO, [
            "**Segredo de justiça na geração**: 403 e registro na auditoria",
            "Ortografia das peças compiladas e dos modelos de exemplo",
            "Download com `charset=UTF-8`",
            "Painel: avisos mais recentes, \"meus prazos\" pela OAB, relógio do domínio",
            "Mensagens de erro úteis: sem \"null\" e sem erro interno",
        ], "p6-problemas"),
        ("Reorganizado", AZUL, AZUL_FUNDO, [
            "Regras de permissão nos agregados `Prazo` e `DocumentoGerado`",
            "`CampoDaPeca`: uma declaração no lugar de três cópias",
            "`PrazoMapper` e `DocumentoMapper`, fora do mapeador geral",
            "Casos de uso em `usecase/prazo` e `usecase/documento`",
            "`AgendaWebController` e `DocumentoWebController`",
            "`MuralDeAvisos`: a apresentação não importa mais infraestrutura",
        ], "p2-depois"),
    ]
    x = 0.55
    for titulo, cor_faixa, fundo, itens, alvo in grupos:
        d.caixa(s, x, 1.5, 3.93, 3.75, preenchimento=BRANCO, borda=BORDA, raio=0.06)
        d.caixa(s, x, 1.5, 3.93, 0.5, titulo, pt=14, preenchimento=cor_faixa, borda=None, cor_texto=BRANCO, negrito=True,
                raio=0)
        d.texto(s, x + 0.15, 2.12, 3.65, 3.05, itens, pt=11, marcador=True, entre=0.34, minimo=8.4)
        d.area_de_link(s, x, 1.5, 3.93, 0.5, alvo)
        x += 4.15

    numeros = [("41", "testes novos, todos passando"), ("90 → 94", "cenários BDD"), ("58", "verificações ponta a ponta"),
               ("0", "migrações novas"), ("0", "URLs ou corpos JSON quebrados")]
    x = 0.55
    for valor, rotulo in numeros:
        d.caixa(s, x, 5.42, 2.35, 1.0, preenchimento=TINTA, borda=None, raio=0.06)
        d.texto(s, x + 0.1, 5.46, 2.15, 0.5, valor, pt=21, negrito=True, cor_texto=BRANCO, alinhamento="centro", minimo=14)
        d.texto(s, x + 0.1, 5.98, 2.15, 0.38, rotulo, pt=9.2, cor_texto="C9D6EC", alinhamento="centro", minimo=7.6)
        x += 2.47
    d.arquivo(s, 0.55, 6.57, "docs/prazos-e-documentos.md")
    d.texto(s, 3.0, 6.57, 5.4, 0.27, "A lista completa das 19 mudanças está na seção 6 desse documento.", pt=9.6,
            cor_texto=CINZA, ancora="meio")
    d.ver(s, 10.2, 6.57, "o que isso melhora", "p7-ganhos")


# ----------------------------------------------------------------------------- ganhos e evolucao
def ganhos(d):
    s = d.slide("p7-ganhos", S, "O que melhorou na arquitetura — e como continuar a partir daqui",
                fala="O que melhorou, em números. O mapeador geral tinha 844 linhas e traduzia todos os "
                     "agregados; agora tem 515, e prazo e peça têm o seu próprio. O controller do painel tinha "
                     "486 linhas e três assuntos; virou dois. Os casos de uso estavam soltos num pacote só. E "
                     "as regras que estavam duplicadas têm um dono. À direita, o que isso facilita. Uma peça "
                     "nova é uma subclasse, e a tela passa a oferecer os campos dela sem ninguém tocar no "
                     "controller. Uma regra nova de dia não útil é uma classe. E o próximo passo natural, "
                     "exportar a peça em PDF, é um adaptador a mais: o domínio não muda.")
    linhas = [
        ["", "Antes", "Depois"],
        ["`PersistenciaMapper`", "844 linhas: todos os agregados", "515 linhas + `PrazoMapper` (162) + `DocumentoMapper` (212)"],
        ["Controller do painel", "`PainelWebController`: 486 linhas, três assuntos", "`AgendaWebController` (139) + `DocumentoWebController` (390)"],
        ["`application/usecase`", "36 classes num pacote só", "fatias `prazo/` e `documento/`"],
        ["Quem encerra o prazo", "regra no serviço e repetida no controller", "`Prazo.podeSerEncerradoPor`"],
        ["Campos das peças", "três cópias, todas incompletas", "`CampoDaPeca`, declarado no gerador"],
        ["Avisos do painel", "controller importava `NotificadorPainel`", "contrato de domínio `MuralDeAvisos`"],
        ["Data de hoje nas telas", "`LocalDate.now()` nos controllers", "`Relogio`, o mesmo do motor"],
    ]
    d.tabela(s, 0.55, 1.5, [1.85, 2.5, 2.6], linhas, pt=10, altura_linha=0.5, altura_max=4.35, minimo=7.6)
    d.caixa(s, 0.55, 5.98, 6.95, 0.44,
            "As camadas já existiam. O trabalho foi tirar regra de onde ela não devia estar.",
            pt=10.2, preenchimento=AZUL_FUNDO, borda=None, cor_texto=TINTA, negrito=True, minimo=8.5)

    d.cartao(s, 7.72, 1.5, 5.06, 4.92, faixa=VERDE)
    d.texto(s, 7.97, 1.58, 4.7, 0.32, "Como evoluir sem desfazer isso", pt=13, negrito=True, cor_texto=VERDE)
    d.texto(s, 7.97, 1.98, 4.72, 4.38, [
        "**Peça nova compilada**: subclasse de `GeradorDocumento`, seus `CampoDaPeca`, um valor em "
        "`TipoDocumento` e o bean em `DominioConfig`. Tela e API oferecem os campos sozinhas.",
        "**Regra nova de dia não útil**: uma implementação de `RegraDiaNaoUtil`, acrescentada em "
        "`CalendarioForense.regrasPadrao`.",
        "**Nível novo de alerta**: `NivelAlerta` e `PoliticaDeAlerta.nivelPara`.",
        "**Coluna nova**: entidade, mapeador e migração Flyway; `MigracaoFlywayTest` confere.",
        "**Sugestão de próximo passo**: exportar a peça em PDF ou DOCX (Release 2) como um adaptador de saída; "
        "o domínio continua devolvendo texto.",
    ], pt=10.8, marcador=True, entre=0.34, minimo=8.3)
    d.arquivo(s, 0.55, 6.57, "docs/arquitetura.md")
    x = 8.5
    x += d.ver(s, x, 6.57, "antes × depois", "p2-depois") + 0.1
    d.ver(s, x, 6.57, "roteiro da demonstração", "p7-demo")


# ----------------------------------------------------------------------------- demonstracao
def demo(d):
    s = d.slide("p7-demo", S, "Roteiro da demonstração: oito passos, com plano B",
                fala="Este é o roteiro da demonstração ao vivo, em oito passos, na ordem em que as coisas "
                     "acontecem para o advogado. Abrir um prazo e ver o vencimento calculado. Suspender, "
                     "retomar e dilatar, e mostrar a trilha. Simular uma data e rodar a varredura duas vezes, "
                     "para mostrar que o alerta não repete. Gerar uma petição e baixar o arquivo. Regenerar "
                     "com outro valor da causa e comparar as versões. Tentar gerar no processo sigiloso e ser "
                     "barrada. E entrar como chefe para ver a tentativa na auditoria. Se a aplicação não "
                     "subir, cada passo tem a captura real num slide: é só clicar em ver a captura.")
    passos = [
        ("1", "Entrar como Ana e abrir o painel do dia", "`ana.souza@praxis.adv.br`", None),
        ("2", "Processo 0001234-56…: abrir prazo \"Contestação\", intimação 27/11/2026, 15 dias úteis, fatal",
         "esperado: \"vence em 21/01/2027\"", "p3-abrir"),
        ("3", "Na ficha do prazo: suspender em 01/12, retomar em 02/12 e dilatar 2 dias; mostrar a trilha",
         "esperado: 22/01/2027 e depois 26/01/2027", "p3-suspensao"),
        ("4", "No painel: \"Simular Data\" 11/12/2026 e varrer; varrer de novo", "esperado: alertas na 1ª vez, nenhum repetido na 2ª",
         "p3-agenda"),
        ("5", "Documentos: gerar Petição inicial com os quatro campos; baixar o `.txt`",
         "esperado: \"Peça #N gerada como rascunho.\"", "p4-resultado"),
        ("6", "Na ficha da peça: regenerar com valor da causa R$ 80.000,00 e comparar v1 com a atual",
         "esperado: 1 linha incluída e 1 removida", "p4-versoes"),
        ("7", "Processo sigiloso 0007654-32…: tentar gerar uma Procuração", "esperado: recusa por segredo de justiça", "p4-sigilo"),
        ("8", "Sair, entrar como chefe e abrir a Auditoria de Acesso", "esperado: \"Geração de peça negada\", resultado Negado",
         "p4-sigilo"),
    ]
    y = 1.5
    for numero, acao, esperado, alvo in passos:
        d.caixa(s, 0.55, y, 8.05, 0.55, preenchimento=BRANCO, borda=BORDA, raio=0.05)
        d.caixa(s, 0.65, y + 0.12, 0.31, 0.31, numero, pt=10, preenchimento=TINTA, borda=None, cor_texto=BRANCO,
                negrito=True, raio=0.5)
        d.texto(s, 1.08, y + 0.03, 6.0, 0.27, acao, pt=9.6, negrito=True, cor_texto=TINTA, minimo=7.6)
        d.texto(s, 1.08, y + 0.29, 6.0, 0.23, esperado, pt=8.6, cor_texto=CINZA, minimo=7.2)
        if alvo:
            d.ver(s, 7.2, y + 0.125, "captura", alvo, largura=1.25)
        y += 0.615

    d.cartao(s, 8.82, 1.5, 3.96, 2.25, faixa=AZUL)
    d.texto(s, 9.07, 1.58, 3.6, 0.3, "Antes de começar", pt=12, negrito=True, cor_texto=AZUL)
    d.texto(s, 9.07, 1.92, 3.62, 1.78, [
        "`.\\mvnw.cmd spring-boot:run` e abrir `http://localhost:8080`.",
        "H2 em memória: cada subida recomeça com a carga de exemplo.",
        "Usuários e senhas de exemplo: no `README.md`.",
        "Datas do roteiro: válidas de 02/12/2026 a 20/01/2027.",
    ], pt=10, marcador=True, entre=0.26, minimo=8)

    d.cartao(s, 8.82, 3.9, 3.96, 2.52, faixa=AMBAR)
    d.texto(s, 9.07, 3.98, 3.6, 0.3, "Se a demonstração falhar", pt=12, negrito=True, cor_texto=AMBAR)
    d.texto(s, 9.07, 4.32, 3.62, 2.05, [
        "**Porta ocupada**: subir com `--server.port=8081`.",
        "**A aplicação não sobe**: seguir pelos slides; cada passo tem a captura real no botão \"captura\".",
        "**Dado alterado no meio**: reiniciar a aplicação devolve a carga de exemplo.",
        "**Sem tempo**: fazer só os passos 2, 5 e 7.",
    ], pt=10, marcador=True, entre=0.26, minimo=7.8)
    d.arquivo(s, 0.55, 6.57, "docs/apresentacao/roteiro-demo.md")
    d.arquivo(s, 2.2, 6.57, "docs/visita-guiada.md")
    d.ver(s, 11.0, 6.57, "perguntas", "p7-fim")


# ----------------------------------------------------------------------------- encerramento
def fim(d):
    s = d.slide("p7-fim", S, "Perguntas: onde está cada resposta",
                fala="Obrigado. Para as perguntas, este slide é um mapa: cada pergunta provável leva ao slide "
                     "que responde, com o código e a evidência. A documentação técnica, o relatório de "
                     "validação e a declaração de uso de inteligência artificial estão no repositório, nos "
                     "links de baixo.")
    perguntas = [
        ("Onde a peça é gerada e onde ela fica guardada?", "em memória; no banco, em duas tabelas; sem arquivo em disco", "p4-onde"),
        ("De onde vem cada dado que aparece na peça?", "dos autos, do formulário e da sessão", "p4-origem"),
        ("Como o vencimento é calculado? E se cadastrarem um feriado depois?", "Strategy + calendário; o vencimento é congelado", "p3-contagem"),
        ("Por que a varredura não manda o mesmo alerta duas vezes?", "idempotência por marco, no agregado", "p3-regua"),
        ("O que impede regra de negócio de ir parar no controller?", "a regra mora no agregado; o controller pergunta", "p2-regra"),
        ("O que mudou na arquitetura, afinal?", "antes × depois", "p2-depois"),
        ("Como você sabe que funciona?", "cinco níveis de verificação", "p6-estrategia"),
        ("O que ficou de fora?", "limitações e decisões de não mexer", "p6-limites"),
    ]
    w, h = 6.0, 1.02
    for i, (pergunta, resposta, alvo) in enumerate(perguntas):
        linha, coluna = divmod(i, 2)
        x = 0.55 + coluna * (w + 0.23)
        y = 1.5 + linha * (h + 0.12)
        d.caixa(s, x, y, w, h, preenchimento=BRANCO, borda=BORDA, raio=0.06)
        d.caixa(s, x + 0.15, y + 0.33, 0.36, 0.36, str(i + 1), pt=11, preenchimento=AZUL, borda=None, cor_texto=BRANCO,
                negrito=True, raio=0.5)
        d.texto(s, x + 0.65, y + 0.12, w - 1.15, 0.46, pergunta, pt=11.4, negrito=True, cor_texto=TINTA, ancora="meio",
                minimo=9.2)
        d.texto(s, x + 0.65, y + 0.62, w - 1.15, 0.3, resposta, pt=9.4, cor_texto=CINZA, minimo=8)
        d.texto(s, x + w - 0.48, y + 0.3, 0.36, 0.4, "→", pt=16, negrito=True, cor_texto=AZUL, alinhamento="centro")
        d.area_de_link(s, x, y, w, h, alvo)
    d.texto(s, 0.55, 6.1, 5.0, 0.36, "Obrigado.", pt=16, negrito=True, cor_texto=TINTA)
    x = 0.55
    x += d.arquivo(s, x, 6.57, "docs/prazos-e-documentos.md") + 0.1
    x += d.arquivo(s, x, 6.57, "docs/relatorio-validacao-prazos-documentos.md") + 0.1
    x += d.arquivo(s, x, 6.57, "docs/apresentacao/perguntas.md") + 0.1
    d.arquivo(s, x, 6.57, "docs/declaracao-uso-ia.md")
    d.ver(s, 11.3, 6.57, "sumário", "sumario")
