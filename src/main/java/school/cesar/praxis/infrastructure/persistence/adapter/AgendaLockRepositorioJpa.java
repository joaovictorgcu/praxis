package school.cesar.praxis.infrastructure.persistence.adapter;

import org.springframework.stereotype.Repository;
import school.cesar.praxis.application.port.out.AgendaLockRepositorio;
import school.cesar.praxis.infrastructure.persistence.repository.AgendaLockJpaRepository;

@Repository
public class AgendaLockRepositorioJpa implements AgendaLockRepositorio {

    private final AgendaLockJpaRepository repository;

    public AgendaLockRepositorioJpa(AgendaLockJpaRepository repository) {
        this.repository = repository;
    }

    @Override
    public void bloquearAgenda() {
        repository.lockAgenda(1L)
                .orElseThrow(() -> new IllegalStateException("bloqueio da agenda não foi inicializado"));
    }
}
