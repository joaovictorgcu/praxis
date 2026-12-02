package school.cesar.praxis.domain.documento;

import java.util.List;

/** Peca concreta: peticao inicial (CPC art. 319). */
public class PeticaoInicial extends GeradorDocumento {

    static final CampoDaPeca FATOS = new CampoDaPeca(
            "fatos", "Dos Fatos", "Narrativa dos fatos", "(fatos a preencher)");
    static final CampoDaPeca FUNDAMENTOS = new CampoDaPeca(
            "fundamentos", "Do Direito", "Fundamentos jurídicos", "(fundamentos a preencher)");
    static final CampoDaPeca VALOR_CAUSA = new CampoDaPeca(
            "valorCausa", "Valor da Causa", "R$ 50.000,00", "R$ 0,00");
    static final CampoDaPeca PEDIDO_PRINCIPAL = new CampoDaPeca(
            "pedidoPrincipal", "Pedido Principal", "a condenação da ré ao pagamento do débito",
            "a condenação da ré na obrigação discutida");

    @Override
    protected String corpo(DadosDocumento dados) {
        return "DOS FATOS\n" + dados.campo(FATOS)
                + "\n\nDO DIREITO\n" + dados.campo(FUNDAMENTOS)
                + "\n\nDO VALOR DA CAUSA\nDá-se à causa o valor de "
                + dados.campo(VALOR_CAUSA) + ".";
    }

    @Override
    protected String pedidos(DadosDocumento dados) {
        return "DOS PEDIDOS\n"
                + "a) a citação da parte ré para, querendo, apresentar contestação;\n"
                + "b) a procedência integral dos pedidos, com "
                + dados.campo(PEDIDO_PRINCIPAL) + ";\n"
                + "c) a condenação da ré em custas processuais e honorários sucumbenciais;\n"
                + "d) a produção de todas as provas em direito admitidas.";
    }

    @Override
    public List<CampoDaPeca> camposEsperados() {
        return List.of(FATOS, FUNDAMENTOS, VALOR_CAUSA, PEDIDO_PRINCIPAL);
    }

    @Override
    public TipoDocumento tipo() {
        return TipoDocumento.PETICAO_INICIAL;
    }
}
