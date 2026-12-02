package school.cesar.praxis.infrastructure.persistence.mapper;

import school.cesar.praxis.domain.prazo.EventoPrazo;
import school.cesar.praxis.domain.prazo.ExecucaoVarredura;
import school.cesar.praxis.domain.prazo.NivelAlerta;
import school.cesar.praxis.domain.prazo.PeriodoSuspensao;
import school.cesar.praxis.domain.prazo.Prazo;
import school.cesar.praxis.domain.prazo.SituacaoPrazo;
import school.cesar.praxis.domain.processo.Advogado;
import school.cesar.praxis.domain.processo.NumeroCnj;
import school.cesar.praxis.infrastructure.persistence.entity.PeriodoSuspensaoEmbeddable;
import school.cesar.praxis.infrastructure.persistence.entity.PrazoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.PrazoEventoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.VarreduraExecucaoEntity;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.EnumSet;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * Tradutor do contexto <b>Prazos &amp; Agenda</b> entre dominio e JPA: o
 * agregado {@link Prazo} ({@code prazo} e {@code prazo_suspensao}), a trilha
 * ({@code prazo_evento}) e as execucoes da varredura ({@code varredura_execucao}).
 *
 * <p>Fica separado do {@link PersistenciaMapper} geral para que mexer na
 * persistencia de prazos nao toque no arquivo de todos os outros agregados.
 */
public final class PrazoMapper {

    private PrazoMapper() {
    }

    // --- Prazo ---

    public static PrazoEntity paraEntidade(Prazo prazo) {
        PrazoEntity entidade = new PrazoEntity();
        entidade.setId(prazo.getId());
        entidade.setNumeroProcesso(prazo.getNumeroProcesso().valor());
        entidade.setDescricao(prazo.getDescricao());
        entidade.setIntimacao(prazo.getIntimacao());
        entidade.setQuantidadeDias(prazo.getQuantidadeDias());
        entidade.setRegime(prazo.getRegime());
        entidade.setPrerrogativa(prazo.getPrerrogativa());
        entidade.setVencimentoOriginal(prazo.getVencimentoOriginal());
        entidade.setVencimento(prazo.getVencimento());
        entidade.setDiasAcrescidos(prazo.getDiasAcrescidos());
        entidade.setFatal(prazo.isFatal());
        entidade.setResponsavelNome(prazo.getResponsavel().nome());
        entidade.setResponsavelEmail(prazo.getResponsavel().email());
        entidade.setResponsavelOab(prazo.getResponsavel().oab());
        entidade.setAlertasEmitidos(prazo.getAlertasEmitidos().stream()
                .map(Enum::name)
                .collect(Collectors.joining(",")));
        entidade.setSituacao(prazo.getSituacao());
        entidade.setCumprido(prazo.isCumprido());
        entidade.setCumpridoEm(prazo.getCumpridoEm());
        entidade.setSuspensoes(prazo.getSuspensoes().stream()
                .map(periodo -> new PeriodoSuspensaoEmbeddable(periodo.inicio(), periodo.fim(), periodo.motivo()))
                .collect(Collectors.toCollection(ArrayList::new)));
        return entidade;
    }

    public static Prazo paraDominio(PrazoEntity entidade) {
        Set<NivelAlerta> alertas = EnumSet.noneOf(NivelAlerta.class);
        if (entidade.getAlertasEmitidos() != null && !entidade.getAlertasEmitidos().isBlank()) {
            Arrays.stream(entidade.getAlertasEmitidos().split(","))
                    .map(String::trim)
                    .filter(valor -> !valor.isEmpty())
                    .map(NivelAlerta::valueOf)
                    .forEach(alertas::add);
        }

        // Linha gravada antes da V7 nao tem situacao: o booleano antigo decide.
        SituacaoPrazo situacao = entidade.getSituacao() != null
                ? entidade.getSituacao()
                : entidade.isCumprido() ? SituacaoPrazo.CUMPRIDO : SituacaoPrazo.EM_ABERTO;
        List<PeriodoSuspensao> suspensoes = entidade.getSuspensoes() == null
                ? List.of()
                : entidade.getSuspensoes().stream()
                        .map(periodo -> new PeriodoSuspensao(periodo.getInicio(), periodo.getFim(), periodo.getMotivo()))
                        .sorted(Comparator.comparing(PeriodoSuspensao::inicio))
                        .toList();

        return new Prazo(
                entidade.getId(),
                NumeroCnj.de(entidade.getNumeroProcesso()),
                entidade.getDescricao(),
                entidade.getIntimacao(),
                entidade.getQuantidadeDias(),
                entidade.getRegime(),
                entidade.getPrerrogativa(),
                entidade.getVencimentoOriginal(),
                entidade.getVencimento(),
                entidade.isFatal(),
                new Advogado(entidade.getResponsavelNome(),
                        entidade.getResponsavelEmail(),
                        entidade.getResponsavelOab()),
                alertas,
                situacao,
                entidade.getCumpridoEm(),
                entidade.getDiasAcrescidos(),
                suspensoes);
    }

    // --- Trilha do prazo e execucoes da varredura ---

    public static PrazoEventoEntity paraEntidade(EventoPrazo evento) {
        PrazoEventoEntity entidade = new PrazoEventoEntity();
        entidade.setId(evento.id());
        entidade.setPrazoId(evento.prazoId());
        entidade.setTipo(evento.tipo());
        entidade.setOcorridoEm(evento.ocorridoEm());
        entidade.setVencimentoAnterior(evento.vencimentoAnterior());
        entidade.setVencimentoNovo(evento.vencimentoNovo());
        entidade.setDetalhe(ColunaDeTexto.limitar(evento.detalhe(), 500));
        entidade.setAutorOab(evento.autorOab());
        entidade.setAutorNome(ColunaDeTexto.limitar(evento.autorNome(), 150));
        return entidade;
    }

    public static EventoPrazo paraDominio(PrazoEventoEntity entidade) {
        return new EventoPrazo(
                entidade.getId(),
                entidade.getPrazoId(),
                entidade.getTipo(),
                entidade.getOcorridoEm(),
                entidade.getVencimentoAnterior(),
                entidade.getVencimentoNovo(),
                entidade.getDetalhe(),
                entidade.getAutorOab(),
                entidade.getAutorNome());
    }

    public static VarreduraExecucaoEntity paraEntidade(ExecucaoVarredura execucao) {
        VarreduraExecucaoEntity entidade = new VarreduraExecucaoEntity();
        entidade.setId(execucao.id());
        entidade.setOrigem(execucao.origem());
        entidade.setDataReferencia(execucao.dataReferencia());
        entidade.setIniciadaEm(execucao.iniciadaEm());
        entidade.setConcluidaEm(execucao.concluidaEm());
        entidade.setPrazosAvaliados(execucao.prazosAvaliados());
        entidade.setAlertasEmitidos(execucao.alertasEmitidos());
        entidade.setSolicitante(ColunaDeTexto.limitar(execucao.solicitante(), 150));
        return entidade;
    }

    public static ExecucaoVarredura paraDominio(VarreduraExecucaoEntity entidade) {
        return new ExecucaoVarredura(
                entidade.getId(),
                entidade.getOrigem(),
                entidade.getDataReferencia(),
                entidade.getIniciadaEm(),
                entidade.getConcluidaEm(),
                entidade.getPrazosAvaliados(),
                entidade.getAlertasEmitidos(),
                entidade.getSolicitante());
    }
}
