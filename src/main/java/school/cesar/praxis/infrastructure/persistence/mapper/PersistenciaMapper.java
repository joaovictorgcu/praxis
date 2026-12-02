package school.cesar.praxis.infrastructure.persistence.mapper;

import school.cesar.praxis.domain.acesso.AcessoAoProcesso;
import school.cesar.praxis.domain.acesso.SolicitacaoAcesso;
import school.cesar.praxis.domain.acesso.StatusSolicitacao;
import school.cesar.praxis.domain.cliente.Cliente;
import school.cesar.praxis.domain.feriado.Abrangencia;
import school.cesar.praxis.domain.feriado.DataUnica;
import school.cesar.praxis.domain.feriado.Feriado;
import school.cesar.praxis.domain.feriado.RecorrenciaAnualFixa;
import school.cesar.praxis.domain.feriado.RegraRecorrencia;
import school.cesar.praxis.domain.agenda.Audiencia;
import school.cesar.praxis.domain.anexo.ArquivoAnexo;
import school.cesar.praxis.domain.honorario.BaseCalculo;
import school.cesar.praxis.domain.honorario.ContratoHonorario;
import school.cesar.praxis.domain.honorario.Parcela;
import school.cesar.praxis.domain.honorario.RegistroHonorario;
import school.cesar.praxis.domain.partecontraria.ParteContraria;
import school.cesar.praxis.domain.processo.*;
import school.cesar.praxis.domain.usuario.Usuario;
import school.cesar.praxis.domain.escritorio.Escritorio;
import school.cesar.praxis.infrastructure.persistence.entity.AdvogadoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.AndamentoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.AudienciaEntity;
import school.cesar.praxis.infrastructure.persistence.entity.ArquivoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.ClienteEntity;
import school.cesar.praxis.infrastructure.persistence.entity.ContratoHonorarioEntity;
import school.cesar.praxis.infrastructure.persistence.entity.EscritorioEntity;
import school.cesar.praxis.infrastructure.persistence.entity.FeriadoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.ParcelaEntity;
import school.cesar.praxis.infrastructure.persistence.entity.ParteContrariaEntity;
import school.cesar.praxis.infrastructure.persistence.entity.AcessoAoProcessoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.SolicitacaoAcessoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.ProcessoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.UsuarioEntity;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * Tradutor entre modelo de dominio (puro) e entidades JPA. Existe justamente
 * para que o dominio nao carregue anotacao de framework - requisito da
 * arquitetura limpa.
 */
public final class PersistenciaMapper {

    private PersistenciaMapper() {
    }

    // --- Processo ---

    public static ProcessoEntity paraEntidade(Processo processo) {
        ProcessoEntity entidade = new ProcessoEntity();
        entidade.setId(processo.getId());
        entidade.setNumeroCnj(processo.getNumero().valor());
        entidade.setCliente(processo.getCliente());
        entidade.setComarca(processo.getComarca());
        entidade.setSegredoJustica(processo.isSegredoJustica());
        entidade.setResponsavelNome(processo.getResponsavel().nome());
        entidade.setResponsavelEmail(processo.getResponsavel().email());
        entidade.setResponsavelOab(processo.getResponsavel().oab());
        if (processo.getVara() != null) {
            entidade.setVaraTribunal(processo.getVara().tribunal());
            entidade.setVaraComarca(processo.getVara().comarca());
            entidade.setVaraNumero(processo.getVara().numero());
        }

        List<AndamentoEntity> andamentos = new ArrayList<>();
        for (Andamento andamento : processo) {
            AndamentoEntity item = new AndamentoEntity();
            item.setId(andamento.getId());
            item.setData(andamento.getData());
            item.setDescricao(andamento.getDescricao());
            item.setTipo(andamento.getTipo());
            andamentos.add(item);
        }
        entidade.setAndamentos(andamentos);
        return entidade;
    }

    public static Processo paraDominio(ProcessoEntity entidade) {
        Vara vara = entidade.getVaraTribunal() == null && entidade.getVaraNumero() == null
                ? null
                : new Vara(entidade.getVaraTribunal(), entidade.getVaraComarca(), entidade.getVaraNumero());

        Processo processo = new Processo(
                entidade.getId(),
                NumeroCnj.de(entidade.getNumeroCnj()),
                entidade.getCliente(),
                entidade.getComarca(),
                entidade.isSegredoJustica(),
                new Advogado(entidade.getResponsavelNome(),
                        entidade.getResponsavelEmail(),
                        entidade.getResponsavelOab()),
                vara);

        for (AndamentoEntity item : entidade.getAndamentos()) {
            processo.restaurarAndamento(new Andamento(
                    item.getId(), item.getData(), item.getDescricao(), item.getTipo()));
        }
        return processo;
    }

    // --- Feriado ---

    public static FeriadoEntity paraEntidade(Feriado feriado) {
        FeriadoEntity entidade = new FeriadoEntity();
        entidade.setId(feriado.getId());
        entidade.setDescricao(feriado.getDescricao());
        entidade.setData(feriado.getRecorrencia().dataDeReferencia());
        entidade.setRepeteTodoAno(feriado.getRecorrencia() instanceof RecorrenciaAnualFixa);
        entidade.setAbrangenciaNivel(feriado.getAbrangencia().nivel());
        entidade.setAbrangenciaValor(feriado.getAbrangencia().valor());
        return entidade;
    }

    public static Feriado paraDominio(FeriadoEntity entidade) {
        // A flag no banco e o que decide qual Strategy reconstruir.
        RegraRecorrencia recorrencia = entidade.isRepeteTodoAno()
                ? RecorrenciaAnualFixa.de(entidade.getData())
                : new DataUnica(entidade.getData());

        return new Feriado(
                entidade.getId(),
                entidade.getDescricao(),
                recorrencia,
                new Abrangencia(entidade.getAbrangenciaNivel(), entidade.getAbrangenciaValor()));
    }

    // --- Cliente ---

    public static ClienteEntity paraEntidade(Cliente cliente) {
        ClienteEntity entidade = new ClienteEntity();
        entidade.setId(cliente.getId());
        entidade.setNome(cliente.getNome());
        entidade.setCpfOuCnpj(cliente.getCpfOuCnpj());
        entidade.setTipoPessoa(cliente.getTipoPessoa());
        entidade.setEmail(cliente.getEmail());
        entidade.setTelefone(cliente.getTelefone());
        entidade.setCelular(cliente.getCelular());
        entidade.setEndereco(cliente.getEndereco());
        entidade.setCidade(cliente.getCidade());
        entidade.setEstado(cliente.getEstado());
        entidade.setCep(cliente.getCep());
        entidade.setProfissao(cliente.getProfissao());
        entidade.setEmpresaTrabalho(cliente.getEmpresaTrabalho());
        entidade.setObservacoes(cliente.getObservacoes());
        entidade.setAtivo(cliente.isAtivo());
        entidade.setCriadoEm(cliente.getCriadoEm());
        entidade.setAtualizadoEm(cliente.getAtualizadoEm());
        return entidade;
    }

    public static Cliente paraDominio(ClienteEntity entidade) {
        return new Cliente(
                entidade.getId(),
                entidade.getNome(),
                entidade.getCpfOuCnpj(),
                entidade.getTipoPessoa(),
                entidade.getEmail(),
                entidade.getTelefone(),
                entidade.getCelular(),
                entidade.getEndereco(),
                entidade.getCidade(),
                entidade.getEstado(),
                entidade.getCep(),
                entidade.getProfissao(),
                entidade.getEmpresaTrabalho(),
                entidade.getObservacoes(),
                entidade.isAtivo(),
                entidade.getCriadoEm(),
                entidade.getAtualizadoEm());
    }

    // --- Parte contraria ---

    public static ParteContrariaEntity paraEntidade(ParteContraria parteContraria) {
        ParteContrariaEntity entidade = new ParteContrariaEntity();
        entidade.setId(parteContraria.getId());
        entidade.setNome(parteContraria.getNome());
        entidade.setCpfOuCnpj(parteContraria.getCpfOuCnpj());
        entidade.setTipoPessoa(parteContraria.getTipoPessoa());
        entidade.setEmail(parteContraria.getEmail());
        entidade.setTelefone(parteContraria.getTelefone());
        entidade.setEndereco(parteContraria.getEndereco());
        entidade.setCidade(parteContraria.getCidade());
        entidade.setEstado(parteContraria.getEstado());
        entidade.setCep(parteContraria.getCep());
        entidade.setObservacoes(parteContraria.getObservacoes());
        entidade.setAtiva(parteContraria.isAtiva());
        entidade.setCriadaEm(parteContraria.getCriadaEm());
        entidade.setAtualizadaEm(parteContraria.getAtualizadaEm());
        return entidade;
    }

    public static ParteContraria paraDominio(ParteContrariaEntity entidade) {
        return new ParteContraria(
                entidade.getId(),
                entidade.getNome(),
                entidade.getCpfOuCnpj(),
                entidade.getTipoPessoa(),
                entidade.getEmail(),
                entidade.getTelefone(),
                entidade.getEndereco(),
                entidade.getCidade(),
                entidade.getEstado(),
                entidade.getCep(),
                entidade.getObservacoes(),
                entidade.isAtiva(),
                entidade.getCriadaEm(),
                entidade.getAtualizadaEm());
    }

    // --- Audiencia ---

    public static AudienciaEntity paraEntidade(Audiencia audiencia) {
        AudienciaEntity entidade = new AudienciaEntity();
        entidade.setId(audiencia.getId());
        entidade.setNumeroProcesso(audiencia.getNumeroProcesso());
        entidade.setNomeParteAutora(audiencia.getNomeParteAutora());
        entidade.setClienteId(audiencia.getClienteId());
        entidade.setParteContrariaId(audiencia.getParteContrariaId());
        entidade.setDataHoraInicio(audiencia.getDataHoraInicio());
        entidade.setDataHoraFim(audiencia.getDataHoraFim());
        entidade.setSala(audiencia.getSala());
        entidade.setObservacoes(audiencia.getObservacoes());
        entidade.setAtiva(audiencia.isAtiva());
        entidade.setCriadaEm(audiencia.getCriadaEm());
        entidade.setAtualizadaEm(audiencia.getAtualizadaEm());
        return entidade;
    }

    public static Audiencia paraDominio(AudienciaEntity entidade) {
        return new Audiencia(
                entidade.getId(),
                entidade.getNumeroProcesso(),
                entidade.getNomeParteAutora(),
                entidade.getDataHoraInicio(),
                entidade.getDataHoraFim(),
                entidade.getSala(),
                entidade.getObservacoes(),
                entidade.isAtiva(),
                entidade.getCriadaEm(),
                entidade.getAtualizadaEm(),
                entidade.getClienteId(),
                entidade.getParteContrariaId());
    }

    // --- Arquivo anexado ---

    public static ArquivoEntity paraEntidade(ArquivoAnexo anexo) {
        ArquivoEntity entidade = new ArquivoEntity();
        entidade.setId(anexo.getId());
        entidade.setNumeroProcesso(anexo.getNumeroProcesso().valor());
        entidade.setNome(anexo.getNome());
        entidade.setTipo(anexo.getTipo());
        entidade.setConteudo(anexo.getConteudo());
        entidade.setDescricao(anexo.getDescricao());
        entidade.setAnexadoEm(anexo.getAnexadoEm());
        entidade.setAnexadoPorOab(anexo.getAnexadoPorOab());
        entidade.setSegredoJustica(anexo.isSegredoJustica());
        entidade.setOabsHabilitadas(String.join(",", anexo.getOabsHabilitadas()));
        return entidade;
    }

    public static ArquivoAnexo paraDominio(ArquivoEntity entidade) {
        return new ArquivoAnexo(
                entidade.getId(),
                NumeroCnj.de(entidade.getNumeroProcesso()),
                entidade.getNome(),
                entidade.getTipo(),
                entidade.getConteudo(),
                entidade.getDescricao(),
                entidade.getAnexadoEm(),
                entidade.getAnexadoPorOab(),
                entidade.isSegredoJustica(),
                lerOabs(entidade.getOabsHabilitadas()));
    }

    /** OABs habilitadas ficam em coluna unica, separadas por virgula. */
    private static Set<String> lerOabs(String valor) {
        Set<String> oabs = new LinkedHashSet<>();
        if (valor != null && !valor.isBlank()) {
            Arrays.stream(valor.split(","))
                    .map(String::trim)
                    .filter(oab -> !oab.isEmpty())
                    .forEach(oabs::add);
        }
        return oabs;
    }

    public static ContratoHonorarioEntity paraEntidade(ContratoHonorario contrato) {
        BaseCalculo base = contrato.getBaseCalculo();
        ContratoHonorarioEntity entidade = new ContratoHonorarioEntity();
        entidade.setId(contrato.getId());
        entidade.setNumeroProcesso(contrato.getNumeroProcesso().valor());
        entidade.setModalidade(contrato.getModalidade());
        entidade.setCelebradoEm(contrato.getCelebradoEm());
        entidade.setValorFixo(base.valorFixo());
        entidade.setValorHora(base.valorHora());
        entidade.setHorasTrabalhadas(base.horasTrabalhadas());
        entidade.setValorCausa(base.valorCausa());
        entidade.setPercentualExito(base.percentualExito());
        entidade.setValorContratado(contrato.getValorContratado());
        entidade.setQuantidadeParcelas(contrato.getQuantidadeParcelas());
        entidade.setPrimeiroVencimento(contrato.getPrimeiroVencimento());
        entidade.setValorObtido(contrato.getValorObtido());
        entidade.setHonorariosSucumbencia(contrato.getHonorariosSucumbencia());
        entidade.setHistorico(serializarHistoricoHonorario(contrato.getHistorico()));
        entidade.setParcelas(contrato.getParcelas().stream()
                .map(PersistenciaMapper::paraEntidade)
                .collect(Collectors.toList()));
        return entidade;
    }

    public static ContratoHonorario paraDominio(ContratoHonorarioEntity entidade) {
        List<Parcela> parcelas = entidade.getParcelas().stream()
                .map(PersistenciaMapper::paraDominio)
                .sorted(java.util.Comparator.comparingInt(Parcela::getNumero))
                .toList();
        return new ContratoHonorario(
                entidade.getId(),
                NumeroCnj.de(entidade.getNumeroProcesso()),
                entidade.getModalidade(),
                new BaseCalculo(
                        entidade.getValorFixo(),
                        entidade.getValorHora(),
                        entidade.getHorasTrabalhadas(),
                        entidade.getValorCausa(),
                        entidade.getPercentualExito()),
                entidade.getCelebradoEm(),
                entidade.getValorContratado(),
                entidade.getQuantidadeParcelas(),
                entidade.getPrimeiroVencimento(),
                parcelas,
                entidade.getValorObtido(),
                entidade.getHonorariosSucumbencia(),
                desserializarHistoricoHonorario(entidade.getHistorico()));
    }

    private static ParcelaEntity paraEntidade(Parcela parcela) {
        ParcelaEntity entidade = new ParcelaEntity();
        entidade.setNumero(parcela.getNumero());
        entidade.setVencimento(parcela.getVencimento());
        entidade.setValor(parcela.getValor());
        entidade.setValorPago(parcela.getValorPago());
        entidade.setDataPagamento(parcela.getDataPagamento());
        return entidade;
    }

    private static Parcela paraDominio(ParcelaEntity entidade) {
        return new Parcela(entidade.getNumero(), entidade.getVencimento(), entidade.getValor(),
                entidade.getValorPago(), entidade.getDataPagamento());
    }

    private static String serializarHistoricoHonorario(List<RegistroHonorario> historico) {
        return historico.stream()
                .map(r -> String.join("|", r.getTipo(), r.getDescricao(), r.getQuando().toString()))
                .collect(Collectors.joining(";"));
    }

    private static List<RegistroHonorario> desserializarHistoricoHonorario(String valor) {
        List<RegistroHonorario> historico = new ArrayList<>();
        if (valor == null || valor.isBlank()) {
            return historico;
        }
        for (String entrada : valor.split(";")) {
            String[] partes = entrada.split("\\|", -1);
            historico.add(new RegistroHonorario(partes[0], partes[1], LocalDateTime.parse(partes[2])));
        }
        return historico;
    }

    // --- Usuario ---

    public static UsuarioEntity paraEntidade(Usuario usuario) {
        UsuarioEntity entidade = new UsuarioEntity();
        entidade.setId(usuario.getId());
        entidade.setNome(usuario.getNome());
        entidade.setEmail(usuario.getEmail());
        entidade.setOab(usuario.getOab());
        entidade.setPapel(usuario.getPapel());
        entidade.setSenhaCodificada(usuario.getSenhaCodificada());
        entidade.setSenhaProvisoria(usuario.isSenhaProvisoria());
        return entidade;
    }

    public static Usuario paraDominio(UsuarioEntity entidade) {
        return new Usuario(
                entidade.getId(),
                entidade.getNome(),
                entidade.getEmail(),
                entidade.getOab(),
                entidade.getPapel(),
                entidade.getSenhaCodificada(),
                entidade.isSenhaProvisoria());
    }

    // --- Escritorio ---

    public static EscritorioEntity paraEntidade(Escritorio escritorio) {
        EscritorioEntity entidade = new EscritorioEntity();
        entidade.setId(escritorio.getId());
        entidade.setNome(escritorio.getNome());
        entidade.setCnpj(escritorio.getCnpj());
        entidade.setEmail(escritorio.getEmail());
        entidade.setTelefone(escritorio.getTelefone());
        entidade.setUf(escritorio.getUf());
        entidade.setComarca(escritorio.getComarca());
        entidade.setSenhaCodificada(escritorio.getSenhaCodificada());
        return entidade;
    }

    public static Escritorio paraDominio(EscritorioEntity entidade) {
        return new Escritorio(
                entidade.getId(),
                entidade.getNome(),
                entidade.getCnpj(),
                entidade.getEmail(),
                entidade.getTelefone(),
                entidade.getUf(),
                entidade.getComarca(),
                entidade.getSenhaCodificada());
    }

    // --- Advogado ---

    public static AdvogadoEntity paraEntidade(school.cesar.praxis.domain.advogado.Advogado advogado) {
        AdvogadoEntity entidade = new AdvogadoEntity();
        entidade.setId(advogado.getId());
        entidade.setNome(advogado.getNome());
        entidade.setEmail(advogado.getEmail());
        entidade.setOab(advogado.getOab());
        entidade.setTelefone(advogado.getTelefone());
        entidade.setEspecialidade(advogado.getEspecialidade());
        entidade.setStatus(advogado.getStatus());
        entidade.setDisponivel(advogado.isDisponivel());
        entidade.setDataAdmissao(advogado.getDataAdmissao());
        return entidade;
    }

    public static school.cesar.praxis.domain.advogado.Advogado paraDominio(AdvogadoEntity entidade) {
        return new school.cesar.praxis.domain.advogado.Advogado(
                entidade.getId(),
                entidade.getNome(),
                entidade.getEmail(),
                entidade.getOab(),
                entidade.getTelefone(),
                entidade.getEspecialidade(),
                entidade.getStatus(),
                entidade.isDisponivel(),
                entidade.getDataAdmissao());
    }

    // --- AcessoAoProcesso ---

    public static AcessoAoProcessoEntity paraEntidade(AcessoAoProcesso acesso) {
        AcessoAoProcessoEntity entidade = new AcessoAoProcessoEntity();
        entidade.setId(acesso.getId());
        entidade.setNumeroProcesso(acesso.getNumeroProcesso().valor());
        entidade.setOab(acesso.getOab());
        entidade.setConcedidoPor(acesso.getConcedidoPor());
        entidade.setConcedidoEm(acesso.getConcedidoEm());
        entidade.setExpiraEm(acesso.getExpiraEm());
        entidade.setRevogadoEm(acesso.getRevogadoEm());
        entidade.setMotivoRevogacao(acesso.getMotivoRevogacao());
        return entidade;
    }

    public static AcessoAoProcesso paraDominio(AcessoAoProcessoEntity entidade) {
        return new AcessoAoProcesso(
                entidade.getId(),
                NumeroCnj.de(entidade.getNumeroProcesso()),
                entidade.getOab(),
                entidade.getConcedidoPor(),
                entidade.getConcedidoEm(),
                entidade.getExpiraEm(),
                entidade.getRevogadoEm(),
                entidade.getMotivoRevogacao());
    }

    // --- SolicitacaoAcesso ---

    public static SolicitacaoAcessoEntity paraEntidade(SolicitacaoAcesso solicitacao) {
        SolicitacaoAcessoEntity entidade = new SolicitacaoAcessoEntity();
        entidade.setId(solicitacao.getId());
        entidade.setNumeroProcesso(solicitacao.getNumeroProcesso().valor());
        entidade.setOabSolicitante(solicitacao.getOabSolicitante());
        entidade.setJustificativa(solicitacao.getJustificativa());
        entidade.setSolicitadoEm(solicitacao.getSolicitadoEm());
        entidade.setStatus(solicitacao.getStatus().name());
        entidade.setDecididoEm(solicitacao.getDecididoEm());
        entidade.setDecididoPorOab(solicitacao.getDecididoPorOab());
        entidade.setMotivoNegacao(solicitacao.getMotivoNegacao());
        return entidade;
    }

    public static SolicitacaoAcesso paraDominio(SolicitacaoAcessoEntity entidade) {
        return new SolicitacaoAcesso(
                entidade.getId(),
                NumeroCnj.de(entidade.getNumeroProcesso()),
                entidade.getOabSolicitante(),
                entidade.getJustificativa(),
                entidade.getSolicitadoEm(),
                StatusSolicitacao.valueOf(entidade.getStatus()),
                entidade.getDecididoEm(),
                entidade.getDecididoPorOab(),
                entidade.getMotivoNegacao());
    }
}
