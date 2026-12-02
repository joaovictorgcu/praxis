package school.cesar.praxis.presentation.web;

import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;
import school.cesar.praxis.application.port.in.ClienteUseCase;
import school.cesar.praxis.application.port.in.DocumentosUseCases;
import school.cesar.praxis.application.port.in.PrazosUseCases;
import school.cesar.praxis.application.port.in.PrazosUseCases.ConsultarAgenda.ItemAgenda;
import school.cesar.praxis.application.port.in.ProcessosUseCases;
import school.cesar.praxis.domain.compartilhado.Relogio;
import school.cesar.praxis.domain.notificacao.MuralDeAvisos;
import school.cesar.praxis.domain.notificacao.Notificacao;
import school.cesar.praxis.domain.prazo.OrigemVarredura;
import school.cesar.praxis.domain.processo.Processo;
import school.cesar.praxis.presentation.web.seguranca.UsuarioLogado;

import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Painel do dia ({@code /painel}): agenda de prazos, resumo do que exige acao,
 * avisos entregues e a varredura manual do motor de prazos. Nao contem regra -
 * o que e "critico" e o que e "meu" quem diz e o {@link ItemAgenda}; aqui so se
 * traduz a tela em caso de uso.
 *
 * <p>A data de hoje vem do {@link Relogio}, o mesmo que o motor usa: a tela e a
 * varredura nunca discordam sobre que dia e.
 */
@Controller
@RequestMapping("/painel")
public class AgendaWebController {

    /** Horizonte da agenda quando a tela nao informa "ate". */
    static final int JANELA_PADRAO_EM_DIAS = 30;

    private final PrazosUseCases.ConsultarAgenda agenda;
    private final PrazosUseCases.VarrerPrazos varredura;
    private final PrazosUseCases.ListarVarreduras listarVarreduras;
    private final DocumentosUseCases.ListarDocumentos listarDocumentos;
    private final ProcessosUseCases.ListarProcessos listarProcessos;
    private final ClienteUseCase clientes;
    private final MuralDeAvisos avisos;
    private final Relogio relogio;

    public AgendaWebController(PrazosUseCases.ConsultarAgenda agenda,
                               PrazosUseCases.VarrerPrazos varredura,
                               PrazosUseCases.ListarVarreduras listarVarreduras,
                               DocumentosUseCases.ListarDocumentos listarDocumentos,
                               ProcessosUseCases.ListarProcessos listarProcessos,
                               ClienteUseCase clientes,
                               MuralDeAvisos avisos,
                               Relogio relogio) {
        this.agenda = agenda;
        this.varredura = varredura;
        this.listarVarreduras = listarVarreduras;
        this.listarDocumentos = listarDocumentos;
        this.listarProcessos = listarProcessos;
        this.clientes = clientes;
        this.avisos = avisos;
        this.relogio = relogio;
    }

    @GetMapping
    public String agenda(@RequestParam(required = false) String ate, UsuarioLogado usuario, Model model) {
        LocalDate hoje = relogio.hoje();
        LocalDate limite = hoje.plusDays(JANELA_PADRAO_EM_DIAS);
        if (ate != null && !ate.isBlank()) {
            try {
                limite = LocalDate.parse(ate);
            } catch (DateTimeParseException invalida) {
                model.addAttribute("erro", "data inválida: " + ate + " (use AAAA-MM-DD)");
            }
        }
        var itens = agenda.executar(limite);
        var documentos = listarDocumentos.executar(null);

        model.addAttribute("hoje", hoje);
        model.addAttribute("limite", limite);
        model.addAttribute("itens", itens);
        model.addAttribute("avisos", avisosMaisRecentesPrimeiro());
        model.addAttribute("varreduras", listarVarreduras.executar(5));

        // Resumo do dia: o que exige acao de quem esta logado.
        model.addAttribute("vencidos", itens.stream().filter(ItemAgenda::vencido).count());
        model.addAttribute("criticos", itens.stream().filter(ItemAgenda::critico).count());
        model.addAttribute("meus", usuario == null ? 0 : itens.stream()
                .filter(item -> item.sobResponsabilidadeDe(usuario.oab())).count());
        model.addAttribute("emRevisao", documentos.stream()
                .filter(d -> "EM_REVISAO".equals(d.status())).count());
        model.addAttribute("rascunhos", documentos.stream()
                .filter(d -> "RASCUNHO".equals(d.status()) || "REJEITADO".equals(d.status())).count());

        // Carteira do escritorio: os dois cartoes de contexto do dashboard.
        var carteira = listarProcessos.executar();
        model.addAttribute("processos", carteira.size());
        model.addAttribute("processosSigilosos", carteira.stream().filter(Processo::isSegredoJustica).count());
        model.addAttribute("clientesAtivos", clientes.listarClientes().size());
        model.addAttribute("clientesTotal", clientes.listarTodosOsClientes().size());
        return "painel";
    }

    /**
     * O painel mostra so os primeiros avisos: tem de ser os mais novos, senao o
     * alerta que a varredura acabou de emitir fica escondido atras dos antigos.
     */
    private List<Notificacao> avisosMaisRecentesPrimeiro() {
        List<Notificacao> recentes = new ArrayList<>(avisos.getEntregues());
        Collections.reverse(recentes);
        return recentes;
    }

    /**
     * Varredura manual: grava a execucao com quem pediu e a data usada. Com
     * "Simular Data", a data de referencia e a informada; sem ela, hoje.
     */
    @PostMapping("/varredura")
    public String varrer(@RequestParam(required = false) String hoje, UsuarioLogado usuario, RedirectAttributes flash) {
        try {
            LocalDate referencia = hoje == null || hoje.isBlank() ? relogio.hoje() : LocalDate.parse(hoje);
            PrazosUseCases.VarrerPrazos.Resultado resultado = varredura.executar(new PrazosUseCases.VarrerPrazos.Comando(
                    referencia, OrigemVarredura.MANUAL, usuario == null ? null : usuario.nome()));
            int alertas = resultado.alertas().size();
            int avaliados = resultado.execucao().prazosAvaliados();
            flash.addFlashAttribute("mensagem", "Varredura concluída: " + avaliados + " prazo(s) em aberto avaliado(s), "
                    + (alertas == 0 ? "nenhum alerta novo." : alertas + " alerta(s) emitido(s)."));
        } catch (DateTimeParseException invalida) {
            flash.addFlashAttribute("erro", "data inválida: " + hoje + " (use AAAA-MM-DD)");
        }
        return "redirect:/painel";
    }
}
