package school.cesar.praxis.infrastructure.messaging;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.connection.CorrelationData;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Profile;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import school.cesar.praxis.infrastructure.persistence.entity.NotificacaoOutboxEntity;
import school.cesar.praxis.infrastructure.persistence.repository.NotificacaoOutboxJpaRepository;

import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.util.concurrent.TimeUnit;

/**
 * Publica no RabbitMQ os eventos gravados em {@code notificacao_outbox}.
 *
 * <p>Garantias:
 * <ul>
 *   <li><b>Uma transacao por evento.</b> A linha e reservada com
 *       {@code FOR UPDATE SKIP LOCKED}, publicada e marcada na mesma transacao
 *       curta. Se o worker morrer no meio, so aquele evento volta a pendente
 *       (e o consumidor idempotente absorve uma eventual republicacao).</li>
 *   <li><b>So marca depois do publisher confirm.</b> Sem ack do broker, ou
 *       mensagem devolvida por falta de rota, a linha continua pendente.</li>
 *   <li><b>Falha interrompe o ciclo.</b> Com o broker fora, insistir no resto
 *       do lote so somaria timeouts; a falha e registrada na linha
 *       ({@code tentativas}, {@code ultimo_erro}) e o ciclo seguinte tenta de
 *       novo.</li>
 *   <li><b>Varios workers.</b> O {@code SKIP LOCKED} reparte as linhas, entao
 *       escalar o servico {@code worker} nao duplica publicacao.</li>
 * </ul>
 */
@Component
@Profile("worker")
public class PublicadorNotificacoesOutbox {

    private static final Logger log = LoggerFactory.getLogger(PublicadorNotificacoesOutbox.class);

    enum Resultado { PUBLICADO, NADA_PENDENTE, FALHOU }

    private final NotificacaoOutboxJpaRepository outbox;
    private final RabbitTemplate rabbit;
    private final TransactionTemplate transacao;
    private final int loteMaximo;
    private final long timeoutConfirmacaoMs;

    public PublicadorNotificacoesOutbox(NotificacaoOutboxJpaRepository outbox,
                                        RabbitTemplate rabbit,
                                        PlatformTransactionManager transacoes,
                                        @Value("${praxis.outbox.lote-maximo:50}") int loteMaximo,
                                        @Value("${praxis.outbox.timeout-confirmacao-ms:5000}") long timeoutConfirmacaoMs) {
        this.outbox = outbox;
        this.rabbit = rabbit;
        this.transacao = new TransactionTemplate(transacoes);
        this.loteMaximo = Math.max(1, loteMaximo);
        this.timeoutConfirmacaoMs = Math.max(100, timeoutConfirmacaoMs);
    }

    /** Ciclo do agendador: publica ate {@code loteMaximo} eventos e para na primeira falha. */
    @Scheduled(fixedDelayString = "${praxis.outbox.poll-interval-ms:1000}")
    public int publicarPendentes() {
        int publicados = 0;
        for (int i = 0; i < loteMaximo; i++) {
            Resultado resultado = transacao.execute(status -> publicarProximo());
            if (resultado != Resultado.PUBLICADO) {
                break;
            }
            publicados++;
        }
        return publicados;
    }

    private Resultado publicarProximo() {
        NotificacaoOutboxEntity evento = outbox.reservarProximoPendente().orElse(null);
        if (evento == null) {
            return Resultado.NADA_PENDENTE;
        }
        try {
            publicar(evento);
            evento.marcarPublicado(LocalDateTime.now());
            log.info("notificacao publicada no RabbitMQ: evento={} tentativa={}",
                    evento.getId(), evento.getTentativas());
            return Resultado.PUBLICADO;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            evento.registrarFalha(LocalDateTime.now(), "publicacao interrompida");
            log.warn("publicacao interrompida; evento permanece no outbox: {}", evento.getId());
            return Resultado.FALHOU;
        } catch (Exception e) {
            evento.registrarFalha(LocalDateTime.now(), e.getClass().getSimpleName() + ": " + e.getMessage());
            log.warn("falha ao publicar; evento permanece no outbox para nova tentativa: evento={} tentativa={} erro={}",
                    evento.getId(), evento.getTentativas(), evento.getUltimoErro());
            return Resultado.FALHOU;
        }
    }

    private void publicar(NotificacaoOutboxEntity evento) throws Exception {
        MessageProperties propriedades = new MessageProperties();
        propriedades.setContentType(MessageProperties.CONTENT_TYPE_TEXT_PLAIN);
        propriedades.setDeliveryMode(MessageDeliveryMode.PERSISTENT);
        propriedades.setMessageId(evento.getId());
        Message mensagem = new Message(evento.getId().getBytes(StandardCharsets.UTF_8), propriedades);
        CorrelationData confirmacao = new CorrelationData(evento.getId());

        rabbit.send(RabbitMessagingConfiguration.EXCHANGE,
                RabbitMessagingConfiguration.ROUTING_KEY, mensagem, confirmacao);
        CorrelationData.Confirm resultado = confirmacao.getFuture().get(timeoutConfirmacaoMs, TimeUnit.MILLISECONDS);
        if (!resultado.isAck()) {
            throw new IllegalStateException("RabbitMQ rejeitou a mensagem: " + resultado.getReason());
        }
        if (confirmacao.getReturned() != null) {
            throw new IllegalStateException("RabbitMQ não roteou a mensagem para uma fila durável");
        }
    }
}
