package school.cesar.praxis;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import school.cesar.praxis.application.port.in.AcessoUseCases;
import school.cesar.praxis.application.port.in.DocumentosUseCases;
import school.cesar.praxis.application.port.in.ProcessosUseCases;
import school.cesar.praxis.domain.documento.DocumentoGerado;
import school.cesar.praxis.domain.documento.TipoDocumento;
import school.cesar.praxis.domain.usuario.Papel;
import school.cesar.praxis.infrastructure.persistence.repository.AuditoriaAcessoJpaRepository;
import school.cesar.praxis.infrastructure.persistence.repository.ProcessoJpaRepository;

import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.Map;

import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.matchesPattern;
import static org.hamcrest.Matchers.not;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Contrato HTTP da geracao de pecas, de ponta a ponta: o catalogo dos campos
 * que cada peca pede, a geracao pela API e pela tela, o download do texto e o
 * segredo de justica na geracao. Banco proprio, para nao dividir tabelas com
 * os outros contextos de teste.
 */
@SpringBootTest
@AutoConfigureMockMvc
@Import(ApoioDeTesteWeb.class)
@TestPropertySource(properties = "spring.datasource.url=jdbc:h2:mem:praxis-geracao-http;DB_CLOSE_DELAY=-1")
class GeracaoDePecasHttpTest {

    private static final String PUBLICO = "0020001-11.2026.8.17.0001";
    private static final String SIGILOSO = "0020002-22.2026.8.17.0001";

    @Autowired private MockMvc mvc;
    @Autowired private ProcessosUseCases.CadastrarProcesso cadastrarProcesso;
    @Autowired private DocumentosUseCases.GerarDocumento gerarDocumento;
    @Autowired private DocumentosUseCases.ListarDocumentos listarDocumentos;
    @Autowired private AcessoUseCases.ConcederAcesso concederAcesso;
    @Autowired private ProcessoJpaRepository processosJpa;
    @Autowired private AuditoriaAcessoJpaRepository auditoriaJpa;

    private static MockHttpSession ana() {
        return ApoioDeTesteWeb.sessaoDe(2L, "Ana Souza", "PE12345", Papel.ADVOGADO);
    }

    private static MockHttpSession bruno() {
        return ApoioDeTesteWeb.sessaoDe(3L, "Bruno Carvalho", "PE54321", Papel.ADVOGADO);
    }

    /** O escritorio logado e chefe e nao tem OAB propria. */
    private static MockHttpSession escritorio() {
        return ApoioDeTesteWeb.sessaoDe(9L, "Escritório Praxis", "", Papel.CHEFE);
    }

    /** Ana responde pelo processo publico; Bruno, pelo que corre em segredo de justica. */
    @BeforeEach
    void processos() {
        if (processosJpa.findAll().stream().noneMatch(p -> PUBLICO.equals(p.getNumeroCnj()))) {
            cadastrarProcesso.executar(new ProcessosUseCases.CadastrarProcesso.Comando(
                    PUBLICO, "Construtora Alfa Ltda.", "Recife", false, "Ana Souza", "ana@praxis.adv.br", "PE12345"));
            cadastrarProcesso.executar(new ProcessosUseCases.CadastrarProcesso.Comando(
                    SIGILOSO, "M. R. S.", "Olinda", true, "Bruno Carvalho", "bruno@praxis.adv.br", "PE54321"));
        }
    }

    private String gerarPelaApi(MockHttpSession sessao, String corpo) throws Exception {
        return mvc.perform(post("/api/documentos").session(sessao)
                        .contentType(MediaType.APPLICATION_JSON).content(corpo))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString(StandardCharsets.UTF_8);
    }

    private static long idDe(String json) {
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("\"id\":(\\d+)").matcher(json);
        assertTrue(m.find(), "resposta sem id: " + json);
        return Long.parseLong(m.group(1));
    }

    @Test
    @DisplayName("GET /api/documentos/pecas publica os campos que cada peca compilada declara")
    void catalogoDasPecas() throws Exception {
        mvc.perform(get("/api/documentos/pecas"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$", hasSize(3)))
                .andExpect(jsonPath("$[0].tipo").value("PETICAO_INICIAL"))
                .andExpect(jsonPath("$[0].rotulo").value("Petição inicial"))
                .andExpect(jsonPath("$[0].campos[*].nome",
                        contains("fatos", "fundamentos", "valorCausa", "pedidoPrincipal")))
                .andExpect(jsonPath("$[0].campos[2].rotulo").value("Valor da Causa"))
                .andExpect(jsonPath("$[0].campos[2].padrao").value("R$ 0,00"))
                .andExpect(jsonPath("$[1].campos[*].nome", contains("preliminares", "merito")))
                .andExpect(jsonPath("$[2].tipo").value("PROCURACAO"))
                .andExpect(jsonPath("$[2].campos[*].nome", contains("qualificacaoOutorgante", "poderesEspeciais")));
    }

    @Test
    @DisplayName("gerar pela API e baixar: texto/plain em UTF-8 declarado, anexo com nome, acentos intactos")
    void gerarEBaixar() throws Exception {
        long id = idDe(gerarPelaApi(ana(), """
                {"numeroProcesso":"%s","tipo":"PETICAO_INICIAL",
                 "campos":{"fatos":"inadimplemento contratual","fundamentos":"art. 475 do Código Civil",
                           "valorCausa":"R$ 50.000,00","pedidoPrincipal":"o pagamento do débito"}}""".formatted(PUBLICO)));

        MvcResult download = mvc.perform(get("/api/documentos/" + id).session(ana()))
                .andExpect(status().isOk())
                .andExpect(content().contentType("text/plain;charset=UTF-8"))
                .andExpect(header().string(HttpHeaders.CONTENT_DISPOSITION,
                        "attachment; filename=\"peticao_inicial-0020001-11-2026-8-17-0001.txt\""))
                .andReturn();

        // Os bytes que saem sao UTF-8 de verdade, como o cabecalho declara.
        String texto = new String(download.getResponse().getContentAsByteArray(), StandardCharsets.UTF_8);
        assertTrue(texto.startsWith("PETIÇÃO INICIAL - PROCESSO N. " + PUBLICO), texto);
        assertTrue(texto.contains("EXCELENTÍSSIMO SENHOR DOUTOR JUIZ DE DIREITO DA COMARCA DE RECIFE."));
        assertTrue(texto.contains("vem respeitosamente à presença de Vossa Excelência"));
        assertTrue(texto.contains("DOS FATOS\ninadimplemento contratual"));
        assertTrue(texto.contains("Dá-se à causa o valor de R$ 50.000,00."));
        assertTrue(texto.contains("a procedência integral dos pedidos, com o pagamento do débito;"));
        assertTrue(texto.endsWith("Ana Souza\nOAB PE12345"), texto);

        mvc.perform(get("/api/documentos/" + id))
                .andExpect(status().isUnauthorized());
    }

    @Test
    @DisplayName("sem tipo e sem modelo a API explica o que falta, em vez de falar em 'peça null'")
    void semTipoNemModelo() throws Exception {
        mvc.perform(post("/api/documentos").session(ana())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"numeroProcesso\":\"" + PUBLICO + "\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.erro", containsString("informe o tipo da peça")))
                .andExpect(jsonPath("$.erro", not(containsString("null"))));
    }

    @Test
    @DisplayName("segredo de justica: so gera peca quem pode ler os autos; a recusa e 403 e fica na auditoria")
    void sigiloNaGeracao() throws Exception {
        String procuracao = "{\"numeroProcesso\":\"" + SIGILOSO + "\",\"tipo\":\"PROCURACAO\",\"campos\":{}}";

        // Ana nao responde pelo processo nem recebeu acesso: nao gera e nao entra nos autos.
        int pecasAntes = listarDocumentos.executar(SIGILOSO).size();
        mvc.perform(post("/api/documentos").session(ana())
                        .contentType(MediaType.APPLICATION_JSON).content(procuracao))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.erro", containsString("segredo de justiça")))
                .andExpect(jsonPath("$.erro", containsString("PE12345")));
        assertEquals(pecasAntes, listarDocumentos.executar(SIGILOSO).size(),
                "a geração negada não pode deixar peça nos autos");
        assertTrue(auditoriaJpa.findAll().stream().anyMatch(registro ->
                        "GERACAO_NEGADA".equals(registro.getTipoEvento())
                                && "NEGADO".equals(registro.getResultado())
                                && "PE12345".equals(registro.getOab())
                                && "Ana Souza".equals(registro.getUsuarioNome())
                                && SIGILOSO.equals(registro.getNumeroProcesso())),
                "a tentativa negada deveria estar na auditoria de acesso");

        // O escritorio logado e chefe, mas nao tem OAB: sigilo nao tem excecao por cargo.
        mvc.perform(post("/api/documentos").session(escritorio())
                        .contentType(MediaType.APPLICATION_JSON).content(procuracao))
                .andExpect(status().isForbidden());

        // Bruno, o responsavel, gera normalmente.
        long doBruno = idDe(gerarPelaApi(bruno(), procuracao));
        mvc.perform(get("/api/documentos/" + doBruno).session(ana()))
                .andExpect(status().isForbidden());

        // Com acesso ao processo concedido, Ana passa a gerar - e le o que gerou.
        concederAcesso.executar(new AcessoUseCases.ConcederAcesso.Comando(
                SIGILOSO, "PE12345", "PE54321", LocalDate.now().plusDays(30)));
        long daAna = idDe(gerarPelaApi(ana(), procuracao));
        mvc.perform(get("/api/documentos/" + daAna).session(ana()))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("OUTORGANTE: M. R. S.")));
    }

    @Test
    @DisplayName("tela de geracao: um campo por CampoDaPeca do gerador, inclusive os que a tela antiga nao tinha")
    void telaDeGeracao() throws Exception {
        mvc.perform(get("/painel/documentos").session(ana()))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("name=\"campo_fatos\"")))
                .andExpect(content().string(containsString("name=\"campo_fundamentos\"")))
                .andExpect(content().string(containsString("name=\"campo_valorCausa\"")))
                .andExpect(content().string(containsString("name=\"campo_pedidoPrincipal\"")))
                .andExpect(content().string(containsString("name=\"campo_preliminares\"")))
                .andExpect(content().string(containsString("name=\"campo_qualificacaoOutorgante\"")))
                .andExpect(content().string(containsString("name=\"campo_poderesEspeciais\"")))
                .andExpect(content().string(containsString("data-tipos=\"PROCURACAO\"")))
                .andExpect(content().string(containsString("Qualificação do Outorgante")))
                .andExpect(content().string(not(containsString("name=\"fatos\""))));

        mvc.perform(post("/painel/documentos").session(ana())
                        .param("numeroProcesso", PUBLICO)
                        .param("tipo", "PETICAO_INICIAL")
                        .param("campo_fatos", "atraso na entrega da obra")
                        .param("campo_valorCausa", "R$ 80.000,00")
                        .param("campo_pedidoPrincipal", "a rescisão do contrato"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("gerada como rascunho")))
                .andExpect(content().string(containsString("atraso na entrega da obra")))
                .andExpect(content().string(containsString("Dá-se à causa o valor de R$ 80.000,00.")))
                .andExpect(content().string(containsString("com a rescisão do contrato;")));

        // O nome simples do campo, como o formulario antigo enviava, continua aceito.
        mvc.perform(post("/painel/documentos").session(ana())
                        .param("numeroProcesso", PUBLICO)
                        .param("tipo", "CONTESTACAO")
                        .param("preliminares", "ilegitimidade passiva"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("DAS PRELIMINARES\nilegitimidade passiva")));
    }

    @Test
    @DisplayName("tela: geracao barrada pelo sigilo vira mensagem na pagina, nunca erro 500")
    void sigiloPelaTela() throws Exception {
        // Advogada sem acesso nenhum aos autos (a Ana recebe acesso em outro teste desta classe).
        MockHttpSession paula = ApoioDeTesteWeb.sessaoDe(7L, "Paula Lima", "PE77777", Papel.ADVOGADO);
        mvc.perform(post("/painel/documentos").session(paula)
                        .param("numeroProcesso", SIGILOSO)
                        .param("tipo", "PROCURACAO"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("segredo de justiça")))
                .andExpect(content().string(not(containsString("gerada como rascunho"))));

        // A recusa aparece para o chefe na tela de auditoria, com a etiqueta de negado na linha dela.
        // (a coluna Usuario e resolvida pelo cadastro: OAB sem usuario cadastrado aparece como a propria OAB)
        mvc.perform(get("/painel/auditoria").param("oab", "PE77777").session(escritorio()))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("Geração de peça negada")))
                .andExpect(content().string(matchesPattern(
                        "(?s).*<td>PE77777</td>\\s*<td>[^<]*</td>\\s*<td>\\s*<span class=\"etiqueta vermelha\">Negado</span>.*")))
                .andExpect(content().string(containsString("leitura ou geração de peça barrada")));
    }

    @Test
    @DisplayName("ficha da peca: a regeneracao oferece todos os campos do gerador, com o valor usado")
    void regeneracaoOfereceOsCamposDoGerador() throws Exception {
        DocumentoGerado procuracao = gerarDocumento.executar(new DocumentosUseCases.GerarDocumento.Comando(
                PUBLICO, TipoDocumento.PROCURACAO, Map.of("poderesEspeciais", "receber e dar quitação"),
                "PE12345", null, "Ana Souza"));

        mvc.perform(get("/painel/documentos/" + procuracao.getId()).session(ana()))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("Regenerar pelo Gerador Original")))
                .andExpect(content().string(containsString("name=\"campo_qualificacaoOutorgante\"")))
                .andExpect(content().string(containsString("name=\"campo_poderesEspeciais\"")))
                .andExpect(content().string(containsString("receber e dar quitação")))
                .andExpect(content().string(containsString("Excluir Rascunho")))
                .andExpect(content().string(containsString("Editar Texto")));

        // Bruno le a peca publica, mas nao a gerou nem e chefe: nao ve a exclusao.
        mvc.perform(get("/painel/documentos/" + procuracao.getId()).session(bruno()))
                .andExpect(status().isOk())
                .andExpect(content().string(not(containsString("Excluir Rascunho"))));
    }

    @Test
    @DisplayName("sem OAB propria (escritorio logado), a peca de processo publico sai em nome do responsavel")
    void escritorioGeraEmNomeDoResponsavel() throws Exception {
        long id = idDe(gerarPelaApi(escritorio(),
                "{\"numeroProcesso\":\"" + PUBLICO + "\",\"tipo\":\"CONTESTACAO\",\"campos\":{}}"));

        assertEquals("PE12345", listarDocumentos.executar(PUBLICO).stream()
                .filter(item -> item.id() == id).findFirst().orElseThrow().geradoPorOab());
    }
}
