#!/usr/bin/env bash
# Sauvegarde PostgreSQL, Keycloak, la CA et les mots de passe. Le lab doit être démarré.
# Keycloak est interrompu quelques secondes : sa base embarquée ne se copie pas à chaud.
#   scripts/backup.sh [dossier parent]    par défaut ~/.zero-trust-api/backups
set -euo pipefail
umask 077
DIR=${CERTS_DIR:-$HOME/.zero-trust-api}
PROJECT=${COMPOSE_PROJECT_NAME:-zero-trust-api}
OUT=${1:-$DIR/backups}/$(date +%Y%m%d-%H%M%S)
container() { docker ps -aq --filter "label=com.docker.compose.project=$PROJECT" --filter "label=com.docker.compose.service=$1" --filter "label=com.docker.compose.oneoff=False"; }
PG=$(container postgres); KC=$(container keycloak)
[[ -n $PG && -n $KC ]] || { echo "Conteneurs introuvables : lancer scripts/lab.sh up" >&2; exit 1; }

mkdir -p "$OUT.partiel"
docker exec "$PG" pg_dump -U postgres -Fc documents > "$OUT.partiel/documents.dump"
trap 'docker start "$KC" >/dev/null' EXIT
docker stop "$KC" >/dev/null
docker cp "$KC:/opt/keycloak/data/h2" - > "$OUT.partiel/keycloak.tar"
cp "$DIR/.env" "$OUT.partiel/env"
cp "$DIR/ca.crt" "$DIR/ca.key" "$OUT.partiel/"
mv "$OUT.partiel" "$OUT" # le nom définitif n'existe que si tout a réussi
echo "Sauvegarde : $OUT"
