package school.cesar.praxis.infrastructure.persistence.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import school.cesar.praxis.infrastructure.persistence.entity.FeriadoEntity;

/** Repositorio Spring Data do feriado (detalhe de infraestrutura). */
public interface FeriadoJpaRepository extends JpaRepository<FeriadoEntity, Long> {

    /**
     * Maior id ja gravado (0 sem feriados). O id vem de IDENTITY e nunca e
     * reutilizado, entao todo cadastro faz este numero crescer.
     */
    @Query("select coalesce(max(f.id), 0) from FeriadoEntity f")
    long maiorId();
}
