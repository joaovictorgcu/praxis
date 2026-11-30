package school.cesar.praxis.infrastructure.persistence;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.TestPropertySource;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import school.cesar.praxis.domain.feriado.Abrangencia;
import school.cesar.praxis.domain.feriado.DataUnica;
import school.cesar.praxis.domain.feriado.Feriado;
import school.cesar.praxis.infrastructure.persistence.adapter.FeriadoRepositorioJpa;
import school.cesar.praxis.infrastructure.persistence.repository.FeriadoJpaRepository;

import java.time.LocalDate;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Duas instancias da aplicacao (app e app2 no compose) tem cada uma o seu cache
 * de feriados, e o banco e o mesmo. Aqui cada instancia e um
 * {@link FeriadoRepositorioJpa} proprio sobre o mesmo banco: o feriado gravado
 * por uma tem que aparecer na outra, sem reiniciar nada.
 */
@SpringBootTest
@TestPropertySource(properties = {
        "spring.datasource.url=jdbc:h2:mem:praxis-feriado-cache;DB_CLOSE_DELAY=-1",
        "praxis.dados-exemplo=false",
        "praxis.feriados-iniciais=false"
})
class FeriadoCacheEntreInstanciasTest {

    private static final LocalDate DIA = LocalDate.of(2031, 3, 12);

    @Autowired
    private FeriadoJpaRepository jpa;
    @Autowired
    private PlatformTransactionManager transacoes;

    private TransactionTemplate transacao;

    @BeforeEach
    void limpar() {
        transacao = new TransactionTemplate(transacoes);
        jpa.deleteAll();
    }

    @Test
    @DisplayName("feriado cadastrado na instancia A passa a valer na instancia B, e a remocao tambem")
    void cadastroERemocaoPropagamEntreInstancias() {
        FeriadoRepositorioJpa instanciaA = new FeriadoRepositorioJpa(jpa, 0);
        FeriadoRepositorioJpa instanciaB = new FeriadoRepositorioJpa(jpa, 0);
        assertFalse(contem(instanciaB.vigentes()), "B comeca sem o feriado (cache aquecido)");

        Feriado salvo = transacao.execute(status -> instanciaA.salvar(novoFeriado()));
        assertTrue(contem(instanciaB.vigentes()), "B enxerga o feriado gravado por A");

        transacao.executeWithoutResult(status -> instanciaA.remover(salvo.getId()));
        assertFalse(contem(instanciaB.vigentes()), "B deixa de enxergar o feriado removido por A");
    }

    @Test
    @DisplayName("dentro do intervalo de verificacao o cache responde sem ir ao banco (atraso limitado)")
    void respeitaIntervaloDeVerificacao() {
        FeriadoRepositorioJpa instanciaA = new FeriadoRepositorioJpa(jpa, 0);
        FeriadoRepositorioJpa instanciaB = new FeriadoRepositorioJpa(jpa, 60_000);
        assertFalse(contem(instanciaB.vigentes()));

        transacao.execute(status -> instanciaA.salvar(novoFeriado()));

        // Com intervalo de 60 s, B ainda responde do cache: e o atraso maximo
        // configurado (1 s em producao), nao uma inconsistencia permanente.
        assertFalse(contem(instanciaB.vigentes()));
        assertTrue(contem(new FeriadoRepositorioJpa(jpa, 60_000).vigentes()),
                "uma instancia que carrega agora ja ve o feriado");
    }

    @Test
    @DisplayName("na propria instancia que gravou o feriado vale na hora, mesmo com intervalo longo")
    void instanciaQueGravouInvalidaNaHora() {
        FeriadoRepositorioJpa instancia = new FeriadoRepositorioJpa(jpa, 60_000);
        assertFalse(contem(instancia.vigentes()));

        transacao.execute(status -> instancia.salvar(novoFeriado()));

        assertTrue(contem(instancia.vigentes()));
    }

    private static Feriado novoFeriado() {
        return new Feriado("Feriado de teste entre instancias", new DataUnica(DIA),
                new Abrangencia(Abrangencia.Nivel.NACIONAL, null));
    }

    private static boolean contem(List<Feriado> feriados) {
        return feriados.stream().anyMatch(f -> "Feriado de teste entre instancias".equals(f.getDescricao()));
    }
}
