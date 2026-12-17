-- Esquema de Supabase para la app de Amigo Secreto.
-- Ejecutar esto una vez en el SQL Editor del proyecto de Supabase.

create table if not exists grupos (
    id uuid primary key default gen_random_uuid(),
    nombre text not null
);

create table if not exists participantes (
    id uuid primary key default gen_random_uuid(),
    nombre text not null,
    grupo_id uuid not null references grupos(id) on delete cascade,
    codigo text unique not null,       -- código largo y aleatorio del enlace personal
    abierto_en timestamptz             -- se llena la primera vez que esa persona abre su enlace
);

create table if not exists asignaciones (
    dador_id uuid primary key references participantes(id) on delete cascade,
    receptor_id uuid not null references participantes(id) on delete cascade
);

-- Fila única que indica si el sorteo ya se realizó (para bloquear el botón).
create table if not exists sorteo_estado (
    id int primary key default 1,
    realizado boolean not null default false,
    fecha timestamptz,
    constraint un_solo_registro check (id = 1)
);

insert into sorteo_estado (id, realizado)
values (1, false)
on conflict (id) do nothing;
