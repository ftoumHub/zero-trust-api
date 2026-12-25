#!/bin/sh
# PostgreSQL refuse une clé privée qui ne lui appartient pas : on la copie avec les bons droits.
copy='install -o postgres -m 600 /certs/service.crt /certs/service.key /infra/ca.crt /infra/pg_hba.conf /tls/'
install -d -o postgres /tls
until [ -s /certs/service.crt ] && [ -s /certs/service.key ]; do sleep 1; done
$copy
exec sh /infra/reload-on-change.sh "$copy && gosu postgres pg_ctl reload -D \"\$PGDATA\"" -- \
  docker-entrypoint.sh postgres -c ssl=on -c ssl_min_protocol_version=TLSv1.3 \
  -c ssl_cert_file=/tls/service.crt -c ssl_key_file=/tls/service.key -c ssl_ca_file=/tls/ca.crt \
  -c hba_file=/tls/pg_hba.conf
