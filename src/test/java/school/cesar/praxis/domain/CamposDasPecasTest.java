package school.cesar.praxis.domain;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import school.cesar.praxis.domain.documento.CampoDaPeca;
import school.cesar.praxis.domain.documento.Contestacao;
import school.cesar.praxis.domain.documento.DadosDocumento;
import school.cesar.praxis.domain.documento.GeradorDocumento;
import school.cesar.praxis.domain.documento.PeticaoInicial;
import school.cesar.praxis.domain.documento.Procuracao;
import school.cesar.praxis.domain.documento.TipoDocumento;
import school.cesar.praxis.domain.modelo.CodigoModelo;
import school.cesar.praxis.domain.modelo.GeradorPorModelo;
import school.cesar.praxis.domain.modelo.ModeloDocumento;
import school.cesar.praxis.domain.modelo.TextoModelo;
import school.cesar.praxis.domain.processo.Advogado;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Os campos livres de cada peca sao declarados pelo proprio gerador
 * ({@link GeradorDocumento#camposEsperados()}) e so por ele: e o que a tela de
 * geracao, a API e a regeneracao leem. Estes testes prendem a declaracao ao
 * texto - campo declarado que o texto nao usa, ou campo usado que nao e
 * declarado, quebra aqui.
 */
class CamposDasPecasTest {

    private static final List<GeradorDocumento> COMPILADAS =
            List.of(new PeticaoInicial(), new Contestacao(), new Procuracao());

    private final Advogado ana = new Advogado("Ana Souza", "ana@praxis.adv.br", "PE12345");

    private DadosDocumento dados(Map<String, String> campos) {
        return new DadosDocumento("0001234-56.2026.8.17.0001", "Construtora Alfa Ltda.", "Recife", ana, campos);
    }

    private static List<String> nomes(GeradorDocumento gerador) {
        return gerador.camposEsperados().stream().map(CampoDaPeca::nome).toList();
    }

    @Test
    @DisplayName("cada peca compilada declara exatamente os campos livres que o seu texto usa")
    void camposDeclarados() {
        assertEquals(List.of("fatos", "fundamentos", "valorCausa", "pedidoPrincipal"), nomes(new PeticaoInicial()));
        assertEquals(List.of("preliminares", "merito"), nomes(new Contestacao()));
        assertEquals(List.of("qualificacaoOutorgante", "poderesEspeciais"), nomes(new Procuracao()));
    }

    @Test
    @DisplayName("todo campo declarado entra no texto quando informado, e o padrao some")
    void campoInformadoEntraNoTexto() {
        for (GeradorDocumento gerador : COMPILADAS) {
            Map<String, String> campos = new LinkedHashMap<>();
            gerador.camposEsperados().forEach(campo -> campos.put(campo.nome(), "<<" + campo.nome() + ">>"));

            String peca = gerador.gerar(dados(campos));

            for (CampoDaPeca campo : gerador.camposEsperados()) {
                assertTrue(peca.contains("<<" + campo.nome() + ">>"),
                        gerador.tipo() + " declara " + campo.nome() + " mas o texto nao usa:\n" + peca);
                assertFalse(peca.contains(campo.padrao()),
                        gerador.tipo() + ": padrao de " + campo.nome() + " ficou no texto mesmo com valor");
            }
        }
    }

    @Test
    @DisplayName("campo nao informado deixa a lacuna visivel com o padrao declarado; nenhum outro marcador sobra")
    void campoAusenteUsaPadrao() {
        for (GeradorDocumento gerador : COMPILADAS) {
            String peca = gerador.gerar(dados(Map.of()));

            for (CampoDaPeca campo : gerador.camposEsperados()) {
                assertTrue(peca.contains(campo.padrao()),
                        gerador.tipo() + ": sem " + campo.nome() + " o texto deveria trazer \"" + campo.padrao() + "\"");
            }
            // Todo "(... a preencher)" do texto vem de um campo declarado: nao ha campo usado e esquecido.
            long lacunas = peca.split("a preencher", -1).length - 1L;
            long declaradas = gerador.camposEsperados().stream()
                    .filter(campo -> campo.padrao().contains("a preencher")).count();
            assertEquals(declaradas, lacunas, gerador.tipo() + " tem lacuna sem campo declarado:\n" + peca);
        }
    }

    @Test
    @DisplayName("campo em branco conta como nao informado: a lacuna aparece, em vez de sumir")
    void campoEmBrancoUsaPadrao() {
        String peca = new PeticaoInicial().gerar(dados(Map.of("fatos", "   ", "valorCausa", "")));

        assertTrue(peca.contains("DOS FATOS\n(fatos a preencher)"));
        assertTrue(peca.contains("Dá-se à causa o valor de R$ 0,00."));
    }

    @Test
    @DisplayName("as pecas saem com a ortografia correta: acento e crase fazem parte do texto juridico")
    void ortografiaDasPecas() {
        String inicial = new PeticaoInicial().gerar(dados(Map.of()));
        assertTrue(inicial.contains("vem respeitosamente à presença de Vossa Excelência expor e requerer"));
        assertTrue(inicial.contains("Dá-se à causa o valor de"));
        assertTrue(inicial.contains("a procedência integral dos pedidos"));
        assertTrue(inicial.contains("a produção de todas as provas em direito admitidas"));

        String contestacao = new Contestacao().gerar(dados(Map.of()));
        assertTrue(contestacao.contains("com a extinção do feito"));
        assertTrue(contestacao.contains("a improcedência integral dos pedidos"));

        for (String peca : List.of(inicial, contestacao)) {
            for (String semAcento : List.of("presenca", "Excelencia", "Da-se", "procedencia", "producao", "extincao")) {
                assertFalse(peca.contains(semAcento), "sobrou \"" + semAcento + "\" na peça");
            }
        }
    }

    @Test
    @DisplayName("peca por modelo declara os marcadores do cadastro, menos os que vem dos autos")
    void camposDoModelo() {
        ModeloDocumento modelo = new ModeloDocumento(CodigoModelo.de("COBRANCA_TESTE"), "Cobrança",
                TipoDocumento.PETICAO_INICIAL, null,
                new TextoModelo("{{cliente}} cobra {{valorDivida}} do imóvel em {{enderecoImovel}}."),
                new TextoModelo("a) o pagamento de {{valorDivida}} na comarca de {{comarca}}."), true);

        List<CampoDaPeca> campos = new GeradorPorModelo(modelo).camposEsperados();

        assertEquals(List.of("valorDivida", "enderecoImovel"), campos.stream().map(CampoDaPeca::nome).toList());
        assertEquals("(valorDivida a preencher)", campos.get(0).padrao());
    }

    @Test
    @DisplayName("CampoDaPeca e autovalidado: nome no formato dos marcadores, rotulo e padrao obrigatorios")
    void invariantesDoCampo() {
        assertThrows(IllegalArgumentException.class, () -> new CampoDaPeca("valor causa", "Valor", "", "R$ 0,00"));
        assertThrows(IllegalArgumentException.class, () -> new CampoDaPeca(null, "Valor", "", "R$ 0,00"));
        assertThrows(IllegalArgumentException.class, () -> new CampoDaPeca("valorCausa", " ", "", "R$ 0,00"));
        assertThrows(IllegalArgumentException.class, () -> new CampoDaPeca("valorCausa", "Valor", "", ""));
        assertEquals("", new CampoDaPeca("valorCausa", "Valor", null, "R$ 0,00").orientacao());
    }
}
