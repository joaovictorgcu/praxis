-- Uma linha de bloqueio pessimista serializa a validacao check-then-act entre
-- instancias. A regra continua no dominio; o banco coordena os escritores.
create table agenda_lock (
    id        bigint primary key,
    descricao varchar(40) not null
);
insert into agenda_lock (id, descricao) values (1, 'agenda de audiencias');
