package school.cesar.praxis.infrastructure.persistence.adapter;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import school.cesar.praxis.application.port.out.FeriadoRepositorio;
import school.cesar.praxis.domain.feriado.Feriado;
import school.cesar.praxis.infrastructure.persistence.mapper.PersistenciaMapper;
import school.cesar.praxis.infrastructure.persistence.repository.FeriadoJpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.concurrent.TimeUnit;

/**
 * Adaptador de saida: cadastro de feriados em JPA.
 *
 * <p>Mantem a lista em memoria porque o calendario pergunta dia a dia ao
 * percorrer um prazo: sem isso, contar 15 dias uteis viraria 15 consultas, e a
 * varredura diaria multiplicaria isso pelo numero de prazos em aberto.
 *
 * <p><b>Varias instancias.</b> No compose rodam {@code app}, {@code app2} e
 * {@code worker}, cada um com o seu cache. Invalidar so na instancia que
 * gravou deixaria as outras com o calendario velho para sempre - e um prazo
 * aberto na 8081 venceria em outra data que o mesmo prazo aberto na 8080.
 * Por isso o cache guarda tambem a <i>assinatura</i> da tabela no momento da
 * carga ({@code count(*)} e {@code max(id)}) e, no maximo a cada
 * {@code praxis.feriados.cache-verificacao-ms} (padrao 1 s), confere essa
 * assinatura no banco. O cadastro so insere e remove (nao ha edicao) e o id
 * nunca e reutilizado, entao qualquer escrita muda a assinatura:
 * inserir faz o {@code max(id)} crescer, remover faz o {@code count} cair.
 *
 * <p>Resultado: na instancia que gravou, o feriado vale na hora (invalidacao
 * local apos o commit); nas demais, em ate 1 s. E consistencia eventual com
 * atraso limitado, escolhida de proposito: feriado e cadastro raro, e o custo
 * de ir ao banco a cada dia contado seria pago em toda varredura.
 */
@Repository
public class FeriadoRepositorioJpa implements FeriadoRepositorio {

    private final FeriadoJpaRepository jpa;
    private final long intervaloVerificacaoNanos;
    private volatile Cache cache;

    public FeriadoRepositorioJpa(FeriadoJpaRepository jpa,
                                 @Value("${praxis.feriados.cache-verificacao-ms:1000}") long intervaloVerificacaoMs) {
        this.jpa = jpa;
        this.intervaloVerificacaoNanos = TimeUnit.MILLISECONDS.toNanos(Math.max(0, intervaloVerificacaoMs));
    }

    @Override
    public List<Feriado> vigentes() {
        Cache atual = cache;
        long agora = System.nanoTime();
        if (atual != null && agora - atual.verificadoEm() < intervaloVerificacaoNanos) {
            return atual.feriados();
        }

        // A assinatura e lida ANTES da lista: se outra instancia gravar entre as
        // duas leituras, a lista sai mais nova que a assinatura e a proxima
        // verificacao recarrega. Na ordem inversa o cache poderia ficar velho.
        Assinatura assinatura = assinaturaAtual();
        if (atual != null && atual.assinatura().equals(assinatura)) {
            cache = new Cache(atual.feriados(), assinatura, agora);
            return atual.feriados();
        }
        List<Feriado> carregados = jpa.findAll().stream().map(PersistenciaMapper::paraDominio).toList();
        cache = new Cache(carregados, assinatura, agora);
        return carregados;
    }

    @Override
    public Feriado salvar(Feriado feriado) {
        Feriado salvo = PersistenciaMapper.paraDominio(
                jpa.save(PersistenciaMapper.paraEntidade(feriado)));
        invalidarAposCommit();
        return salvo;
    }

    @Override
    public Optional<Feriado> porId(Long id) {
        return jpa.findById(id).map(PersistenciaMapper::paraDominio);
    }

    @Override
    public void remover(Long id) {
        jpa.deleteById(id);
        invalidarAposCommit();
    }

    private Assinatura assinaturaAtual() {
        return new Assinatura(jpa.count(), jpa.maiorId());
    }

    /**
     * Invalidar dentro da transacao abre janela: outra thread recarrega o cache
     * antes do commit, sem a linha nova, e fica com calendario velho ate a proxima
     * escrita. Por isso a invalidacao e agendada para depois do commit (e feita
     * tambem agora, para leitura na mesma transacao).
     */
    private void invalidarAposCommit() {
        cache = null;
        if (TransactionSynchronizationManager.isSynchronizationActive()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override
                public void afterCommit() {
                    cache = null;
                }
            });
        }
    }

    private record Assinatura(long quantidade, long maiorId) {
    }

    private record Cache(List<Feriado> feriados, Assinatura assinatura, long verificadoEm) {
    }
}
