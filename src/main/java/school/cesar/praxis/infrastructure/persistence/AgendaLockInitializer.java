package school.cesar.praxis.infrastructure.persistence;

import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import school.cesar.praxis.infrastructure.persistence.entity.AgendaLockEntity;
import school.cesar.praxis.infrastructure.persistence.repository.AgendaLockJpaRepository;

// Roda antes de qualquer carga inicial (DadosDeExemplo cria audiencia e precisa
// da linha de bloqueio). No H2 de desenvolvimento o esquema vem do Hibernate e
// nao passa pela V10, entao e este runner que insere a linha.
@Order(Ordered.HIGHEST_PRECEDENCE)
@Component
public class AgendaLockInitializer implements ApplicationRunner {

    private final AgendaLockJpaRepository repository;

    public AgendaLockInitializer(AgendaLockJpaRepository repository) {
        this.repository = repository;
    }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        if (!repository.existsById(1L)) {
            repository.save(new AgendaLockEntity(1L, "agenda de audiencias"));
        }
    }
}
