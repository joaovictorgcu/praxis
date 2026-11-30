alter table audiencias
    add column cliente_id bigint;

alter table audiencias
    add column parte_contraria_id bigint;

alter table audiencias
    add constraint fk_audiencias_cliente
        foreign key (cliente_id) references clientes (id);

alter table audiencias
    add constraint fk_audiencias_parte_contraria
        foreign key (parte_contraria_id) references partes_contrarias (id);

create index idx_audiencias_cliente on audiencias (cliente_id);
create index idx_audiencias_parte_contraria on audiencias (parte_contraria_id);
