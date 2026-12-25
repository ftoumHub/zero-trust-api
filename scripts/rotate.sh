#!/usr/bin/env bash
# Force le renouvellement immédiat du certificat d'un service, sans l'arrêter.
#   scripts/rotate.sh proxy|web|api|keycloak|postgres
set -euo pipefail
cd "$(dirname "$0")/.."
case ${1:-} in
  web|api) name=documents-$1 ;;
  proxy|keycloak|postgres) name=$1 ;;
  *) sed -n '2,3s/^# *//p' "$0"; exit 1 ;;
esac
agent=$(docker ps -aq --filter "label=com.docker.compose.project=${COMPOSE_PROJECT_NAME:-zero-trust-api}" --filter "label=com.docker.compose.service=agent-$1")
[[ -n $agent ]] || { echo "Agent introuvable : lancer scripts/lab.sh up" >&2; exit 1; }
serial() { docker exec "$agent" sha256sum /certs/service.crt 2>/dev/null | cut -c1-16; }
before=$(serial)
./scripts/vault.sh "$name"
# L'agent réutilise un certificat encore valide : on le retire pour qu'il en demande un autre.
docker exec "$agent" rm /certs/service.crt
docker restart "$agent" >/dev/null
for _ in $(seq 30); do
  after=$(serial)
  [[ -n $after && $after != "$before" ]] && { echo "Certificat de $1 renouvelé"; exit; }
  sleep 1
done
echo "ECHEC : pas de nouveau certificat pour $1, voir les journaux de agent-$1" >&2
exit 1
