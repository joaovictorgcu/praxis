package school.cesar.praxis.infrastructure.config;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.beans.factory.SmartInitializingSingleton;
import org.springframework.stereotype.Component;
import school.cesar.praxis.application.port.out.ModeloRepositorio;
import school.cesar.praxis.domain.documento.TipoDocumento;
import school.cesar.praxis.domain.modelo.CodigoModelo;
import school.cesar.praxis.domain.modelo.ModeloDocumento;
import school.cesar.praxis.domain.modelo.TextoModelo;

/**
 * Modelos de exemplo, para o cadastro nascer demonstravel: um que vai a juizo
 * e outro que nao se enderaca ao juizo.
 */
@Component
@ConditionalOnProperty(name = "praxis.modelos-iniciais", havingValue = "true",
        matchIfMissing = true)
public class ModelosIniciais implements SmartInitializingSingleton {

    private final ModeloRepositorio modelos;

    public ModelosIniciais(ModeloRepositorio modelos) {
        this.modelos = modelos;
    }

    /**
     * Roda depois de todos os singletons existirem e ANTES de o servidor web abrir a
     * porta (ContextRefreshedEvent dispara depois do servidor subir: um login no
     * primeiro segundo encontraria a tabela vazia). Roda tambem no @SpringBootTest.
     */
    @Override
    public void afterSingletonsInstantiated() {
        carregar();
    }

    public void carregar() {
        if (!modelos.listar().isEmpty()) {
            return;
        }

        modelos.salvar(new ModeloDocumento(
                CodigoModelo.de("COBRANCA_ALUGUEL"),
                "Cobrança de aluguel",
                TipoDocumento.PETICAO_INICIAL,
                null,
                new TextoModelo("""
                        DOS FATOS
                        {{cliente}} celebrou contrato de locação do imóvel situado em \
                        {{enderecoImovel}}, na comarca de {{comarca}}.
                        O locatário deixou de pagar os aluguéis, acumulando {{valorDivida}}.

                        DO DIREITO
                        Aplica-se a Lei 8.245/91, que autoriza a cobrança dos aluguéis vencidos."""),
                new TextoModelo("""
                        DOS PEDIDOS
                        a) a citação do réu para pagar ou contestar;
                        b) a condenação ao pagamento de {{valorDivida}}, com correção e juros;
                        c) a condenação em custas e honorários sucumbenciais."""),
                true));

        modelos.salvar(new ModeloDocumento(
                CodigoModelo.de("ACORDO_EXTRAJUDICIAL"),
                "Acordo extrajudicial",
                TipoDocumento.PECA_AVULSA,
                "Instrumento particular de acordo",
                new TextoModelo("""
                        As partes, sendo {{cliente}} de um lado e {{outraParte}} de outro, \
                        ajustam a composição amigável do litígio referente ao processo {{processo}}.

                        O valor ajustado é de {{valorAcordo}}, a ser pago em {{formaPagamento}}."""),
                new TextoModelo("""
                        CLÁUSULAS FINAIS
                        a) o cumprimento do acordo extingue a obrigação discutida;
                        b) as partes dão recíproca quitação;
                        c) elegem o foro da comarca de {{comarca}} para dirimir dúvidas."""),
                false));
    }
}
