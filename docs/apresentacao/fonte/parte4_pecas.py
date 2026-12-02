# -*- coding: utf-8 -*-
"""Parte 4 - Geracao de documentos e pecas."""
import os

from kit import (AMBAR, AMBAR_FUNDO, AZUL, AZUL_FUNDO, BORDA, BRANCO, CINZA, CINZA_CLARO, JAVA, PAPEL, TINTA,
                 TINTA_CLARA, VERDE, VERDE_FUNDO, VERMELHO, VERMELHO_FUNDO, largura_pt)

PRINTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "prints")
S = "pecas"
DOMINIO = "DCE3F0"          # mesmo tom usado para o dominio nas outras partes
RECURSOS = "src/main/resources/"


def montar(d):
    abertura(d)
    onde(d)
    template(d)
    campos(d)
    modelos(d)
    fluxo(d)
    origem(d)
    resultado(d)
    codigo(d)
    sigilo(d)
    versoes(d)
    persistencia(d)
    falhas(d)


def _arquivos(d, s, caminhos, x=0.55, y=6.57):
    """Fileira de chips de arquivo; devolve o x livre depois do ultimo."""
    for caminho in caminhos:
        x += d.arquivo(s, x, y, caminho) + 0.1
    return x


def _nota(d, s, x, largura, texto, pt=9.6, y=6.57):
    """Texto de apoio na mesma linha dos chips de arquivo."""
    d.texto(s, x + 0.05, y, largura, 0.27, texto, pt=pt, cor_texto=CINZA, ancora="meio", minimo=7.5)


# ----------------------------------------------------------------------------- abertura
def abertura(d):
    s = d.slide("p4-abertura", S, "Geração de peças: o que ela faz, função por função",
                fala="Agora a segunda funcionalidade: a geração de peças. Também são seis funções. Montar o "
                     "texto, que é o Template Method. Os campos que cada peça pede. Os modelos que o chefe "
                     "cadastra. O fluxo de gerar e registrar, que é o centro desta parte. O segredo de justiça, "
                     "na leitura e na geração. E o texto versionado. Uma coisa para guardar desde já: a peça é "
                     "texto puro. Ela nasce em memória, fica no banco e sai como arquivo de texto. Não existe "
                     "PDF, não existe DOCX e não existe arquivo em disco.")
    funcoes = [
        ("1", "Montar o texto", "Esqueleto fixo: cabeçalho, endereçamento, qualificação, corpo, pedidos e assinatura. "
                                "Cada peça preenche o que é seu.",
         "regra de domínio · Template Method", "p4-template", VERDE),
        ("2", "Campos de cada peça", "Cada gerador declara os campos livres que pede. A tela, a API e a regeneração "
                                     "leem da mesma declaração.",
         "regra de domínio", "p4-campos", VERDE),
        ("3", "Modelos cadastrados", "O chefe cadastra corpo e pedidos com marcadores {{campo}}. O esqueleto continua "
                                     "sendo o do domínio.",
         "inicia: chefe · Interpreter", "p4-modelos", VERDE),
        ("4", "Gerar e registrar", "Carrega o processo, confere o sigilo, gera o texto, grava a peça e a versão 1 e "
                                   "avisa o responsável.",
         "inicia: advogado, na tela ou na API", "p4-fluxo", AZUL),
        ("5", "Segredo de justiça", "Em processo sigiloso, só gera e só lê quem pode ler os autos. Toda tentativa "
                                    "fica na auditoria.",
         "Proxy · auditoria de acesso", "p4-sigilo", AZUL),
        ("6", "Texto versionado", "Editar, regenerar, restaurar e comparar. Cada mudança grava o texto inteiro como "
                                  "versão nova.",
         "inicia: advogado", "p4-versoes", AZUL),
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
    d.texto(s, 0.55, 6.6, 6.6, 0.3,
            "A peça é **texto puro**: nasce em memória, fica no banco e sai como `.txt`. Sem arquivo em disco.",
            pt=10, cor_texto=CINZA)
    x = 7.35
    x += d.ver(s, x, 6.57, "onde fica cada coisa", "p4-onde") + 0.1
    x += d.ver(s, x, 6.57, "tabelas", "p4-persistencia") + 0.1
    d.ver(s, x, 6.57, "quando falha", "p4-falhas")


# ----------------------------------------------------------------------------- onde nasce, onde fica, como sai
def onde(d):
    s = d.slide("p4-onde", S, "A peça em quatro momentos: gerar, guardar, registrar e recuperar",
                fala="Antes do fluxo, a pergunta que mais confunde: onde a peça é gerada e onde ela fica. São "
                     "quatro momentos diferentes. Primeiro, a geração do conteúdo: o gerador devolve uma String, "
                     "em memória, dentro da transação do caso de uso. Segundo, o armazenamento: esse texto vai "
                     "para a coluna conteúdo da tabela documento, e uma cópia inteira vai para a tabela de "
                     "versões. Não há arquivo em disco. Terceiro, o registro: a linha da tabela documento "
                     "guarda o processo, o tipo, quem gerou, o sigilo, o estado, o modelo e os campos usados. "
                     "Quarto, a recuperação: pela tela ou por download, sempre passando pelo Proxy. O nome do "
                     "arquivo só existe na hora do download.")
    momentos = [
        ("1", "Geração do conteúdo", VERDE, [
            "`GeradorDocumento.gerar(dados)` devolve uma `String` com a peça inteira.",
            "Acontece **em memória**, na transação de `GerarDocumentoService.executar`.",
            "Sem biblioteca externa: é `StringBuilder`.",
        ]),
        ("2", "Armazenamento do texto", AMBAR, [
            "`documento.conteudo`: o texto atual da peça.",
            "`documento_versao.conteudo`: o texto inteiro de cada versão.",
            "**Não existe arquivo em disco** nem pasta de saída.",
        ]),
        ("3", "Registro no banco", AZUL, [
            "Linha em `documento`: processo, tipo, quem gerou, sigilo, OABs habilitadas, estado, modelo, campos e versão.",
            "Versão 1 em `documento_versao`, origem `GERACAO`.",
            "Uma transação: grava tudo ou nada.",
        ]),
        ("4", "Recuperação", TINTA_CLARA, [
            "Tela `GET /painel/documentos/{id}`: o texto na página.",
            "Download `GET /api/documentos/{id}`: anexo `.txt`, em `text/plain;charset=UTF-8`.",
            "Sempre pelo `DocumentoProxy`, com a OAB da sessão.",
        ]),
    ]
    x = 0.55
    for i, (numero, titulo, cor_faixa, linhas) in enumerate(momentos):
        d.caixa(s, x, 1.5, 2.9, 2.62, preenchimento=BRANCO, borda=BORDA, raio=0.06)
        d.caixa(s, x, 1.5, 2.9, 0.08, preenchimento=cor_faixa, borda=None, raio=0)
        d.caixa(s, x + 0.15, 1.7, 0.36, 0.36, numero, pt=12, preenchimento=cor_faixa, borda=None, cor_texto=BRANCO,
                negrito=True, raio=0.5)
        d.texto(s, x + 0.6, 1.7, 2.2, 0.36, titulo, pt=12.5, negrito=True, cor_texto=cor_faixa, ancora="meio",
                minimo=10)
        d.texto(s, x + 0.15, 2.18, 2.62, 1.88, linhas, pt=10.6, marcador=True, entre=0.3, minimo=8.2)
        if i < 3:
            d.seta(s, x + 2.92, 2.8, x + 3.09, 2.8, cor_linha=TINTA_CLARA, espessura=2)
        x += 3.11

    linhas = [
        ["Pergunta", "Resposta", "Onde está no código"],
        ["Em que formato a peça sai?",
         "Texto puro, em UTF-8. Exportar em PDF ou DOCX é história do Release 2 do mapa de histórias: **não implementado**.",
         "DocumentoRestController.baixar"],
        ["Como se chama o arquivo baixado?",
         "`peticao_inicial-0001234-56-2026-8-17-0001.txt`: tipo em minúsculas + CNJ com os pontos trocados por hífen. "
         "O nome é montado na hora do download.",
         "DocumentoGerado.nomeArquivo()"],
        ["A que a peça fica vinculada?",
         "Ao processo (`numero_processo`), a quem gerou (`gerado_por_oab`) e ao modelo usado (`modelo_codigo`).",
         "DocumentoEntity · DocumentoMapper"],
        ["Quem consegue ler depois?",
         "Processo público: qualquer usuário identificado por OAB. Em segredo de justiça: OAB habilitada na peça ou "
         "com acesso ativo ao processo. Toda tentativa é auditada.",
         "PoliticaDeLeituraDosAutos.podeLer"],
    ]
    d.tabela(s, 0.55, 4.32, [2.45, 6.6, 3.18], linhas, pt=9.6, altura_max=2.12, mono=(2,), minimo=7.5)
    x = _arquivos(d, s, [JAVA + "domain/documento/DocumentoGerado.java",
                         JAVA + "presentation/rest/DocumentoRestController.java"])
    d.ver(s, 10.55, 6.57, "o fluxo passo a passo", "p4-fluxo")


# ----------------------------------------------------------------------------- template method
def template(d):
    s = d.slide("p4-template", S, "Montar o texto: o esqueleto é regra do domínio (Template Method)",
                fala="Como o texto é montado. Toda peça tem o mesmo esqueleto: cabeçalho, endereçamento, "
                     "qualificação, corpo, pedidos e assinatura. Esse esqueleto é o método gerar, que é final: "
                     "nenhuma peça consegue mudar a ordem. Corpo e pedidos são abstratos, então toda peça é "
                     "obrigada a escrevê-los. Os outros passos têm um texto padrão, que a peça pode trocar. A "
                     "tabela mostra quem escreve o quê. A procuração, por exemplo, troca o endereçamento, "
                     "porque procuração não se dirige ao juiz. E o modelo cadastrado é só mais uma subclasse: "
                     "ele lê o corpo e os pedidos do cadastro.")
    d.codigo(s, 0.55, 1.5, 6.0, 3.62, """
// domain/documento/GeradorDocumento.java
public final String gerar(DadosDocumento dados) {
    StringBuilder peca = new StringBuilder();
    peca.append(cabecalho(dados)).append("\\n\\n");
    peca.append(enderecamento(dados)).append("\\n\\n");
    peca.append(qualificacao(dados)).append("\\n\\n");
    peca.append(corpo(dados)).append("\\n\\n");
    peca.append(pedidos(dados)).append("\\n\\n");
    peca.append(assinatura(dados));
    return peca.toString();
}

protected abstract String corpo(DadosDocumento dados);
protected abstract String pedidos(DadosDocumento dados);
public abstract TipoDocumento tipo();
public abstract List<CampoDaPeca> camposEsperados();
""", titulo="O esqueleto: gerar() é final", pt=11, destaque=("final", "abstract"))
    d.cartao(s, 0.55, 5.27, 6.0, 1.15, faixa=VERDE)
    d.texto(s, 0.8, 5.34, 5.65, 1.04, [
        "`final`: a ordem das seções é regra do domínio, não escolha de cada peça.",
        "Peça nova é subclasse nova: caso de uso, controller e tela não mudam.",
        "`DadosDocumento` leva o que vem dos autos (processo, cliente, comarca, advogado) e os campos livres.",
    ], pt=9.6, marcador=True, entre=0.2, minimo=8.3)

    d.texto(s, 6.8, 1.5, 5.98, 0.3, "Quem escreve cada passo", pt=12.5, negrito=True, cor_texto=TINTA_CLARA)
    linhas = [
        ["Passo", "Petição inicial e Contestação", "Procuração", "Modelo cadastrado"],
        ["cabecalho", "padrão: TIPO - PROCESSO N.", "\"PROCURAÇÃO AD JUDICIA ET EXTRA\"", "título do modelo, se houver"],
        ["enderecamento", "padrão: \"EXCELENTÍSSIMO SENHOR DOUTOR JUIZ…\"", "\"Processo de referência…\": não se endereça ao juízo",
         "padrão, ou \"Processo de referência\""],
        ["qualificacao", "padrão: o cliente, \"por seu advogado…\"", "OUTORGANTE e a qualificação", "padrão, ou \"qualificado nos autos\""],
        ["corpo", "fatos, direito e valor da causa · preliminares e mérito", "OUTORGADO e os poderes ad judicia",
         "`corpo` do modelo, interpretado"],
        ["pedidos", "pedidos de a) a d) · de a) a c)", "poderes especiais", "`pedidos` do modelo, interpretado"],
        ["assinatura", "padrão: \"Termos em que pede deferimento\", nome e OAB", "comarca, data e o outorgante",
         "padrão, ou comarca, cliente e advogado"],
    ]
    fim = d.tabela(s, 6.8, 1.85, [1.22, 1.72, 1.5, 1.54], linhas, pt=8.8, altura_max=4.0, mono=(0,), minimo=7.3)
    d.texto(s, 6.8, fim + 0.1, 5.98, 0.52, [
        "**padrão** = texto herdado de `GeradorDocumento`, que a peça pode trocar.",
        "`corpo` e `pedidos` são **abstratos**: toda peça é obrigada a escrever.",
    ], pt=9.2, cor_texto=CINZA, entre=0.1, minimo=8)
    x = _arquivos(d, s, [JAVA + "domain/documento/GeradorDocumento.java", JAVA + "domain/documento/PeticaoInicial.java",
                         JAVA + "domain/documento/Procuracao.java"])
    _nota(d, s, x, 3.6, "Teste: `GeracaoDeDocumentosTest` (10 casos).")
    d.ver(s, 10.4, 6.57, "os campos de cada peça", "p4-campos")


# ----------------------------------------------------------------------------- campos
def campos(d):
    s = d.slide("p4-campos", S, "Campos de cada peça: declarados no gerador, a tela nasce deles",
                fala="Cada peça pede campos diferentes. A petição inicial pede fatos, fundamentos, valor da "
                     "causa e pedido principal. A contestação, preliminares e mérito. A procuração, a "
                     "qualificação do outorgante e os poderes especiais. Esses campos são declarados no próprio "
                     "gerador, e a tela da esquerda é montada a partir dessa declaração: troque o tipo de peça "
                     "e os campos mudam. Se o advogado deixa um campo em branco, isso não é erro: a peça sai "
                     "com a lacuna visível, entre parênteses, a preencher. É melhor uma lacuna que se vê do que "
                     "uma que passa despercebida.")
    lx, ly, lw, lh = d.imagem(s, os.path.join(PRINTS, "08-gerar-peca-formulario.png"), 0.55, 1.5, 6.1, 3.1,
                              recorte=(0.2, 0.255, 0.985, 0.965), alinhar="topo")
    d.texto(s, 0.55, ly + lh + 0.08, 6.1, 0.26,
            "Captura real: os quatro campos são os de `PeticaoInicial.camposEsperados()`.", pt=9, cor_texto=CINZA)
    d.cartao(s, 0.55, 5.0, 6.1, 1.42, faixa=AZUL)
    d.texto(s, 0.8, 5.07, 5.75, 0.28, "Como a tela é montada", pt=11.5, negrito=True, cor_texto=AZUL)
    d.texto(s, 0.8, 5.36, 5.75, 1.02, [
        "`DocumentoWebController` pede a lista a `ListarPecasCompiladas`.",
        "`documentos.html` cria um `<textarea name=\"campo_<nome>\">` por campo, com rótulo e orientação.",
        "`praxis.js` mostra só os campos do tipo escolhido e desabilita os outros.",
    ], pt=9.3, marcador=True, entre=0.18, minimo=8)

    linhas = [
        ["Peça", "Campos livres", "Texto quando o campo não vem"],
        ["Petição inicial", "fatos\nfundamentos\nvalorCausa\npedidoPrincipal",
         "(fatos a preencher)\n(fundamentos a preencher)\nR$ 0,00\na condenação da ré na obrigação discutida"],
        ["Contestação", "preliminares\nmerito", "(preliminares a preencher)\n(mérito a preencher)"],
        ["Procuração ad judicia", "qualificacaoOutorgante\npoderesEspeciais",
         "qualificação a preencher\nnenhum poder especial outorgado"],
        ["Modelo cadastrado", "marcadores do modelo, menos os reservados", "(<campo> a preencher)"],
    ]
    fim = d.tabela(s, 6.9, 1.5, [1.4, 1.95, 2.53], linhas, pt=9.2, altura_max=3.45, mono=(1,), minimo=7.6)
    d.codigo(s, 6.9, fim + 0.15, 5.88, 6.42 - fim - 0.15, """
GET /api/documentos/pecas
[{"tipo":"PETICAO_INICIAL","rotulo":"Petição inicial",
  "campos":[{"nome":"fatos","rotulo":"Dos Fatos",
             "orientacao":"Narrativa dos fatos",
             "padrao":"(fatos a preencher)"}, ...]},
 {"tipo":"CONTESTACAO", ...}, {"tipo":"PROCURACAO", ...}]
""", titulo="A mesma declaração, pela API (resposta real, abreviada)", pt=9.8)
    x = _arquivos(d, s, [JAVA + "domain/documento/CampoDaPeca.java", RECURSOS + "templates/documentos.html"])
    _nota(d, s, x, 3.2, "Teste: `CamposDasPecasTest` (7 casos).")
    x = 8.95
    x += d.ver(s, x, 6.57, "antes e depois", "p2-campos") + 0.1
    d.ver(s, x, 6.57, "modelos cadastrados", "p4-modelos")


# ----------------------------------------------------------------------------- modelos (Interpreter)
def modelos(d):
    s = d.slide("p4-modelos", S, "Modelos cadastrados: a linguagem {{campo}} (Interpreter)",
                fala="Além das três peças que vêm no código, o chefe pode cadastrar modelos. O modelo é um "
                     "texto com marcadores entre chaves duplas. Na construção, o texto é analisado uma única "
                     "vez e vira uma lista de termos: literais e referências a campo. Para gerar, cada termo "
                     "devolve o seu texto. Cinco nomes são reservados e vêm sempre dos autos: processo, "
                     "cliente, comarca, advogado e OAB. Qualquer outro nome vira um campo pedido na tela, como "
                     "na captura de baixo. E repare: o modelo define só corpo e pedidos. O esqueleto continua "
                     "sendo o do Template Method, então modelo cadastrado não consegue produzir peça fora do "
                     "padrão.")
    d.codigo(s, 0.55, 1.5, 6.05, 1.3, """
DOS FATOS
{{cliente}} celebrou contrato de locação do imóvel situado em
{{enderecoImovel}}, na comarca de {{comarca}}.
O locatário deixou de pagar os aluguéis, acumulando {{valorDivida}}.
""", titulo="modelo_documento.corpo · COBRANCA_ALUGUEL (carga inicial)", pt=9.6,
             destaque=("{{cliente}}", "{{enderecoImovel}}", "{{comarca}}", "{{valorDivida}}"))

    d.texto(s, 0.55, 2.9, 6.05, 0.26, "`TextoModelo` analisa uma vez e guarda os termos, na ordem:", pt=9.8,
            cor_texto=TINTA)
    termos = [
        ("\"DOS FATOS↵\"", "L"), ("cliente", "A"), ("\" celebrou … situado em↵\"", "L"), ("enderecoImovel", "F"),
        ("\", na comarca de \"", "L"), ("comarca", "A"), ("\".↵O locatário … acumulando \"", "L"),
        ("valorDivida", "F"), ("\".\"", "L"),
    ]
    estilo = {"L": (CINZA_CLARO, TINTA), "A": (AZUL_FUNDO, AZUL), "F": (AMBAR_FUNDO, AMBAR)}
    x, y = 0.55, 3.2
    for rotulo, tipo in termos:
        w = largura_pt(rotulo, 8.2, "Consolas") / 72.0 + 0.24
        if x + w > 6.6:
            x, y = 0.55, y + 0.33
        d.chip(s, x, y, rotulo, pt=8.2, preenchimento=estilo[tipo][0], cor_texto=estilo[tipo][1], largura=w)
        x += w + 0.07
    y += 0.36
    lx = 0.55
    for fundo, cor_nome, nome in ((CINZA_CLARO, CINZA, "Literal"),
                                  (AZUL_FUNDO, AZUL, "ReferenciaCampo reservada: vem dos autos"),
                                  (AMBAR_FUNDO, AMBAR, "ReferenciaCampo livre: pedida na tela")):
        d.caixa(s, lx, y + 0.04, 0.22, 0.16, preenchimento=fundo, borda=None, raio=0.04)
        d.texto(s, lx + 0.28, y, 2.9, 0.24, nome, pt=8.4, cor_texto=cor_nome, negrito=True)
        lx += 0.34 + largura_pt(nome, 8.4, negrito=True) / 72.0 + 0.16
    y += 0.34
    d.caixa(s, 0.55, y, 6.05, 0.6,
            ["`interpretar(ContextoTexto)` →  \"Construtora Alfa Ltda. celebrou contrato de locação do imóvel "
             "situado em Rua da Aurora, 120, Boa Vista, na comarca de Recife.\""],
            pt=9.2, preenchimento=VERDE_FUNDO, borda=None, cor_texto=TINTA, alinhamento="esquerda", margem=0.14,
            minimo=7.8)
    y += 0.72
    lx, ly, lw, lh = d.imagem(s, os.path.join(PRINTS, "13-gerar-por-modelo.png"), 0.55, y, 6.05, 6.12 - y,
                              recorte=(0.2, 0.41, 0.985, 0.845), alinhar="topo")
    d.texto(s, 0.55, ly + lh + 0.06, 6.05, 0.22,
            "Captura real: ao escolher o modelo, a tela pede só os dois campos livres dele.", pt=8.6, cor_texto=CINZA)

    cartoes = [
        (VERDE, "Análise uma única vez",
         "`TextoModelo` (Value Object) quebra o texto em `Literal` e `ReferenciaCampo` no construtor. O texto "
         "original fica guardado para o cadastro."),
        (AZUL, "Nomes reservados vêm dos autos",
         "`processo`, `cliente`, `comarca`, `advogado` e `oab` são gravados por último no `ContextoTexto`: o que "
         "o usuário digitar com esses nomes é ignorado."),
        (AMBAR, "Campo sem valor não quebra a geração",
         "`ReferenciaCampo.interpretar` devolve `(campo a preencher)`: a lacuna aparece na peça, como nas "
         "peças compiladas."),
        (TINTA_CLARA, "Continua sendo Template Method",
         "`GeradorPorModelo extends GeradorDocumento`: o modelo preenche só `corpo` e `pedidos`. O campo "
         "`endereca_ao_juizo` decide endereçamento, qualificação e assinatura."),
    ]
    y = 1.5
    for cor_faixa, titulo, texto in cartoes:
        d.caixa(s, 6.85, y, 5.93, 1.13, preenchimento=BRANCO, borda=BORDA, raio=0.05)
        d.caixa(s, 6.85, y + 0.1, 0.07, 0.93, preenchimento=cor_faixa, borda=None, raio=0)
        d.texto(s, 7.08, y + 0.07, 5.55, 0.3, titulo, pt=11.5, negrito=True, cor_texto=cor_faixa)
        d.texto(s, 7.08, y + 0.4, 5.55, 0.7, texto, pt=10, cor_texto=TINTA, minimo=8)
        y += 1.23
    x = _arquivos(d, s, [JAVA + "domain/modelo/TextoModelo.java", JAVA + "domain/modelo/GeradorPorModelo.java",
                         JAVA + "domain/modelo/ContextoTexto.java"])
    _nota(d, s, x, 4.4, "Testes: `ModeloDeDocumentoTest` (11), `cadastro_de_modelos.feature` (8).")
    d.ver(s, 11.05, 6.57, "o fluxo completo", "p4-fluxo")


# ----------------------------------------------------------------------------- fluxo (diagrama de sequencia)
def fluxo(d):
    s = d.slide("p4-fluxo", S, "Gerar uma peça: do clique à tabela (diagrama de sequência)",
                fala="Este é o fluxo completo, em sequência. A advogada envia o formulário. O controller não "
                     "decide nada: monta o comando, e a OAB e o nome vêm da sessão, nunca do formulário. O "
                     "serviço carrega o processo e pergunta à política de leitura se essa OAB pode ler os "
                     "autos. Se o processo é sigiloso e ela não pode, a geração para aqui, com acesso negado, e "
                     "só a tentativa fica na auditoria. Se pode, o serviço escolhe o gerador, que devolve o "
                     "texto. Aí vêm as duas gravações: a peça na tabela documento e a versão um na tabela de "
                     "versões. Por fim o observador avisa o responsável. Tudo isso é uma transação só.")
    participantes = [
        ("Advogada\n(navegador)", BRANCO, TINTA),
        ("DocumentoWeb\nController", AZUL_FUNDO, AZUL),
        ("GerarDocumento\nService", VERDE_FUNDO, VERDE),
        ("Processo\nRepositorio", VERDE_FUNDO, VERDE),
        ("PoliticaDeLeitura\nDosAutos", DOMINIO, TINTA),
        ("GeradorDocumento", DOMINIO, TINTA),
        ("Documento e Versao\nRepositorio", VERDE_FUNDO, VERDE),
        ("Observador\nProcesso", DOMINIO, TINTA),
    ]
    w, passo = 1.38, 1.55
    centros = [0.55 + w / 2 + i * passo for i in range(len(participantes))]
    topo, base = 2.05, 5.86
    for (nome, fundo, cor_nome), cx in zip(participantes, centros):
        d.linha(s, cx, topo, cx, base, cor_linha="B6BCC6", espessura=1, tracejada=True)
    for (nome, fundo, cor_nome), cx in zip(participantes, centros):
        d.caixa(s, cx - w / 2, 1.5, w, 0.55, nome, pt=8.8, preenchimento=fundo, borda=BORDA if fundo == BRANCO else None,
                cor_texto=cor_nome, negrito=True, fonte="Consolas", minimo=7, margem=0.04)
    # barra de ativacao do caso de uso: a transacao
    d.caixa(s, centros[2] - 0.07, 2.84, 0.14, 2.75, preenchimento=VERDE, borda=None, raio=0)

    def mensagem(numero, de, para, y, rotulo, tracejada=False, largura=None, cor_linha=TINTA, centro=None):
        x1, x2 = centros[de], centros[para]
        folga = 0.07 if de == 2 or para == 2 else 0.0
        if x2 > x1:
            xa, xb = x1 + (folga if de == 2 else 0), x2 - (folga if para == 2 else 0)
        else:
            xa, xb = x1 - (folga if de == 2 else 0), x2 + (folga if para == 2 else 0)
        texto = ("%d  " % numero if numero else "") + rotulo
        lw = largura or (largura_pt(texto, 8.6, "Consolas") / 72.0 + 0.2)
        meio = centro if centro is not None else (xa + xb) / 2
        d.caixa(s, meio - lw / 2, y - 0.27, lw, 0.24, texto, pt=8.6, preenchimento=PAPEL, borda=None,
                cor_texto=cor_linha, fonte="Consolas", raio=0, margem=0.02, minimo=7)
        d.linha(s, xa, y, xb, y, cor_linha=cor_linha, espessura=1.4, seta=True, tracejada=tracejada)

    mensagem(1, 0, 1, 2.45, "POST /painel/documentos", centro=centros[0] + 0.95)
    mensagem(2, 1, 2, 2.9, "GerarDocumento.Comando", centro=centros[1] + 0.95)
    mensagem(3, 2, 3, 3.35, "porNumero(numero)", centro=centros[2] + 0.95)
    mensagem(4, 2, 4, 3.8, "podeLerProcesso(processo, OAB)?", centro=centros[3])
    mensagem(5, 2, 5, 4.25, "escolherGerador → gerar(DadosDocumento)", centro=centros[4] - 0.1)
    mensagem(6, 2, 6, 4.7, "salvar(peça) · registrar(versão 1, GERACAO)", centro=centros[4] + 0.55)
    mensagem(7, 2, 7, 5.15, "notificar(EventoProcesso.DocumentoGerado)", centro=centros[5])
    mensagem(8, 2, 1, 5.6, "DocumentoGerado", tracejada=True, cor_linha=CINZA, centro=centros[1] + 0.74)
    mensagem(9, 1, 0, 5.6, "prévia + mensagem", tracejada=True, cor_linha=CINZA)

    # o que cada passo devolve ou grava
    d.texto(s, centros[3] + 0.1, 3.14, 1.3, 0.22, "⇒ Processo", pt=8.4, cor_texto=CINZA, fonte="Consolas")
    d.texto(s, centros[5] + 0.1, 4.04, 1.5, 0.22, "⇒ String (o texto)", pt=8.4, cor_texto=CINZA, fonte="Consolas")
    d.caixa(s, centros[6] + 0.12, 4.56, 2.1, 0.28, "→ `documento` · `documento_versao`", pt=8.4, preenchimento=AMBAR_FUNDO,
            borda=None, cor_texto=AMBAR, raio=0.5, minimo=7, margem=0.04)
    d.caixa(s, centros[6] - 0.62, 5.24, 2.84, 0.28, "→ painel · outbox de e-mail · `notificacao`", pt=8.4,
            preenchimento=AMBAR_FUNDO, borda=None, cor_texto=AMBAR, raio=0.5, minimo=7, margem=0.04)
    # desvio: sigilo
    d.caixa(s, centros[4] + 0.16, 3.5, 5.18, 0.5,
            ["**não pode** (sigiloso e OAB sem acesso) → `AcessoNegadoException`: nada é gerado; só "
             "`GERACAO_NEGADA` vai para `auditoria_acesso`. Tela: mensagem · API: 403"],
            pt=8.4, preenchimento=VERMELHO_FUNDO, borda=VERMELHO, cor_texto=VERMELHO, alinhamento="esquerda",
            margem=0.1, minimo=7.2, espessura=0.8)

    d.caixa(s, 0.55, 5.98, 12.23, 0.46,
            "A barra verde é **uma transação** (`@Transactional` em `GerarDocumentoService.executar`): se um passo "
            "falha, não fica peça sem versão nem versão sem peça.",
            pt=10, preenchimento=AZUL_FUNDO, borda=None, cor_texto=TINTA, alinhamento="esquerda", margem=0.18,
            minimo=8.5)
    x = _arquivos(d, s, [JAVA + "application/usecase/documento/GerarDocumentoService.java",
                         JAVA + "presentation/web/DocumentoWebController.java"])
    x = 8.2
    x += d.ver(s, x, 6.57, "origem de cada dado", "p4-origem") + 0.1
    x += d.ver(s, x, 6.57, "o código", "p4-codigo") + 0.1
    d.ver(s, x, 6.57, "sigilo", "p4-sigilo")


# ----------------------------------------------------------------------------- origem dos dados + caso real
def origem(d):
    s = d.slide("p4-origem", S, "De onde vem cada dado da peça — e um caso real",
                fala="Agora a origem de cada dado, que é o que mais interessa numa pergunta de banca. O número "
                     "do processo, o cliente e a comarca vêm do processo, lido no banco. Quem assina a peça é o "
                     "advogado responsável pelo processo. O sigilo é herdado do processo. Os campos livres vêm "
                     "do formulário. O corpo e os pedidos, quando há modelo, vêm da tabela de modelos. E quem "
                     "gerou vem da sessão: nada que identifica o autor vem do formulário. À direita, o caso "
                     "real que eu executei: a Ana gerou uma petição inicial no processo da Construtora Alfa. "
                     "Entraram os dados dos autos e quatro campos; saíram uma linha em documento, uma em "
                     "versão, um aviso e um arquivo para download.")
    linhas = [
        ["Informação usada na peça", "De onde vem"],
        ["Número do processo, cliente e comarca", "`Processo` (tabela `processo`), por `ProcessoRepositorio.porNumero`"],
        ["Advogado que assina (nome e OAB)", "`Processo.getResponsavel()`"],
        ["Segredo de justiça da peça", "`Processo.isSegredoJustica()`: a peça herda"],
        ["OABs habilitadas a ler a peça", "o responsável pelo processo + a OAB de quem gerou"],
        ["Campos livres", "formulário (`campo_<nome>`) ou JSON (`campos`)"],
        ["Corpo e pedidos, quando há modelo", "tabela `modelo_documento`, por `ModeloRepositorio.porCodigo`"],
        ["Quem gerou (OAB e nome)", "`UsuarioLogado`, da sessão HTTP"],
        ["Data da geração e hora da versão", "`Relogio.hoje()` e `Relogio.agora()`"],
    ]
    fim = d.tabela(s, 0.55, 1.5, [2.3, 3.4], linhas, pt=9.6, altura_max=4.0, minimo=8)
    d.caixa(s, 0.55, fim + 0.14, 5.7, 6.42 - fim - 0.14,
            ["**Nada que identifica o autor vem do formulário.** A OAB e o nome saem da sessão; o advogado que "
             "assina sai do processo. Um corpo de requisição forjado não muda quem gerou a peça."],
            pt=10, preenchimento=VERDE_FUNDO, borda=None, cor_texto=VERDE, alinhamento="esquerda", margem=0.18,
            minimo=8.5)

    d.texto(s, 6.5, 1.5, 6.28, 0.3, "Caso real, executado em 02/12/2026 com a carga de exemplo", pt=12, negrito=True,
            cor_texto=TINTA_CLARA)
    blocos = [
        ("ORIGEM", AZUL, AZUL_FUNDO, [
            "**Sessão**: Ana Beatriz Souza, OAB PE12345",
            "**Processo** `0001234-56.2026.8.17.0001`: cliente Construtora Alfa Ltda., comarca de Recife, responsável: a própria Ana",
            "**Formulário**: Petição inicial, sem modelo; `fatos`, `fundamentos`, `valorCausa` = R$ 50.000,00 e `pedidoPrincipal`",
        ], 1.42),
        ("PROCESSAMENTO", TINTA, DOMINIO, [
            "Processo público: a política de leitura libera.",
            "`escolherGerador` → `PeticaoInicial` (peça compilada).",
            "`gerar(DadosDocumento)` → texto de 26 linhas.",
        ], 0.98),
        ("DESTINO", AMBAR, AMBAR_FUNDO, [
            "`documento` #2: tipo PETICAO_INICIAL, status RASCUNHO, gerado_por_oab PE12345, versao_atual 1, campos_geracao com os 4 campos",
            "`documento_versao`: numero 1, origem GERACAO, \"Gerada pela peça compilada (Petição inicial)\"",
            "Aviso \"Documento gerado - processo 0001234-56…\" ao responsável",
            "Download: `peticao_inicial-0001234-56-2026-8-17-0001.txt`",
        ], 1.86),
    ]
    y = 1.88
    for i, (rotulo, cor_nome, fundo, itens, h) in enumerate(blocos):
        d.caixa(s, 6.5, y, 6.28, h, preenchimento=fundo, borda=None, raio=0.06)
        d.caixa(s, 6.62, y + 0.12, 1.38, 0.26, rotulo, pt=8.6, preenchimento=cor_nome, borda=None, cor_texto=BRANCO,
                negrito=True, raio=0.5)
        d.texto(s, 8.12, y + 0.08, 4.56, h - 0.14, itens, pt=10, cor_texto=TINTA, marcador=True, entre=0.16,
                minimo=7.8)
        if i < len(blocos) - 1:
            d.seta(s, 7.3, y + h + 0.01, 7.3, y + h + 0.13, cor_linha=TINTA, espessura=1.8)
        y += h + 0.14
    x = _arquivos(d, s, [JAVA + "application/port/in/DocumentosUseCases.java"])
    _nota(d, s, x, 5.6, "O comando do caso de uso: `DocumentosUseCases.GerarDocumento.Comando`.")
    d.ver(s, 10.6, 6.57, "ver a peça gerada", "p4-resultado")


# ----------------------------------------------------------------------------- resultado na tela
def resultado(d):
    s = d.slide("p4-resultado", S, "O resultado: a peça na tela e o arquivo baixado",
                fala="Este é o resultado na tela, captura real. A mensagem confirma: peça número dois gerada "
                     "como rascunho. O texto segue o esqueleto: o cabeçalho com o número do processo, o "
                     "endereçamento ao juiz da comarca, a qualificação com o cliente, os fatos e o direito que "
                     "a Ana digitou, o valor da causa, os pedidos e a assinatura com o nome e a OAB dela. À "
                     "direita, de onde veio cada trecho. E embaixo, a resposta real do download: o tipo de "
                     "conteúdo é texto puro com charset UTF-8, e o nome do arquivo vem do método nomeArquivo do "
                     "agregado. Antes desta revisão o charset não era declarado, e um cliente HTTP podia "
                     "mostrar os acentos trocados.")
    lx, ly, lw, lh = d.imagem(s, os.path.join(PRINTS, "09-peca-gerada.png"), 0.55, 1.5, 5.95, 4.9,
                              recorte=(0.2, 0.505, 0.985, 0.938), alinhar="topo")
    d.texto(s, 0.55, ly + lh + 0.07, 5.95, 0.26, "Captura real da peça #2 (tela `documentos.html`).", pt=9,
            cor_texto=CINZA)

    d.texto(s, 6.75, 1.5, 6.03, 0.3, "De onde veio cada trecho do texto", pt=12, negrito=True, cor_texto=TINTA_CLARA)
    trechos = [
        (TINTA, "PETIÇÃO INICIAL - PROCESSO N. …", "`cabecalho`: rótulo do `TipoDocumento` + número do processo"),
        (TINTA, "EXCELENTÍSSIMO … COMARCA DE RECIFE.", "`enderecamento`: comarca do `Processo`"),
        (TINTA, "Construtora Alfa Ltda., por seu advogado…", "`qualificacao`: cliente do `Processo`"),
        (AMBAR, "DOS FATOS · DO DIREITO · DO VALOR DA CAUSA", "`PeticaoInicial.corpo`: campos `fatos`, `fundamentos` e `valorCausa`"),
        (AMBAR, "DOS PEDIDOS  a) … d)", "`PeticaoInicial.pedidos`: campo `pedidoPrincipal` no item b"),
        (TINTA, "Ana Beatriz Souza · OAB PE12345", "`assinatura`: `Processo.getResponsavel()`"),
    ]
    y = 1.86
    for cor_faixa, trecho, fonte_dado in trechos:
        d.caixa(s, 6.75, y, 6.03, 0.44, preenchimento=BRANCO, borda=BORDA, raio=0.04)
        d.caixa(s, 6.75, y + 0.05, 0.06, 0.34, preenchimento=cor_faixa, borda=None, raio=0)
        d.texto(s, 6.9, y + 0.02, 2.5, 0.4, trecho, pt=8.4, negrito=True, cor_texto=TINTA, fonte="Consolas",
                ancora="meio", minimo=6.8)
        d.texto(s, 9.45, y + 0.02, 3.25, 0.4, fonte_dado, pt=8.8, cor_texto=TINTA, ancora="meio", minimo=7.3)
        y += 0.48
    d.texto(s, 6.75, y, 6.03, 0.22, "azul-escuro: dado dos autos   ·   âmbar: campo livre digitado", pt=8.4,
            cor_texto=CINZA)
    d.codigo(s, 6.75, y + 0.28, 6.03, 6.42 - y - 0.28, """
GET /api/documentos/2          (sessão da Ana)
200
Content-Type: text/plain;charset=UTF-8
Content-Disposition: attachment;
    filename="peticao_inicial-0001234-56-2026-8-17-0001.txt"
""", titulo="O download (resposta real)", pt=9.6, destaque=("charset=UTF-8",))
    x = _arquivos(d, s, [JAVA + "domain/documento/PeticaoInicial.java"])
    _nota(d, s, x, 4.4, "Teste: `GeracaoDePecasHttpTest.gerarEBaixar`.")
    d.ver(s, 10.7, 6.57, "o caso de uso", "p4-codigo")


# ----------------------------------------------------------------------------- o caso de uso no codigo
def codigo(d):
    s = d.slide("p4-codigo", S, "O caso de uso no código: GerarDocumentoService.executar",
                fala="Este é o método que orquestra a geração, quase inteiro. Sete passos, na ordem em que "
                     "aparecem. Carrega o processo. Exige a leitura dos autos, que é a checagem de sigilo que "
                     "eu acrescentei. Escolhe o gerador: modelo cadastrado tem precedência sobre a peça "
                     "compilada. Gera o texto. Monta as OABs habilitadas: o responsável e quem gerou. Salva a "
                     "peça. Registra a versão um. E notifica. Repare no que não está aqui: não há regra de "
                     "texto, que é do domínio; não há SQL, que é do adaptador; e não há HTTP. O serviço só "
                     "coordena. O tipo da peça vem do gerador, não do comando: quem usa modelo produz a peça "
                     "que o modelo declara.")
    d.codigo(s, 0.55, 1.5, 7.55, 4.92, """
@Override
@Transactional
public DocumentoGerado executar(GerarDocumento.Comando comando) {
    NumeroCnj numero = NumeroCnj.de(comando.numeroProcesso());
    Processo processo = carregarProcesso(numero);                    // 1
    exigirLeituraDosAutos(processo, comando);                        // 2

    String codigoModelo = vazioComoNulo(comando.codigoModelo());
    GeradorDocumento gerador = escolherGerador(codigoModelo, comando.tipo());   // 3
    Map<String, String> campos = comando.campos() == null ? Map.of() : comando.campos();
    String conteudo = gerador.gerar(dadosDo(processo, campos));      // 4

    String oabSolicitante = vazioComoNulo(comando.oabSolicitante());
    Set<String> habilitadas = new LinkedHashSet<>();
    habilitadas.add(processo.getResponsavel().oab());
    if (oabSolicitante != null) habilitadas.add(oabSolicitante);

    TipoDocumento tipo = gerador.tipo();
    DocumentoGerado documento = documentos.salvar(new DocumentoGerado(   // 5
            null, numero, tipo, conteudo, relogio.hoje(),
            oabSolicitante == null ? processo.getResponsavel().oab() : oabSolicitante,
            processo.isSegredoJustica(), habilitadas, /* modelo */ ..., campos, 1));

    versoes.registrar(new VersaoDocumento(null, documento.getId(), 1,    // 6
            documento.getConteudo(), OrigemVersao.GERACAO, ...));
    observador.notificar(new EventoProcesso.DocumentoGerado(         // 7
            numero.valor(), processo.getResponsavel(), tipo.rotulo()));
    return documento;
}
""", titulo="application/usecase/documento/GerarDocumentoService.java (trecho; \"...\" marca o que foi abreviado)", pt=9.4,
             destaque=("exigirLeituraDosAutos", "escolherGerador", "gerador.gerar", "documentos.salvar",
                       "versoes.registrar", "observador.notificar", "carregarProcesso"))
    passos = [
        ("1", "Carrega o processo", "`ProcessoRepositorio.porNumero`; inexistente → 404."),
        ("2", "Confere o sigilo", "`PoliticaDeLeituraDosAutos.podeLerProcesso`; recusa auditada."),
        ("3", "Escolhe o gerador", "modelo cadastrado tem precedência; sem modelo, a peça compilada do tipo."),
        ("4", "Gera o texto", "domínio puro: `GeradorDocumento.gerar` devolve a `String`."),
        ("5", "Salva a peça", "`DocumentoRepositorio.salvar` → tabela `documento`."),
        ("6", "Registra a versão 1", "`VersaoDocumentoRepositorio.registrar` → `documento_versao`."),
        ("7", "Avisa o responsável", "`ObservadorProcesso.notificar` → painel, outbox e `notificacao`."),
    ]
    y = 1.5
    for numero, titulo, detalhe in passos:
        d.caixa(s, 8.3, y, 4.48, 0.64, preenchimento=BRANCO, borda=BORDA, raio=0.05)
        d.caixa(s, 8.4, y + 0.17, 0.3, 0.3, numero, pt=9.5, preenchimento=VERDE, borda=None, cor_texto=BRANCO,
                negrito=True, raio=0.5)
        d.texto(s, 8.8, y + 0.04, 3.9, 0.24, titulo, pt=10, negrito=True)
        d.texto(s, 8.8, y + 0.28, 3.9, 0.34, detalhe, pt=8.5, cor_texto=CINZA, minimo=7.2)
        y += 0.705
    x = _arquivos(d, s, [JAVA + "application/usecase/documento/GerarDocumentoService.java",
                         JAVA + "application/port/out/DocumentoRepositorio.java"])
    _nota(d, s, x, 4.6, "O serviço coordena: sem regra de texto, sem SQL, sem HTTP.")
    d.ver(s, 10.9, 6.57, "segredo de justiça", "p4-sigilo")


# ----------------------------------------------------------------------------- segredo de justica
def sigilo(d):
    s = d.slide("p4-sigilo", S, "Segredo de justiça: quem gera, quem lê e quem altera",
                fala="O segredo de justiça é a regra mais sensível desta parte. Ela vale em três momentos. Na "
                     "geração: em processo sigiloso, só gera quem pode ler os autos, que é o responsável ou "
                     "quem recebeu acesso do chefe. Na leitura: toda leitura passa pelo Proxy, e toda "
                     "tentativa, permitida ou negada, vai para a auditoria. E na alteração: quem não pode ler "
                     "não pode editar, regenerar, restaurar nem excluir. A checagem na geração foi a falha "
                     "mais séria que eu encontrei: antes, qualquer advogado gerava uma peça num processo "
                     "sigiloso e, por ter gerado, entrava na lista de habilitados. Era um atalho para se "
                     "habilitar sem passar pelo chefe. As capturas mostram a recusa na tela e na auditoria.")
    momentos = [
        ("GERAR", VERDE, "`PoliticaDeLeituraDosAutos.podeLerProcesso`",
         "Só o responsável pelo processo ou a OAB com acesso ativo. Recusa: `AcessoNegadoException` e evento "
         "`GERACAO_NEGADA`."),
        ("LER", AZUL, "`DocumentoProxy` → `PoliticaDeLeituraDosAutos.podeLer`",
         "OAB habilitada na peça **ou** acesso ativo ao processo. Toda tentativa vira linha em `auditoria_acesso`."),
        ("ALTERAR", AMBAR, "`PoliticaDeLeituraDosAutos.exigirLeitura`",
         "Editar, regenerar, restaurar e excluir exigem poder ler. Chefe sem OAB habilitada também é barrado."),
    ]
    x = 0.55
    for rotulo, cor_faixa, onde_esta, regra in momentos:
        d.caixa(s, x, 1.5, 3.93, 1.4, preenchimento=BRANCO, borda=BORDA, raio=0.06)
        d.caixa(s, x, 1.5, 3.93, 0.08, preenchimento=cor_faixa, borda=None, raio=0)
        d.caixa(s, x + 0.15, 1.66, 0.95, 0.27, rotulo, pt=9, preenchimento=cor_faixa, borda=None, cor_texto=BRANCO,
                negrito=True, raio=0.5)
        d.texto(s, x + 1.2, 1.66, 2.6, 0.27, onde_esta, pt=8.4, cor_texto=TINTA, minimo=6.8, ancora="meio")
        d.texto(s, x + 0.15, 2.02, 3.65, 0.82, regra, pt=9.8, cor_texto=TINTA, minimo=8)
        x += 4.15

    d.cartao(s, 0.55, 3.05, 4.55, 3.37, faixa=VERMELHO)
    d.texto(s, 0.8, 3.13, 4.2, 0.3, "A falha encontrada e corrigida", pt=12, negrito=True, cor_texto=VERMELHO)
    d.texto(s, 0.8, 3.48, 4.2, 2.9, [
        "**Antes**: a geração não conferia o acesso. Qualquer OAB gerava peça em processo sigiloso e, por ter "
        "gerado, passava a constar como habilitada nela.",
        "**Como foi achada**: teste por HTTP na aplicação no ar, com a Ana gerando no processo do Bruno.",
        "**Depois**: `GerarDocumentoService.exigirLeituraDosAutos`. A recusa é 403 na API e mensagem na tela.",
        "**Regra de origem**: `visita-guiada.md` já dizia que outra OAB \"precisa ser habilitada pelo chefe\". "
        "Nenhuma regra jurídica nova foi criada.",
    ], pt=9.6, marcador=True, entre=0.26, minimo=8)

    lx, ly, lw, lh = d.imagem(s, os.path.join(PRINTS, "14-sigilo-geracao-negada.png"), 5.3, 3.08, 7.48, 0.52,
                              recorte=(0.2, 0.135, 0.985, 0.272), alinhar="topo")
    d.texto(s, 5.3, ly + lh + 0.05, 7.48, 0.22, "1 · Na tela de geração: Ana (OAB PE12345) tenta gerar no processo sigiloso do Bruno.",
            pt=8.6, cor_texto=CINZA)
    y2 = ly + lh + 0.36
    lx, ly, lw, lh = d.imagem(s, os.path.join(PRINTS, "16-auditoria-geracao-negada.png"), 5.3, y2, 7.48, 0.88,
                              recorte=(0.2, 0.155, 0.985, 0.305), alinhar="topo")
    y3 = ly + lh + 0.1
    lx, ly, lw, lh = d.imagem(s, os.path.join(PRINTS, "16-auditoria-geracao-negada.png"), 5.3, y3, 7.48, 6.12 - y3,
                              recorte=(0.2, 0.495, 0.985, 0.725), alinhar="topo")
    d.texto(s, 5.3, ly + lh + 0.05, 7.48, 0.22,
            "2 · Na auditoria de acesso, vista pelo chefe: evento, OAB, resultado \"Negado\" e o motivo.", pt=8.6,
            cor_texto=CINZA)
    x = _arquivos(d, s, [JAVA + "domain/compartilhado/PoliticaDeLeituraDosAutos.java",
                         JAVA + "domain/compartilhado/ProxyDeAcesso.java"])
    _nota(d, s, x, 5.0, "Testes: `LeituraDosAutosDoProcessoTest` (5), `GeracaoDePecasHttpTest.sigiloNaGeracao`.", pt=9)
    d.ver(s, 10.95, 6.57, "texto versionado", "p4-versoes")


# ----------------------------------------------------------------------------- texto versionado
def versoes(d):
    s = d.slide("p4-versoes", S, "Texto versionado: cada mudança grava a peça inteira",
                fala="Depois de gerada, a peça pode mudar, e nada se perde. Editar grava uma versão nova. "
                     "Regenerar chama o mesmo gerador com os campos corrigidos: quem corrige só o valor da "
                     "causa não redigita o resto. Restaurar não volta no tempo: copia o texto antigo como uma "
                     "versão nova, então o histórico só cresce. E comparar mostra a diferença linha a linha. "
                     "Na captura, a mesma peça de antes: versão um da geração, versão dois de uma edição e "
                     "versão três de uma regeneração que trocou o valor da causa. Quem decide se o texto ainda "
                     "pode mudar é o estado da peça: rascunho e rejeitada podem; em revisão, aprovada e "
                     "protocolada não.")
    linhas = [
        ["Operação", "Caso de uso", "O que acontece", "Origem da versão"],
        ["Editar", "EdicaoDocumentoService", "`DocumentoGerado.editar`: texto novo, versão + 1", "EDICAO"],
        ["Regenerar", "GerarDocumentoService", "mesmo gerador; campos novos mesclados sobre os guardados", "REGENERACAO"],
        ["Restaurar", "EdicaoDocumentoService", "texto de versão anterior vira versão nova", "RESTAURACAO"],
        ["Comparar", "VersoesDocumentoService", "`ComparadorDeVersoes`: diferença linha a linha (LCS)", "—"],
        ["Excluir", "EdicaoDocumentoService", "só rascunho nunca revisado, por quem gerou ou pelo chefe; fica `EXCLUSAO_PECA` na auditoria", "—"],
    ]
    fim = d.tabela(s, 0.55, 1.5, [1.0, 2.05, 2.75, 1.2], linhas, pt=8.9, altura_max=2.75, mono=(1, 3), minimo=7.4)
    d.cartao(s, 0.55, fim + 0.15, 7.0, 6.42 - fim - 0.15, faixa=AZUL)
    d.texto(s, 0.8, fim + 0.22, 6.6, 0.28, "As regras, todas no agregado `DocumentoGerado`", pt=11.5, negrito=True,
            cor_texto=AZUL)
    d.texto(s, 0.8, fim + 0.52, 6.65, 6.42 - fim - 0.6, [
        "**O estado decide**: `StatusDocumento.editar` aceita em rascunho e rejeitada; recusa em revisão, aprovada e protocolada.",
        "**Texto igual não vira versão**: \"o texto não mudou: nada a salvar\".",
        "**O histórico só cresce**: restaurar a v1 cria a v4 com o texto da v1.",
        "**A tela pergunta ao agregado**: `admiteEdicao()` e `podeSerExcluidoPor(oab, chefe)`.",
    ], pt=10.4, marcador=True, entre=0.3, minimo=8)

    lx, ly, lw, lh = d.imagem(s, os.path.join(PRINTS, "10-versoes-do-texto.png"), 7.75, 1.5, 5.03, 2.3,
                              recorte=(0.2, 0.03, 0.985, 0.97), alinhar="topo")
    d.texto(s, 7.75, ly + lh + 0.06, 5.03, 0.22, "Versões da peça #2: geração, edição e regeneração.", pt=8.6,
            cor_texto=CINZA)
    y2 = ly + lh + 0.34
    lx, ly, lw, lh = d.imagem(s, os.path.join(PRINTS, "12-comparacao-versoes.png"), 7.75, y2, 5.03, 6.16 - y2,
                              recorte=(0.2, 0.02, 0.985, 0.62), alinhar="topo")
    d.texto(s, 7.75, ly + lh + 0.06, 5.03, 0.22, "Comparação v1 → v3: o valor da causa mudou.", pt=8.6, cor_texto=CINZA)
    x = _arquivos(d, s, [JAVA + "application/usecase/documento/EdicaoDocumentoService.java",
                         JAVA + "domain/documento/ComparadorDeVersoes.java"])
    _nota(d, s, x, 4.4, "Testes: `VersoesDaPecaTest` (7), `versoes_da_peca.feature` (6).")
    d.ver(s, 11.3, 6.57, "as tabelas", "p4-persistencia")


# ----------------------------------------------------------------------------- persistencia
def persistencia(d):
    s = d.slide("p4-persistencia", S, "Onde os dados da peça ficam: quatro tabelas",
                fala="Na persistência, quatro tabelas. A tabela documento guarda a peça e o texto atual. A "
                     "tabela de versões guarda o texto inteiro de cada versão. A tabela de modelos guarda o "
                     "corpo e os pedidos com os marcadores. E a auditoria de acesso guarda as leituras, a "
                     "exclusão de rascunho e a geração negada. Três colunas da tabela documento guardam "
                     "estruturas em texto: as OABs habilitadas, o histórico de aprovação e os campos usados na "
                     "geração. O formato dessas três colunas está num lugar só, o DocumentoMapper, com teste de "
                     "ida e volta. Eu não criei nenhuma migração: o banco é o mesmo de antes.")
    tabelas = [
        ("documento", "V1 · V8", TINTA,
         ["numero_processo · tipo", "conteudo  (texto atual)", "gerado_em · gerado_por_oab", "segredo_justica",
          "oabs_habilitadas", "status · historico", "modelo_codigo", "campos_geracao", "versao_atual"]),
        ("documento_versao", "V8", VERDE,
         ["documento_id · numero", "conteudo  (texto inteiro)", "origem  (GERACAO | EDICAO |", "  REGENERACAO | RESTAURACAO)",
          "autor_oab · autor_nome", "criada_em", "resumo"]),
        ("modelo_documento", "V1", AZUL,
         ["codigo  (único)", "nome · tipo", "titulo  (opcional)", "corpo  (com {{campo}})", "pedidos  (com {{campo}})",
          "endereca_ao_juizo"]),
        ("auditoria_acesso", "V6", AMBAR,
         ["tipo_evento  (LEITURA |", "  EXCLUSAO_PECA | GERACAO_NEGADA …)", "numero_processo", "oab · usuario_nome",
          "quando", "resultado  (PERMITIDO | NEGADO)", "motivo"]),
    ]
    x = 0.55
    for nome, migracao, cor_topo, colunas in tabelas:
        d.caixa(s, x, 1.5, 2.9, 3.05, preenchimento=BRANCO, borda=BORDA, raio=0.05)
        d.caixa(s, x, 1.5, 2.9, 0.4, nome, pt=11.5, preenchimento=cor_topo, borda=None, cor_texto=BRANCO, negrito=True,
                raio=0, fonte="Consolas")
        d.texto(s, x + 0.12, 2.0, 2.66, 2.2, colunas, pt=9, cor_texto=TINTA, fonte="Consolas", entre=0.24, minimo=7)
        d.chip(s, x + 0.12, 4.2, "migração " + migracao, pt=8, preenchimento=CINZA_CLARO, cor_texto=CINZA, mono=False)
        x += 3.11

    etapas = [("DocumentoGerado", "agregado (domínio)", DOMINIO, TINTA),
              ("DocumentoRepositorio", "porta de saída", VERDE_FUNDO, VERDE),
              ("DocumentoRepositorioJpa", "adaptador", AMBAR_FUNDO, AMBAR),
              ("DocumentoMapper", "domínio ⇄ JPA", AMBAR_FUNDO, AMBAR),
              ("DocumentoEntity", "@Entity", AMBAR_FUNDO, AMBAR)]
    x = 0.55
    for i, (nome, papel, fundo, cor_nome) in enumerate(etapas):
        d.caixa(s, x, 4.72, 2.28, 0.72, preenchimento=fundo, borda=None, raio=0.06)
        d.texto(s, x + 0.06, 4.75, 2.16, 0.34, nome, pt=10, negrito=True, cor_texto=cor_nome, alinhamento="centro",
                fonte="Consolas", minimo=7.5)
        d.texto(s, x + 0.06, 5.09, 2.16, 0.28, papel, pt=8.8, cor_texto=TINTA, alinhamento="centro")
        if i < len(etapas) - 1:
            d.seta(s, x + 2.29, 5.08, x + 2.48, 5.08, cor_linha=TINTA, espessura=1.8)
        x += 2.4875
    d.texto(s, 0.55, 5.56, 12.2, 0.9, [
        "**Três colunas guardam estrutura em texto**, com o formato num lugar só (`DocumentoMapper`): `oabs_habilitadas` "
        "(separadas por vírgula), `historico` (campos por `|`, registros por `;`) e `campos_geracao` (`chave=valor`, por `&`).",
        "Valores com `&`, `=`, `;` ou acento são codificados (percent-encoding): `DocumentoMapperTest` prova a ida e a volta.",
    ], pt=9.6, cor_texto=TINTA, marcador=True, entre=0.18, minimo=8.2)
    x = _arquivos(d, s, [JAVA + "infrastructure/persistence/mapper/DocumentoMapper.java",
                         JAVA + "infrastructure/persistence/entity/DocumentoEntity.java",
                         RECURSOS + "db/migration/V8__versoes_das_pecas.sql"])
    d.ver(s, 11.2, 6.57, "quando falha", "p4-falhas")


# ----------------------------------------------------------------------------- falhas
def falhas(d):
    s = d.slide("p4-falhas", S, "Quando a geração falha: o que o usuário vê e o que fica gravado",
                fala="Para fechar a geração: o que acontece quando dá errado. Processo que não existe é "
                     "quatrocentos e quatro. Pedido sem tipo e sem modelo é quatrocentos, com uma mensagem que "
                     "diz o que fazer; antes desta revisão a mensagem era a peça null não tem gerador. Modelo "
                     "que não existe é quatrocentos e quatro. Processo sigiloso sem acesso é quatrocentos e "
                     "três. Em nenhum desses casos fica peça gravada, porque a transação é uma só. A única "
                     "coisa que fica é o registro da geração negada na auditoria, que roda numa transação "
                     "própria justamente para sobreviver à recusa. E campo em branco não é falha: a peça sai "
                     "com a lacuna visível.")
    linhas = [
        ["Falha", "Resposta da API", "Na tela", "Fica algo gravado?"],
        ["Processo inexistente", "404  processo não encontrado", "mensagem na página", "não"],
        ["Sem tipo e sem modelo", "400  informe o tipo da peça ou o código de um modelo cadastrado", "o formulário exige o tipo", "não"],
        ["Tipo sem gerador compilado (PECA_AVULSA) e sem modelo", "400", "mensagem na página", "não"],
        ["Modelo inexistente", "404  modelo não encontrado", "mensagem na página", "não"],
        ["Processo sigiloso e OAB sem acesso aos autos", "403", "mensagem na página", "só `GERACAO_NEGADA` em `auditoria_acesso`"],
        ["Campo livre em branco", "200: **não é falha**", "peça gerada", "sim: a peça, com a lacuna visível"],
    ]
    fim = d.tabela(s, 0.55, 1.5, [2.45, 2.5, 1.45, 1.6], linhas, pt=9, altura_max=3.5, minimo=7.6)
    d.cartao(s, 0.55, fim + 0.15, 8.0, 6.42 - fim - 0.15, faixa=AZUL)
    d.texto(s, 0.8, fim + 0.22, 7.6, 0.28, "Por que nada fica pela metade", pt=11.5, negrito=True, cor_texto=AZUL)
    d.texto(s, 0.8, fim + 0.52, 7.65, 6.42 - fim - 0.6, [
        "`GerarDocumentoService.executar` é uma transação: a recusa desfaz tudo o que já tinha sido gravado nela.",
        "A auditoria é a exceção, de propósito: o adaptador grava em transação própria (`REQUIRES_NEW`), para o "
        "registro sobreviver à recusa.",
        "API: `TratadorDeErrosRest` devolve sempre `{\"erro\": \"...\"}`. Tela: o controller captura a exceção de "
        "domínio e mostra a mensagem; nunca erro 500.",
    ], pt=10.2, marcador=True, entre=0.26, minimo=8)

    d.codigo(s, 8.75, 1.5, 4.03, 4.92, """
POST /api/documentos
  {"numeroProcesso":"9999999-99...",
   "tipo":"PROCURACAO"}
404 {"erro":"processo não encontrado:
     9999999-99.2026.8.17.0001"}

POST /api/documentos
  {"numeroProcesso":"0001234-56...",
   "campos":{}}
400 {"erro":"informe o tipo da peça
     ou o código de um modelo
     cadastrado"}

POST /api/documentos        (Ana)
  {"numeroProcesso":"0007654-32...",
   "tipo":"PROCURACAO"}
403 {"erro":"o processo
     0007654-32.2026.8.17.0002 está
     em segredo de justiça e a OAB
     PE12345 não tem acesso aos
     autos: solicite o acesso ao
     processo antes de gerar peça"}
""", titulo="Respostas reais (02/12/2026)", pt=9.4)
    x = _arquivos(d, s, [JAVA + "presentation/rest/TratadorDeErrosRest.java"])
    _nota(d, s, x, 5.6, "Testes: `GeracaoDePecasHttpTest.semTipoNemModelo`, `sigiloNaGeracao`, `sigiloPelaTela`.", pt=9)
    d.ver(s, 10.6, 6.57, "integração e dados", "p5-mapa")
