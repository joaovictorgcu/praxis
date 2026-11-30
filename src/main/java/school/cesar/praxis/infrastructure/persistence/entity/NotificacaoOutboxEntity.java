package school.cesar.praxis.infrastructure.persistence.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "notificacao_outbox")
public class NotificacaoOutboxEntity {

    @Id
    @Column(length = 36)
    private String id = UUID.randomUUID().toString();

    @Column(nullable = false, length = 160)
    private String destinatario;

    @Column(nullable = false, length = 300)
    private String assunto;

    @Column(nullable = false, length = 1000)
    private String corpo;

    @Column(name = "numero_processo", length = 30)
    private String numeroProcesso;

    @Column(name = "criado_em", nullable = false)
    private LocalDateTime criadoEm = LocalDateTime.now();

    @Column(name = "publicado_em")
    private LocalDateTime publicadoEm;

    @Column(nullable = false)
    private int tentativas;

    @Column(name = "ultima_tentativa_em")
    private LocalDateTime ultimaTentativaEm;

    @Column(name = "ultimo_erro", length = 500)
    private String ultimoErro;

    public String getId() {
        return id;
    }

    public String getDestinatario() {
        return destinatario;
    }

    public void setDestinatario(String destinatario) {
        this.destinatario = destinatario;
    }

    public String getAssunto() {
        return assunto;
    }

    public void setAssunto(String assunto) {
        this.assunto = assunto;
    }

    public String getCorpo() {
        return corpo;
    }

    public void setCorpo(String corpo) {
        this.corpo = corpo;
    }

    public String getNumeroProcesso() {
        return numeroProcesso;
    }

    public void setNumeroProcesso(String numeroProcesso) {
        this.numeroProcesso = numeroProcesso;
    }

    public LocalDateTime getCriadoEm() {
        return criadoEm;
    }

    public LocalDateTime getPublicadoEm() {
        return publicadoEm;
    }

    public int getTentativas() {
        return tentativas;
    }

    public LocalDateTime getUltimaTentativaEm() {
        return ultimaTentativaEm;
    }

    public String getUltimoErro() {
        return ultimoErro;
    }

    public void marcarPublicado(LocalDateTime quando) {
        this.tentativas++;
        this.ultimaTentativaEm = quando;
        this.publicadoEm = quando;
        this.ultimoErro = null;
    }

    /** A linha continua pendente; so registra a tentativa e o motivo. */
    public void registrarFalha(LocalDateTime quando, String erro) {
        this.tentativas++;
        this.ultimaTentativaEm = quando;
        this.ultimoErro = erro == null ? null : erro.length() > 500 ? erro.substring(0, 500) : erro;
    }
}
