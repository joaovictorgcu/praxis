package school.cesar.praxis.domain.documento;

public class Rascunho implements StatusDocumento {

    @Override
    public StatusDocumento enviarParaRevisao(DocumentoGerado documento) {
        return new EmRevisao();
    }

    @Override
    public StatusDocumento aprovar(DocumentoGerado documento, String oabAprovador, String comentario) {
        return transicaoInvalida("aprovar");
    }

    @Override
    public StatusDocumento rejeitar(DocumentoGerado documento, String oabAprovador, String motivo) {
        return transicaoInvalida("rejeitar");
    }

    @Override
    public StatusDocumento protocolar(DocumentoGerado documento) {
        return transicaoInvalida("protocolar");
    }

    @Override
    public StatusDocumento editar(DocumentoGerado documento) {
        return new Rascunho();
    }

    @Override
    public boolean admiteExclusao() {
        return true;
    }

    @Override
    public boolean admiteEdicao() {
        return true;
    }

    @Override
    public String nome() {
        return "RASCUNHO";
    }
}