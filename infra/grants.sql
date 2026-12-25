-- Moindre privilège : l'API manipule des lignes, elle ne peut ni modifier le schéma ni vider la table.
revoke all on database documents from public;
revoke all on schema public from public;
create role "documents-api" login;
grant connect on database documents to "documents-api";
grant usage on schema public to "documents-api";
grant select, insert, update, delete on documents to "documents-api";
