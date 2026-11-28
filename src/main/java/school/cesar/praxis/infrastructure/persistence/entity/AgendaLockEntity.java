package school.cesar.praxis.infrastructure.persistence.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "agenda_lock")
public class AgendaLockEntity {

    @Id
    private Long id;

    @Column(nullable = false, length = 40)
    private String descricao;

    protected AgendaLockEntity() {
    }

    public AgendaLockEntity(Long id, String descricao) {
        this.id = id;
        this.descricao = descricao;
    }
}
