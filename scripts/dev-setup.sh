#!/usr/bin/env bash
# Génère la CA racine, les certificats de Vault et des clients de démonstration (30 jours), et les mots de passe.
# Ceux des services viennent de Vault. Avec --dev, en génère aussi pour travailler sur l'API sans Vault.
# Tout va dans ~/.zero-trust-api : hors du dépôt, et sur un système de fichiers qui respecte
# les permissions (sous WSL, /mnt/c rend chaque fichier lisible par tous).
# Relancer le script renouvelle les certificats en gardant la même CA et les mêmes mots de passe.
set -euo pipefail
umask 077
DIR=${CERTS_DIR:-$HOME/.zero-trust-api}
mkdir -p "$DIR"
cd "$DIR"
[[ $(stat -c %a .) == 700 ]] || { echo "$DIR doit être en mode 700 (chmod 700)"; exit 1; }

# Ancienne CA, d'avant Vault : elle n'autorise pas d'autorité intermédiaire.
if [[ -f ca.crt ]] && openssl x509 -in ca.crt -noout -ext basicConstraints | grep -q 'pathlen:0'; then
  mkdir -p ancienne-ca; mv ca.crt ca.key ancienne-ca/
  rm -f documents-api.* documents-web.* postgres.* keycloak.* proxy.*
fi
if [[ ! -f ca.key ]]; then
  openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 365 \
    -subj "/CN=zero-trust dev CA" -keyout ca.key -out ca.crt \
    -addext "basicConstraints=critical,CA:TRUE,pathlen:1" -addext "keyUsage=critical,keyCertSign,cRLSign" 2>/dev/null
fi

issue() { # nom, usages, SAN
  openssl req -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -subj "/CN=$1" \
    -keyout "$1.key" -out "$1.csr" 2>/dev/null
  openssl x509 -req -in "$1.csr" -CA ca.crt -CAkey ca.key -days 30 -out "$1.crt" \
    -extfile <(printf 'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=%s\nsubjectAltName=%s\n' "$2" "$3") 2>/dev/null
  rm "$1.csr"
}

T=spiffe://sandbox.local
issue vault         serverAuth "DNS:vault"
issue documents-cli clientAuth "URI:$T/documents-cli"
issue reporting     clientAuth "URI:$T/reporting"
issue unknown       clientAuth "URI:$T/unknown"      # CA valide mais hors liste blanche (démo)

if [[ ${1:-} == --dev ]]; then
  dev() { issue "$@"; mkdir -p "dev/$1"; mv "$1.crt" "dev/$1/service.crt"; mv "$1.key" "dev/$1/service.key"; }
  dev documents-api serverAuth,clientAuth "DNS:localhost,DNS:api.localhost,URI:$T/documents-api"
  dev postgres      serverAuth            "DNS:localhost"
  dev keycloak      serverAuth            "DNS:localhost,DNS:admin.localhost"
fi

if [[ ! -f .env ]]; then
  for v in POSTGRES_PASSWORD KEYCLOAK_ADMIN_PASSWORD DEMO_PASSWORD; do echo "$v=$(openssl rand -hex 16)"; done > .env
  printf 'CERTS_DIR=%s\nHOST_UID=%s\n' "$DIR" "$(id -u)" >> .env
fi
echo "Certificats et mots de passe (.env) dans $DIR"
