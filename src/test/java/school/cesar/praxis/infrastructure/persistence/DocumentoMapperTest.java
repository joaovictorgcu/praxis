package school.cesar.praxis.infrastructure.persistence;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import school.cesar.praxis.domain.documento.DocumentoGerado;
import school.cesar.praxis.domain.documento.OrigemVersao;
import school.cesar.praxis.domain.documento.RegistroAprovacao;
import school.cesar.praxis.domain.documento.TipoDocumento;
import school.cesar.praxis.domain.documento.VersaoDocumento;
import school.cesar.praxis.domain.modelo.CodigoModelo;
import school.cesar.praxis.domain.modelo.ModeloDocumento;
import school.cesar.praxis.domain.modelo.TextoModelo;
import school.cesar.praxis.domain.processo.NumeroCnj;
import school.cesar.praxis.infrastructure.persistence.entity.DocumentoEntity;
import school.cesar.praxis.infrastructure.persistence.mapper.DocumentoMapper;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * O tradutor de documentos entre dominio e JPA, sem banco. Tres colunas de
 * texto guardam estruturas do agregado (OABs, historico, campos da geracao):
 * o formato delas precisa aguentar exatamente os caracteres que ele mesmo usa
 * como separador.
 */
class DocumentoMapperTest {

    private static final NumeroCnj PROCESSO = NumeroCnj.de("0007654-32.2026.8.17.0002");

    private static DocumentoGerado sigilosaPorModelo(Map<String, String> campos) {
        Set<String> oabs = new LinkedHashSet<>(List.of("PE54321", "PE12345"));
        return new DocumentoGerado(42L, PROCESSO, TipoDocumento.PECA_AVULSA,
                "INSTRUMENTO PARTICULAR DE ACORDO\n\nAs partes ajustam a composição.",
                LocalDate.of(2026, 9, 8), "PE12345", true, oabs, "ACORDO_EXTRAJUDICIAL", campos, 3);
    }

    @Test
    @DisplayName("peca volta identica: conteudo, sigilo, OABs habilitadas, modelo, versao e campos da geracao")
    void pecaIdaEVolta() {
        Map<String, String> campos = new LinkedHashMap<>();
        campos.put("valorAcordo", "R$ 12.500,00 (50% à vista & o resto em 10x)");
        campos.put("formaPagamento", "PIX; chave=cnpj\nsegunda linha");
        campos.put("outraParte", "João & Maria Ltda.");

        DocumentoEntity entidade = DocumentoMapper.paraEntidade(sigilosaPorModelo(campos));
        DocumentoGerado volta = DocumentoMapper.paraDominio(entidade);

        assertEquals(Set.of("PE54321", "PE12345"), Set.of(entidade.getOabsHabilitadas().split(",")),
                "as OABs habilitadas vão para uma coluna só, separadas por vírgula");
        assertEquals(42L, volta.getId());
        assertEquals(PROCESSO.valor(), volta.getNumeroProcesso().valor());
        assertEquals(TipoDocumento.PECA_AVULSA, volta.getTipo());
        assertEquals("INSTRUMENTO PARTICULAR DE ACORDO\n\nAs partes ajustam a composição.", volta.getConteudo());
        assertEquals(LocalDate.of(2026, 9, 8), volta.getGeradoEm());
        assertEquals("PE12345", volta.getGeradoPorOab());
        assertTrue(volta.isSegredoJustica());
        assertEquals(Set.of("PE54321", "PE12345"), volta.getOabsHabilitadas());
        assertEquals("ACORDO_EXTRAJUDICIAL", volta.getModeloCodigo());
        assertEquals(3, volta.getVersaoAtual());
        assertEquals(campos, volta.getCamposGeracao(), "separadores (&, =, ;) e acentos nos valores não podem quebrar");
        assertEquals(new ArrayList<>(campos.keySet()), new ArrayList<>(volta.getCamposGeracao().keySet()),
                "a ordem dos campos é a da geração");
        assertEquals("RASCUNHO", volta.getStatus().nome());
    }

    @Test
    @DisplayName("estado e historico do fluxo de aprovacao sobrevivem, mesmo com ';' e '|' no comentario")
    void estadoEHistorico() {
        DocumentoGerado peca = sigilosaPorModelo(Map.of());
        peca.enviarParaRevisao();
        peca.rejeitar("PE00001", "faltou procuração; refazer | ver item 2");

        DocumentoGerado volta = DocumentoMapper.paraDominio(DocumentoMapper.paraEntidade(peca));

        assertEquals("REJEITADO", volta.getStatus().nome());
        assertTrue(volta.admiteEdicao());
        assertFalse(volta.admiteExclusao(), "já foi para revisão: o histórico voltou junto");
        List<RegistroAprovacao> historico = volta.getHistorico();
        assertEquals(2, historico.size());
        assertEquals("RASCUNHO", historico.get(0).getDeEstado());
        assertEquals("EM_REVISAO", historico.get(0).getParaEstado());
        assertNull(historico.get(0).getResponsavelOab());
        assertEquals("REJEITADO", historico.get(1).getParaEstado());
        assertEquals("PE00001", historico.get(1).getResponsavelOab());
        assertEquals("faltou procuração; refazer | ver item 2", historico.get(1).getComentario());
        assertEquals(peca.getHistorico().get(1).getQuando(), historico.get(1).getQuando());
    }

    @Test
    @DisplayName("peca compilada nao tem modelo nem campos; versao ausente no banco vale 1")
    void pecaCompiladaELinhaAntiga() {
        DocumentoGerado compilada = new DocumentoGerado(1L, PROCESSO, TipoDocumento.PROCURACAO,
                "PROCURAÇÃO AD JUDICIA ET EXTRA", LocalDate.of(2026, 9, 8), "PE54321", false, Set.of());

        DocumentoEntity entidade = DocumentoMapper.paraEntidade(compilada);
        assertNull(entidade.getCamposGeracao(), "sem campos, a coluna fica nula");
        assertNull(entidade.getModeloCodigo());

        entidade.setVersaoAtual(0); // linha anterior a V8
        DocumentoGerado volta = DocumentoMapper.paraDominio(entidade);
        assertTrue(volta.getCamposGeracao().isEmpty());
        assertTrue(volta.getOabsHabilitadas().isEmpty());
        assertEquals(1, volta.getVersaoAtual());
    }

    @Test
    @DisplayName("versao do texto volta identica; resumo longo e cortado no tamanho da coluna")
    void versaoIdaEVolta() {
        LocalDateTime quando = LocalDateTime.of(2026, 9, 10, 14, 5);
        VersaoDocumento versao = new VersaoDocumento(null, 42L, 2, "texto da versão 2", OrigemVersao.EDICAO,
                "PE12345", "Ana Souza", quando, "r".repeat(400));

        VersaoDocumento volta = DocumentoMapper.paraDominio(DocumentoMapper.paraEntidade(versao));

        assertEquals(42L, volta.documentoId());
        assertEquals(2, volta.numero());
        assertEquals("texto da versão 2", volta.conteudo());
        assertEquals(OrigemVersao.EDICAO, volta.origem());
        assertEquals("PE12345", volta.autorOab());
        assertEquals("Ana Souza", volta.autorNome());
        assertEquals(quando, volta.criadaEm());
        assertEquals(300, volta.resumo().length());
        assertTrue(volta.resumo().endsWith("…"));
    }

    @Test
    @DisplayName("modelo cadastrado volta com os mesmos marcadores e o mesmo enderecamento")
    void modeloIdaEVolta() {
        ModeloDocumento modelo = new ModeloDocumento(5L, CodigoModelo.de("COBRANCA_ALUGUEL"), "Cobrança de aluguel",
                TipoDocumento.PETICAO_INICIAL, null,
                new TextoModelo("{{cliente}} cobra {{valorDivida}} do imóvel em {{enderecoImovel}}."),
                new TextoModelo("a) a condenação ao pagamento de {{valorDivida}}."), true);

        ModeloDocumento volta = DocumentoMapper.paraDominio(DocumentoMapper.paraEntidade(modelo));

        assertEquals(5L, volta.getId());
        assertEquals(modelo.getCodigo(), volta.getCodigo());
        assertEquals("Cobrança de aluguel", volta.getNome());
        assertEquals(TipoDocumento.PETICAO_INICIAL, volta.getTipo());
        assertNull(volta.getTitulo());
        assertEquals(modelo.getCorpo(), volta.getCorpo());
        assertEquals(modelo.getPedidos(), volta.getPedidos());
        assertTrue(volta.isEnderecaAoJuizo());
        assertEquals(Set.of("valorDivida", "enderecoImovel"), volta.camposEsperados());
    }
}
