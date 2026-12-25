#!/usr/bin/env bash
# Prépare Vault : ouverture, autorité intermédiaire, un rôle par service, identifiants de départ des agents.
# Appelé par scripts/lab.sh ; peut être relancé sans risque.
set -euo pipefail
umask 077
DIR=${CERTS_DIR:-$HOME/.zero-trust-api}
VAULT=${COMPOSE_PROJECT_NAME:-zero-trust-api}_vault_1
docker inspect "$VAULT" >/dev/null 2>&1 || VAULT=${VAULT//_/-} # nommage de Compose v2
INIT=$DIR/vault-init
TTL=${CERT_TTL:-24h}

# Le jeton passe par l'environnement, jamais en argument : il serait visible dans la liste des processus.
v() { docker exec -i -e VAULT_TOKEN -e VAULT_ADDR=https://vault:8200 -e VAULT_CACERT=/bootstrap/ca.crt "$VAULT" vault "$@"; }
status() { v status 2>/dev/null | awk -v k="$1" '$1 == k { print $2 }'; }

if [[ -z ${1:-} ]]; then # première préparation ; les appels suivants ne visent qu'un service
  for _ in $(seq 30); do [[ -n $(status Initialized) ]] && break; sleep 1; done
  [[ -n $(status Initialized) ]] || { echo "Vault ne répond pas : docker logs $VAULT" >&2; exit 1; }
  if [[ $(status Initialized) == false ]]; then
    # Lab : une seule clé, gardée à côté. En production : plusieurs détenteurs, ou un descellement par KMS.
    v operator init -key-shares=1 -key-threshold=1 > "$INIT"
  fi
  [[ -s $INIT ]] || { echo "Vault est initialisé mais $INIT manque : scripts/lab.sh down, puis up" >&2; exit 1; }
  [[ $(status Sealed) == true ]] && v write sys/unseal key=- < <(sed -n 's/^Unseal Key 1: //p' "$INIT" | tr -d '\n') >/dev/null
fi
VAULT_TOKEN=$(sed -n 's/^Initial Root Token: //p' "$INIT"); export VAULT_TOKEN

if [[ -z ${1:-} ]]; then
  enabled() { [[ $(v "$1" list 2>/dev/null) == *"$2/"* ]]; }
  enabled audit stdout || v audit enable -path=stdout file file_path=stdout >/dev/null
  enabled auth approle || v auth enable approle >/dev/null
  if ! enabled secrets pki; then
    v secrets enable pki >/dev/null
    v secrets tune -max-lease-ttl=2160h pki >/dev/null
  fi

  # La clé intermédiaire naît dans Vault et n'en sort pas. La racine ne sert qu'à signer cette demande.
  if ! v read -field=certificate pki/cert/ca 2>/dev/null | openssl verify -attime "$(date -d "+30 days" +%s)" -CAfile "$DIR/ca.crt" >/dev/null 2>&1; then
    tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
    v write -field=csr pki/intermediate/generate/internal common_name="zero-trust intermediate CA" key_type=ec key_bits=256 > "$tmp/csr"
    openssl x509 -req -in "$tmp/csr" -CA "$DIR/ca.crt" -CAkey "$DIR/ca.key" -days 90 -out "$tmp/crt" -extfile <(
      printf 'basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid\n') 2>/dev/null
    issuer=$(v write -format=json pki/intermediate/set-signed certificate=- < "$tmp/crt" | tr -d ' \n' | sed -n 's/.*"imported_issuers":\["\([^"]*\)".*/\1/p')
    [[ -n $issuer ]] && v write pki/config/issuers default="$issuer" >/dev/null
  fi
fi

service() { # nom, noms DNS, certificat client ?
  v write "pki/roles/$1" allowed_domains="$1,$2" allow_bare_domains=true allow_subdomains=false allow_localhost=false \
    allow_ip_sans=false allowed_uri_sans="spiffe://sandbox.local/$1" key_type=ec key_bits=256 key_usage=DigitalSignature \
    server_flag=true client_flag="$3" ttl="$TTL" max_ttl="$TTL" \
    not_before_duration=1s >/dev/null # 30 s par défaut : ce serait avant la naissance de l'autorité intermédiaire
  # Un service ne peut demander que son propre certificat, rien d'autre.
  printf 'path "pki/issue/%s" { capabilities = ["update"] }\n' "$1" | v policy write "$1" - >/dev/null
  v write "auth/approle/role/$1" token_policies="$1" token_no_default_policy=false token_period=1h \
    secret_id_num_uses=1 secret_id_ttl=10m >/dev/null
  mkdir -p "$DIR/agents/$1"
  cp "$DIR/ca.crt" "$DIR/agents/$1/ca.crt"
  v read -field=role_id "auth/approle/role/$1/role-id" > "$DIR/agents/$1/role-id"
  v write -f -field=secret_id "auth/approle/role/$1/secret-id" > "$DIR/agents/$1/secret-id"
}
# --as <service> <chemin> : demande un certificat avec les droits de ce service (utilisé par scripts/test-rotation.sh).
if [[ ${1:-} == --as ]]; then
  VAULT_TOKEN=$(v token create -policy="$2" -no-default-policy -ttl=1m -field=token)
  v write "$3" common_name="${3##*/}" >/dev/null
  exit
fi
# Avec un argument : seulement un nouvel identifiant pour ce service (utilisé par scripts/rotate.sh).
while read -r name dns client <&3; do
  [[ -n ${1:-} && $1 != "$name" ]] || service "$name" "$dns" "$client"
done 3<<'LIST'
proxy app.localhost,auth.localhost true
documents-web web true
documents-api api,api.localhost true
keycloak admin.localhost false
postgres postgres.localhost false
LIST
