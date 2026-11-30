package school.cesar.praxis.application.usecase;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import school.cesar.praxis.application.dto.AudienciaResponse;
import school.cesar.praxis.application.dto.CriarAudienciaRequest;
import school.cesar.praxis.application.port.out.*;
import school.cesar.praxis.domain.cliente.Cliente;
import school.cesar.praxis.domain.partecontraria.ParteContraria;

import java.time.LocalDateTime;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

class AgendaDeAudienciasAppServiceTest {

    private static final String NUMERO_PROCESSO = "0001234-56.2026.8.17.0001";

    private AudienciaRepositorio audiencias;
    private AgendaLockRepositorio bloqueiosAgenda;
    private ClienteRepositorio clientes;
    private ParteContrariaRepositorio partesContrarias;
    private AgendaDeAudienciasAppService service;

    @BeforeEach
    void setUp() {
        audiencias = mock(AudienciaRepositorio.class);
        bloqueiosAgenda = mock(AgendaLockRepositorio.class);
        clientes = mock(ClienteRepositorio.class);
        partesContrarias = mock(ParteContrariaRepositorio.class);
        service = new AgendaDeAudienciasAppService(
                audiencias, bloqueiosAgenda, clientes, partesContrarias);
    }

    @Test
    void criarRejeitaClienteSemCadastro() {
        when(clientes.porId(10L)).thenReturn(Optional.empty());

        IllegalArgumentException erro = assertThrows(IllegalArgumentException.class,
                () -> service.criarAudiencia(request()));

        assertTrue(erro.getMessage().contains("Cliente"));
        verify(audiencias, never()).salvar(any());
    }

    @Test
    void criarRejeitaParteContrariaSemCadastro() {
        configurarCliente();
        when(partesContrarias.porId(20L)).thenReturn(Optional.empty());

        IllegalArgumentException erro = assertThrows(IllegalArgumentException.class,
                () -> service.criarAudiencia(request()));

        assertTrue(erro.getMessage().contains("Parte contrária"));
        verify(audiencias, never()).salvar(any());
    }

    @Test
    void criarRejeitaAssociacoesAusentes() {
        CriarAudienciaRequest request = request();
        request.setClienteId(null);

        IllegalArgumentException erro = assertThrows(IllegalArgumentException.class,
                () -> service.criarAudiencia(request));

        assertTrue(erro.getMessage().contains("Cliente"));
        verify(audiencias, never()).salvar(any());
    }

    @Test
    void criarPersisteIdsDasEntidadesAssociadas() {
        configurarCliente();
        configurarParte();
        when(audiencias.salvar(any())).thenAnswer(invocacao -> invocacao.getArgument(0));

        AudienciaResponse criada = service.criarAudiencia(request());

        assertEquals(10L, criada.getClienteId());
        assertEquals(20L, criada.getParteContrariaId());
    }

    private void configurarCliente() {
        Cliente cliente = mock(Cliente.class);
        when(cliente.isAtivo()).thenReturn(true);
        when(cliente.getNome()).thenReturn("Cliente de teste");
        when(clientes.porId(10L)).thenReturn(Optional.of(cliente));
    }

    private void configurarParte() {
        ParteContraria parte = mock(ParteContraria.class);
        when(parte.isAtiva()).thenReturn(true);
        when(partesContrarias.porId(20L)).thenReturn(Optional.of(parte));
    }

    private static CriarAudienciaRequest request() {
        CriarAudienciaRequest request = new CriarAudienciaRequest();
        request.setNumeroProcesso(NUMERO_PROCESSO);
        request.setNomeParteAutora("Parte autora");
        request.setDataHoraInicio(LocalDateTime.of(2026, 12, 1, 10, 0));
        request.setDataHoraFim(LocalDateTime.of(2026, 12, 1, 11, 0));
        request.setSala("Sala 1");
        request.setClienteId(10L);
        request.setParteContrariaId(20L);
        return request;
    }
}
