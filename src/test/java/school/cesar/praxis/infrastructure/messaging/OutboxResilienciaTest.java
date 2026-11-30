package school.cesar.praxis.infrastructure.messaging;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.amqp.AmqpConnectException;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.connection.CorrelationData;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.TestPropertySource;
import org.springframework.transaction.PlatformTransactionManager;
import school.cesar.praxis.infrastructure.persistence.entity.NotificacaoOutboxEntity;
import school.cesar.praxis.infrastructure.persistence.repository.EntregaNotificacaoJpaRepository;
import school.cesar.praxis.infrastructure.persistence.repository.NotificacaoOutboxJpaRepository;

import java.net.ConnectException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Tolerancia a falhas do caminho outbox -> broker -> entrega, sem precisar de
 * Docker: o RabbitMQ e substituido por um dublê que pode estar fora do ar,
 * recusar (nack) ou confirmar. O banco e o de verdade (H2), com as mesmas
 * tabelas e consultas do worker.
 *
 * <p>A demonstracao com o broker real e {@code scripts/demo-falha.ps1}.
 */
@SpringBootTest
@TestPropertySource(properties = {
        "spring.datasource.url=jdbc:h2:mem:praxis-outbox;DB_CLOSE_DELAY=-1",
        "praxis.dados-exemplo=false"
})
class OutboxResilienciaTest {

    @Autowired
    private NotificacaoOutboxJpaRepository outbox;
    @Autowired
    private EntregaNotificacaoJpaRepository entregas;
    @Autowired
    private PlatformTransactionManager transacoes;

    @BeforeEach
    void limpar() {
        entregas.deleteAll();
        outbox.deleteAll();
    }

    @Test
    @DisplayName("broker fora: nada e perdido, a falha fica registrada e o ciclo para na primeira tentativa")
    void brokerForaMantemEventosPendentes() {
        gravarEventos(3);
        BrokerDuble broker = new BrokerDuble(Modo.FORA_DO_AR);

        int publicados = publicador(broker).publicarPendentes();

        assertEquals(0, publicados);
        assertEquals(1, broker.tentativas, "nao insiste no resto do lote com o broker fora");
        assertEquals(3, outbox.countByPublicadoEmIsNull(), "os 3 eventos continuam no outbox");
        NotificacaoOutboxEntity tentado = outbox.findAll().stream()
                .filter(e -> e.getTentativas() == 1).findFirst().orElseThrow();
        assertTrue(tentado.getUltimoErro().contains("AmqpConnectException"), tentado.getUltimoErro());
    }

    @Test
    @DisplayName("broker volta: o proximo ciclo drena o outbox inteiro")
    void brokerVoltaEDrena() {
        gravarEventos(5);
        BrokerDuble broker = new BrokerDuble(Modo.FORA_DO_AR);
        PublicadorNotificacoesOutbox publicador = publicador(broker);
        publicador.publicarPendentes();
        publicador.publicarPendentes();
        assertEquals(5, outbox.countByPublicadoEmIsNull());

        broker.modo = Modo.CONFIRMA;
        int publicados = publicador.publicarPendentes();

        assertEquals(5, publicados);
        assertEquals(0, outbox.countByPublicadoEmIsNull());
        assertEquals(5, broker.recebidos.size());
        outbox.findAll().forEach(e -> {
            assertNotNull(e.getPublicadoEm());
            assertNull(e.getUltimoErro(), "o erro antigo e limpo ao publicar");
        });
    }

    @Test
    @DisplayName("nack do broker: o evento nao e marcado como publicado")
    void nackMantemPendente() {
        gravarEventos(1);

        publicador(new BrokerDuble(Modo.NACK)).publicarPendentes();

        assertEquals(1, outbox.countByPublicadoEmIsNull());
        assertTrue(outbox.findAll().get(0).getUltimoErro().contains("rejeitou"));
    }

    @Test
    @DisplayName("evento que falhou vai para o fim da fila e nao segura os outros")
    void eventoComFalhaNaoTravaAFila() {
        List<String> ids = gravarEventos(3);
        BrokerDuble broker = new BrokerDuble(Modo.CONFIRMA);
        broker.recusarId = ids.get(0);   // so o mais antigo falha sempre

        publicador(broker).publicarPendentes();   // tenta o mais antigo e para
        int publicados = publicador(broker).publicarPendentes();

        assertEquals(2, publicados, "os outros dois passam na frente do que falhou");
        assertEquals(1, outbox.countByPublicadoEmIsNull());
    }

    @Test
    @DisplayName("dois workers ao mesmo tempo nao publicam o mesmo evento duas vezes")
    void doisWorkersNaoDuplicamPublicacao() throws Exception {
        gravarEventos(40);
        BrokerDuble broker = new BrokerDuble(Modo.CONFIRMA);
        ExecutorService workers = Executors.newFixedThreadPool(2);
        CountDownLatch largada = new CountDownLatch(1);
        try {
            List<Future<Integer>> resultados = new ArrayList<>();
            for (int i = 0; i < 2; i++) {
                PublicadorNotificacoesOutbox publicador = publicador(broker);
                resultados.add(workers.submit(() -> {
                    largada.await();
                    return publicador.publicarPendentes();
                }));
            }
            largada.countDown();
            int total = 0;
            for (Future<Integer> r : resultados) {
                total += r.get(30, TimeUnit.SECONDS);
            }
            // Uma linha travada por um worker so e publicada por ele; o outro
            // espera ou pula. O total de publicacoes e exatamente o de eventos.
            assertEquals(40, total);
            assertEquals(40, broker.recebidos.size());
            assertEquals(40, broker.recebidos.stream().distinct().count(), "nenhum evento publicado duas vezes");
            assertEquals(0, outbox.countByPublicadoEmIsNull());
        } finally {
            workers.shutdownNow();
        }
    }

    @Test
    @DisplayName("redelivery da mesma mensagem gera uma unica entrega")
    void redeliveryNaoDuplicaEntrega() {
        String id = gravarEventos(1).get(0);
        ConsumidorNotificacoesEmail consumidor = new ConsumidorNotificacoesEmail(outbox, entregas);

        consumidor.entregar(id);
        consumidor.entregar(id);
        consumidor.entregar(id);

        assertEquals(1, entregas.count());
    }

    private PublicadorNotificacoesOutbox publicador(RabbitTemplate broker) {
        return new PublicadorNotificacoesOutbox(outbox, broker, transacoes, 50, 1000);
    }

    private List<String> gravarEventos(int quantidade) {
        List<String> ids = new ArrayList<>();
        for (int i = 0; i < quantidade; i++) {
            NotificacaoOutboxEntity evento = new NotificacaoOutboxEntity();
            evento.setDestinatario("ana@praxis.adv.br");
            evento.setAssunto("Prazo em risco " + i);
            evento.setCorpo("corpo " + i);
            evento.setNumeroProcesso("0001234-56.2026.8.17.0001");
            ids.add(outbox.save(evento).getId());
            try {
                Thread.sleep(2);   // criado_em distinto, para a ordem da fila ser deterministica
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
        return ids;
    }

    enum Modo { CONFIRMA, NACK, FORA_DO_AR }

    /** Dublê do RabbitMQ: decide se a conexao existe e se o publisher confirm e ack ou nack. */
    static class BrokerDuble extends RabbitTemplate {

        volatile Modo modo;
        volatile String recusarId;
        int tentativas;
        final List<String> recebidos = java.util.Collections.synchronizedList(new ArrayList<>());

        BrokerDuble(Modo modo) {
            this.modo = modo;
        }

        @Override
        public void send(String exchange, String routingKey, Message message, CorrelationData correlationData) {
            synchronized (this) {
                tentativas++;
            }
            String id = new String(message.getBody(), StandardCharsets.UTF_8);
            if (modo == Modo.FORA_DO_AR) {
                throw new AmqpConnectException(new ConnectException("Connection refused"));
            }
            if (modo == Modo.NACK || id.equals(recusarId)) {
                correlationData.getFuture().complete(new CorrelationData.Confirm(false, "fila cheia"));
                return;
            }
            recebidos.add(id);
            correlationData.getFuture().complete(new CorrelationData.Confirm(true, null));
        }
    }
}
