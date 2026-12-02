package school.cesar.praxis.domain.notificacao;

import java.util.List;

/**
 * Os avisos ja entregues no painel do escritorio, do mais antigo para o mais
 * recente. E o lado de leitura do canal "painel" da cadeia de notificadores:
 * as telas dependem deste contrato, e nao da classe de infraestrutura que
 * guarda os avisos.
 */
public interface MuralDeAvisos {

    List<Notificacao> getEntregues();
}
