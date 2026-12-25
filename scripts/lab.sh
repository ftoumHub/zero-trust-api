#!/usr/bin/env bash
# Construit et démarre tout le lab, puis déroule le parcours Playwright.
#   scripts/lab.sh         démarrer et dérouler le parcours
#   scripts/lab.sh up      démarrer seulement
#   scripts/lab.sh dev     seulement PostgreSQL et Keycloak, pour lancer l'API avec Maven (sans Vault)
#   scripts/lab.sh stop    arrêter en gardant les données
#   scripts/lab.sh down    tout arrêter et effacer les données
set -euo pipefail
cd "$(dirname "$0")/.."
DIR=${CERTS_DIR:-$HOME/.zero-trust-api}
if docker compose version >/dev/null 2>&1; then compose=(docker compose); else compose=(docker-compose); fi
compose+=(--env-file "$DIR/.env")

case ${1:-all} in
  down) "${compose[@]}" down -v; rm -rf "$DIR/agents" "$DIR/vault-init"; exit ;;
  stop) "${compose[@]}" stop; exit ;;
  dev)
    ./scripts/dev-setup.sh --dev
    compose+=(-f compose.yml -f compose.dev.yml)
    "${compose[@]}" stop
    "${compose[@]}" rm -sf postgres keycloak >/dev/null 2>&1 # même contournement que plus bas
    exec "${compose[@]}" up -d postgres keycloak ;;
  up|all) ;;
  *) sed -n '2,8s/^# *//p' "$0"; exit 1 ;;
esac

if openssl x509 -in "$DIR/ca.crt" -noout -checkend 0 >/dev/null 2>&1 && ! openssl x509 -in "$DIR/ca.crt" -noout -checkend 2592000 >/dev/null; then
  echo "ATTENTION : l'autorité de certification expire dans moins de 30 jours, voir docs/MAINTENANCE.md" >&2
fi
# Certificats absents, ou expirant dans moins de dix jours : on les (re)génère.
if ! openssl x509 -in "$DIR/vault.crt" -noout -checkend 864000 >/dev/null 2>&1; then
  ./scripts/dev-setup.sh
fi
"${compose[@]}" build api web
# docker-compose 1.x plante (KeyError ContainerConfig) en recréant un conteneur dont l'image a changé.
# On supprime donc les conteneurs avant de les relancer ; les données sont dans des volumes nommés.
# Cela fait aussi prendre en compte les certificats renouvelés.
services=(proxy web api keycloak postgres)
agents=("${services[@]/#/agent-}")
"${compose[@]}" rm -sf "${services[@]}" "${agents[@]}" vault >/dev/null 2>&1

# Ordre imposé : Vault, puis les agents qui lui demandent les certificats, puis les services qui les utilisent.
"${compose[@]}" up -d vault
./scripts/vault.sh
"${compose[@]}" up -d "${agents[@]}"
for agent in "${agents[@]}"; do
  for try in $(seq 60); do
    "${compose[@]}" exec -T "$agent" test -s /certs/service.crt 2>/dev/null && break
    [[ $try == 60 ]] && { echo "Pas de certificat pour $agent : voir ses journaux" >&2; exit 1; }
    sleep 1
  done
done
"${compose[@]}" up -d "${services[@]}"
echo "Application : https://app.localhost:8443   Console Keycloak : https://admin.localhost:9443/admin"
if [[ ${1:-all} == all ]]; then
  "${compose[@]}" build lab
  "${compose[@]}" run --rm lab
  echo "Guide illustré : docs/LAB.md"
fi
