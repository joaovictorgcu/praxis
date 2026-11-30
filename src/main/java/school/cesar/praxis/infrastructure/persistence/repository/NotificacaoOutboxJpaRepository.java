package school.cesar.praxis.infrastructure.persistence.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import school.cesar.praxis.infrastructure.persistence.entity.NotificacaoOutboxEntity;

import java.util.Optional;

public interface NotificacaoOutboxJpaRepository extends JpaRepository<NotificacaoOutboxEntity, String> {

    /**
     * Reserva o proximo evento pendente para ESTA transacao.
     *
     * <p>{@code FOR UPDATE SKIP LOCKED}: se houver mais de um worker, cada um
     * pega uma linha diferente e nenhum publica o mesmo evento em paralelo; quem
     * encontra a linha travada pula para a seguinte em vez de esperar. A ordem
     * por {@code tentativas} manda para o fim da fila o evento que acabou de
     * falhar, para que um evento problematico nao segure os outros.
     */
    @Query(value = """
            select * from notificacao_outbox
             where publicado_em is null
             order by tentativas, criado_em
             limit 1
             for update skip locked
            """, nativeQuery = true)
    Optional<NotificacaoOutboxEntity> reservarProximoPendente();

    long countByPublicadoEmIsNull();
}
