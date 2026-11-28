package school.cesar.praxis.infrastructure.messaging;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.core.MessageProperties;
import org.springframework.amqp.rabbit.connection.CorrelationData;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.context.annotation.Profile;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import school.cesar.praxis.infrastructure.persistence.entity.NotificacaoOutboxEntity;
import school.cesar.praxis.infrastructure.persistence.repository.NotificacaoOutboxJpaRepository;

import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.util.List;
import java.util.concurrent.TimeUnit;

@Component
@Profile("worker")
public class PublicadorNotificacoesOutbox {

    private static final Logger log = LoggerFactory.getLogger(PublicadorNotificacoesOutbox.class);

    private final NotificacaoOutboxJpaRepository outbox;
    private final RabbitTemplate rabbit;

    public PublicadorNotificacoesOutbox(NotificacaoOutboxJpaRepository outbox, RabbitTemplate rabbit) {
        this.outbox = outbox;
        this.rabbit = rabbit;
    }

    @Scheduled(fixedDelayString = "${praxis.outbox.poll-interval-ms:1000}")
    @Transactional
    public void publicarPendentes() {
        List<NotificacaoOutboxEntity> pendentes = outbox.findTop50ByPublicadoEmIsNullOrderByCriadoEmAsc();
        for (NotificacaoOutboxEntity evento : pendentes) {
            try {
                publicar(evento);
                evento.marcarPublicado(LocalDateTime.now());
                log.info("notificacao publicada no RabbitMQ: evento={}", evento.getId());
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                log.error("publicacao interrompida; evento permanece no outbox: {}", evento.getId(), e);
                return;
            } catch (Exception e) {
                log.error("falha ao publicar; evento permanece no outbox para nova tentativa: {}",
                        evento.getId(), e);
            }
        }
    }

    private void publicar(NotificacaoOutboxEntity evento) throws Exception {
        MessageProperties propriedades = new MessageProperties();
        propriedades.setContentType(MessageProperties.CONTENT_TYPE_TEXT_PLAIN);
        propriedades.setDeliveryMode(MessageDeliveryMode.PERSISTENT);
        Message mensagem = new Message(evento.getId().getBytes(StandardCharsets.UTF_8), propriedades);
        CorrelationData confirmacao = new CorrelationData(evento.getId());

        rabbit.send(RabbitMessagingConfiguration.EXCHANGE,
                RabbitMessagingConfiguration.ROUTING_KEY, mensagem, confirmacao);
        CorrelationData.Confirm resultado = confirmacao.getFuture().get(5, TimeUnit.SECONDS);
        if (!resultado.isAck()) {
            throw new IllegalStateException("RabbitMQ rejeitou a mensagem: " + resultado.getReason());
        }
        if (confirmacao.getReturned() != null) {
            throw new IllegalStateException("RabbitMQ não roteou a mensagem para uma fila durável");
        }
    }
}
