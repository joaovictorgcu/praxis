-- A notificacao de negocio e gravada na mesma transacao que o outbox.
-- O publicador so marca a linha depois do publisher-confirm do RabbitMQ.
create table notificacao_outbox (
    id              varchar(36)   primary key,
    destinatario    varchar(160)  not null,
    assunto         varchar(300)  not null,
    corpo           varchar(1000) not null,
    numero_processo varchar(30),
    criado_em       timestamp     not null,
    publicado_em    timestamp
);
create index idx_notificacao_outbox_pendente
    on notificacao_outbox (publicado_em, criado_em);

-- A chave do evento torna o consumidor idempotente em caso de redelivery.
create table notificacao_entrega (
    evento_id       varchar(36)   primary key,
    destinatario    varchar(160)  not null,
    assunto         varchar(300)  not null,
    numero_processo varchar(30),
    entregue_em     timestamp     not null
);
