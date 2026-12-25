#!/usr/bin/env bash
# Remplace les données de PostgreSQL et de Keycloak par celles d'une sauvegarde. Le lab doit être démarré.
# La CA et les mots de passe ne sont pas touchés : voir docs/MAINTENANCE.md.
#   scripts/restore.sh <dossier de sauvegarde> --oui
set -euo pipefail
PROJECT=${COMPOSE_PROJECT_NAME:-zero-trust-api}
SRC=${1:-}
[[ -s $SRC/documents.dump && -s $SRC/keycloak.tar ]] || { echo "Usage : $0 <dossier de sauvegarde> --oui" >&2; exit 1; }
[[ ${2:-} == --oui ]] || { echo "Les données actuelles seront REMPLACÉES. Ajouter --oui pour confirmer." >&2; exit 1; }
container() { docker ps -aq --filter "label=com.docker.compose.project=$PROJECT" --filter "label=com.docker.compose.service=$1" --filter "label=com.docker.compose.oneoff=False"; }
PG=$(container postgres); KC=$(container keycloak); API=$(container api)
[[ -n $PG && -n $KC && -n $API ]] || { echo "Conteneurs introuvables : lancer scripts/lab.sh up" >&2; exit 1; }

trap 'docker start "$KC" "$API" >/dev/null' EXIT
docker stop "$API" "$KC" >/dev/null
docker exec -i "$PG" pg_restore -U postgres -d documents --clean --if-exists --single-transaction < "$SRC/documents.dump"
docker cp - "$KC:/opt/keycloak/data" < "$SRC/keycloak.tar"
echo "Données restaurées. Keycloak redémarre (une à deux minutes)."
