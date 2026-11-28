package school.cesar.praxis.infrastructure.messaging;

import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.DirectExchange;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.core.QueueBuilder;
import org.springframework.amqp.rabbit.annotation.EnableRabbit;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;

@Configuration
@EnableRabbit
@Profile("worker")
public class RabbitMessagingConfiguration {

    static final String EXCHANGE = "praxis.notifications";
    static final String ROUTING_KEY = "email.requested";
    static final String QUEUE = "praxis.notifications.email";
    static final String DEAD_EXCHANGE = "praxis.notifications.dead";
    static final String DEAD_QUEUE = "praxis.notifications.email.dead";
    static final String DEAD_ROUTING_KEY = "email.dead";

    @Bean
    DirectExchange notificationsExchange() {
        return new DirectExchange(EXCHANGE, true, false);
    }

    @Bean
    DirectExchange notificationsDeadExchange() {
        return new DirectExchange(DEAD_EXCHANGE, true, false);
    }

    @Bean
    Queue notificationsQueue() {
        return QueueBuilder.durable(QUEUE)
                .deadLetterExchange(DEAD_EXCHANGE)
                .deadLetterRoutingKey(DEAD_ROUTING_KEY)
                .build();
    }

    @Bean
    Queue notificationsDeadQueue() {
        return QueueBuilder.durable(DEAD_QUEUE).build();
    }

    @Bean
    Binding notificationsBinding(Queue notificationsQueue, DirectExchange notificationsExchange) {
        return BindingBuilder.bind(notificationsQueue).to(notificationsExchange).with(ROUTING_KEY);
    }

    @Bean
    Binding notificationsDeadBinding(Queue notificationsDeadQueue,
                                     DirectExchange notificationsDeadExchange) {
        return BindingBuilder.bind(notificationsDeadQueue)
                .to(notificationsDeadExchange)
                .with(DEAD_ROUTING_KEY);
    }

}
