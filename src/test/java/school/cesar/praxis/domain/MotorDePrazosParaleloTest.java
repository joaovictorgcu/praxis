package school.cesar.praxis.domain;

import org.junit.jupiter.api.Test;
import school.cesar.praxis.domain.notificacao.EventoProcesso;
import school.cesar.praxis.domain.prazo.*;
import school.cesar.praxis.domain.processo.Advogado;
import school.cesar.praxis.domain.processo.NumeroCnj;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.concurrent.Executors;

import static org.junit.jupiter.api.Assertions.assertEquals;

class MotorDePrazosParaleloTest {

    @Test
    void varreduraParalelaMantemAlertasEEventosNaOrdemDosAgregados() {
        LocalDate hoje = LocalDate.of(2026, 9, 4);
        CalendarioForense calendario = new CalendarioForense(Set.of(LocalDate.of(2026, 9, 7)));
        ContagemPrazoStrategy diasUteis = new ContagemDiasUteis(calendario);
        Advogado ana = new Advogado("Ana Souza", "ana@praxis.adv.br", "PE12345");
        NumeroCnj processo = NumeroCnj.de("0001234-56.2026.8.17.0001");
        List<Prazo> prazos = new ArrayList<>();
        for (int i = 0; i < 300; i++) {
            prazos.add(new Prazo(processo, "Contestacao " + i, hoje, 5, true, ana, diasUteis));
        }

        var executor = Executors.newFixedThreadPool(4);
        try {
            MotorDePrazos motor = new MotorDePrazos(
                    List.of(diasUteis), PoliticaDeAlerta.padrao(), executor, 4, 1);
            List<EventoProcesso> eventos = new ArrayList<>();
            motor.assinar(eventos::add);

            List<AlertaPrazo> alertas = motor.avaliarTodos(prazos, hoje);

            assertEquals(300, alertas.size());
            assertEquals(300, eventos.size());
            assertEquals("Contestacao 0", alertas.get(0).descricaoPrazo());
            assertEquals("Contestacao 299", alertas.get(299).descricaoPrazo());
        } finally {
            executor.shutdownNow();
        }
    }

    @Test
    void agregadosDuplicadosUsamCaminhoSequencialEEmitemAlertaUmaVez() {
        LocalDate hoje = LocalDate.of(2026, 9, 4);
        ContagemPrazoStrategy diasUteis = new ContagemDiasUteis(
                new CalendarioForense(Set.of(LocalDate.of(2026, 9, 7))));
        Prazo compartilhado = new Prazo(
                NumeroCnj.de("0001234-56.2026.8.17.0001"),
                "Contestacao",
                hoje,
                5,
                true,
                new Advogado("Ana Souza", "ana@praxis.adv.br", "PE12345"),
                diasUteis);
        var executor = Executors.newFixedThreadPool(2);
        try {
            MotorDePrazos motor = new MotorDePrazos(
                    List.of(diasUteis), PoliticaDeAlerta.padrao(), executor, 2, 1);

            assertEquals(1, motor.avaliarTodos(List.of(compartilhado, compartilhado), hoje).size());
        } finally {
            executor.shutdownNow();
        }
    }
}
