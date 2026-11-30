package school.cesar.praxis;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.web.servlet.MockMvc;
import school.cesar.praxis.application.dto.CriarClienteRequest;
import school.cesar.praxis.application.dto.CriarParteContrariaRequest;
import school.cesar.praxis.application.port.in.ClienteUseCase;
import school.cesar.praxis.application.port.in.ParteContrariaUseCase;
import school.cesar.praxis.domain.compartilhado.TipoPessoa;
import school.cesar.praxis.domain.usuario.Papel;
import school.cesar.praxis.presentation.web.seguranca.CsrfInterceptor;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@Import(ApoioDeTesteWeb.class)
@DirtiesContext(classMode = DirtiesContext.ClassMode.AFTER_EACH_TEST_METHOD)
class AudienciaHttpIT {

    @Autowired private MockMvc mvc;
    @Autowired private ClienteUseCase clientes;
    @Autowired private ParteContrariaUseCase partesContrarias;
    private Long clienteId;
    private Long parteContrariaId;
    private String clienteNome;
    private String parteContrariaNome;

    @BeforeEach
    void prepararCadastrosRelacionados() {
        clienteId = clientes.listarTodosOsClientes().stream()
                .filter(cliente -> cliente.getCpfOuCnpj().equals("12.345.678/0001-90"))
                .map(cliente -> cliente.getId())
                .findFirst()
                .orElseGet(() -> clientes.criarCliente(new CriarClienteRequest(
                        "Cliente de teste", "12.345.678/0001-90", TipoPessoa.JURIDICA)).getId());
        clienteNome = clientes.listarTodosOsClientes().stream()
                .filter(cliente -> cliente.getId().equals(clienteId))
                .findFirst().orElseThrow().getNome();
        parteContrariaId = partesContrarias.listarTodasAsPartesContrarias().stream()
                .filter(parte -> parte.getCpfOuCnpj().equals("98.765.432/0001-10"))
                .map(parte -> parte.getId())
                .findFirst()
                .orElseGet(() -> partesContrarias.criarParteContraria(new CriarParteContrariaRequest(
                        "Parte contrária de teste", "98.765.432/0001-10", TipoPessoa.JURIDICA)).getId());
        parteContrariaNome = partesContrarias.listarTodasAsPartesContrarias().stream()
                .filter(parte -> parte.getId().equals(parteContrariaId))
                .findFirst().orElseThrow().getNome();
    }

    private MockHttpSession advComum() {
        return ApoioDeTesteWeb.sessaoDe(99L, "Advogado Sem Permissão", "PE00000", Papel.ADVOGADO);
    }

    private MockHttpSession chefe() {
        return ApoioDeTesteWeb.sessaoDe(1L, "Carla Mendes", "PE00001", Papel.CHEFE);
    }

    private String payload(String numeroProcesso, String inicio, String fim, String sala) {
        return """
                {
                  "numeroProcesso": "%s",
                  "dataHoraInicio": "%s",
                  "dataHoraFim": "%s",
                  "sala": "%s",
                  "clienteId": %d,
                  "parteContrariaId": %d
                }""".formatted(numeroProcesso, inicio, fim, sala, clienteId, parteContrariaId);
    }

    @Test
    @DisplayName("API: POST /api/audiencias - Deve retornar 401 para usuario nao autenticado")
    void deveRetornar401QuandoNaoAutenticado() throws Exception {
        mvc.perform(post("/api/audiencias")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{}"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    @DisplayName("API: POST /api/audiencias - Deve validar payload com 400 em requisicao autenticada")
    void deveRetornar400QuandoPayloadInvalido() throws Exception {
        mvc.perform(post("/api/audiencias")
                .session(advComum())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{}"))
                .andExpect(status().isBadRequest());
    }

    @Test
    @DisplayName("POST /api/audiencias com fim antes do inicio → 400 {erro}")
    void horarioInvertidoVira400ComErro() throws Exception {
        mvc.perform(post("/api/audiencias").session(chefe())
                        .header(CsrfInterceptor.CABECALHO, ApoioDeTesteWeb.TOKEN_CSRF)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "numeroProcesso": "0001111-11.2026.8.17.0011",
                                  "dataHoraInicio": "2026-09-15T15:00:00",
                                  "dataHoraFim": "2026-09-15T14:00:00",
                                  "sala": "Sala 1",
                                  "clienteId": %d,
                                  "parteContrariaId": %d
                                }""".formatted(clienteId, parteContrariaId)))
                .andExpect(status().isBadRequest())
                .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))
                .andExpect(jsonPath("$.erro", containsString("posterior")));
    }

    @Test
    @DisplayName("POST /api/audiencias em sala/horario ocupados → 409 {erro}")
    void conflitoVira409ComErro() throws Exception {
        String primeira = payload("0002222-22.2026.8.17.0022",
                "2026-09-15T10:00:00", "2026-09-15T11:00:00", "Sala 1");
        mvc.perform(post("/api/audiencias").session(chefe())
                        .header(CsrfInterceptor.CABECALHO, ApoioDeTesteWeb.TOKEN_CSRF)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(primeira))
                .andExpect(status().isCreated());

        mvc.perform(post("/api/audiencias").session(chefe())
                        .header(CsrfInterceptor.CABECALHO, ApoioDeTesteWeb.TOKEN_CSRF)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload("0003333-33.2026.8.17.0033",
                                "2026-09-15T10:30:00", "2026-09-15T11:30:00", "Sala 1")))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.erro", containsString("Conflito")));
    }

    @Test
    @DisplayName("Tela oferece cadastros existentes e consulta por período sem parte autora")
    void telaOfereceAssociacoesEConsultaPorData() throws Exception {
        mvc.perform(get("/painel/cadastros/audiencias").session(chefe()))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("name=\"clienteId\"")))
                .andExpect(content().string(containsString("name=\"parteContrariaId\"")))
                .andExpect(content().string(containsString("name=\"dataInicio\"")))
                .andExpect(content().string(not(containsString("name=\"nomeParteAutora\""))))
                .andExpect(content().string(containsString(clienteNome)))
                .andExpect(content().string(containsString(parteContrariaNome)));

        mvc.perform(post("/api/audiencias").session(chefe())
                        .header(CsrfInterceptor.CABECALHO, ApoioDeTesteWeb.TOKEN_CSRF)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload("0004444-44.2026.8.17.0044",
                                "2026-09-15T10:00:00", "2026-09-15T11:00:00", "Sala 2")))
                .andExpect(status().isCreated());
        mvc.perform(post("/api/audiencias").session(chefe())
                        .header(CsrfInterceptor.CABECALHO, ApoioDeTesteWeb.TOKEN_CSRF)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload("0005555-55.2026.8.17.0055",
                                "2026-09-16T10:00:00", "2026-09-16T11:00:00", "Sala 2")))
                .andExpect(status().isCreated());

        mvc.perform(get("/painel/cadastros/audiencias")
                        .session(chefe())
                        .param("dataInicio", "2026-09-15")
                        .param("dataFim", "2026-09-15"))
                .andExpect(status().isOk())
                .andExpect(content().string(containsString("0004444-44.2026.8.17.0044")))
                .andExpect(content().string(not(containsString("0005555-55.2026.8.17.0055"))));
    }
}
