package school.cesar.praxis.infrastructure.persistence.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import school.cesar.praxis.infrastructure.persistence.entity.EntregaNotificacaoEntity;

public interface EntregaNotificacaoJpaRepository extends JpaRepository<EntregaNotificacaoEntity, String> {
}
