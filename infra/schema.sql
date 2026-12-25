create table documents (
    id             uuid primary key,
    title          varchar(200) not null,
    content        varchar(10000) not null,
    classification varchar(20) not null check (classification in ('PUBLIC', 'INTERNAL', 'CONFIDENTIAL')),
    owner_id       varchar(255) not null,
    department     varchar(255),
    version        bigint not null,
    updated_at     timestamp with time zone not null
);
