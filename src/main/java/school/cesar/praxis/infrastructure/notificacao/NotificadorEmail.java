package school.cesar.praxis.infrastructure.notificacao;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import school.cesar.praxis.domain.notificacao.Notificacao;
import school.cesar.praxis.domain.notificacao.Notificador;
import school.cesar.praxis.domain.notificacao.NotificadorDecorator;
import school.cesar.praxis.infrastructure.persistence.entity.NotificacaoOutboxEntity;
import school.cesar.praxis.infrastructure.persistence.repository.NotificacaoOutboxJpaRepository;

/**
 * Decorator concreto: mantem o aviso no painel e grava o envio de e-mail no
 * outbox, na mesma transacao de negocio. Um worker publica a linha no broker.
 */
public class NotificadorEmail extends NotificadorDecorator {

    private static final Logger log = LoggerFactory.getLogger(NotificadorEmail.class);

    private final NotificacaoOutboxJpaRepository outbox;

    public NotificadorEmail(Notificador delegado, NotificacaoOutboxJpaRepository outbox) {
        super(delegado);
        this.outbox = outbox;
    }

    @Override
    public void enviar(Notificacao notificacao) {
        super.enviar(notificacao);
        NotificacaoOutboxEntity evento = new NotificacaoOutboxEntity();
        evento.setDestinatario(notificacao.destinatario());
        evento.setAssunto(notificacao.assunto());
        evento.setCorpo(notificacao.corpo());
        evento.setNumeroProcesso(notificacao.numeroProcesso());
        outbox.save(evento);
        log.info("[e-mail] evento={} enfileirado para entrega assíncrona", evento.getId());
    }
}
