package school.cesar.praxis.infrastructure.persistence.mapper;

/** Apoio dos tradutores: texto livre do dominio em coluna de tamanho fixo. */
final class ColunaDeTexto {

    private ColunaDeTexto() {
    }

    /** Corta em vez de estourar o insert; a reticencia mostra que houve corte. */
    static String limitar(String texto, int maximo) {
        if (texto == null || texto.length() <= maximo) {
            return texto;
        }
        return texto.substring(0, maximo - 1) + "…";
    }
}
