package school.cesar.praxis.infrastructure.messaging;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import school.cesar.praxis.infrastructure.persistence.entity.EntregaNotificacaoEntity;
import school.cesar.praxis.infrastructure.persistence.repository.EntregaNotificacaoJpaRepository;
import school.cesar.praxis.infrastructure.persistence.repository.NotificacaoOutboxJpaRepository;

import java.time.Duration;
import java.time.LocalDateTime;

@Component
@Profile("worker")
public class ConsumidorNotificacoesEmail {

    private static final Logger log = LoggerFactory.getLogger(ConsumidorNotificacoesEmail.class);

    private final NotificacaoOutboxJpaRepository outbox;
    private final EntregaNotificacaoJpaRepository entregas;

    public ConsumidorNotificacoesEmail(NotificacaoOutboxJpaRepository outbox,
                                       EntregaNotificacaoJpaRepository entregas) {
        this.outbox = outbox;
        this.entregas = entregas;
    }

    @RabbitListener(queues = RabbitMessagingConfiguration.QUEUE)
    @Transactional
    public void entregar(String eventoId) {
        if (entregas.existsById(eventoId)) {
            log.info("redelivery ignorada (evento ja entregue): {}", eventoId);
            return;
        }

        var evento = outbox.findById(eventoId)
                .orElseThrow(() -> new IllegalStateException("evento ausente no outbox: " + eventoId));
        LocalDateTime agora = LocalDateTime.now();
        // Dois consumidores com a mesma redelivery: o segundo bate na PK de
        // evento_id no commit, a transacao volta, o retry roda de novo e cai no
        // existsById acima. A chave primaria e a garantia; o if e so o atalho.
        entregas.save(new EntregaNotificacaoEntity(
                evento.getId(),
                evento.getDestinatario(),
                evento.getAssunto(),
                evento.getNumeroProcesso(),
                agora));
        log.info("[e-mail simulado] entregue: evento={} para={} assunto={} latencia_ms={}",
                eventoId, evento.getDestinatario(), evento.getAssunto(),
                Duration.between(evento.getCriadoEm(), agora).toMillis());
    }
}
