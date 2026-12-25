#!/usr/bin/env bash
# Parcours de démonstration contre l'environnement local (Keycloak + PostgreSQL + API démarrés).
set -euo pipefail
cd "${CERTS_DIR:-$HOME/.zero-trust-api}"
source .env
API=https://api.localhost:8443
TOKEN_URL=https://admin.localhost:9443/realms/zero-trust/protocol/openid-connect/token
failures=0

as() { local id=$1; shift; curl -sS --max-time 30 --cacert ca.crt --cert "$id.crt" --key "$id.key" "$@"; }
token() { # utilisateur
  as documents-cli "$TOKEN_URL" -d grant_type=password -d client_id=documents-cli -d scope=documents:write \
    -d username="$1" --data-urlencode password@<(printf %s "$DEMO_PASSWORD") | sed -n 's/.*"access_token":"\([^"]*\)".*/\1/p'
}
check() { # attendu, description, application, jeton, arguments curl...
  local want=$1 what=$2 id=$3 tok=$4 got; shift 4
  got=$(as "$id" -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $tok" -H 'Content-Type: application/json' "$@")
  if [[ $got == "$want" ]]; then echo "ok    $got  $what"; else echo "ECHEC $got (attendu $want)  $what"; failures=$((failures + 1)); fi
}

ALICE=$(token alice); BOB=$(token bob); DIANE=$(token diane)
[[ -n $ALICE && -n $BOB && -n $DIANE ]] || { echo "Impossible d'obtenir un jeton"; exit 1; }

if curl -s --max-time 30 --cacert ca.crt "$API/api/documents" -o /dev/null; then
  echo "ECHEC connexion acceptée sans certificat"; failures=$((failures + 1))
else
  echo "ok    ---  sans certificat client : connexion refusée"
fi

DOC='{"title":"Budget","content":"Prévisions","classification":"CONFIDENTIAL"}'
LOCATION=$(as documents-cli -o /dev/null -w '%header{location}' -H "Authorization: Bearer $ALICE" \
  -H 'Content-Type: application/json' -d "$DOC" "$API/api/documents")
[[ -n $LOCATION ]] || { echo "ECHEC création du document"; exit 1; }
echo "ok    201  alice crée un document CONFIDENTIAL"
check 200 "alice lit son document"                             documents-cli "$ALICE" "$API$LOCATION"
check 404 "bob ne le voit pas"                                 documents-cli "$BOB"   "$API$LOCATION"
check 403 "bob ne peut pas créer au-dessus de son habilitation" documents-cli "$BOB"  -d "$DOC" "$API/api/documents"
check 200 "diane, sans le rôle redacteur, le lit"               documents-cli "$DIANE" "$API$LOCATION"
check 403 "diane ne peut rien créer, même public"              documents-cli "$DIANE" -d "${DOC/CONFIDENTIAL/PUBLIC}" "$API/api/documents"
check 401 "jeton d'alice volé, rejoué depuis reporting"        reporting     "$ALICE" "$API$LOCATION"
check 403 "certificat valide mais application inconnue"        unknown       "$ALICE" "$API$LOCATION"
check 204 "alice supprime son document"                        documents-cli "$ALICE" -X DELETE "$API$LOCATION"

# Un conteneur compromis ne doit pas pouvoir envoyer de données vers Internet.
NETWORK=${COMPOSE_PROJECT_NAME:-zero-trust-api}_app
docker network inspect "$NETWORK" >/dev/null
if docker run --rm --network "$NETWORK" postgres:18-alpine nc -z -w 3 1.1.1.1 443; then
  echo "ECHEC le réseau app peut sortir vers Internet"; failures=$((failures + 1))
else
  echo "ok    ---  réseau app : sortie vers Internet bloquée"
fi
exit "$((failures > 0))"
