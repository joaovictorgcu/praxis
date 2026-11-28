package school.cesar.praxis.infrastructure.persistence.repository;

import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import school.cesar.praxis.infrastructure.persistence.entity.AgendaLockEntity;

import java.util.Optional;

public interface AgendaLockJpaRepository extends JpaRepository<AgendaLockEntity, Long> {

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select l from AgendaLockEntity l where l.id = :id")
    Optional<AgendaLockEntity> lockAgenda(@Param("id") Long id);
}
