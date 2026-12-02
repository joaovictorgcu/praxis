package school.cesar.praxis.domain.compartilhado;

import school.cesar.praxis.domain.processo.Processo;

import java.time.LocalDate;

/**
 * Unica regra de "pode ler os autos?", usada pelo {@link ProxyDeAcesso} para
 * peca e anexo - nao duplicada em nenhum outro lugar. Processo publico: o
 * proprio {@link ConteudoRestrito#podeSerLidoPor} ja responde sim. Em segredo
 * de justica: a OAB precisa estar habilitada nesta peca/anexo (idem) OU ter
 * acesso ativo e nao expirado ao processo inteiro.
 */
public final class PoliticaDeLeituraDosAutos {

    private PoliticaDeLeituraDosAutos() {
    }

    public static boolean podeLer(ConteudoRestrito conteudo, String oabSolicitante,
                                  VerificadorDeAcessoAoProcesso verificadorAcesso, LocalDate hoje) {
        if (conteudo.podeSerLidoPor(oabSolicitante)) {
            return true;
        }
        if (oabSolicitante == null || oabSolicitante.isBlank() || verificadorAcesso == null) {
            return false;
        }
        return verificadorAcesso.possuiAcessoAtivo(conteudo.getNumeroProcesso(), oabSolicitante, hoje);
    }

    /**
     * A mesma decisao para quem ja tem o conteudo em maos e vai mudar o texto
     * (editar, regenerar, restaurar, excluir): quem nao pode ler nao pode mexer.
     * Recusa com a mesma excecao do {@link ProxyDeAcesso}, para a API responder
     * 403 nos dois caminhos.
     */
    public static void exigirLeitura(ConteudoRestrito conteudo, String substantivo, Long id, String oabSolicitante,
                                     VerificadorDeAcessoAoProcesso verificadorAcesso, LocalDate hoje) {
        if (!podeLer(conteudo, oabSolicitante, verificadorAcesso, hoje)) {
            throw new ProxyDeAcesso.AcessoNegadoException(substantivo + " " + id
                    + " está em segredo de justiça e a OAB " + oabSolicitante + " não está habilitada nos autos");
        }
    }

    /**
     * Pode ler os autos do <b>processo</b> - e portanto produzir peca nele, que
     * leva dados dos autos e passa a integra-los? Processo publico: sim. Em
     * segredo de justica: so o advogado responsavel ou a OAB com acesso ativo
     * ao processo, concedido pelo chefe. Sem OAB identificada, nao.
     */
    public static boolean podeLerProcesso(Processo processo, String oabSolicitante,
                                          VerificadorDeAcessoAoProcesso verificadorAcesso, LocalDate hoje) {
        if (!processo.isSegredoJustica()) {
            return true;
        }
        if (oabSolicitante == null || oabSolicitante.isBlank()) {
            return false;
        }
        if (oabSolicitante.equalsIgnoreCase(processo.getResponsavel().oab())) {
            return true;
        }
        return verificadorAcesso != null
                && verificadorAcesso.possuiAcessoAtivo(processo.getNumero(), oabSolicitante, hoje);
    }
}
