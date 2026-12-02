package school.cesar.praxis.infrastructure.persistence.mapper;

import school.cesar.praxis.domain.documento.DocumentoGerado;
import school.cesar.praxis.domain.documento.RegistroAprovacao;
import school.cesar.praxis.domain.documento.StatusDocumento;
import school.cesar.praxis.domain.documento.VersaoDocumento;
import school.cesar.praxis.domain.modelo.CodigoModelo;
import school.cesar.praxis.domain.modelo.ModeloDocumento;
import school.cesar.praxis.domain.modelo.TextoModelo;
import school.cesar.praxis.domain.processo.NumeroCnj;
import school.cesar.praxis.infrastructure.persistence.entity.DocumentoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.DocumentoVersaoEntity;
import school.cesar.praxis.infrastructure.persistence.entity.ModeloEntity;

import java.net.URLDecoder;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * Tradutor do contexto <b>Documentos</b> entre dominio e JPA: a peca
 * ({@code documento}), as versoes do texto ({@code documento_versao}) e os
 * modelos cadastrados ({@code modelo_documento}).
 *
 * <p>Tres colunas de texto guardam estruturas do agregado e tem formato proprio,
 * definido aqui: OABs habilitadas (separadas por virgula), historico do fluxo
 * de aprovacao e campos da geracao (ambos percent-encoded).
 */
public final class DocumentoMapper {

    private DocumentoMapper() {
    }

    // --- Documento ---

    public static DocumentoEntity paraEntidade(DocumentoGerado documento) {
        DocumentoEntity entidade = new DocumentoEntity();
        entidade.setId(documento.getId());
        entidade.setNumeroProcesso(documento.getNumeroProcesso().valor());
        entidade.setTipo(documento.getTipo());
        entidade.setConteudo(documento.getConteudo());
        entidade.setGeradoEm(documento.getGeradoEm());
        entidade.setGeradoPorOab(documento.getGeradoPorOab());
        entidade.setSegredoJustica(documento.isSegredoJustica());
        entidade.setOabsHabilitadas(String.join(",", documento.getOabsHabilitadas()));
        entidade.setStatus(documento.getStatus().nome());
        entidade.setHistorico(serializarHistorico(documento.getHistorico()));
        entidade.setModeloCodigo(documento.getModeloCodigo());
        entidade.setCamposGeracao(serializarCampos(documento.getCamposGeracao()));
        entidade.setVersaoAtual(documento.getVersaoAtual());
        return entidade;
    }

    public static DocumentoGerado paraDominio(DocumentoEntity entidade) {
        Set<String> oabs = new LinkedHashSet<>();
        if (entidade.getOabsHabilitadas() != null && !entidade.getOabsHabilitadas().isBlank()) {
            Arrays.stream(entidade.getOabsHabilitadas().split(","))
                    .map(String::trim)
                    .filter(valor -> !valor.isEmpty())
                    .forEach(oabs::add);
        }

        DocumentoGerado documento = new DocumentoGerado(
                entidade.getId(),
                NumeroCnj.de(entidade.getNumeroProcesso()),
                entidade.getTipo(),
                entidade.getConteudo(),
                entidade.getGeradoEm(),
                entidade.getGeradoPorOab(),
                entidade.isSegredoJustica(),
                oabs,
                entidade.getModeloCodigo(),
                desserializarCampos(entidade.getCamposGeracao()),
                Math.max(1, entidade.getVersaoAtual()));
        documento.restaurarStatusPersistido(StatusDocumento.porNome(entidade.getStatus()));
        documento.restaurarHistoricoPersistido(desserializarHistorico(entidade.getHistorico()));
        return documento;
    }

    /**
     * Historico em coluna texto: campos separados por '|' e registros por ';'.
     * Cada campo e percent-encoded, entao um comentario "faltou procuracao; refazer"
     * nao quebra a leitura de todo o documento.
     */
    private static String serializarHistorico(List<RegistroAprovacao> historico) {
        return historico.stream()
                .map(r -> String.join("|",
                        codificar(r.getDeEstado()),
                        codificar(r.getParaEstado()),
                        codificar(r.getResponsavelOab()),
                        codificar(r.getComentario()),
                        codificar(r.getQuando().toString())))
                .collect(Collectors.joining(";"));
    }

    private static List<RegistroAprovacao> desserializarHistorico(String valor) {
        List<RegistroAprovacao> historico = new ArrayList<>();
        if (valor == null || valor.isBlank()) {
            return historico;
        }
        for (String entrada : valor.split(";")) {
            String[] partes = entrada.split("\\|", -1);
            if (partes.length < 5) {
                continue; // registro truncado por versao anterior: nao derruba a leitura
            }
            historico.add(new RegistroAprovacao(
                    decodificar(partes[0]),
                    decodificar(partes[1]),
                    decodificar(partes[2]),
                    decodificar(partes[3]),
                    LocalDateTime.parse(decodificar(partes[4]))));
        }
        return historico;
    }

    /** Campos da geracao: "chave=valor" percent-encoded, separados por '&' (ordem preservada). */
    private static String serializarCampos(Map<String, String> campos) {
        if (campos == null || campos.isEmpty()) {
            return null;
        }
        return campos.entrySet().stream()
                .map(campo -> codificar(campo.getKey()) + "=" + codificar(campo.getValue()))
                .collect(Collectors.joining("&"));
    }

    private static Map<String, String> desserializarCampos(String valor) {
        Map<String, String> campos = new LinkedHashMap<>();
        if (valor == null || valor.isBlank()) {
            return campos;
        }
        for (String par : valor.split("&")) {
            int separador = par.indexOf('=');
            if (separador > 0) {
                campos.put(decodificar(par.substring(0, separador)),
                        par.length() > separador + 1 ? decodificar(par.substring(separador + 1)) : "");
            }
        }
        return campos;
    }

    // --- Versao do documento ---

    public static DocumentoVersaoEntity paraEntidade(VersaoDocumento versao) {
        DocumentoVersaoEntity entidade = new DocumentoVersaoEntity();
        entidade.setId(versao.id());
        entidade.setDocumentoId(versao.documentoId());
        entidade.setNumero(versao.numero());
        entidade.setConteudo(versao.conteudo());
        entidade.setOrigem(versao.origem());
        entidade.setAutorOab(versao.autorOab());
        entidade.setAutorNome(ColunaDeTexto.limitar(versao.autorNome(), 150));
        entidade.setCriadaEm(versao.criadaEm());
        entidade.setResumo(ColunaDeTexto.limitar(versao.resumo(), 300));
        return entidade;
    }

    public static VersaoDocumento paraDominio(DocumentoVersaoEntity entidade) {
        return new VersaoDocumento(
                entidade.getId(),
                entidade.getDocumentoId(),
                entidade.getNumero(),
                entidade.getConteudo(),
                entidade.getOrigem(),
                entidade.getAutorOab(),
                entidade.getAutorNome(),
                entidade.getCriadaEm(),
                entidade.getResumo());
    }

    private static String codificar(String valor) {
        return valor == null ? "" : URLEncoder.encode(valor, StandardCharsets.UTF_8);
    }

    private static String decodificar(String valor) {
        return valor == null || valor.isEmpty() ? null : URLDecoder.decode(valor, StandardCharsets.UTF_8);
    }

    // --- Modelo de documento ---

    public static ModeloEntity paraEntidade(ModeloDocumento modelo) {
        ModeloEntity entidade = new ModeloEntity();
        entidade.setId(modelo.getId());
        entidade.setCodigo(modelo.getCodigo().valor());
        entidade.setNome(modelo.getNome());
        entidade.setTipo(modelo.getTipo());
        entidade.setTitulo(modelo.getTitulo());
        entidade.setCorpo(modelo.getCorpo().texto());
        entidade.setPedidos(modelo.getPedidos().texto());
        entidade.setEnderecaAoJuizo(modelo.isEnderecaAoJuizo());
        return entidade;
    }

    public static ModeloDocumento paraDominio(ModeloEntity entidade) {
        return new ModeloDocumento(
                entidade.getId(),
                CodigoModelo.de(entidade.getCodigo()),
                entidade.getNome(),
                entidade.getTipo(),
                entidade.getTitulo(),
                new TextoModelo(entidade.getCorpo()),
                new TextoModelo(entidade.getPedidos()),
                entidade.isEnderecaAoJuizo());
    }
}
