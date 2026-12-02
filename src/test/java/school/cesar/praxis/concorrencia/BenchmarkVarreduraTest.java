package school.cesar.praxis.concorrencia;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.TestPropertySource;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import school.cesar.praxis.application.port.in.PrazosUseCases;
import school.cesar.praxis.application.port.out.ExecucaoVarreduraRepositorio;
import school.cesar.praxis.application.port.out.HistoricoDePrazoRepositorio;
import school.cesar.praxis.application.port.out.PrazoRepositorio;
import school.cesar.praxis.application.usecase.prazo.VarrerPrazosService;
import school.cesar.praxis.domain.compartilhado.Relogio;
import school.cesar.praxis.domain.feriado.FonteDeFeriados;
import school.cesar.praxis.domain.notificacao.ObservadorProcesso;
import school.cesar.praxis.domain.prazo.ContagemDiasUteis;
import school.cesar.praxis.domain.prazo.ContagemPrazoStrategy;
import school.cesar.praxis.domain.prazo.MotorDePrazos;
import school.cesar.praxis.domain.prazo.OrigemVarredura;
import school.cesar.praxis.domain.prazo.PoliticaDeAlerta;
import school.cesar.praxis.domain.prazo.Prazo;
import school.cesar.praxis.domain.processo.Advogado;
import school.cesar.praxis.domain.processo.NumeroCnj;

import java.time.LocalDate;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Benchmark da varredura de PONTA A PONTA, com banco: carregar os prazos em
 * aberto, avaliar (sequencial x paralelo) e gravar marcos, trilha, notificacoes
 * (outbox) e a execucao. Complementa o {@link BenchmarkPrazosTest}, que mede so
 * a CPU, e responde onde fica o gargalo quando o banco entra na conta.
 *
 * <p>Cada rodada roda numa transacao desfeita no fim (rollback), entao todas
 * partem do mesmo estado e emitem os mesmos alertas.
 *
 * <p>Banco: H2 em memoria, no mesmo processo. Mede o custo de ORM/mapeamento,
 * nao a rede ate o PostgreSQL - no compose essa parte cresce, e a linha
 * {@code varredura: ... carregar_ms=... avaliar_ms=... gravar_ms=...} do log
 * mostra o mesmo recorte medido no ambiente distribuido.
 * <pre>
 * .\mvnw.cmd "-Djacoco.skip=true" "-Dtest=BenchmarkVarreduraTest" test
 * </pre>
 */
@SpringBootTest
@TestPropertySource(properties = {
        "spring.datasource.url=jdbc:h2:mem:praxis-benchmark-varredura;DB_CLOSE_DELAY=-1",
        "praxis.dados-exemplo=false",
        "logging.level.school.cesar.praxis=WARN",
        "logging.level.org.hibernate=WARN"
})
class BenchmarkVarreduraTest {

    private static final int QUANTIDADE = Integer.getInteger("benchmark.varredura.prazos", 5_000);
    private static final int PROXIMOS = 100;
    private static final int AQUECIMENTO = Integer.getInteger("benchmark.aquecimento", 3);
    private static final int REPETICOES = Integer.getInteger("benchmark.repeticoes", 7);
    private static final LocalDate HOJE = LocalDate.of(2026, 1, 5);

    @Autowired private PrazoRepositorio prazos;
    @Autowired private HistoricoDePrazoRepositorio historico;
    @Autowired private ExecucaoVarreduraRepositorio execucoes;
    @Autowired private MotorDePrazos motorParalelo;
    @Autowired private Relogio relogio;
    @Autowired private FonteDeFeriados feriados;
    @Autowired private List<ContagemPrazoStrategy> estrategias;
    @Autowired private PoliticaDeAlerta politica;
    @Autowired private ObservadorProcesso observador;
    @Autowired private PlatformTransactionManager transacoes;

    @Test
    void varreduraComBancoSequencialXParalela() {
        semear();

        MotorDePrazos motorSequencial = new MotorDePrazos(estrategias, politica);
        motorSequencial.assinar(observador);
        VarrerPrazosService sequencial = new VarrerPrazosService(prazos, historico, execucoes,
                motorSequencial, relogio, feriados);
        VarrerPrazosService paralela = new VarrerPrazosService(prazos, historico, execucoes,
                motorParalelo, relogio, feriados);

        TransactionTemplate transacao = new TransactionTemplate(transacoes);
        for (int i = 0; i < AQUECIMENTO; i++) {
            rodada(transacao, sequencial);
            rodada(transacao, paralela);
            carregar(transacao);
        }

        long[] tSeq = new long[REPETICOES];
        long[] tPar = new long[REPETICOES];
        long[] tCarga = new long[REPETICOES];
        for (int i = 0; i < REPETICOES; i++) {
            tSeq[i] = rodada(transacao, sequencial);
            tPar[i] = rodada(transacao, paralela);
            tCarga[i] = carregar(transacao);
        }

        double seq = mediana(tSeq) / 1e6;
        double par = mediana(tPar) / 1e6;
        double carga = mediana(tCarga) / 1e6;
        System.out.printf(Locale.ROOT,
                "BENCHMARK ambiente: java=%s, so=%s %s, processadores=%d, jacoco=%s%n",
                System.getProperty("java.version"), System.getProperty("os.name"),
                System.getProperty("os.version"), Runtime.getRuntime().availableProcessors(),
                java.lang.management.ManagementFactory.getRuntimeMXBean().getInputArguments()
                        .stream().anyMatch(a -> a.contains("jacoco")) ? "ATIVO (resultado invalido)" : "desligado");
        System.out.printf(Locale.ROOT,
                "BENCHMARK varredura ponta a ponta: prazos=%d, alertas=%d, aquecimento=%d, repeticoes=%d, "
                        + "sequencial_mediana_ms=%.1f, paralela_mediana_ms=%.1f, speedup=%.2fx, "
                        + "so_carregar_do_banco_ms=%.1f (%.0f%% da paralela)%n",
                QUANTIDADE, PROXIMOS, AQUECIMENTO, REPETICOES, seq, par, seq / par, carga, 100 * carga / par);
    }

    /** Uma varredura inteira, desfeita no fim para a proxima partir do mesmo estado. */
    private long rodada(TransactionTemplate transacao, VarrerPrazosService servico) {
        Long tempo = transacao.execute(status -> {
            long inicio = System.nanoTime();
            PrazosUseCases.VarrerPrazos.Resultado resultado = servico.executar(
                    new PrazosUseCases.VarrerPrazos.Comando(HOJE, OrigemVarredura.MANUAL, "benchmark"));
            long fim = System.nanoTime();
            assertEquals(PROXIMOS, resultado.alertas().size());
            status.setRollbackOnly();
            return fim - inicio;
        });
        return tempo;
    }

    /** So a leitura dos prazos em aberto: a parte da varredura que nao paraleliza. */
    private long carregar(TransactionTemplate transacao) {
        Long tempo = transacao.execute(status -> {
            long inicio = System.nanoTime();
            assertEquals(QUANTIDADE, prazos.emAberto().size());
            return System.nanoTime() - inicio;
        });
        return tempo;
    }

    private void semear() {
        ContagemPrazoStrategy diasUteis = estrategias.stream()
                .filter(ContagemDiasUteis.class::isInstance).findFirst().orElseThrow();
        Advogado ana = new Advogado("Ana Souza", "ana@praxis.adv.br", "PE12345");
        NumeroCnj processo = NumeroCnj.de("0001234-56.2026.8.17.0001");
        TransactionTemplate transacao = new TransactionTemplate(transacoes);
        int lote = 500;
        for (int inicio = 0; inicio < QUANTIDADE; inicio += lote) {
            int de = inicio;
            transacao.executeWithoutResult(status -> {
                for (int i = de; i < Math.min(de + lote, QUANTIDADE); i++) {
                    int dias = i < PROXIMOS ? 5 : 365;
                    prazos.salvar(new Prazo(processo, "Prazo " + i, HOJE.minusDays(1), dias, true, ana, diasUteis));
                }
            });
        }
    }

    private static long mediana(long[] valores) {
        long[] ordenados = valores.clone();
        Arrays.sort(ordenados);
        return ordenados[ordenados.length / 2];
    }
}
