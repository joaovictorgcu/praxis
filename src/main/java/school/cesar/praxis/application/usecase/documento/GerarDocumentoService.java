package school.cesar.praxis.application.usecase.documento;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import school.cesar.praxis.application.port.in.DocumentosUseCases;
import school.cesar.praxis.application.port.out.DocumentoRepositorio;
import school.cesar.praxis.application.port.out.ModeloRepositorio;
import school.cesar.praxis.application.port.out.ProcessoRepositorio;
import school.cesar.praxis.application.port.out.VersaoDocumentoRepositorio;
import school.cesar.praxis.domain.compartilhado.EventoDeAuditoria;
import school.cesar.praxis.domain.compartilhado.PoliticaDeLeituraDosAutos;
import school.cesar.praxis.domain.compartilhado.ProxyDeAcesso;
import school.cesar.praxis.domain.compartilhado.RegistradorDeAuditoria;
import school.cesar.praxis.domain.compartilhado.Relogio;
import school.cesar.praxis.domain.compartilhado.ResultadoAcesso;
import school.cesar.praxis.domain.compartilhado.VerificadorDeAcessoAoProcesso;
import school.cesar.praxis.domain.documento.CampoDaPeca;
import school.cesar.praxis.domain.documento.DadosDocumento;
import school.cesar.praxis.domain.documento.DocumentoGerado;
import school.cesar.praxis.domain.documento.GeradorDocumento;
import school.cesar.praxis.domain.documento.OrigemVersao;
import school.cesar.praxis.domain.documento.TipoDocumento;
import school.cesar.praxis.domain.documento.VersaoDocumento;
import school.cesar.praxis.domain.modelo.CodigoModelo;
import school.cesar.praxis.domain.modelo.GeradorPorModelo;
import school.cesar.praxis.domain.notificacao.EventoProcesso;
import school.cesar.praxis.domain.notificacao.ObservadorProcesso;
import school.cesar.praxis.domain.processo.NumeroCnj;
import school.cesar.praxis.domain.processo.Processo;

import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.NoSuchElementException;
import java.util.Set;

/**
 * Casos de uso: gerar peca a partir de template (Template Method no dominio),
 * regenerar a peca com campos novos e dizer quais campos cada gerador pede.
 *
 * <p>A escolha do gerador e feita por tipo ou por modelo cadastrado; o conteudo e
 * produzido pelo dominio; o documento resultante herda o segredo de justica do
 * processo e a lista de OABs habilitadas, que o Proxy vai conferir na leitura.
 * A peca guarda o modelo e os campos usados, e o texto gerado vira a versao 1
 * em {@code documento_versao} - tudo na mesma transacao.
 *
 * <p>Em processo sob segredo de justica, gerar exige poder ler os autos: a peca
 * leva dados deles e quem a gera entra na lista de OABs habilitadas. Sem essa
 * checagem, gerar seria um atalho para se habilitar sem passar pelo chefe.
 */
@Service
public class GerarDocumentoService implements DocumentosUseCases.GerarDocumento,
        DocumentosUseCases.RegenerarDocumento,
        DocumentosUseCases.ListarPecasCompiladas,
        DocumentosUseCases.ConsultarCamposDeGeracao {

    /** Tipo do evento na auditoria de acesso quando a geracao e barrada pelo sigilo. */
    static final String EVENTO_GERACAO_NEGADA = "GERACAO_NEGADA";

    private final ProcessoRepositorio processos;
    private final DocumentoRepositorio documentos;
    private final VersaoDocumentoRepositorio versoes;
    private final ModeloRepositorio modelos;
    private final Map<TipoDocumento, GeradorDocumento> geradores =
            new EnumMap<>(TipoDocumento.class);
    private final ObservadorProcesso observador;
    private final VerificadorDeAcessoAoProcesso verificadorAcesso;
    private final RegistradorDeAuditoria auditoria;
    private final Relogio relogio;

    public GerarDocumentoService(ProcessoRepositorio processos,
                                 DocumentoRepositorio documentos,
                                 VersaoDocumentoRepositorio versoes,
                                 ModeloRepositorio modelos,
                                 List<GeradorDocumento> geradoresDisponiveis,
                                 ObservadorProcesso observador,
                                 VerificadorDeAcessoAoProcesso verificadorAcesso,
                                 RegistradorDeAuditoria auditoria,
                                 Relogio relogio) {
        this.processos = processos;
        this.documentos = documentos;
        this.versoes = versoes;
        this.modelos = modelos;
        for (GeradorDocumento gerador : geradoresDisponiveis) {
            this.geradores.put(gerador.tipo(), gerador);
        }
        this.observador = observador;
        this.verificadorAcesso = verificadorAcesso;
        this.auditoria = auditoria;
        this.relogio = relogio;
    }

    @Override
    @Transactional
    public DocumentoGerado executar(DocumentosUseCases.GerarDocumento.Comando comando) {
        NumeroCnj numero = NumeroCnj.de(comando.numeroProcesso());
        Processo processo = carregarProcesso(numero);
        exigirLeituraDosAutos(processo, comando);

        String codigoModelo = vazioComoNulo(comando.codigoModelo());
        GeradorDocumento gerador = escolherGerador(codigoModelo, comando.tipo());
        Map<String, String> campos = comando.campos() == null ? Map.of() : comando.campos();
        String conteudo = gerador.gerar(dadosDo(processo, campos));

        // Sem solicitante identificado por OAB (carga de exemplo, escritorio
        // logado), a peca sai em nome do advogado responsavel pelos autos.
        String oabSolicitante = vazioComoNulo(comando.oabSolicitante());
        Set<String> habilitadas = new LinkedHashSet<>();
        habilitadas.add(processo.getResponsavel().oab());
        if (oabSolicitante != null) {
            habilitadas.add(oabSolicitante);
        }

        // O tipo vem do gerador, e nao do comando: quem usa modelo cadastrado
        // produz a peca que o modelo declara.
        TipoDocumento tipo = gerador.tipo();
        DocumentoGerado documento = documentos.salvar(new DocumentoGerado(
                null,
                numero,
                tipo,
                conteudo,
                relogio.hoje(),
                oabSolicitante == null ? processo.getResponsavel().oab() : oabSolicitante,
                processo.isSegredoJustica(),
                habilitadas,
                codigoModelo == null ? null : CodigoModelo.de(codigoModelo).valor(),
                campos,
                1));

        versoes.registrar(new VersaoDocumento(null, documento.getId(), 1, documento.getConteudo(),
                OrigemVersao.GERACAO, documento.getGeradoPorOab(), comando.nomeSolicitante(), relogio.agora(),
                codigoModelo == null
                        ? "Gerada pela peça compilada (" + tipo.rotulo() + ")"
                        : "Gerada pelo modelo " + documento.getModeloCodigo()));

        observador.notificar(new EventoProcesso.DocumentoGerado(
                numero.valor(), processo.getResponsavel(), tipo.rotulo()));
        return documento;
    }

    /**
     * Regenera com o mesmo gerador da geracao. Os campos novos sao mesclados
     * sobre os guardados: quem corrige so a data nao precisa redigitar o resto.
     * O estado da peca (State) decide se o texto ainda pode mudar.
     */
    @Override
    @Transactional
    public DocumentoGerado executar(DocumentosUseCases.RegenerarDocumento.Comando comando) {
        DocumentoGerado documento = documentos.carregar(comando.documentoId());
        PoliticaDeLeituraDosAutos.exigirLeitura(documento, "documento", documento.getId(), comando.autorOab(),
                verificadorAcesso, relogio.hoje());
        Processo processo = carregarProcesso(documento.getNumeroProcesso());

        Map<String, String> campos = new LinkedHashMap<>(documento.getCamposGeracao());
        Set<String> alterados = new LinkedHashSet<>();
        if (comando.campos() != null) {
            comando.campos().forEach((chave, valor) -> {
                if (chave != null && !chave.isBlank() && valor != null && !valor.isBlank()
                        && !valor.trim().equals(campos.get(chave.trim()))) {
                    campos.put(chave.trim(), valor.trim());
                    alterados.add(chave.trim());
                }
            });
        }

        GeradorDocumento gerador = escolherGerador(documento.getModeloCodigo(), documento.getTipo());
        documento.regenerar(gerador.gerar(dadosDo(processo, campos)), campos);
        DocumentoGerado salvo = documentos.salvar(documento);
        versoes.registrar(new VersaoDocumento(null, salvo.getId(), salvo.getVersaoAtual(), salvo.getConteudo(),
                OrigemVersao.REGENERACAO, comando.autorOab(), comando.autorNome(), relogio.agora(),
                resumoDaRegeneracao(documento.getModeloCodigo(), alterados)));
        return salvo;
    }

    /** As pecas com gerador compilado e os campos que cada uma declara, na ordem do enum. */
    @Override
    public List<PecaCompilada> executar() {
        return geradores.values().stream()
                .map(gerador -> new PecaCompilada(gerador.tipo(), gerador.tipo().rotulo(), gerador.camposEsperados()))
                .toList();
    }

    /**
     * Campos que o gerador original da peca espera, na ordem dele, ja com o
     * valor usado da ultima vez. Campo guardado que o gerador nao declara mais
     * (modelo editado ou removido) vai no fim, para nao se perder.
     */
    @Override
    @Transactional(readOnly = true)
    public Map<String, String> executar(DocumentoGerado documento) {
        Map<String, String> campos = new LinkedHashMap<>();
        try {
            for (CampoDaPeca campo : escolherGerador(documento.getModeloCodigo(), documento.getTipo())
                    .camposEsperados()) {
                campos.put(campo.nome(), "");
            }
        } catch (NoSuchElementException | IllegalArgumentException geradorIndisponivel) {
            // O modelo foi removido depois da geracao: restam os campos guardados na peca.
        }
        campos.putAll(documento.getCamposGeracao());
        return campos;
    }

    // --- Apoio ---

    /**
     * Segredo de justica (CPC art. 189): so gera peca quem pode ler os autos -
     * o responsavel ou a OAB com acesso ativo ao processo. Comando sem OAB
     * ({@code null}) e chamada interna (carga de exemplo, testes) e sai em
     * nome do responsavel. A tentativa barrada fica na auditoria de acesso.
     */
    private void exigirLeituraDosAutos(Processo processo, DocumentosUseCases.GerarDocumento.Comando comando) {
        String oab = comando.oabSolicitante();
        if (oab == null || PoliticaDeLeituraDosAutos.podeLerProcesso(processo, oab, verificadorAcesso, relogio.hoje())) {
            return;
        }
        String motivo = "geração de peça recusada: processo em segredo de justiça e OAB sem acesso aos autos";
        auditoria.registrar(new EventoDeAuditoria(EVENTO_GERACAO_NEGADA, null, null, processo.getNumero(),
                vazioComoNulo(oab), null, comando.nomeSolicitante(), relogio.agora(), ResultadoAcesso.NEGADO, motivo));
        throw new ProxyDeAcesso.AcessoNegadoException("o processo " + processo.getNumero().valor()
                + " está em segredo de justiça e a OAB " + (oab.isBlank() ? "(não informada)" : oab)
                + " não tem acesso aos autos: solicite o acesso ao processo antes de gerar peça");
    }

    private Processo carregarProcesso(NumeroCnj numero) {
        return processos.porNumero(numero)
                .orElseThrow(() -> new NoSuchElementException(
                        "processo não encontrado: " + numero.valor()));
    }

    private static DadosDocumento dadosDo(Processo processo, Map<String, String> campos) {
        return new DadosDocumento(
                processo.getNumero().valor(),
                processo.getCliente(),
                processo.getComarca(),
                processo.getResponsavel(),
                campos);
    }

    /**
     * Modelo cadastrado tem precedencia; sem modelo, vale a peca compilada.
     * Os dois caminhos devolvem um {@code GeradorDocumento}, entao o resto do
     * caso de uso nao sabe qual foi escolhido.
     */
    private GeradorDocumento escolherGerador(String codigoModelo, TipoDocumento tipo) {
        if (codigoModelo != null) {
            CodigoModelo codigo = CodigoModelo.de(codigoModelo);
            return new GeradorPorModelo(modelos.porCodigo(codigo)
                    .orElseThrow(() -> new NoSuchElementException(
                            "modelo não encontrado: " + codigo)));
        }
        if (tipo == null) {
            throw new IllegalArgumentException(
                    "informe o tipo da peça ou o código de um modelo cadastrado");
        }
        GeradorDocumento compilado = geradores.get(tipo);
        if (compilado == null) {
            throw new IllegalArgumentException(
                    "a peça " + tipo + " não tem gerador compilado;"
                            + " informe o código de um modelo cadastrado");
        }
        return compilado;
    }

    private static String resumoDaRegeneracao(String modelo, Set<String> alterados) {
        String origem = modelo == null ? "pela peça compilada" : "pelo modelo " + modelo;
        return alterados.isEmpty()
                ? "Regenerada " + origem + " com os mesmos campos"
                : "Regenerada " + origem + "; campos alterados: " + String.join(", ", alterados);
    }

    private static String vazioComoNulo(String valor) {
        return valor == null || valor.isBlank() ? null : valor.trim();
    }
}
