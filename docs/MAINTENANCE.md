# Maintenance

Procédures d'entretien du lab. Pour le démarrer et l'utiliser, voir [LAB.md](LAB.md).

Toutes les commandes se lancent depuis la racine du projet. Celles qui parlent à Compose utilisent ce raccourci
(avec Compose v2, écrire `docker compose`) :

```bash
dc() { docker-compose --env-file ~/.zero-trust-api/.env "$@"; }
```

## Calendrier

| Fréquence | Action |
|---|---|
| Chaque jour d'utilisation | [Vérifier l'état](#vérifier-létat), [sauvegarder](#sauvegarder) |
| Chaque semaine | [Lire l'audit](#lire-les-journaux), [chercher les failles connues](#chercher-les-failles-connues) |
| Toutes les 3 semaines | [Relancer `lab.sh up`](#renouveler-les-certificats), qui renouvelle le certificat de Vault |
| Chaque mois | [Mettre à jour les versions](#mettre-à-jour-les-versions), [essayer une restauration](#restaurer) |
| Une fois par an | [Renouveler l'autorité de certification](#renouveler-lautorité-de-certification) |
| À chaque départ ou incident | [Retirer un accès](#retirer-un-accès), [changer les mots de passe](#changer-les-mots-de-passe) |

## Démarrer et arrêter

| Commande | Effet | Données |
|---|---|---|
| `./scripts/lab.sh up` | Reconstruit et recrée les conteneurs | conservées |
| `./scripts/lab.sh dev` | PostgreSQL et Keycloak seuls, pour développer l'API | conservées |
| `./scripts/lab.sh stop` | Arrête | conservées |
| `./scripts/lab.sh down` | Supprime conteneurs et volumes | **effacées** |

`up` interrompt le service une à deux minutes, le temps que Keycloak redémarre, et ferme les sessions web.

## Vérifier l'état

```bash
dc ps
cd ~/.zero-trust-api
curl --cacert ca.crt --cert documents-cli.crt --key documents-cli.key https://api.localhost:8443/actuator/health
for c in ca vault; do echo "$c $(openssl x509 -in $c.crt -noout -enddate)"; done
dc exec agent-web cat /certs/service.crt | openssl x509 -noout -enddate      # ou agent-api, agent-proxy...
```

L'état de santé doit être `UP` ; il passe à `DOWN` si la base ne répond plus. Pour un contrôle complet,
`./scripts/demo.sh` doit afficher onze lignes `ok` et `./scripts/test-rotation.sh` six.

## Lire les journaux

```bash
dc logs --tail=100 api                             # ou proxy, web, keycloak, postgres
dc logs api | grep '"decision":"DENY"'             # accès refusés à un document
dc logs api | grep -E '"status":(401|403)'         # requêtes refusées
dc logs web | grep 'Connexion refusée'             # connexions échouées
dc logs proxy | grep ' 429 '                       # appelants freinés
dc logs vault | grep '"path":"pki/issue/'          # certificats demandés
dc logs agent-web | grep ERROR                     # renouvellements en échec
```

À surveiller : une série de refus pour un même `subject`, ou un `workload` inconnu. Le champ `requestId` relie une
requête à ses décisions ; l'appelant de l'API le reçoit dans l'en-tête `X-Request-Id`.

Docker garde 50 Mo par service puis écrase le plus ancien. Recréer un conteneur (`up`) efface ses journaux : les
exporter avant si l'audit doit être conservé.

```bash
dc logs --no-color api > ~/audit-$(date +%F).log
```

## Sauvegarder

```bash
./scripts/backup.sh                    # dans ~/.zero-trust-api/backups
./scripts/backup.sh /chemin/ailleurs   # ou un autre dossier
```

Le lab doit être démarré. Keycloak s'interrompt pendant la copie puis redémarre. La sauvegarde contient les documents,
Keycloak (utilisateurs, réglages, clés), la CA et les mots de passe.

> Une sauvegarde donne accès à tout. La garder hors du projet et chiffrée, sur une autre machine : dans le dossier par
> défaut, elle disparaît avec le disque. Rien ne supprime les anciennes, à faire à la main.

## Restaurer

```bash
./scripts/lab.sh up                                              # si le lab n'est pas démarré
./scripts/restore.sh ~/.zero-trust-api/backups/<date> --oui      # REMPLACE les données actuelles
```

Les mots de passe redeviennent ceux du jour de la sauvegarde. S'ils ont changé depuis, reprendre `DEMO_PASSWORD` et
`KEYCLOAK_ADMIN_PASSWORD` dans le fichier `env` de la sauvegarde.

Sur une nouvelle machine, avant `lab.sh up` : lancer `./scripts/dev-setup.sh`, qui crée une nouvelle CA et un nouveau
`.env`, puis y reporter ces deux mots de passe. La CA sauvegardée ne sert que si d'autres systèmes lui font confiance.

## Renouveler les certificats

Il n'y a rien à faire pour les services : leurs certificats durent 24 heures et les agents les renouvellent à mi-vie. Pour
en renouveler un tout de suite, sans interruption :

```bash
./scripts/rotate.sh web        # ou proxy, api, keycloak, postgres
```

Le certificat de Vault et ceux des clients de démonstration durent 30 jours. `./scripts/lab.sh up` les renouvelle quand il
en reste moins de 10.

**Les agents n'arrivent plus à renouveler** (machine restée en veille, Vault redémarré) : leur identifiant de départ ne
sert qu'une fois. `./scripts/lab.sh up` en distribue de nouveaux et rouvre Vault.

Il n'y a pas de liste de révocation. Si la clé d'un service a fuité, l'ancien certificat reste valable jusqu'à 24 heures ;
pour le refuser tout de suite, [changer la CA](#renouveler-lautorité-de-certification).

## Vault

Emplacement et format de chaque certificat : voir le [tutoriel](https://ftoumhub.github.io/zero-trust-api/certificats.html).

La clé d'ouverture et le jeton root sont dans `~/.zero-trust-api/vault-init`. Ce fichier permet d'émettre n'importe quelle
identité : le protéger comme la CA. S'il est perdu, `./scripts/lab.sh down` puis `up` recrée tout, mais **efface les données** :
sauvegarder avant. Vault ne contient aucune donnée métier, il n'est donc pas dans la sauvegarde.

La CA intermédiaire dure 90 jours ; `lab.sh up` la remplace quand il en reste moins de 30.

## Renouveler l'autorité de certification

Elle est valable 365 jours. `lab.sh` prévient quand il en reste moins de 30.

```bash
mkdir -p ~/.zero-trust-api/ancienne-ca
mv ~/.zero-trust-api/ca.{crt,key} ~/.zero-trust-api/ancienne-ca/
./scripts/dev-setup.sh
./scripts/lab.sh up
```

Tous les anciens certificats sont refusés dès le redémarrage. Supprimer ensuite `ancienne-ca`.

## Retirer un accès

**Un utilisateur** : console Keycloak, **Users**, ouvrir le compte, puis :

- pour réduire ses droits, modifier `clearance` ou `department` ;
- pour lui interdire d'écrire, onglet **Role mapping**, retirer `redacteur` ;
- pour le bloquer, désactiver **Enabled**.

L'effet est complet en 5 minutes au plus, durée de vie d'un jeton déjà émis.

**Une application** : la retirer de `zero-trust.workloads` dans `src/main/resources/application.yml`, puis
`./scripts/lab.sh up`.

## Changer les mots de passe

Dans la console Keycloak, sur la fiche du compte : onglet **Credentials**, **Reset password**. Le compte `admin` se
trouve dans le royaume **master**, les autres dans **zero-trust**.

Reporter ensuite la valeur dans `~/.zero-trust-api/.env`, car `demo.sh` et le parcours Playwright la lisent :
`KEYCLOAK_ADMIN_PASSWORD` pour `admin`, `DEMO_PASSWORD` pour `alice`, `bob` et `diane`, qui partagent le même. Modifier `.env`
seul ne change aucun compte existant.

`POSTGRES_PASSWORD` ne sert qu'à la création de la base : aucune connexion réseau par mot de passe n'est acceptée.

## Chercher les failles connues

```bash
(cd web/frontend && npm audit); (cd lab && npm audit)
for image in zero-trust-api_api zero-trust-api_web; do      # avec Compose v2 : zero-trust-api-api, zero-trust-api-web
  docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v trivy-cache:/root/.cache \
    aquasec/trivy:0.77.0 image --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed $image
done
```

Le total attendu est 0. Des failles dans l'image de base se corrigent en la mettant à jour (voir ci-dessous) ; dans
`app.jar`, en montant Spring Boot.

La première analyse Trivy télécharge une grosse base de failles et peut prendre plusieurs minutes. Trivy accède ici au
socket Docker, donc à toute la machine : n'utiliser que l'image officielle.

## Mettre à jour les versions

| Composant | Où |
|---|---|
| Spring Boot | `pom.xml` **et** `web/pom.xml`, même version |
| Vue, Vite, TypeScript | `web/frontend/package.json`, puis `npm install --package-lock-only` |
| Playwright | `lab/package.json` **et** `lab/Dockerfile`, même version, puis `npm install --package-lock-only` |
| HAProxy, Keycloak, PostgreSQL, Vault (deux fois) | `compose.yml` |
| Java, Node | `Dockerfile` et `web/Dockerfile` |

1. `./scripts/backup.sh`
2. Changer **un** composant.
3. `mvn test`, puis `./scripts/lab.sh`, qui vérifie tout et refait les captures, puis `./scripts/test-rotation.sh`.
4. En cas d'échec, remettre l'ancienne version, relancer `up` et restaurer la sauvegarde.

Récupérer les correctifs des images à version identique :

```bash
docker pull postgres:18-alpine
docker pull gcr.io/distroless/java21-debian13:nonroot
./scripts/lab.sh
```

**Keycloak** migre sa base au premier démarrage, sans retour arrière possible autrement que par la sauvegarde. Le
parcours Playwright dépend des libellés de sa console : une nouvelle version peut demander d'adapter `lab/lab.spec.ts`.

**PostgreSQL, version majeure** (18 vers 19) : le nouveau serveur ne lit pas les anciens fichiers. Sauvegarder, changer
l'image, `./scripts/lab.sh down`, `./scripts/lab.sh up`, puis restaurer.

## Modifier le schéma ou le royaume

`infra/schema.sql`, `infra/grants.sql` et `infra/realm.json` ne sont lus qu'à la **première** création des volumes. Sur
une installation existante, appliquer aussi le changement à la main :

```bash
dc exec postgres psql -U postgres documents        # puis ALTER TABLE ...
```

et, pour le royaume, dans la console Keycloak. Reporter toujours la même modification dans `infra/`. Si le schéma doit
évoluer souvent, adopter Flyway avec un rôle distinct de celui de l'API.

## Réserver l'écriture au rôle `redacteur`

Déjà en place sur une installation neuve. Sur une installation créée avant l'ajout de ce rôle, tout le monde peut écrire.
Dans la console Keycloak, royaume **zero-trust** :

1. **Realm roles**, **Create role**, nom `redacteur`, **Save**.
2. Donner le rôle à chaque personne qui doit écrire : **Users**, la personne, **Role mapping**, **Assign role**,
   **Realm roles**.
3. **Client scopes**, `documents:write`, onglet **Scope**, **Assign role**, **Realm roles**, `redacteur`.

Garder cet ordre : dès l'étape 3, une personne sans le rôle ne peut plus écrire. Un rôle retiré disparaît du jeton à son
renouvellement, en 5 minutes au plus. Un rôle ajouté demande une nouvelle connexion. Le
[tutoriel](https://ftoumhub.github.io/zero-trust-api/role.html) explique le mécanisme.

## Régler HAProxy

Modifier `infra/haproxy.cfg`, vérifier, puis appliquer :

```bash
dc exec proxy haproxy -c -f /usr/local/etc/haproxy/haproxy.cfg
dc restart proxy
```

Les limites sont les nombres comparés à `sc_http_req_rate` : 100 requêtes en 10 secondes pour l'application, 10 envois de
mot de passe par minute.

Une installation créée **avant** l'ajout de HAProxy garde les anciennes adresses dans Keycloak. Dans la console, client
`documents-web`, remplacer l'adresse de retour par `https://app.localhost:8443/login/oauth2/code/keycloak` et celle de
déconnexion par `https://app.localhost:8443/`, ou repartir de zéro avec `./scripts/lab.sh down`.

## Ajouter une application cliente

1. Certificat : si l'application tourne hors du lab, ajouter une ligne `issue <nom> clientAuth "URI:$T/<nom>"` dans
   `scripts/dev-setup.sh` et le lancer. Si c'est un conteneur, ajouter une ligne à la fin de `scripts/vault.sh`, et un
   agent et un volume dans `compose.yml` sur le modèle des autres.
2. `application.yml` : ajouter `spiffe://sandbox.local/<nom>` à `zero-trust.workloads`, avec les scopes strictement utiles.
3. Keycloak : créer un client sur le modèle de `documents-web` (certificat X.509, jetons liés, audience `documents-api`),
   et le reporter dans `infra/realm.json`.
4. `./scripts/lab.sh up`

## Ce qui a été testé

Exécuté sur ce lab le 25 décembre 2026 : sauvegarde, restauration, renouvellement automatique et forcé des certificats,
session maintenue après expiration du jeton, changement de CA, mode `dev`, cloisonnement des réseaux, analyse de failles, changement d'un mot de passe utilisateur (par l'API d'administration de
Keycloak), commandes d'état et de journaux.

Non exécuté : montée de version de Keycloak ou de PostgreSQL, restauration sur une autre machine, changement du mot de
passe `admin`, ajout d'une application cliente, remplacement de la CA intermédiaire à l'approche de son échéance, OpenBao.
