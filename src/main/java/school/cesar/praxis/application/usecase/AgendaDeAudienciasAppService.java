package school.cesar.praxis.application.usecase;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import school.cesar.praxis.application.dto.AudienciaResponse;
import school.cesar.praxis.application.dto.CriarAudienciaRequest;
import school.cesar.praxis.application.port.in.AgendaDeAudienciasUseCase;
import school.cesar.praxis.application.port.out.AgendaLockRepositorio;
import school.cesar.praxis.application.port.out.AudienciaRepositorio;
import school.cesar.praxis.application.port.out.ClienteRepositorio;
import school.cesar.praxis.application.port.out.ParteContrariaRepositorio;
import school.cesar.praxis.domain.agenda.AgendaDeAudiencias;
import school.cesar.praxis.domain.agenda.Audiencia;
import school.cesar.praxis.domain.agenda.HorarioInvalidoException;
import school.cesar.praxis.domain.cliente.Cliente;
import school.cesar.praxis.domain.partecontraria.ParteContraria;

import java.time.LocalDateTime;
import java.util.List;

@Service
@Transactional
public class AgendaDeAudienciasAppService implements AgendaDeAudienciasUseCase {

    private final AudienciaRepositorio audiencias;
    private final AgendaLockRepositorio bloqueiosAgenda;
    private final ClienteRepositorio clientes;
    private final ParteContrariaRepositorio partesContrarias;

    public AgendaDeAudienciasAppService(AudienciaRepositorio audiencias,
                                        AgendaLockRepositorio bloqueiosAgenda,
                                        ClienteRepositorio clientes,
                                        ParteContrariaRepositorio partesContrarias) {
        this.audiencias = audiencias;
        this.bloqueiosAgenda = bloqueiosAgenda;
        this.clientes = clientes;
        this.partesContrarias = partesContrarias;
    }

    @Override
    public AudienciaResponse criarAudiencia(CriarAudienciaRequest request) {
        bloquearAgenda();
        garantirHorarioValido(request.getDataHoraInicio(), request.getDataHoraFim());
        Cliente cliente = clienteAtivo(request.getClienteId());
        parteContrariaAtiva(request.getParteContrariaId());
        Audiencia nova = new Audiencia(
                request.getNumeroProcesso(),
                cliente.getNome(),
                request.getDataHoraInicio(),
                request.getDataHoraFim(),
                request.getSala(),
                request.getClienteId(),
                request.getParteContrariaId());
        nova.setObservacoes(request.getObservacoes());
        AgendaDeAudiencias.de(audiencias.porSalaAtivas(nova.getSala())).garantirSemConflito(nova);
        return converterParaResponse(audiencias.salvar(nova));
    }

    @Override
    @Transactional(readOnly = true)
    public AudienciaResponse consultarAudiencia(Long id) {
        return audiencias.porId(id)
                .filter(Audiencia::isAtiva)
                .map(this::converterParaResponse)
                .orElse(null);
    }

    @Override
    @Transactional(readOnly = true)
    public AudienciaResponse consultarAudienciaPorProcesso(String numeroProcesso) {
        return audiencias.porNumeroProcessoAtiva(numeroProcesso)
                .map(this::converterParaResponse)
                .orElse(null);
    }

    @Override
    @Transactional(readOnly = true)
    public List<AudienciaResponse> listarAudiencias() {
        return audiencias.listarAtivas().stream().map(this::converterParaResponse).toList();
    }

    @Override
    @Transactional(readOnly = true)
    public List<AudienciaResponse> listarTodasAsAudiencias() {
        return audiencias.listarTodas().stream().map(this::converterParaResponse).toList();
    }

    @Override
    @Transactional(readOnly = true)
    public List<AudienciaResponse> listarTodasAsAudienciasPorPeriodo(LocalDateTime dataInicio, LocalDateTime dataFim) {
        return audiencias.porPeriodoTodas(dataInicio, dataFim).stream()
                .map(this::converterParaResponse).toList();
    }

    @Override
    @Transactional(readOnly = true)
    public List<AudienciaResponse> listarAudienciasPorSala(String sala) {
        return audiencias.porSalaAtivas(sala).stream().map(this::converterParaResponse).toList();
    }

    @Override
    @Transactional(readOnly = true)
    public List<AudienciaResponse> listarAudienciasPorPeriodo(LocalDateTime dataInicio, LocalDateTime dataFim) {
        return audiencias.porPeriodoAtivas(dataInicio, dataFim).stream()
                .map(this::converterParaResponse).toList();
    }

    @Override
    public AudienciaResponse editarAudiencia(Long id, CriarAudienciaRequest request) {
        bloquearAgenda();
        Audiencia audiencia = audiencias.porId(id)
                .orElseThrow(() -> new IllegalArgumentException("Audiência não encontrada com ID: " + id));

        LocalDateTime dataHoraInicio = request.getDataHoraInicio() != null
                ? request.getDataHoraInicio() : audiencia.getDataHoraInicio();
        LocalDateTime dataHoraFim = request.getDataHoraFim() != null
                ? request.getDataHoraFim() : audiencia.getDataHoraFim();
        String sala = request.getSala() != null ? request.getSala() : audiencia.getSala();
        String observacoes = request.getObservacoes() != null
                ? request.getObservacoes() : audiencia.getObservacoes();
        Long clienteId = request.getClienteId() != null ? request.getClienteId() : audiencia.getClienteId();
        Long parteContrariaId = request.getParteContrariaId() != null
                ? request.getParteContrariaId() : audiencia.getParteContrariaId();
        Cliente cliente = clienteAtivo(clienteId);
        parteContrariaAtiva(parteContrariaId);

        garantirHorarioValido(dataHoraInicio, dataHoraFim);
        audiencia.atualizar(cliente.getNome(), dataHoraInicio, dataHoraFim, sala, observacoes,
                clienteId, parteContrariaId);
        AgendaDeAudiencias.de(audiencias.porSalaAtivas(sala)).garantirSemConflito(audiencia);
        return converterParaResponse(audiencias.salvar(audiencia));
    }

    @Override
    public void deletarAudiencia(Long id) {
        bloquearAgenda();
        Audiencia audiencia = audiencias.porId(id)
                .orElseThrow(() -> new IllegalArgumentException("Audiência não encontrada com ID: " + id));
        audiencia.desativar();
        audiencias.salvar(audiencia);
    }

    @Override
    public void reativarAudiencia(Long id) {
        bloquearAgenda();
        Audiencia audiencia = audiencias.porId(id)
                .orElseThrow(() -> new IllegalArgumentException("Audiência não encontrada com ID: " + id));
        if (audiencia.isAtiva()) {
            throw new IllegalArgumentException("Audiência já está ativa");
        }
        AgendaDeAudiencias.de(audiencias.porSalaAtivas(audiencia.getSala())).garantirSemConflito(audiencia);
        audiencia.reativar();
        audiencias.salvar(audiencia);
    }

    @Override
    @Transactional(readOnly = true)
    public List<AudienciaResponse> detectarConflitos(CriarAudienciaRequest request) {
        if (request.getSala() == null || request.getSala().isBlank()
                || request.getDataHoraInicio() == null || request.getDataHoraFim() == null) {
            throw new IllegalArgumentException("Sala, início e fim são obrigatórios para detectar conflitos");
        }
        garantirHorarioValido(request.getDataHoraInicio(), request.getDataHoraFim());
        Audiencia sonda = new Audiencia(
                null,
                request.getNumeroProcesso(),
                request.getNomeParteAutora(),
                request.getDataHoraInicio(),
                request.getDataHoraFim(),
                request.getSala(),
                request.getObservacoes(),
                true,
                request.getDataHoraInicio(),
                null);
        return AgendaDeAudiencias.de(audiencias.porSalaAtivas(request.getSala()))
                .encontrarConflitos(sonda)
                .stream()
                .map(this::converterParaResponse)
                .toList();
    }

    private static void garantirHorarioValido(LocalDateTime inicio, LocalDateTime fim) {
        if (inicio == null || fim == null) {
            throw new IllegalArgumentException("Data e hora de início e fim não podem ser nulas");
        }
        if (!fim.isAfter(inicio)) {
            throw new HorarioInvalidoException(
                    "A hora final da audiência deve ser posterior à hora inicial");
        }
    }

    private void bloquearAgenda() {
        bloqueiosAgenda.bloquearAgenda();
    }

    private Cliente clienteAtivo(Long id) {
        if (id == null) {
            throw new IllegalArgumentException("Cliente é obrigatório");
        }
        return clientes.porId(id)
                .filter(Cliente::isAtivo)
                .orElseThrow(() -> new IllegalArgumentException("Cliente não encontrado ou inativo: " + id));
    }

    private ParteContraria parteContrariaAtiva(Long id) {
        if (id == null) {
            throw new IllegalArgumentException("Parte contrária é obrigatória");
        }
        return partesContrarias.porId(id)
                .filter(ParteContraria::isAtiva)
                .orElseThrow(() -> new IllegalArgumentException(
                        "Parte contrária não encontrada ou inativa: " + id));
    }

    private AudienciaResponse converterParaResponse(Audiencia audiencia) {
        return new AudienciaResponse(
                audiencia.getId(),
                audiencia.getNumeroProcesso(),
                audiencia.getNomeParteAutora(),
                audiencia.getDataHoraInicio(),
                audiencia.getDataHoraFim(),
                audiencia.getSala(),
                audiencia.getObservacoes(),
                audiencia.isAtiva(),
                audiencia.getCriadaEm(),
                audiencia.getAtualizadaEm(),
                audiencia.getClienteId(),
                audiencia.getParteContrariaId());
    }
}
