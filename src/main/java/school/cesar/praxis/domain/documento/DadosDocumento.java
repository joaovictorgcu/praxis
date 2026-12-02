package school.cesar.praxis.domain.documento;

import school.cesar.praxis.domain.processo.Advogado;

import java.util.Map;

/** Value Object com os insumos de uma peca: dados dos autos + campos livres. */
public record DadosDocumento(String numeroProcesso,
                             String cliente,
                             String comarca,
                             Advogado advogado,
                             Map<String, String> campos) {

    public DadosDocumento {
        if (numeroProcesso == null || numeroProcesso.isBlank()) {
            throw new IllegalArgumentException("número do processo é obrigatório");
        }
        if (cliente == null || cliente.isBlank()) {
            throw new IllegalArgumentException("cliente é obrigatório");
        }
        if (comarca == null || comarca.isBlank()) {
            throw new IllegalArgumentException("comarca é obrigatória");
        }
        if (advogado == null) {
            throw new IllegalArgumentException("advogado subscritor é obrigatório");
        }
        campos = campos == null ? Map.of() : Map.copyOf(campos);
    }

    /**
     * Valor do campo livre ou o padrao. Campo em branco conta como nao
     * informado: a lacuna tem de aparecer na peca, e nao sumir em silencio.
     */
    public String campo(String chave, String padrao) {
        String valor = campos.get(chave);
        return valor == null || valor.isBlank() ? padrao : valor;
    }

    /** O valor informado para o campo declarado pelo gerador, ou o padrao dele. */
    public String campo(CampoDaPeca campo) {
        return campo(campo.nome(), campo.padrao());
    }
}
