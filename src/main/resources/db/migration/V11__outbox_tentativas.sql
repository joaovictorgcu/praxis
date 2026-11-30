-- Rastreio das tentativas de publicacao do outbox. Uma linha que falha volta
-- para o fim da fila (ordem por tentativas, criado_em), entao um evento com
-- problema nao trava os demais; e o erro fica visivel numa consulta.
alter table notificacao_outbox add column tentativas integer default 0 not null;
alter table notificacao_outbox add column ultima_tentativa_em timestamp;
alter table notificacao_outbox add column ultimo_erro varchar(500);

drop index idx_notificacao_outbox_pendente;
create index idx_notificacao_outbox_pendente
    on notificacao_outbox (publicado_em, tentativas, criado_em);
