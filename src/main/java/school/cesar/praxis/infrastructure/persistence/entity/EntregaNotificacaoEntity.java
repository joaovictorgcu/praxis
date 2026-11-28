package school.cesar.praxis.infrastructure.persistence.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.LocalDateTime;

@Entity
@Table(name = "notificacao_entrega")
public class EntregaNotificacaoEntity {

    @Id
    @Column(name = "evento_id", length = 36)
    private String eventoId;

    @Column(nullable = false, length = 160)
    private String destinatario;

    @Column(nullable = false, length = 300)
    private String assunto;

    @Column(name = "numero_processo", length = 30)
    private String numeroProcesso;

    @Column(name = "entregue_em", nullable = false)
    private LocalDateTime entregueEm;

    protected EntregaNotificacaoEntity() {
    }

    public EntregaNotificacaoEntity(String eventoId, String destinatario, String assunto,
                                    String numeroProcesso, LocalDateTime entregueEm) {
        this.eventoId = eventoId;
        this.destinatario = destinatario;
        this.assunto = assunto;
        this.numeroProcesso = numeroProcesso;
        this.entregueEm = entregueEm;
    }

    public String getEventoId() {
        return eventoId;
    }
}
