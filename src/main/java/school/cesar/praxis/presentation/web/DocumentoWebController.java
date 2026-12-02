package school.cesar.praxis.presentation.web;

import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;
import school.cesar.praxis.application.port.in.DocumentosUseCases;
import school.cesar.praxis.application.port.in.DocumentosUseCases.ListarPecasCompiladas.PecaCompilada;
import school.cesar.praxis.application.port.in.ModelosUseCases;
import school.cesar.praxis.domain.compartilhado.ProxyDeAcesso;
import school.cesar.praxis.domain.documento.CampoDaPeca;
import school.cesar.praxis.domain.documento.DocumentoGerado;
import school.cesar.praxis.domain.documento.TipoDocumento;
import school.cesar.praxis.presentation.web.seguranca.SomenteChefe;
import school.cesar.praxis.presentation.web.seguranca.UsuarioLogado;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.NoSuchElementException;
import java.util.function.Supplier;

/**
 * Telas de pecas ({@code /painel/documentos}): geracao por template, ficha da
 * peca, texto versionado e fluxo de aprovacao. Nao contem regra - traduz
 * formulario em caso de uso, e o que a tela mostra ou esconde ela pergunta ao
 * agregado ({@link DocumentoGerado#admiteEdicao()},
 * {@link DocumentoGerado#podeSerExcluidoPor(String, boolean)}).
 *
 * <p>Os campos do formulario de geracao nao estao escritos aqui: vem de
 * {@link DocumentosUseCases.ListarPecasCompiladas}, que le o que cada gerador
 * declara. Peca nova com campo novo aparece na tela sem tocar neste arquivo.
 *
 * <p>A OAB do solicitante nao e digitada: vem do {@link UsuarioLogado} da
 * sessao. Assim o Proxy de segredo de justica confere quem realmente esta
 * logado, e nao uma OAB informada a mao.
 */
@Controller
@RequestMapping("/painel")
public class DocumentoWebController {

    /** Prefixo dos inputs dos campos livres da peca: {@code campo_fatos}, {@code campo_valorDivida}. */
    private static final String PREFIXO_CAMPO = "campo_";

    private final DocumentosUseCases.GerarDocumento gerar;
    private final DocumentosUseCases.ListarPecasCompiladas pecasCompiladas;
    private final DocumentosUseCases.ConsultarCamposDeGeracao camposDeGeracao;
    private final DocumentosUseCases.ListarDocumentos listar;
    private final DocumentosUseCases.BaixarDocumento baixar;
    private final DocumentosUseCases.EnviarDocumentoParaRevisao enviarParaRevisao;
    private final DocumentosUseCases.AprovarDocumento aprovar;
    private final DocumentosUseCases.RejeitarDocumento rejeitar;
    private final DocumentosUseCases.DesfazerDecisaoDocumento desfazer;
    private final DocumentosUseCases.ProtocolarDocumento protocolar;
    private final DocumentosUseCases.HabilitarOab habilitarOab;
    private final DocumentosUseCases.EditarDocumento editar;
    private final DocumentosUseCases.RegenerarDocumento regenerar;
    private final DocumentosUseCases.RestaurarVersao restaurar;
    private final DocumentosUseCases.ExcluirDocumento excluir;
    private final DocumentosUseCases.ConsultarVersoes versoes;
    private final ModelosUseCases.ListarModelos listarModelos;

    public DocumentoWebController(DocumentosUseCases.GerarDocumento gerar,
                                  DocumentosUseCases.ListarPecasCompiladas pecasCompiladas,
                                  DocumentosUseCases.ConsultarCamposDeGeracao camposDeGeracao,
                                  DocumentosUseCases.ListarDocumentos listar,
                                  DocumentosUseCases.BaixarDocumento baixar,
                                  DocumentosUseCases.EnviarDocumentoParaRevisao enviarParaRevisao,
                                  DocumentosUseCases.AprovarDocumento aprovar,
                                  DocumentosUseCases.RejeitarDocumento rejeitar,
                                  DocumentosUseCases.DesfazerDecisaoDocumento desfazer,
                                  DocumentosUseCases.ProtocolarDocumento protocolar,
                                  DocumentosUseCases.HabilitarOab habilitarOab,
                                  DocumentosUseCases.EditarDocumento editar,
                                  DocumentosUseCases.RegenerarDocumento regenerar,
                                  DocumentosUseCases.RestaurarVersao restaurar,
                                  DocumentosUseCases.ExcluirDocumento excluir,
                                  DocumentosUseCases.ConsultarVersoes versoes,
                                  ModelosUseCases.ListarModelos listarModelos) {
        this.gerar = gerar;
        this.pecasCompiladas = pecasCompiladas;
        this.camposDeGeracao = camposDeGeracao;
        this.listar = listar;
        this.baixar = baixar;
        this.enviarParaRevisao = enviarParaRevisao;
        this.aprovar = aprovar;
        this.rejeitar = rejeitar;
        this.desfazer = desfazer;
        this.protocolar = protocolar;
        this.habilitarOab = habilitarOab;
        this.editar = editar;
        this.regenerar = regenerar;
        this.restaurar = restaurar;
        this.excluir = excluir;
        this.versoes = versoes;
        this.listarModelos = listarModelos;
    }

    // --- Geracao ---

    @GetMapping("/documentos")
    public String documentos(@RequestParam(required = false) String processo, Model model) {
        model.addAttribute("processoFiltro", processo);
        model.addAttribute("documentos", listar.executar(processo));
        return comOpcoesDoFormulario(model);
    }

    /**
     * Os campos livres chegam como {@code campo_<nome>}, um input por campo que
     * o gerador declara (peca compilada) ou por marcador do modelo. O nome
     * simples ({@code fatos=...}) continua aceito para os campos das pecas
     * compiladas, que e como o formulario os enviava antes.
     */
    @PostMapping("/documentos")
    public String gerarDocumento(@RequestParam String numeroProcesso,
                                 @RequestParam TipoDocumento tipo,
                                 @RequestParam(required = false) String codigoModelo,
                                 @RequestParam(required = false) String camposLivres,
                                 @RequestParam Map<String, String> todosOsParametros,
                                 UsuarioLogado usuario,
                                 Model model) {
        Map<String, String> campos = new LinkedHashMap<>();
        for (PecaCompilada peca : pecasCompiladas.executar()) {
            for (CampoDaPeca campo : peca.campos()) {
                adicionar(campos, campo.nome(), todosOsParametros.get(campo.nome()));
            }
        }
        todosOsParametros.forEach((nome, valor) -> {
            if (nome.startsWith(PREFIXO_CAMPO)) {
                adicionar(campos, nome.substring(PREFIXO_CAMPO.length()), valor);
            }
        });
        campos.putAll(lerCamposLivres(camposLivres)); // compatibilidade: "campo=valor" por linha

        model.addAttribute("processoFiltro", numeroProcesso);
        try {
            DocumentoGerado documento = gerar.executar(new DocumentosUseCases.GerarDocumento.Comando(
                    numeroProcesso, tipo, campos, usuario.oab(), vazioComoNulo(codigoModelo), usuario.nome()));
            model.addAttribute("previa", documento.getConteudo());
            model.addAttribute("documentoGerado", documento.getId());
            model.addAttribute("mensagem", "Peça #" + documento.getId() + " gerada como rascunho.");
        } catch (IllegalArgumentException | IllegalStateException | NoSuchElementException
                 | ProxyDeAcesso.AcessoNegadoException falha) {
            model.addAttribute("erro", falha.getMessage());
        }

        model.addAttribute("documentos", listar.executar(numeroProcesso));
        return comOpcoesDoFormulario(model);
    }

    // --- Ficha da peca ---

    /** Leitura passa pelo Proxy com a OAB de quem esta logado. */
    @GetMapping("/documentos/{id}")
    public String verDocumento(@PathVariable Long id, UsuarioLogado usuario, Model model) {
        fichaDaPeca(id, usuario, model);
        return comOpcoesDoFormulario(model);
    }

    /** Texto de uma versao anterior, ao lado da ficha da peca (leitura auditada pelo Proxy). */
    @GetMapping("/documentos/{id}/versoes/{numero}")
    public String verVersao(@PathVariable Long id, @PathVariable int numero, UsuarioLogado usuario, Model model) {
        if (fichaDaPeca(id, usuario, model)) {
            try {
                model.addAttribute("versaoVista",
                        versoes.versao(id, numero, usuario.oab(), usuario.id(), usuario.nome()));
            } catch (NoSuchElementException | IllegalArgumentException falha) {
                model.addAttribute("erro", falha.getMessage());
            }
        }
        return comOpcoesDoFormulario(model);
    }

    /** Comparacao linha a linha entre duas versoes (LCS no dominio). */
    @GetMapping("/documentos/{id}/comparar")
    public String comparar(@PathVariable Long id,
                           @RequestParam int de,
                           @RequestParam int para,
                           UsuarioLogado usuario,
                           Model model) {
        if (fichaDaPeca(id, usuario, model)) {
            try {
                model.addAttribute("comparacao",
                        versoes.comparar(id, de, para, usuario.oab(), usuario.id(), usuario.nome()));
            } catch (NoSuchElementException | IllegalArgumentException falha) {
                model.addAttribute("erro", falha.getMessage());
            }
        }
        return comOpcoesDoFormulario(model);
    }

    /**
     * Monta a ficha da peca no modelo da tela. Devolve {@code false} quando a
     * leitura foi recusada (sigilo) ou a peca nao existe - a tela mostra o erro.
     */
    private boolean fichaDaPeca(Long id, UsuarioLogado usuario, Model model) {
        try {
            DocumentoGerado documento = baixar.executar(id, usuario.oab(), usuario.id(), usuario.nome());
            model.addAttribute("previa", documento.getConteudo());
            model.addAttribute("documentoGerado", documento.getId());
            model.addAttribute("statusDocumento", documento.getStatus().nome());
            model.addAttribute("historico", documento.getHistorico());
            model.addAttribute("oabsHabilitadas", documento.getOabsHabilitadas());
            model.addAttribute("versaoAtual", documento.getVersaoAtual());
            model.addAttribute("modeloCodigo", documento.getModeloCodigo());
            model.addAttribute("tipoDocumento", documento.getTipo());
            model.addAttribute("camposRegeneracao", camposDeGeracao.executar(documento));
            model.addAttribute("editavel", documento.admiteEdicao());
            model.addAttribute("excluivel", documento.podeSerExcluidoPor(usuario.oab(), usuario.chefe()));
            model.addAttribute("versoes", versoes.listar(documento.getId()));
            model.addAttribute("documentos", listar.executar(documento.getNumeroProcesso().valor()));
            model.addAttribute("processoFiltro", documento.getNumeroProcesso().valor());
            return true;
        } catch (ProxyDeAcesso.AcessoNegadoException negado) {
            model.addAttribute("erro", negado.getMessage());
            model.addAttribute("documentos", listar.executar(null));
        } catch (NoSuchElementException | IllegalArgumentException falha) {
            model.addAttribute("erro", "documento não encontrado: " + id);
            model.addAttribute("documentos", listar.executar(null));
        }
        return false;
    }

    // --- Texto versionado da peca ---

    @PostMapping("/documentos/{id}/editar")
    public String editarTexto(@PathVariable Long id,
                              @RequestParam String conteudo,
                              @RequestParam(required = false) String resumo,
                              UsuarioLogado usuario,
                              RedirectAttributes flash) {
        return executarERedirecionar(flash, "/painel/documentos/" + id,
                "Texto da peça #" + id + " salvo como nova versão.",
                () -> editar.executar(new DocumentosUseCases.EditarDocumento.Comando(
                        id, conteudo, resumo, usuario.oab(), usuario.nome())));
    }

    @PostMapping("/documentos/{id}/regenerar")
    public String regenerarTexto(@PathVariable Long id,
                                 @RequestParam Map<String, String> todosOsParametros,
                                 UsuarioLogado usuario,
                                 RedirectAttributes flash) {
        Map<String, String> campos = new LinkedHashMap<>();
        todosOsParametros.forEach((nome, valor) -> {
            if (nome.startsWith(PREFIXO_CAMPO)) {
                adicionar(campos, nome.substring(PREFIXO_CAMPO.length()), valor);
            }
        });
        return executarERedirecionar(flash, "/painel/documentos/" + id,
                "Peça #" + id + " regenerada pelo gerador original: nova versão criada.",
                () -> regenerar.executar(new DocumentosUseCases.RegenerarDocumento.Comando(
                        id, campos, usuario.oab(), usuario.nome())));
    }

    @PostMapping("/documentos/{id}/versoes/{numero}/restaurar")
    public String restaurarVersao(@PathVariable Long id,
                                  @PathVariable int numero,
                                  UsuarioLogado usuario,
                                  RedirectAttributes flash) {
        return executarERedirecionar(flash, "/painel/documentos/" + id,
                "Texto da versão " + numero + " restaurado como nova versão da peça #" + id + ".",
                () -> restaurar.executar(new DocumentosUseCases.RestaurarVersao.Comando(
                        id, numero, usuario.oab(), usuario.nome())));
    }

    @PostMapping("/documentos/{id}/excluir")
    public String excluirRascunho(@PathVariable Long id, UsuarioLogado usuario, RedirectAttributes flash) {
        try {
            excluir.executar(new DocumentosUseCases.ExcluirDocumento.Comando(
                    id, usuario.oab(), usuario.chefe(), usuario.id(), usuario.nome()));
            flash.addFlashAttribute("mensagem", "Rascunho #" + id + " excluído; a exclusão ficou na auditoria.");
            return "redirect:/painel/documentos";
        } catch (IllegalArgumentException | IllegalStateException | NoSuchElementException
                 | ProxyDeAcesso.AcessoNegadoException falha) {
            flash.addFlashAttribute("erro", falha.getMessage());
            return "redirect:/painel/documentos/" + id;
        }
    }

    // --- Fluxo de aprovacao (State + Command) ---

    @PostMapping("/documentos/{id}/enviar-revisao")
    public String enviarParaRevisao(@PathVariable Long id, RedirectAttributes flash) {
        return executarERedirecionar(flash, "/painel/documentos/" + id,
                "Peça #" + id + " enviada para revisão do chefe.",
                () -> enviarParaRevisao.executar(new DocumentosUseCases.EnviarDocumentoParaRevisao.Comando(id)));
    }

    @SomenteChefe
    @PostMapping("/documentos/{id}/aprovar")
    public String aprovar(@PathVariable Long id,
                          @RequestParam(required = false) String comentario,
                          UsuarioLogado usuario,
                          RedirectAttributes flash) {
        return executarERedirecionar(flash, "/painel/documentos/" + id,
                "Peça #" + id + " aprovada.",
                () -> aprovar.executar(new DocumentosUseCases.AprovarDocumento.Comando(
                        id, usuario.oab(), vazioComoNulo(comentario) == null ? "de acordo" : comentario)));
    }

    @SomenteChefe
    @PostMapping("/documentos/{id}/rejeitar")
    public String rejeitar(@PathVariable Long id,
                           @RequestParam(required = false) String motivo,
                           UsuarioLogado usuario,
                           RedirectAttributes flash) {
        return executarERedirecionar(flash, "/painel/documentos/" + id,
                "Peça #" + id + " rejeitada.",
                () -> rejeitar.executar(new DocumentosUseCases.RejeitarDocumento.Comando(id, usuario.oab(), motivo)));
    }

    @SomenteChefe
    @PostMapping("/documentos/{id}/desfazer")
    public String desfazer(@PathVariable Long id, RedirectAttributes flash) {
        return executarERedirecionar(flash, "/painel/documentos/" + id,
                "Última decisão sobre a peça #" + id + " desfeita.",
                () -> desfazer.executar(new DocumentosUseCases.DesfazerDecisaoDocumento.Comando(id)));
    }

    @PostMapping("/documentos/{id}/protocolar")
    public String protocolar(@PathVariable Long id, RedirectAttributes flash) {
        return executarERedirecionar(flash, "/painel/documentos/" + id,
                "Peça #" + id + " protocolada.",
                () -> protocolar.executar(new DocumentosUseCases.ProtocolarDocumento.Comando(id)));
    }

    /** Habilitar OAB em peca sigilosa: so o chefe amplia o acesso aos autos. */
    @SomenteChefe
    @PostMapping("/documentos/{id}/oabs")
    public String habilitarOab(@PathVariable Long id, @RequestParam String oab, RedirectAttributes flash) {
        return executarERedirecionar(flash, "/painel/documentos/" + id,
                "OAB " + oab + " habilitada na peça #" + id + ".",
                () -> habilitarOab.executar(new DocumentosUseCases.HabilitarOab.Comando(id, oab)));
    }

    // --- Apoio ---

    private String comOpcoesDoFormulario(Model model) {
        model.addAttribute("tipos", TipoDocumento.values());
        model.addAttribute("pecasCompiladas", pecasCompiladas.executar());
        model.addAttribute("modelos", listarModelos.executar());
        return "documentos";
    }

    /**
     * Padrao POST-redirect-GET: a acao roda, o resultado vai como flash e a tela
     * e recarregada por GET - F5 nao repete a acao. Falha de dominio vira
     * mensagem na pagina, nunca 500.
     */
    private static String executarERedirecionar(RedirectAttributes flash, String destino,
                                                String sucesso, Supplier<?> acao) {
        try {
            acao.get();
            flash.addFlashAttribute("mensagem", sucesso);
        } catch (IllegalArgumentException | IllegalStateException | NoSuchElementException
                 | ProxyDeAcesso.AcessoNegadoException falha) {
            flash.addFlashAttribute("erro", falha.getMessage());
        }
        return "redirect:" + destino;
    }

    private static String vazioComoNulo(String valor) {
        return valor == null || valor.isBlank() ? null : valor;
    }

    private static void adicionar(Map<String, String> campos, String chave, String valor) {
        if (valor != null && !valor.isBlank()) {
            campos.put(chave, valor);
        }
    }

    /** Campos do modelo vem do formulario como "campo=valor", um por linha. */
    private static Map<String, String> lerCamposLivres(String texto) {
        Map<String, String> campos = new LinkedHashMap<>();
        if (texto == null || texto.isBlank()) {
            return campos;
        }
        for (String linha : texto.split("\\R")) {
            int separador = linha.indexOf('=');
            if (separador > 0) {
                adicionar(campos, linha.substring(0, separador).trim(),
                        linha.substring(separador + 1).trim());
            }
        }
        return campos;
    }
}
