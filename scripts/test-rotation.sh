#!/usr/bin/env bash
# Vérifie, lab démarré, que les certificats se renouvellent sans déconnecter personne,
# et qu'un service ne peut pas obtenir l'identité d'un autre.
set -euo pipefail
cd "$(dirname "$0")/.."
DIR=${CERTS_DIR:-$HOME/.zero-trust-api}
source "$DIR/.env"
PROJECT=${COMPOSE_PROJECT_NAME:-zero-trust-api}
APP=https://app.localhost:8443
umask 077; tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
failures=0
result() { if [[ $1 == "$2" ]]; then echo "ok    $1  $3"; else echo "ECHEC $1 (attendu $2)  $3"; failures=$((failures + 1)); fi; }
browser() { local jar=$1; shift; curl -sS --max-time 30 --cacert "$DIR/ca.crt" -b "$tmp/$jar" -c "$tmp/$jar" "$@"; }
documents() { browser "$1" -o /dev/null -w '%{http_code}' "$APP/api/documents"; }
login() { # fichier de cookies, utilisateur : même parcours qu'un navigateur
  local form
  form=$(browser "$1" -L "$APP/oauth2/authorization/keycloak" | sed -n 's/.*<form[^>]*action="\([^"]*\)".*/\1/p' | head -1 | sed 's/&amp;/\&/g')
  [[ -n $form ]] || { echo "Page de connexion introuvable" >&2; exit 1; }
  browser "$1" -L -o /dev/null --data-urlencode "username=$2" --data-urlencode password@<(printf %s "$DEMO_PASSWORD") "$form"
}
container() { docker ps -q --filter "label=com.docker.compose.project=$PROJECT" --filter "label=com.docker.compose.service=$1"; }
served() { # service, port, STARTTLS éventuel : empreinte du certificat réellement présenté sur le réseau
  docker run --rm --network "${PROJECT}_$3" --entrypoint sh "$OPENSSL_IMAGE" -c \
    "openssl s_client -connect $1:$2 $4 </dev/null 2>/dev/null | openssl x509 -noout -fingerprint -sha256" | cut -d= -f2
}
OPENSSL_IMAGE=alpine/openssl:3.5.10
all_served() {
  served proxy 8443 app "-servername app.localhost" > "$tmp/$1.proxy" &
  served web 8444 app "" > "$tmp/$1.web" &
  served api 8443 app "" > "$tmp/$1.api" &
  served keycloak 8543 app "" > "$tmp/$1.keycloak" &
  served postgres 5432 data "-starttls postgres" > "$tmp/$1.postgres" &
  wait
}

for _ in $(seq 120); do # Keycloak met une à deux minutes à démarrer la première fois
  curl -sf --max-time 5 --cacert "$DIR/ca.crt" https://auth.localhost:8443/realms/zero-trust -o /dev/null && break; sleep 1
done
login before alice
result "$(documents before)" 200 "alice est connectée"
all_served old
for s in proxy web api postgres keycloak; do ./scripts/rotate.sh "$s" & done; wait

# Tout le monde recharge en quelques secondes, sauf Keycloak qui relit ses fichiers chaque minute.
for _ in $(seq 20); do
  all_served new; stale=
  for s in proxy web api postgres keycloak; do
    [[ -s $tmp/new.$s ]] && ! cmp -s "$tmp/old.$s" "$tmp/new.$s" || stale+=" $s"
  done
  result=$(documents before); [[ $result == 200 ]] || { result "$result" 200 "session d'alice pendant le renouvellement"; break; }
  [[ -z $stale ]] && break
  sleep 4
done
result "${stale:-aucun}" aucun "service présentant encore l'ancien certificat"
result "$(documents before)" 200 "alice, connectée avant, l'est toujours"
login after bob
result "$(documents after)" 200 "bob se connecte après le renouvellement"

# Le jeton de l'agent de web n'ouvre que le certificat de web.
if ! docker exec "$(container agent-web)" sh -c 'test ! -e /bootstrap/secret-id'; then
  result présent effacé "identifiant de départ de web"
else
  result effacé effacé "identifiant de départ de web"
fi
answer=$(./scripts/vault.sh --as documents-web pki/issue/documents-api 2>&1 || true)
[[ $answer == *"permission denied"* ]] && answer=refusé
result "$answer" refusé "web demande le certificat de l'API"
exit "$((failures > 0))"
