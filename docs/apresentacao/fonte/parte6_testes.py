# -*- coding: utf-8 -*-
"""Parte 6 - Testes e validacao."""
from kit import (AMBAR, AMBAR_FUNDO, AZUL, AZUL_FUNDO, BORDA, BRANCO, CINZA, CINZA_CLARO, JAVA, PAPEL, TINTA,
                 TINTA_CLARA, VERDE, VERDE_FUNDO, VERMELHO, VERMELHO_FUNDO)

S = "testes"
DOMINIO = "DCE3F0"
TESTE = "src/test/java/school/cesar/praxis/"


def montar(d):
    estrategia(d)
    matriz_prazos(d)
    matriz_pecas(d)
    ponta_a_ponta(d)
    problemas(d)
    limites(d)


# ----------------------------------------------------------------------------- estrategia
def estrategia(d):
    s = d.slide("p6-estrategia", S, "Como eu sei que funciona: cinco níveis de verificação",
                fala="Como eu sei que funciona. São cinco níveis. No domínio, os testes rodam sem Spring e "
                     "provam as regras: contagem, ciclo de vida, régua, o esqueleto da peça, o interpretador "
                     "e o sigilo. Na infraestrutura, os mapeadores: o que vai para o banco volta igual. No "
                     "nível HTTP, o contrato das telas e da API, inclusive os erros. No BDD, os critérios de "
                     "aceitação escritos em português. E por último a aplicação de verdade no ar, com login, "
                     "sessão e banco. Esta revisão acrescentou 41 testes, e todos passam. A suíte inteira do "
                     "projeto tem 384; duas falhas são de audiências, de outro módulo, e já estavam na main "
                     "quando eu integrei.")
    niveis = [
        ("1", "Domínio", "JUnit 5, sem Spring", DOMINIO, TINTA,
         "As regras isoladas: contagem, ciclo de vida, régua, Template Method, Interpreter e sigilo.",
         "MotorDePrazosTest (9) · CicloDeVidaDoPrazoTest (13) · CalendarioDeFeriadosTest (11) · GeracaoDeDocumentosTest (10) · "
         "CamposDasPecasTest (7) · ModeloDeDocumentoTest (11) · VersoesDaPecaTest (7) · LeituraDosAutosDoProcessoTest (5)"),
        ("2", "Infraestrutura", "JUnit 5", AMBAR_FUNDO, AMBAR,
         "O que vai ao banco volta igual, e o vencimento não é recalculado na volta.",
         "PrazoMapperTest (5) · DocumentoMapperTest (5) · MigracaoFlywayTest"),
        ("3", "HTTP", "MockMvc + Spring + H2", AZUL_FUNDO, AZUL,
         "O contrato das telas e da API: respostas, permissões e erros 400, 403, 404 e 409.",
         "PrazoHttpTest (12) · GeracaoDePecasHttpTest (8) · VersoesDocumentoHttpTest · ModeloHttpTest"),
        ("4", "BDD", "Cucumber, em português", VERDE_FUNDO, VERDE,
         "Os critérios de aceitação das histórias, do jeito que o advogado os descreve.",
         "motor_de_prazos (7) · ciclo_de_vida_do_prazo (6) · geracao_de_documentos (9) · cadastro_de_modelos (8) · versoes_da_peca (6)"),
        ("5", "Ponta a ponta", "aplicação no ar, HTTP real", CINZA_CLARO, TINTA_CLARA,
         "Login, sessão, CSRF e banco de verdade; e a tela, em capturas reais.",
         "scripts/e2e-prazos-documentos.sh: 58 verificações · 17 capturas de tela"),
    ]
    y = 1.5
    for numero, nome, ferramenta, fundo, cor_nome, prova, onde in niveis:
        d.caixa(s, 0.55, y, 7.85, 0.9, preenchimento=fundo, borda=None, raio=0.06)
        d.caixa(s, 0.67, y + 0.27, 0.36, 0.36, numero, pt=11, preenchimento=cor_nome, borda=None, cor_texto=BRANCO,
                negrito=True, raio=0.5)
        d.texto(s, 1.15, y + 0.06, 1.75, 0.3, nome, pt=12, negrito=True, cor_texto=cor_nome)
        d.texto(s, 1.15, y + 0.38, 1.75, 0.46, ferramenta, pt=8.6, cor_texto=CINZA, minimo=7.2)
        d.texto(s, 2.95, y + 0.05, 5.35, 0.3, prova, pt=9.4, cor_texto=TINTA, negrito=True, minimo=7.8)
        d.texto(s, 2.95, y + 0.36, 5.35, 0.5, onde, pt=8.2, cor_texto=TINTA, fonte="Consolas", minimo=6.6)
        y += 0.985

    numeros = [("41", "testes novos desta revisão", "todos passam", VERDE),
               ("384", "testes na suíte inteira", "2 falhas herdadas, em audiências", AMBAR),
               ("94", "cenários BDD em 14 arquivos", "eram 90", AZUL),
               ("58", "verificações na aplicação no ar", "0 falhas", AZUL)]
    for i, (valor, rotulo, nota, cor_valor) in enumerate(numeros):
        linha, coluna = divmod(i, 2)
        x = 8.62 + coluna * 2.12
        yy = 1.5 + linha * 1.4
        d.caixa(s, x, yy, 2.04, 1.3, preenchimento=BRANCO, borda=BORDA, raio=0.06)
        d.texto(s, x + 0.12, yy + 0.06, 1.8, 0.56, valor, pt=30, negrito=True, cor_texto=cor_valor)
        d.texto(s, x + 0.12, yy + 0.66, 1.8, 0.36, rotulo, pt=8.8, cor_texto=TINTA, minimo=7.4)
        d.texto(s, x + 0.12, yy + 1.02, 1.8, 0.22, nota, pt=8.2, cor_texto=CINZA)
    d.codigo(s, 8.62, 4.3, 4.16, 1.52, """
> .\\mvnw.cmd verify "-Dmaven.test.failure.ignore=true"
[ERROR] Tests run: 384, Failures: 2, Errors: 0
[INFO] Tests run: 13, Failures: 0, Errors: 0   (*IT)
[INFO] All coverage checks have been met.
""", titulo="Suíte inteira, já integrada com a main · 02/12/2026", pt=9.2)
    d.texto(s, 8.62, 5.88, 4.16, 0.54,
            "As 2 falhas são de testes de audiências que não acompanharam a migração V12; já estavam na main. "
            "Nenhum teste de prazos ou de peças falha.",
            pt=8.8, cor_texto=CINZA, minimo=7.6)
    d.arquivo(s, 0.55, 6.57, "docs/relatorio-validacao-prazos-documentos.md")
    x = 7.35
    x += d.ver(s, x, 6.57, "requisito → teste", "p6-matriz") + 0.1
    x += d.ver(s, x, 6.57, "ponta a ponta", "p6-e2e") + 0.1
    d.ver(s, x, 6.57, "problemas achados", "p6-problemas")


# ----------------------------------------------------------------------------- matrizes
def matriz_prazos(d):
    s = d.slide("p6-matriz", S, "Rastreabilidade: requisito → implementação → teste (motor de prazos)",
                fala="Esta é a matriz de rastreabilidade do motor de prazos. Cada linha é um critério de "
                     "aceitação da história de usuário. A coluna do meio diz onde ele está implementado, e a "
                     "da direita, qual teste o prova. Os sete critérios da história estão cobertos por cenário "
                     "BDD e por teste de domínio. As duas últimas linhas cobrem o que a história não detalha "
                     "mas o código tem: o ciclo de vida e a persistência.")
    linhas = [
        ["Critério de aceitação", "Implementação", "Teste automatizado"],
        ["1. 5 dias úteis da intimação de 04/09/2026 vencem em 14/09/2026", "`ContagemDiasUteis` · `CalendarioForense`",
         "BDD cenário 2 · `MotorDePrazosTest` · `PrazoHttpTest.fichaDoPrazo`"],
        ["2. Faltando 3 dias úteis, alerta URGENTE com os dias restantes", "`PoliticaDeAlerta` · `MotorDePrazos` · `AdvogadoResponsavel`",
         "BDD cenário 1 · `PrazoHttpTest.agendaEVarreduraUsamORelogio`"],
        ["3. Varredura duas vezes no dia não repete a notificação", "`Prazo.registrarAlerta`", "BDD cenário 3 · E2E"],
        ["4. O alerta escalona de URGENTE para CRÍTICO", "`PoliticaDeAlerta.nivelPara`",
         "BDD cenário 4 · `MotorDePrazosTest.alertaEscalonaENaoRepete`"],
        ["5. Prazo cumprido sai da varredura", "`Prazo.estaEmAberto` · `PrazoRepositorio.emAberto`", "BDD cenário 5 · E2E"],
        ["6. Prazo comum não alerta na política padrão", "`PoliticaDeAlerta.padrao`", "BDD cenário 6 · E2E"],
        ["7. Fatal vencido em aberto gera aviso de perda", "`PoliticaDeAlerta.nivelVencido`", "BDD cenário 7 · `AvisoDePerdaTest`"],
        ["Ciclo de vida: suspender, retomar, dilatar, cancelar, reabrir e prazo em dobro", "`Prazo` · `CicloDeVidaPrazoService`",
         "`ciclo_de_vida_do_prazo.feature` (6) · `CicloDeVidaDoPrazoTest` (13) · `PrazoHttpTest` (12)"],
        ["Persistência do agregado", "`PrazoMapper` · `PrazoRepositorioJpa`", "`PrazoMapperTest` (5) · `MigracaoFlywayTest`"],
    ]
    fim = d.tabela(s, 0.55, 1.5, [4.4, 3.5, 4.33], linhas, pt=10, altura_linha=0.37, altura_max=4.05, minimo=8)
    d.caixa(s, 0.55, fim + 0.14, 12.23, 6.42 - fim - 0.14,
            ["**Como ler**: cada linha numerada é um critério de aceitação da história \"ser avisado com antecedência "
             "dos prazos que estão vencendo\". \"BDD cenário N\" é o N-ésimo cenário de `motor_de_prazos.feature`; "
             "\"E2E\" é o script que roda contra a aplicação no ar."],
            pt=9.8, preenchimento=AZUL_FUNDO, borda=None, cor_texto=TINTA, alinhamento="esquerda", margem=0.18,
            minimo=8.2)
    d.arquivo(s, 0.55, 6.57, "src/test/resources/features/motor_de_prazos.feature")
    d.arquivo(s, 2.85, 6.57, TESTE + "domain/MotorDePrazosTest.java")
    d.texto(s, 5.0, 6.57, 3.6, 0.27, "Critérios: `docs/mapa-historia-usuario.md`.", pt=9.6, cor_texto=CINZA, ancora="meio")
    d.ver(s, 10.55, 6.57, "matriz das peças", "p6-matriz-pecas")


def matriz_pecas(d):
    s = d.slide("p6-matriz-pecas", S, "Rastreabilidade: requisito → implementação → teste (geração de peças)",
                fala="A mesma matriz para a geração de peças. Os cinco critérios da história estão nas "
                     "primeiras linhas. As demais são o que esta revisão acrescentou ou consolidou: o sigilo "
                     "na geração, os campos de cada peça, os modelos cadastrados, o texto versionado e a "
                     "persistência. Em negrito, os testes novos.")
    linhas = [
        ["Critério de aceitação", "Implementação", "Teste automatizado"],
        ["1. Petição inicial com endereçamento, fatos, direito, pedidos e assinatura com OAB", "`GeradorDocumento` · `PeticaoInicial`",
         "BDD cenário 1 · `GeracaoDeDocumentosTest` · **`GeracaoDePecasHttpTest.gerarEBaixar`**"],
        ["2. Procuração não se endereça ao juízo e traz os poderes especiais", "`Procuracao`",
         "BDD cenário 2 · `GeracaoDeDocumentosTest.procuracaoSobrescreveHooks`"],
        ["3. Contestação traz preliminares e mérito", "`Contestacao`", "BDD cenário 3"],
        ["4. Peça registrada nos autos e responsável avisado", "`GerarDocumentoService` · `ObservadorProcesso`", "BDD cenários 1 e 6"],
        ["5. Peça sigilosa só é lida por OAB habilitada", "`DocumentoProxy` · `PoliticaDeLeituraDosAutos`",
         "BDD cenário 7 · `SegurancaApiHttpTest.sigilosoComOabDeOutro`"],
        ["Sigilo também na geração", "`PoliticaDeLeituraDosAutos.podeLerProcesso`",
         "BDD cenários 8 e 9 · **`LeituraDosAutosDoProcessoTest`** (5) · **`GeracaoDePecasHttpTest.sigiloNaGeracao`**"],
        ["Campos de cada peça", "`CampoDaPeca` · `camposEsperados()`", "**`CamposDasPecasTest`** (7) · BDD cenários 4 e 5 · **`telaDeGeracao`**"],
        ["Modelos cadastrados", "`ModeloDocumento` · `TextoModelo` · `GeradorPorModelo`",
         "`cadastro_de_modelos.feature` (8) · `ModeloDeDocumentoTest` (11)"],
        ["Texto versionado", "`DocumentoGerado` · `EdicaoDocumentoService` · `ComparadorDeVersoes`",
         "`versoes_da_peca.feature` (6) · `VersoesDaPecaTest` (7)"],
        ["Persistência", "`DocumentoMapper`", "**`DocumentoMapperTest`** (5)"],
    ]
    fim = d.tabela(s, 0.55, 1.5, [4.4, 3.5, 4.33], linhas, pt=9.8, altura_max=4.45, minimo=7.8)
    d.caixa(s, 0.55, fim + 0.12, 12.23, 6.42 - fim - 0.12,
            ["**Em negrito**: testes criados nesta revisão. As cinco primeiras linhas são os critérios de aceitação da "
             "história \"gerar petição inicial, contestação e procuração a partir de template\"; as demais, o que a "
             "revisão acrescentou ou consolidou."],
            pt=9.8, preenchimento=AZUL_FUNDO, borda=None, cor_texto=TINTA, alinhamento="esquerda", margem=0.18,
            minimo=8.2)
    d.arquivo(s, 0.55, 6.57, "src/test/resources/features/geracao_de_documentos.feature")
    d.arquivo(s, 3.35, 6.57, TESTE + "GeracaoDePecasHttpTest.java")
    d.ver(s, 10.3, 6.57, "validação ponta a ponta", "p6-e2e")


# ----------------------------------------------------------------------------- ponta a ponta
def ponta_a_ponta(d):
    s = d.slide("p6-e2e", S, "Ponta a ponta: 58 verificações na aplicação no ar",
                fala="Além dos testes automáticos, eu validei a aplicação de verdade, no ar. Um script faz "
                     "login como advogada, como outro advogado e como chefe, e confere 58 respostas reais por "
                     "HTTP. São cinco blocos: o motor de prazos, a geração de peças, o sigilo na geração, o "
                     "texto versionado e as telas. À direita, um trecho do log real. Esse script não sobe nada "
                     "sozinho: ele usa a aplicação que já está rodando, então qualquer pessoa do grupo consegue "
                     "repetir. Foi num teste desses, e não num teste de unidade, que apareceu a falha de sigilo "
                     "na geração.")
    linhas = [
        ["Bloco", "Verificações", "O que confere"],
        ["Motor de prazos", "26", "contagem em dias úteis e corridos, prazo em dobro, suspender → retomar → dilatar, trilha, "
                                  "permissão de cancelar, varredura com data simulada, idempotência, escalonamento e corpo inválido"],
        ["Geração de peças", "16", "catálogo de campos, download com charset e nome de arquivo, ortografia, valor da causa, "
                                   "peça por modelo com marcador, dado dos autos e lacuna visível"],
        ["Sigilo na geração", "6", "403 para OAB sem acesso, responsável gera, Proxy barra a leitura, auditoria registra com a etiqueta Negado"],
        ["Texto versionado", "5", "editar, regenerar, comparar, restaurar e bloqueio em revisão"],
        ["Telas", "5", "campos novos no formulário, painel e ficha do prazo"],
    ]
    fim = d.tabela(s, 0.55, 1.5, [1.75, 1.05, 3.9], linhas, pt=9.4, altura_max=3.6, minimo=7.8)
    d.cartao(s, 0.55, fim + 0.15, 6.7, 6.42 - fim - 0.15, faixa=AZUL)
    d.texto(s, 0.8, fim + 0.22, 6.3, 0.28, "Como repetir", pt=11.5, negrito=True, cor_texto=AZUL)
    d.texto(s, 0.8, fim + 0.52, 6.35, 6.42 - fim - 0.6, [
        "Terminal 1: `.\\mvnw.cmd spring-boot:run` (H2 em memória, carga de exemplo).",
        "Terminal 2: `bash scripts/e2e-prazos-documentos.sh` (Git Bash, Linux ou macOS).",
        "Saída esperada: `Resultado: 58 verificacoes OK, 0 falha(s)`.",
        "O script não sobe nada: usa a aplicação que já está no ar e entra como Ana, Bruno e chefe.",
        "Cada verificação compara a resposta HTTP real com o valor esperado; o log completo está no relatório de validação.",
    ], pt=10, marcador=True, entre=0.24, minimo=8)

    d.codigo(s, 7.45, 1.5, 5.33, 4.92, """
## 1. Motor de prazos
[OK] criterio 1: 5 dias uteis da intimacao de
     04/09/2026 vencem em 14/09/2026
[OK] cumprir prazo suspenso e recusado
     (409, art. 314)
[OK] retomar em 02/12: saldo restituido,
     vence 15/12 (art. 221)
[OK] mesma varredura de novo: nenhum alerta
     repetido (idempotencia por marco)
[OK] varredura em 15/12: o mesmo prazo
     escalona para URGENTE (3 dias)

## 2. Geracao de pecas
[OK] download: Content-Type text/plain com
     charset UTF-8 declarado
[OK] peca por modelo: campo nao informado
     vira lacuna visivel

## 3. Segredo de justica na geracao
[OK] OAB sem acesso aos autos nao gera peca
     em processo sigiloso: 403
[OK] auditoria de acesso registra a geracao
     negada

## 4. Texto versionado
[OK] restaurar v1: vira a versao 4
     (historico so cresce)

## Resultado: 58 verificacoes OK, 0 falha(s)
""", titulo="Trecho do log real (linhas selecionadas)", pt=9.6, destaque=("[OK]", "58 verificacoes OK, 0 falha(s)"))
    d.arquivo(s, 0.55, 6.57, "scripts/e2e-prazos-documentos.sh")
    d.arquivo(s, 2.9, 6.57, "docs/relatorio-validacao-prazos-documentos.md", rotulo="log completo (apêndice do relatório)")
    d.ver(s, 10.75, 6.57, "problemas achados", "p6-problemas")


# ----------------------------------------------------------------------------- problemas
def problemas(d):
    s = d.slide("p6-problemas", S, "O que a validação encontrou — e o teste que impede a volta",
                fala="A validação serviu para achar defeito, não só para confirmar o que funcionava. Foram "
                     "catorze. O mais sério é o primeiro: a geração em processo sigiloso. Os outros vão de "
                     "funcionalidade incompleta, como os campos que faltavam na tela, a detalhes que um "
                     "professor percebe, como peça jurídica com palavra sem acento. A coluna da direita é o "
                     "que importa: quase todo problema ganhou um teste automatizado, então ele não volta sem "
                     "alguém ver. E um dos achados foi nos próprios testes: havia verificação que nunca "
                     "falhava, porque procurava um texto que a peça nunca teve.")
    linhas = [
        ["#", "Problema", "Como foi encontrado", "Teste que impede a volta"],
        ["1", "Advogada sem acesso gerava peça em processo sigiloso e virava habilitada", "HTTP na aplicação no ar", "GeracaoDePecasHttpTest.sigiloNaGeracao"],
        ["2", "Tela sem valor da causa, pedido principal e qualificação do outorgante", "campos do gerador × inputs da tela", "CamposDasPecasTest · telaDeGeracao"],
        ["3", "Peças e modelos de exemplo com palavras sem acento", "leitura do texto baixado", "CamposDasPecasTest.ortografiaDasPecas"],
        ["4", "Download em text/plain sem charset", "cabeçalhos da resposta", "GeracaoDePecasHttpTest.gerarEBaixar"],
        ["5", "Corpo inválido em POST /api/prazos sem o formato {erro}; campo ausente devolvia erro do leitor de JSON", "HTTP na aplicação no ar", "PrazoHttpTest.corpoInvalido"],
        ["6", "Geração sem tipo respondia \"a peça null não tem gerador\"", "HTTP na aplicação no ar", "GeracaoDePecasHttpTest.semTipoNemModelo"],
        ["7", "\"Sob sua responsabilidade\" contava pelo nome, não pela OAB", "leitura do controller", "PrazoHttpTest.meusPrazosPelaOab"],
        ["8", "Painel mostrava os avisos mais antigos, não os recém-emitidos", "captura de tela", "PrazoHttpTest.avisosMaisRecentesPrimeiro"],
        ["9", "Agenda e varredura sem data usavam o relógio do sistema", "leitura dos controllers", "PrazoHttpTest.agendaEVarreduraUsamORelogio"],
        ["10", "Escritório logado (sem OAB) gravava a peça com autor em branco", "leitura do caso de uso", "escritorioGeraEmNomeDoResponsavel"],
        ["11", "Asserções \"não deve conter\" que nunca falhavam", "revisão dos testes", "as próprias asserções, corrigidas"],
        ["12", "Regras de permissão repetidas em controller e serviço", "leitura do código", "quemPodeEncerrar · perguntasDaTela"],
        ["13", "Geração negada aparecia na auditoria sem a etiqueta \"Negado\"", "captura de tela", "GeracaoDePecasHttpTest.sigiloPelaTela"],
        ["14", "Tela de modelos com texto sem acento", "captura de tela", "— (texto de interface)"],
    ]
    d.tabela(s, 0.55, 1.5, [0.42, 5.4, 2.55, 3.86], linhas, pt=8.8, altura_max=4.9, mono=(3,), minimo=7.2)
    d.arquivo(s, 0.55, 6.57, "docs/relatorio-validacao-prazos-documentos.md")
    d.texto(s, 4.6, 6.57, 4.6, 0.27, "A falha 1 em detalhe está na Parte 4.", pt=9.6, cor_texto=CINZA, ancora="meio")
    x = 9.3
    x += d.ver(s, x, 6.57, "falha de sigilo", "p4-sigilo") + 0.1
    d.ver(s, x, 6.57, "o que ficou de fora", "p6-limites")


# ----------------------------------------------------------------------------- limites
def limites(d):
    s = d.slide("p6-limites", S, "O que não foi validado e o que eu decidi não mexer",
                fala="Tão importante quanto o que foi testado é dizer o que não foi. O perfil de produção, "
                     "com PostgreSQL, não rodou nesta máquina, que não tem Docker; o que cobre esse perfil é o "
                     "teste de migração. A varredura agendada das sete da manhã não foi esperada em "
                     "relógio real: ela chama o mesmo caso de uso da varredura manual. O e-mail é simulado. "
                     "E a peça é só texto: PDF e DOCX estão fora do escopo. À direita, o que eu vi, avaliei e "
                     "decidi não mudar, com o motivo. A regra foi: só mexer onde havia um problema concreto, "
                     "e sem quebrar o que os outros integrantes usam.")
    d.cartao(s, 0.55, 1.5, 6.0, 4.92, faixa=AMBAR)
    d.texto(s, 0.8, 1.58, 5.6, 0.32, "Não validado, e por quê", pt=13, negrito=True, cor_texto=AMBAR)
    d.texto(s, 0.8, 1.98, 5.62, 4.38, [
        "**Perfil `prod` (PostgreSQL) e `docker compose`**: não rodaram nesta máquina, sem Docker. Cobertura "
        "indireta: `MigracaoFlywayTest`. Esta revisão não mudou migração nem entidade.",
        "**Varredura agendada (cron das 7h)**: não foi esperada em relógio real. O `VarreduraDePrazosJob` chama "
        "o mesmo caso de uso da varredura manual e não tem teste próprio.",
        "**E-mail**: o envio é simulado. Validou-se o aviso no painel, na tabela `notificacao` e no outbox.",
        "**Navegadores**: telas conferidas por HTTP e por captura em Chrome headless; outros não.",
        "**PDF e DOCX**: fora do escopo (Release 2). A peça é texto puro.",
        "**Protocolar a peça não cumpre o prazo**: são duas ações separadas; não há ligação automática.",
    ], pt=11, marcador=True, entre=0.34, minimo=8.3)

    d.cartao(s, 6.78, 1.5, 6.0, 4.92, faixa=TINTA_CLARA)
    d.texto(s, 7.03, 1.58, 5.6, 0.32, "Vi, avaliei e decidi não mexer", pt=13, negrito=True, cor_texto=TINTA_CLARA)
    d.texto(s, 7.03, 1.98, 5.62, 4.38, [
        "**Paralelismo dentro de `MotorDePrazos`**: é `java.util.concurrent`, injetado, e a Entrega 2 aponta para "
        "esse trecho. Mover não mudaria o comportamento.",
        "**Casos de uso devolvem o agregado** à apresentação, em vez de DTO: trocar exigiria reescrever telas e "
        "testes sem ganho funcional.",
        "**Exceções do JDK como exceções de domínio**: o mapeamento para 400, 409 e 404 é consistente no projeto inteiro.",
        "**`LocalDateTime.now()` em `ProxyDeAcesso`**: afeta só o horário gravado na auditoria.",
        "**JSON malformado** ainda responde com a mensagem do leitor de JSON: o tratador é compartilhado com "
        "os outros módulos. Fica como sugestão ao grupo.",
        "**2 testes de audiências falhando na `main`** (outro módulo, desde a migração V12): decidir o "
        "comportamento esperado é de quem mantém; apontei e não alterei.",
        "**Nenhuma migração nova** nesta revisão.",
    ], pt=11, marcador=True, entre=0.34, minimo=8.3)
    d.arquivo(s, 0.55, 6.57, "docs/limitacoes.md")
    d.arquivo(s, 2.0, 6.57, "docs/prazos-e-documentos.md")
    d.ver(s, 11.25, 6.57, "conclusão", "p7-entregue")
