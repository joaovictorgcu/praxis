package school.cesar.praxis.domain.prazo;

import school.cesar.praxis.domain.notificacao.EventoProcesso;
import school.cesar.praxis.domain.notificacao.ObservadorProcesso;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Future;

/**
 * Servico de dominio do subdominio <b>Prazos &amp; Agenda</b> - o motor de prazos.
 *
 * <p>Responsabilidades:
 * <ol>
 *   <li>selecionar a {@link ContagemPrazoStrategy} pelo regime de cada prazo (Strategy);</li>
 *   <li>derivar o {@link NivelAlerta} pela {@link PoliticaDeAlerta};</li>
 *   <li>emitir cada nivel <b>uma unica vez</b> por prazo (idempotencia por marco);</li>
 *   <li>publicar o evento aos observadores registrados (Observer).</li>
 * </ol>
 *
 * <p>Nao conhece persistencia, e-mail nem HTTP: recebe os prazos, devolve os
 * alertas e deixa a camada de aplicacao decidir o que fazer com eles.
 */
public class MotorDePrazos {

    private final Map<RegimeContagem, ContagemPrazoStrategy> estrategias =
            new EnumMap<>(RegimeContagem.class);
    private final PoliticaDeAlerta politica;
    private final List<ObservadorProcesso> observadores = new ArrayList<>();
    private final ExecutorService executor;
    private final int parallelism;
    private final int parallelThreshold;

    public MotorDePrazos(List<ContagemPrazoStrategy> estrategias, PoliticaDeAlerta politica) {
        this(estrategias, politica, null, 1, Integer.MAX_VALUE);
    }

    public MotorDePrazos(List<ContagemPrazoStrategy> estrategias, PoliticaDeAlerta politica,
                         ExecutorService executor, int parallelism, int parallelThreshold) {
        if (parallelism < 1 || parallelThreshold < 1) {
            throw new IllegalArgumentException("paralelismo e limiar devem ser positivos");
        }
        for (ContagemPrazoStrategy estrategia : estrategias) {
            this.estrategias.put(estrategia.regime(), estrategia);
        }
        this.politica = politica;
        this.executor = executor;
        this.parallelism = parallelism;
        this.parallelThreshold = parallelThreshold;
    }

    public void assinar(ObservadorProcesso observador) {
        observadores.add(observador);
    }

    public ContagemPrazoStrategy estrategiaPara(RegimeContagem regime) {
        ContagemPrazoStrategy estrategia = estrategias.get(regime);
        if (estrategia == null) {
            throw new IllegalArgumentException("sem estratégia de contagem para o regime " + regime);
        }
        return estrategia;
    }

    /**
     * Avalia um prazo isolado. Muta o prazo apenas para registrar o marco
     * alertado, de modo que a camada de aplicacao possa persistir a mudanca.
     */
    public Optional<AlertaPrazo> avaliar(Prazo prazo, LocalDate hoje) {
        Optional<AlertaPrazo> alerta = calcularAlerta(prazo, hoje);
        alerta.ifPresent(this::publicar);
        return alerta;
    }

    private Optional<AlertaPrazo> calcularAlerta(Prazo prazo, LocalDate hoje) {
        if (!prazo.estaEmAberto()) {
            return Optional.empty();
        }

        ContagemPrazoStrategy contagem = estrategiaPara(prazo.getRegime());
        boolean vencido = prazo.venceu(hoje);
        int restantes = vencido ? 0 : prazo.diasRestantes(hoje, contagem);

        // A politica decide nos dois casos: prazo nao fatal fora da regua tambem
        // nao avisa perda. Vencido tem marco proprio, entao o aviso sai mesmo que
        // "vence hoje" ja tenha sido emitido no dia do vencimento.
        Optional<NivelAlerta> nivel = vencido
                ? politica.nivelVencido(prazo.isFatal())
                : politica.nivelPara(restantes, prazo.isFatal());
        if (nivel.isEmpty()) {
            return Optional.empty();
        }
        if (!prazo.registrarAlerta(nivel.get())) {
            return Optional.empty();
        }

        AlertaPrazo alerta = new AlertaPrazo(
                prazo.getId(),
                prazo.getNumeroProcesso().valor(),
                prazo.getDescricao(),
                prazo.getVencimento(),
                restantes,
                nivel.get(),
                vencido,
                prazo.getResponsavel());

        return Optional.of(alerta);
    }

    /** Varredura da agenda: avalia todos os prazos em aberto recebidos. */
    public List<AlertaPrazo> avaliarTodos(List<Prazo> prazos, LocalDate hoje) {
        List<AlertaPrazo> alertas = executor == null || prazos.size() < parallelThreshold
                || contemAgregadoRepetido(prazos)
                ? avaliarSequencialmente(prazos, hoje)
                : avaliarEmParalelo(prazos, hoje);
        alertas.forEach(this::publicar);
        return alertas;
    }

    private List<AlertaPrazo> avaliarSequencialmente(List<Prazo> prazos, LocalDate hoje) {
        List<AlertaPrazo> alertas = new ArrayList<>();
        for (Prazo prazo : prazos) {
            calcularAlerta(prazo, hoje).ifPresent(alertas::add);
        }
        return alertas;
    }

    private List<AlertaPrazo> avaliarEmParalelo(List<Prazo> prazos, LocalDate hoje) {
        int tamanhoLote = (prazos.size() + parallelism - 1) / parallelism;
        List<Callable<List<AlertaPrazo>>> tarefas = new ArrayList<>();
        for (int inicio = 0; inicio < prazos.size(); inicio += tamanhoLote) {
            int fim = Math.min(inicio + tamanhoLote, prazos.size());
            List<Prazo> lote = prazos.subList(inicio, fim);
            tarefas.add(() -> avaliarSequencialmente(lote, hoje));
        }

        try {
            List<Future<List<AlertaPrazo>>> resultados = executor.invokeAll(tarefas);
            List<AlertaPrazo> alertas = new ArrayList<>();
            for (Future<List<AlertaPrazo>> resultado : resultados) {
                alertas.addAll(resultado.get());
            }
            return alertas;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("varredura paralela de prazos foi interrompida", e);
        } catch (ExecutionException e) {
            Throwable causa = e.getCause();
            if (causa instanceof RuntimeException runtime) {
                throw runtime;
            }
            throw new IllegalStateException("falha ao avaliar prazos em paralelo", causa);
        }
    }

    private static boolean contemAgregadoRepetido(List<Prazo> prazos) {
        Set<Prazo> vistos = Collections.newSetFromMap(new IdentityHashMap<>());
        for (Prazo prazo : prazos) {
            if (!vistos.add(prazo)) {
                return true;
            }
        }
        return false;
    }

    private void publicar(AlertaPrazo alerta) {
        EventoProcesso evento = alerta.vencido()
                ? new EventoProcesso.PrazoVencido(
                        alerta.numeroProcesso(), alerta.destinatario(),
                        alerta.descricaoPrazo(), alerta.vencimento())
                : new EventoProcesso.PrazoEmRisco(
                        alerta.numeroProcesso(), alerta.destinatario(), alerta.descricaoPrazo(),
                        alerta.vencimento(), alerta.diasRestantes(), alerta.nivel());

        for (ObservadorProcesso observador : observadores) {
            observador.notificar(evento);
        }
    }
}
