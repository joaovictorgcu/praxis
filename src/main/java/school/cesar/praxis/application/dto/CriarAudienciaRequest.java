package school.cesar.praxis.application.dto;

import java.time.LocalDateTime;

/**
 * DTO para criar/atualizar uma audiência.
 * Recebe dados da camada de apresentação.
 */
public class CriarAudienciaRequest {

    private String numeroProcesso;
    private String nomeParteAutora;
    private LocalDateTime dataHoraInicio;
    private LocalDateTime dataHoraFim;
    private String sala;
    private String observacoes;
    private Long clienteId;
    private Long parteContrariaId;

    public CriarAudienciaRequest() {}

    public CriarAudienciaRequest(String numeroProcesso, String nomeParteAutora,
                                  LocalDateTime dataHoraInicio, LocalDateTime dataHoraFim,
                                  String sala, String observacoes) {
        this(numeroProcesso, nomeParteAutora, dataHoraInicio, dataHoraFim, sala, observacoes, null, null);
    }

    public CriarAudienciaRequest(String numeroProcesso, String nomeParteAutora,
                                  LocalDateTime dataHoraInicio, LocalDateTime dataHoraFim,
                                  String sala, String observacoes, Long clienteId, Long parteContrariaId) {
        this.numeroProcesso = numeroProcesso;
        this.nomeParteAutora = nomeParteAutora;
        this.dataHoraInicio = dataHoraInicio;
        this.dataHoraFim = dataHoraFim;
        this.sala = sala;
        this.observacoes = observacoes;
        this.clienteId = clienteId;
        this.parteContrariaId = parteContrariaId;
    }

    public String getNumeroProcesso() {
        return numeroProcesso;
    }

    public void setNumeroProcesso(String numeroProcesso) {
        this.numeroProcesso = numeroProcesso;
    }

    public String getNomeParteAutora() {
        return nomeParteAutora;
    }

    public void setNomeParteAutora(String nomeParteAutora) {
        this.nomeParteAutora = nomeParteAutora;
    }

    public LocalDateTime getDataHoraInicio() {
        return dataHoraInicio;
    }

    public void setDataHoraInicio(LocalDateTime dataHoraInicio) {
        this.dataHoraInicio = dataHoraInicio;
    }

    public LocalDateTime getDataHoraFim() {
        return dataHoraFim;
    }

    public void setDataHoraFim(LocalDateTime dataHoraFim) {
        this.dataHoraFim = dataHoraFim;
    }

    public String getSala() {
        return sala;
    }

    public void setSala(String sala) {
        this.sala = sala;
    }

    public String getObservacoes() {
        return observacoes;
    }

    public void setObservacoes(String observacoes) {
        this.observacoes = observacoes;
    }

    public Long getClienteId() {
        return clienteId;
    }

    public void setClienteId(Long clienteId) {
        this.clienteId = clienteId;
    }

    public Long getParteContrariaId() {
        return parteContrariaId;
    }

    public void setParteContrariaId(Long parteContrariaId) {
        this.parteContrariaId = parteContrariaId;
    }
}
