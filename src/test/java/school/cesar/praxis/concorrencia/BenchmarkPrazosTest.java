package school.cesar.praxis.concorrencia;

import org.junit.jupiter.api.Test;
import school.cesar.praxis.domain.prazo.*;
import school.cesar.praxis.domain.processo.Advogado;
import school.cesar.praxis.domain.processo.NumeroCnj;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.concurrent.Executors;

import static org.junit.jupiter.api.Assertions.assertEquals;

class BenchmarkPrazosTest {

    private static final int QUANTIDADE_PRAZOS = 5_000;
    private static final int PRAZOS_PROXIMOS = 100;
    private static final int AVALIACOES_POR_RODADA = 5;
    private static final int AQUECIMENTO = 2;
    private static final LocalDate HOJE = LocalDate.of(2026, 1, 5);

    @Test
    void comparaVarreduraSequencialEParalela() {
        CalendarioForense calendario = new CalendarioForense(Set.of());
        ContagemPrazoStrategy diasUteis = new ContagemDiasUteis(calendario);
        Advogado ana = new Advogado("Ana Souza", "ana@praxis.adv.br", "PE12345");
        NumeroCnj processo = NumeroCnj.de("0001234-56.2026.8.17.0001");
        MotorDePrazos sequencial = new MotorDePrazos(
                List.of(diasUteis), PoliticaDeAlerta.padrao());
        int paralelismo = 4;
        var executor = Executors.newFixedThreadPool(paralelismo);
        MotorDePrazos paralelo = new MotorDePrazos(
                List.of(diasUteis), PoliticaDeAlerta.padrao(), executor, paralelismo, 1);

        try {
            for (int i = 0; i < AQUECIMENTO; i++) {
                assertEquals(PRAZOS_PROXIMOS, sequencial.avaliarTodos(
                        criarPrazos(ana, processo, diasUteis), HOJE).size());
                assertEquals(PRAZOS_PROXIMOS, paralelo.avaliarTodos(
                        criarPrazos(ana, processo, diasUteis), HOJE).size());
            }

            long[] temposSequenciais = new long[AVALIACOES_POR_RODADA];
            long[] temposParalelos = new long[AVALIACOES_POR_RODADA];
            for (int i = 0; i < AVALIACOES_POR_RODADA; i++) {
                List<Prazo> loteSequencial = criarPrazos(ana, processo, diasUteis);
                long inicioSequencial = System.nanoTime();
                int alertasSequenciais = sequencial.avaliarTodos(loteSequencial, HOJE).size();
                temposSequenciais[i] = System.nanoTime() - inicioSequencial;

                List<Prazo> loteParalelo = criarPrazos(ana, processo, diasUteis);
                long inicioParalelo = System.nanoTime();
                int alertasParalelos = paralelo.avaliarTodos(loteParalelo, HOJE).size();
                temposParalelos[i] = System.nanoTime() - inicioParalelo;
                assertEquals(alertasSequenciais, alertasParalelos);
                assertEquals(PRAZOS_PROXIMOS, alertasSequenciais);
            }

            long medianaSequencial = mediana(temposSequenciais);
            long medianaParalela = mediana(temposParalelos);
            double ganho = (double) medianaSequencial / medianaParalela;
            System.out.printf(
                    "BENCHMARK prazos: total=%d, proximos=%d, repeticoes=%d, processadores=%d, "
                            + "sequencial_mediana_ms=%.3f, paralelo_mediana_ms=%.3f, speedup=%.2fx%n",
                    QUANTIDADE_PRAZOS,
                    PRAZOS_PROXIMOS,
                    AVALIACOES_POR_RODADA,
                    Runtime.getRuntime().availableProcessors(),
                    medianaSequencial / 1_000_000.0,
                    medianaParalela / 1_000_000.0,
                    ganho);
        } finally {
            executor.shutdownNow();
        }
    }

    private static List<Prazo> criarPrazos(Advogado advogado, NumeroCnj processo,
                                           ContagemPrazoStrategy diasUteis) {
        List<Prazo> prazos = new ArrayList<>(QUANTIDADE_PRAZOS);
        for (int i = 0; i < QUANTIDADE_PRAZOS; i++) {
            int dias = i < PRAZOS_PROXIMOS ? 5 : 365;
            prazos.add(new Prazo(processo, "Prazo " + i, HOJE.minusDays(1), dias,
                    true, advogado, diasUteis));
        }
        return prazos;
    }

    private static long mediana(long[] valores) {
        long[] ordenados = valores.clone();
        java.util.Arrays.sort(ordenados);
        return ordenados[ordenados.length / 2];
    }
}
