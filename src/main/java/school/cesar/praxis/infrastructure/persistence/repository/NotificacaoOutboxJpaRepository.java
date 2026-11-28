package school.cesar.praxis.infrastructure.persistence.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import school.cesar.praxis.infrastructure.persistence.entity.NotificacaoOutboxEntity;

import java.util.List;

public interface NotificacaoOutboxJpaRepository extends JpaRepository<NotificacaoOutboxEntity, String> {

    List<NotificacaoOutboxEntity> findTop50ByPublicadoEmIsNullOrderByCriadoEmAsc();
}
