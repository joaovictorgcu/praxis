package school.cesar.praxis.application.port.out;

/** Coordena escrita concorrente da agenda entre transacoes e instancias. */
public interface AgendaLockRepositorio {

    void bloquearAgenda();
}
