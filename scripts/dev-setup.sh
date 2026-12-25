#!/usr/bin/env bash
# Génère la CA de développement, les certificats (30 jours) et des mots de passe aléatoires.
# Tout va dans ~/.zero-trust-api : hors du dépôt, et sur un système de fichiers qui respecte
# les permissions (sous WSL, /mnt/c rend chaque fichier lisible par tous).
# Relancer le script renouvelle les certificats en gardant la même CA et les mêmes mots de passe.
set -euo pipefail
umask 077
DIR=${CERTS_DIR:-$HOME/.zero-trust-api}
mkdir -p "$DIR"
cd "$DIR"
[[ $(stat -c %a .) == 700 ]] || { echo "$DIR doit être en mode 700 (chmod 700)"; exit 1; }

if [[ ! -f ca.key ]]; then
  openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 365 \
    -subj "/CN=zero-trust dev CA" -keyout ca.key -out ca.crt \
    -addext "basicConstraints=critical,CA:TRUE,pathlen:0" -addext "keyUsage=critical,keyCertSign,cRLSign" 2>/dev/null
fi

issue() { # nom, usages, SAN
  openssl req -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -subj "/CN=$1" \
    -keyout "$1.key" -out "$1.csr" 2>/dev/null
  openssl x509 -req -in "$1.csr" -CA ca.crt -CAkey ca.key -days 30 -out "$1.crt" \
    -extfile <(printf 'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=%s\nsubjectAltName=%s\n' "$2" "$3") 2>/dev/null
  rm "$1.csr"
}

T=spiffe://sandbox.local
issue documents-api serverAuth,clientAuth "DNS:localhost,DNS:api,DNS:api.localhost,URI:$T/documents-api"
issue documents-web serverAuth,clientAuth "DNS:localhost,DNS:web,URI:$T/documents-web"
issue postgres      serverAuth            "DNS:localhost,DNS:postgres"
issue keycloak      serverAuth            "DNS:localhost,DNS:keycloak,DNS:admin.localhost"
issue proxy         serverAuth,clientAuth "DNS:app.localhost,DNS:auth.localhost,URI:$T/proxy"
issue documents-cli clientAuth            "URI:$T/documents-cli"
issue reporting     clientAuth            "URI:$T/reporting"
issue unknown       clientAuth            "URI:$T/unknown"      # CA valide mais hors liste blanche (démo)

# Le pilote JDBC PostgreSQL attend une clé PKCS#8 au format DER.
openssl pkcs8 -topk8 -nocrypt -in documents-api.key -outform DER -out documents-api.pk8

if [[ ! -f .env ]]; then
  for v in POSTGRES_PASSWORD KEYCLOAK_ADMIN_PASSWORD DEMO_PASSWORD; do echo "$v=$(openssl rand -hex 16)"; done > .env
  printf 'CERTS_DIR=%s\nHOST_UID=%s\n' "$DIR" "$(id -u)" >> .env
fi
echo "Certificats et mots de passe (.env) dans $DIR"
