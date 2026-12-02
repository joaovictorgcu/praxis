package school.cesar.praxis.domain.documento;

import java.util.List;

/** Peca concreta: contestacao (CPC art. 335 e 336). */
public class Contestacao extends GeradorDocumento {

    static final CampoDaPeca PRELIMINARES = new CampoDaPeca(
            "preliminares", "Das Preliminares", "Ilegitimidade passiva, incompetência, prescrição...",
            "(preliminares a preencher)");
    static final CampoDaPeca MERITO = new CampoDaPeca(
            "merito", "Do Mérito", "Impugnação específica dos fatos e do direito alegados",
            "(mérito a preencher)");

    @Override
    protected String corpo(DadosDocumento dados) {
        return "DAS PRELIMINARES\n" + dados.campo(PRELIMINARES)
                + "\n\nDO MÉRITO\n" + dados.campo(MERITO);
    }

    @Override
    protected String pedidos(DadosDocumento dados) {
        return "DOS PEDIDOS\n"
                + "a) o acolhimento das preliminares arguidas, com a extinção do feito;\n"
                + "b) subsidiariamente, a improcedência integral dos pedidos;\n"
                + "c) a condenação da parte autora em custas e honorários sucumbenciais.";
    }

    @Override
    public List<CampoDaPeca> camposEsperados() {
        return List.of(PRELIMINARES, MERITO);
    }

    @Override
    public TipoDocumento tipo() {
        return TipoDocumento.CONTESTACAO;
    }
}
