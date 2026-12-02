package school.cesar.praxis.domain;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import school.cesar.praxis.domain.compartilhado.PoliticaDeLeituraDosAutos;
import school.cesar.praxis.domain.compartilhado.ProxyDeAcesso;
import school.cesar.praxis.domain.compartilhado.VerificadorDeAcessoAoProcesso;
import school.cesar.praxis.domain.documento.DocumentoGerado;
import school.cesar.praxis.domain.documento.TipoDocumento;
import school.cesar.praxis.domain.processo.Advogado;
import school.cesar.praxis.domain.processo.NumeroCnj;
import school.cesar.praxis.domain.processo.Processo;

import java.time.LocalDate;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Quem pode ler os autos de um processo - e, por isso, gerar peca nele. Em
 * segredo de justica (CPC art. 189), so o responsavel ou a OAB com acesso ativo
 * ao processo. Dominio puro: o acesso concedido e simulado pelo verificador.
 */
class LeituraDosAutosDoProcessoTest {

    private static final LocalDate HOJE = LocalDate.of(2026, 9, 10);
    private static final NumeroCnj NUMERO = NumeroCnj.de("0007654-32.2026.8.17.0002");

    private final Advogado bruno = new Advogado("Bruno Carvalho", "bruno@praxis.adv.br", "PE54321");
    private final Processo sigiloso = new Processo(NUMERO, "M. R. S.", "Olinda", true, bruno);
    private final Processo publico = new Processo(
            NumeroCnj.de("0001234-56.2026.8.17.0001"), "Construtora Alfa Ltda.", "Recife", false, bruno);

    private static final VerificadorDeAcessoAoProcesso NINGUEM = (processo, oab, hoje) -> false;

    /** Acesso ativo concedido a uma unica OAB, so neste processo e ate a data limite. */
    private static VerificadorDeAcessoAoProcesso acessoDe(String oabComAcesso, LocalDate ate) {
        return (processo, oab, hoje) -> processo.equals(NUMERO) && oabComAcesso.equals(oab) && !hoje.isAfter(ate);
    }

    @Test
    @DisplayName("processo publico: qualquer um le os autos, ate sem OAB identificada")
    void processoPublico() {
        assertTrue(PoliticaDeLeituraDosAutos.podeLerProcesso(publico, "PE99999", NINGUEM, HOJE));
        assertTrue(PoliticaDeLeituraDosAutos.podeLerProcesso(publico, null, NINGUEM, HOJE));
        assertTrue(PoliticaDeLeituraDosAutos.podeLerProcesso(publico, "", null, HOJE));
    }

    @Test
    @DisplayName("segredo de justica: o responsavel le; a comparacao de OAB nao depende de maiusculas")
    void responsavelLe() {
        assertTrue(PoliticaDeLeituraDosAutos.podeLerProcesso(sigiloso, "PE54321", NINGUEM, HOJE));
        assertTrue(PoliticaDeLeituraDosAutos.podeLerProcesso(sigiloso, "pe54321", NINGUEM, HOJE));
    }

    @Test
    @DisplayName("segredo de justica: outra OAB, OAB em branco ou ausente nao leem")
    void semAcessoNaoLe() {
        assertFalse(PoliticaDeLeituraDosAutos.podeLerProcesso(sigiloso, "PE12345", NINGUEM, HOJE));
        assertFalse(PoliticaDeLeituraDosAutos.podeLerProcesso(sigiloso, "", NINGUEM, HOJE));
        assertFalse(PoliticaDeLeituraDosAutos.podeLerProcesso(sigiloso, null, NINGUEM, HOJE));
        assertFalse(PoliticaDeLeituraDosAutos.podeLerProcesso(sigiloso, "PE12345", null, HOJE));
    }

    @Test
    @DisplayName("segredo de justica: acesso ativo ao processo libera a leitura, e so enquanto nao expira")
    void acessoConcedidoLibera() {
        VerificadorDeAcessoAoProcesso ateDia15 = acessoDe("PE12345", LocalDate.of(2026, 9, 15));

        assertTrue(PoliticaDeLeituraDosAutos.podeLerProcesso(sigiloso, "PE12345", ateDia15, HOJE));
        assertFalse(PoliticaDeLeituraDosAutos.podeLerProcesso(sigiloso, "PE12345", ateDia15, LocalDate.of(2026, 9, 16)));
        assertFalse(PoliticaDeLeituraDosAutos.podeLerProcesso(sigiloso, "PE99999", ateDia15, HOJE));
    }

    @Test
    @DisplayName("exigirLeitura recusa com a excecao do Proxy quem nao pode ler a peca, e deixa passar quem pode")
    void exigirLeituraDaPeca() {
        DocumentoGerado peca = new DocumentoGerado(9L, NUMERO, TipoDocumento.PETICAO_INICIAL, "conteúdo sigiloso",
                HOJE, "PE54321", true, Set.of("PE54321"));

        assertDoesNotThrow(() -> PoliticaDeLeituraDosAutos.exigirLeitura(
                peca, "documento", 9L, "PE54321", NINGUEM, HOJE));
        assertDoesNotThrow(() -> PoliticaDeLeituraDosAutos.exigirLeitura(
                peca, "documento", 9L, "PE12345", acessoDe("PE12345", HOJE), HOJE));

        ProxyDeAcesso.AcessoNegadoException negado = assertThrows(ProxyDeAcesso.AcessoNegadoException.class,
                () -> PoliticaDeLeituraDosAutos.exigirLeitura(peca, "documento", 9L, "PE12345", NINGUEM, HOJE));
        assertTrue(negado.getMessage().contains("documento 9"));
        assertTrue(negado.getMessage().contains("PE12345"));
    }
}
