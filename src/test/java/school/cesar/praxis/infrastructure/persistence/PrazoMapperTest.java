package school.cesar.praxis.infrastructure.persistence;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import school.cesar.praxis.domain.prazo.CalendarioForense;
import school.cesar.praxis.domain.prazo.ContagemDiasUteis;
import school.cesar.praxis.domain.prazo.ContagemPrazoStrategy;
import school.cesar.praxis.domain.prazo.EventoPrazo;
import school.cesar.praxis.domain.prazo.ExecucaoVarredura;
import school.cesar.praxis.domain.prazo.NivelAlerta;
import school.cesar.praxis.domain.prazo.OrigemVarredura;
import school.cesar.praxis.domain.prazo.PeriodoSuspensao;
import school.cesar.praxis.domain.prazo.Prazo;
import school.cesar.praxis.domain.prazo.PrerrogativaPrazo;
import school.cesar.praxis.domain.prazo.RegimeContagem;
import school.cesar.praxis.domain.prazo.SituacaoPrazo;
import school.cesar.praxis.domain.prazo.TipoEventoPrazo;
import school.cesar.praxis.domain.processo.Advogado;
import school.cesar.praxis.domain.processo.NumeroCnj;
import school.cesar.praxis.infrastructure.persistence.entity.PrazoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.PrazoEventoEntity;
import school.cesar.praxis.infrastructure.persistence.mapper.PrazoMapper;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * O tradutor de prazos entre dominio e JPA, sem banco: o que entra no
 * {@code prazo} tem de voltar igual. O vencimento, em particular, nao pode ser
 * recalculado na volta - ele e congelado na abertura.
 */
class PrazoMapperTest {

    private final CalendarioForense calendario = new CalendarioForense(Set.of(LocalDate.of(2026, 9, 7)));
    private final ContagemPrazoStrategy diasUteis = new ContagemDiasUteis(calendario);
    private final Advogado ana = new Advogado("Ana Souza", "ana@praxis.adv.br", "PE12345");
    private final NumeroCnj processo = NumeroCnj.de("0001234-56.2026.8.17.0001");

    @Test
    @DisplayName("prazo com suspensao, dilacao, prerrogativa e alertas volta identico da entidade")
    void prazoIdaEVolta() {
        Prazo prazo = new Prazo(processo, "Contestação", LocalDate.of(2026, 9, 4), 5, true, ana,
                PrerrogativaPrazo.FAZENDA_PUBLICA, diasUteis);
        prazo.suspender(LocalDate.of(2026, 9, 10), "Convenção das partes (art. 313, II)", LocalDate.of(2026, 9, 16));
        prazo.retomar(LocalDate.of(2026, 9, 16), LocalDate.of(2026, 9, 16), diasUteis);
        prazo.dilatar(2, "Decisão de 16/09/2026", LocalDate.of(2026, 9, 16), diasUteis);
        prazo.registrarAlerta(NivelAlerta.ATENCAO);
        prazo.registrarAlerta(NivelAlerta.URGENTE);

        PrazoEntity entidade = PrazoMapper.paraEntidade(prazo);
        Prazo volta = PrazoMapper.paraDominio(entidade);

        assertEquals("ATENCAO,URGENTE", entidade.getAlertasEmitidos());
        assertEquals(prazo.getNumeroProcesso().valor(), volta.getNumeroProcesso().valor());
        assertEquals(prazo.getDescricao(), volta.getDescricao());
        assertEquals(prazo.getIntimacao(), volta.getIntimacao());
        assertEquals(5, volta.getQuantidadeDias());
        assertEquals(RegimeContagem.DIAS_UTEIS, volta.getRegime());
        assertEquals(PrerrogativaPrazo.FAZENDA_PUBLICA, volta.getPrerrogativa());
        assertEquals(2, volta.getDiasAcrescidos());
        assertEquals(12, volta.diasEfetivos(), "5 dias em dobro mais 2 de dilação");
        assertEquals(prazo.getVencimentoOriginal(), volta.getVencimentoOriginal());
        assertEquals(prazo.getVencimento(), volta.getVencimento());
        assertTrue(volta.isFatal());
        assertEquals(ana, volta.getResponsavel());
        assertEquals(Set.of(NivelAlerta.ATENCAO, NivelAlerta.URGENTE), volta.getAlertasEmitidos());
        assertEquals(SituacaoPrazo.EM_ABERTO, volta.getSituacao());
        assertEquals(List.of(new PeriodoSuspensao(LocalDate.of(2026, 9, 10), LocalDate.of(2026, 9, 15),
                "Convenção das partes (art. 313, II)")), volta.getSuspensoes());
    }

    @Test
    @DisplayName("prazo suspenso e prazo cumprido guardam a situacao e a data do cumprimento")
    void situacoesIdaEVolta() {
        Prazo suspenso = new Prazo(processo, "Réplica", LocalDate.of(2026, 9, 4), 5, false, ana, diasUteis);
        suspenso.suspender(LocalDate.of(2026, 9, 10), "Convenção das partes", LocalDate.of(2026, 9, 10));
        Prazo voltaSuspenso = PrazoMapper.paraDominio(PrazoMapper.paraEntidade(suspenso));
        assertEquals(SituacaoPrazo.SUSPENSO, voltaSuspenso.getSituacao());
        assertTrue(voltaSuspenso.suspensaoAberta().isPresent(), "a suspensão aberta (sem fim) sobrevive");

        Prazo cumprido = new Prazo(processo, "Réplica", LocalDate.of(2026, 9, 4), 5, false, ana, diasUteis);
        cumprido.cumprir(LocalDate.of(2026, 9, 11));
        Prazo voltaCumprido = PrazoMapper.paraDominio(PrazoMapper.paraEntidade(cumprido));
        assertTrue(voltaCumprido.isCumprido());
        assertEquals(LocalDate.of(2026, 9, 11), voltaCumprido.getCumpridoEm());
    }

    @Test
    @DisplayName("linha gravada antes da V7 nao tem situacao: o booleano 'cumprido' decide")
    void linhaAnteriorAV7() {
        Prazo prazo = new Prazo(processo, "Réplica", LocalDate.of(2026, 9, 4), 5, true, ana, diasUteis);
        PrazoEntity antiga = PrazoMapper.paraEntidade(prazo);
        antiga.setSituacao(null);

        antiga.setCumprido(false);
        assertEquals(SituacaoPrazo.EM_ABERTO, PrazoMapper.paraDominio(antiga).getSituacao());
        antiga.setCumprido(true);
        assertEquals(SituacaoPrazo.CUMPRIDO, PrazoMapper.paraDominio(antiga).getSituacao());
    }

    @Test
    @DisplayName("evento da trilha: detalhe e autor longos sao cortados no tamanho da coluna, com reticencia")
    void eventoDaTrilha() {
        LocalDateTime quando = LocalDateTime.of(2026, 9, 10, 9, 30);
        EventoPrazo evento = EventoPrazo.novo(7L, TipoEventoPrazo.DILACAO, quando,
                LocalDate.of(2026, 9, 14), LocalDate.of(2026, 9, 21), "d".repeat(600), "PE12345", "n".repeat(200));

        PrazoEventoEntity entidade = PrazoMapper.paraEntidade(evento);
        EventoPrazo volta = PrazoMapper.paraDominio(entidade);

        assertEquals(500, volta.detalhe().length());
        assertTrue(volta.detalhe().endsWith("…"));
        assertEquals(150, volta.autorNome().length());
        assertEquals(TipoEventoPrazo.DILACAO, volta.tipo());
        assertEquals(quando, volta.ocorridoEm());
        assertTrue(volta.moveuVencimento());
        assertEquals("PE12345", volta.autorOab());
    }

    @Test
    @DisplayName("execucao da varredura volta identica; varredura do agendador nao tem solicitante")
    void execucaoDaVarredura() {
        LocalDateTime inicio = LocalDateTime.of(2026, 9, 10, 7, 0);
        ExecucaoVarredura manual = new ExecucaoVarredura(null, OrigemVarredura.MANUAL, LocalDate.of(2026, 9, 11),
                inicio, inicio.plusSeconds(2), 14, 3, "Ana Souza");

        ExecucaoVarredura volta = PrazoMapper.paraDominio(PrazoMapper.paraEntidade(manual));

        assertEquals(manual, volta);
        assertTrue(volta.dataSimulada());

        ExecucaoVarredura automatica = new ExecucaoVarredura(null, OrigemVarredura.AUTOMATICA,
                LocalDate.of(2026, 9, 10), inicio, inicio, 0, 0, null);
        assertNull(PrazoMapper.paraDominio(PrazoMapper.paraEntidade(automatica)).solicitante());
    }
}
