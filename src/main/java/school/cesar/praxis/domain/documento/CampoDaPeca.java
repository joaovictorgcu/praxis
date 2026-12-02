package school.cesar.praxis.domain.documento;

import java.util.regex.Pattern;

/**
 * Value Object: um campo livre que a peca pede a quem a gera - tudo o que nao
 * vem dos autos.
 *
 * <p>E declarado uma unica vez, pelo proprio {@link GeradorDocumento}, e atende
 * a tres leitores sem que nenhum deles repita o nome do campo:
 * <ul>
 *   <li>o texto da peca, que usa o valor informado ou o {@code padrao};</li>
 *   <li>a tela de geracao, que monta um input com {@code rotulo} e {@code orientacao};</li>
 *   <li>a regeneracao, que reapresenta os campos na mesma ordem.</li>
 * </ul>
 *
 * @param nome       chave do campo no mapa de campos da geracao (ex.: {@code valorCausa})
 * @param rotulo     como o campo se chama na tela
 * @param orientacao dica do que escrever
 * @param padrao     texto que entra na peca quando o campo nao e informado
 */
public record CampoDaPeca(String nome, String rotulo, String orientacao, String padrao) {

    /** O mesmo formato aceito pelos marcadores {@code {{campo}}} dos modelos. */
    private static final Pattern NOME_VALIDO = Pattern.compile("[a-zA-Z][a-zA-Z0-9_]*");

    public CampoDaPeca {
        if (nome == null || !NOME_VALIDO.matcher(nome).matches()) {
            throw new IllegalArgumentException("nome de campo inválido: " + nome);
        }
        if (rotulo == null || rotulo.isBlank()) {
            throw new IllegalArgumentException("campo " + nome + " exige rótulo");
        }
        if (padrao == null || padrao.isBlank()) {
            throw new IllegalArgumentException("campo " + nome + " exige o texto padrão");
        }
        orientacao = orientacao == null ? "" : orientacao;
    }

    /**
     * Campo de modelo cadastrado: o cadastro so conhece o nome do marcador, e a
     * lacuna aparece na peca do mesmo jeito que o Interpreter a escreve.
     */
    public static CampoDaPeca deMarcador(String nome) {
        return new CampoDaPeca(nome, nome, "valor de " + nome, "(" + nome + " a preencher)");
    }
}
