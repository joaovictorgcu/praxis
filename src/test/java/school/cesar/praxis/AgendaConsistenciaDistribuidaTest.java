package school.cesar.praxis;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import school.cesar.praxis.application.dto.CriarClienteRequest;
import school.cesar.praxis.application.dto.CriarAudienciaRequest;
import school.cesar.praxis.application.dto.CriarParteContrariaRequest;
import school.cesar.praxis.application.port.in.ClienteUseCase;
import school.cesar.praxis.application.port.in.ParteContrariaUseCase;
import school.cesar.praxis.application.usecase.AgendaDeAudienciasAppService;
import school.cesar.praxis.domain.agenda.ConflitoDEAudienciaException;
import school.cesar.praxis.domain.compartilhado.TipoPessoa;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

@SpringBootTest
class AgendaConsistenciaDistribuidaTest {

    @Autowired
    private AgendaDeAudienciasAppService agenda;
    @Autowired
    private ClienteUseCase clientes;
    @Autowired
    private ParteContrariaUseCase partesContrarias;
    private Long clienteId;
    private Long parteContrariaId;

    @BeforeEach
    void prepararCadastrosRelacionados() {
        clienteId = clientes.listarTodosOsClientes().stream()
                .filter(cliente -> cliente.getCpfOuCnpj().equals("12.345.678/0001-90"))
                .map(cliente -> cliente.getId())
                .findFirst()
                .orElseGet(() -> clientes.criarCliente(new CriarClienteRequest(
                        "Cliente de teste", "12.345.678/0001-90", TipoPessoa.JURIDICA)).getId());
        parteContrariaId = partesContrarias.listarTodasAsPartesContrarias().stream()
                .filter(parte -> parte.getCpfOuCnpj().equals("98.765.432/0001-10"))
                .map(parte -> parte.getId())
                .findFirst()
                .orElseGet(() -> partesContrarias.criarParteContraria(new CriarParteContrariaRequest(
                        "Parte contrária de teste", "98.765.432/0001-10", TipoPessoa.JURIDICA)).getId());
    }

    @Test
    void apenasUmaAtualizacaoSimultaneaReservaOMesmoHorario() throws Exception {
        int tentativas = 16;
        String sala = "Concorrencia " + UUID.randomUUID();
        LocalDateTime inicio = LocalDateTime.of(2026, 12, 2, 10, 0);
        CountDownLatch largada = new CountDownLatch(1);
        var executor = Executors.newFixedThreadPool(tentativas);
        List<java.util.concurrent.Future<Boolean>> resultados = new ArrayList<>();

        try {
            for (int i = 0; i < tentativas; i++) {
                int numero = i;
                resultados.add(executor.submit(() -> {
                    largada.await();
                    CriarAudienciaRequest request = new CriarAudienciaRequest(
                            "Teste " + UUID.randomUUID() + "-" + numero,
                            null,
                            inicio,
                            inicio.plusHours(1),
                            sala,
                            null,
                            clienteId,
                            parteContrariaId);
                    try {
                        agenda.criarAudiencia(request);
                        return true;
                    } catch (ConflitoDEAudienciaException e) {
                        return false;
                    }
                }));
            }
            largada.countDown();

            long aceitas = 0;
            long rejeitadas = 0;
            for (var resultado : resultados) {
                if (resultado.get(30, TimeUnit.SECONDS)) {
                    aceitas++;
                } else {
                    rejeitadas++;
                }
            }

            assertEquals(1, aceitas);
            assertEquals(tentativas - 1, rejeitadas);
        } finally {
            executor.shutdownNow();
        }
    }
}
