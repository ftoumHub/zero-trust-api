#!/bin/sh
# Attend le premier certificat, puis exécute une commande à chaque renouvellement.
#   reload-on-change.sh <commande de rechargement> -- <service au premier plan...>
reload=$1; shift 2
state() { cat /certs/service.crt /certs/service.key 2>/dev/null | cksum; }
until [ -s /certs/service.crt ] && [ -s /certs/service.key ]; do sleep 1; done
(
  last=$(state)
  while sleep 5; do
    now=$(state)
    [ "$now" = "$last" ] && continue
    sleep 1 # laisse l'agent finir d'écrire les deux fichiers
    last=$(state)
    echo "Certificat renouvelé, rechargement"
    sh -c "$reload"
  done
) &
exec "$@"
