# zero-trust-api

Gestion de documents : API REST (Spring Boot 4.2, Java 21) et application web (Vue 3).

**Tutoriel étape par étape, avec diagrammes ArchiMate : <https://ftoumhub.github.io/zero-trust-api/>**

**Pour démarrer et découvrir l'application, suivre le guide illustré : [docs/LAB.md](docs/LAB.md).**
Pour comprendre à quoi sert chaque logiciel : [docs/BRIQUES.md](docs/BRIQUES.md).
Pour approfondir chaque technologie, articles et documentations choisis : [docs/RESSOURCES.md](docs/RESSOURCES.md).
Vue d'ensemble en une page : [docs/SYNTHESE.md](docs/SYNTHESE.md). Entretien et sauvegardes : [docs/MAINTENANCE.md](docs/MAINTENANCE.md).

```bash
./scripts/lab.sh up      # tout construire et démarrer avec Docker Compose, puis https://app.localhost:8443
./scripts/lab.sh         # idem, puis parcours Playwright qui vérifie tout et régénère le guide
./scripts/lab.sh stop    # arrêter en gardant les données
./scripts/lab.sh down    # tout arrêter et effacer les données
```

| Dossier | Contenu |
|---|---|
| `src` | API |
| `web/src` | Backend du frontend (BFF) : session, jetons, relais mTLS vers l'API |
| `web/frontend` | Application Vue 3 et TypeScript |
| `lab` | Parcours Playwright, source du guide |
| `site` | Tutoriel et vues ArchiMate, publiés par `scripts/publish-site.sh` |
| `infra` | HAProxy, Vault, royaume Keycloak, schéma et droits PostgreSQL |

## Principe

Être sur le « bon » réseau ne donne aucun droit : chaque requête prouve l'identité de l'application **et** celle de l'utilisateur, puis est autorisée document par document.

## Ce qui est vérifié à chaque requête

| Principe | Mise en œuvre | Code |
|---|---|---|
| Une seule entrée | HAProxy : débit limité, administration à part, mTLS de l'API relayé sans être déchiffré | `infra/haproxy.cfg` |
| Pas de sortie vers Internet | Réseaux internes pour tous les services sauf HAProxy | `compose.yml` |
| Des identités de courte durée | Certificats de 24 h délivrés par Vault, renouvelés sans interruption, un rôle par service | `infra/vault`, `scripts/vault.sh`, `MtlsClients` |
| Aucune confiance dans le réseau | TLS 1.3 et certificat client obligatoires (mTLS) | `application.yml` |
| Identifier l'application | URI SPIFFE du certificat, comparée à une liste blanche | `WorkloadFilter` |
| Identifier l'utilisateur | JWT ES256 : émetteur, audience, dates, durée de vie de 5 min au plus | `SecurityConfig` |
| Rendre un jeton volé inutilisable ailleurs | Jeton lié au certificat client (RFC 8705), liaison obligatoire | `SecurityConfig` |
| Moindre privilège | Scope exigé du jeton **et** de l'application ; écriture réservée au rôle `redacteur` ; rôle SQL limité aux lignes | `SecurityConfig`, `infra/realm.json`, `infra/grants.sql` |
| Décision par ressource | Habilitation, propriétaire, département | `DocumentPolicy` |
| Refus par défaut | Toute route non déclarée est refusée | `SecurityConfig` |
| Aucun jeton dans le navigateur | Cookie de session `HttpOnly`, jeton anti-CSRF, CSP stricte | `web/`, `SecurityConfig` |
| Conteneurs restreints | Non root, système de fichiers en lecture seule, réseaux séparés | `compose.yml` |
| Supposer la compromission | Base jointe en mTLS sans mot de passe ; audit JSON de chaque requête et décision | `application.yml`, `AuditFilter` |

Un document que l'on n'a pas le droit de lire répond 404, comme s'il n'existait pas.

## Développer l'API hors conteneur

Prérequis : Java 21 (`sdk env` avec SDKMAN), Maven, Docker avec Compose (`docker compose` ou `docker-compose`), OpenSSL.

```bash
./scripts/lab.sh dev                                           # PostgreSQL et Keycloak seuls, certificats locaux
mvn spring-boot:run                                            # API sur https://api.localhost:8443
./scripts/demo.sh                                              # parcours alice / bob / diane
```

Keycloak met une à deux minutes à démarrer la première fois. `mvn test` ne demande ni Docker ni certificats.

Les secrets sont dans `~/.zero-trust-api` et non dans le projet : sous WSL, `/mnt/c` ignore les permissions
et le pilote PostgreSQL refuse une clé privée lisible par tous. `CERTS_DIR` permet de changer d'emplacement.
Ce mode se passe de Vault : `dev` génère des certificats de 30 jours pour l'API, PostgreSQL et Keycloak. Dans le lab,
Vault les délivre pour 24 h. Revenir au lab avec `./scripts/lab.sh up`.

## API

| Méthode | Chemin | Scope |
|---|---|---|
| GET | `/api/documents?page=0&size=20`, `/api/documents/{id}` | `documents:read` |
| POST | `/api/documents` | `documents:write` |
| PUT, DELETE | `/api/documents/{id}` | `documents:write`, propriétaire uniquement |

Corps : `{"title": "...", "content": "...", "classification": "PUBLIC|INTERNAL|CONFIDENTIAL"}`

## Avant la production

- **Connexion des utilisateurs** : activer la MFA dans Keycloak. Supprimer le client `documents-cli`, qui échange un mot
  de passe contre un jeton et ne sert qu'à `scripts/demo.sh`.
- **Sessions web** : elles sont en mémoire. Avec plusieurs instances de `web`, utiliser Spring Session.
- **Vault** : répartir la clé d'ouverture ou la confier à un KMS, révoquer le jeton root, garder la CA racine hors ligne et
  authentifier les agents par la plateforme (Kubernetes, cloud) plutôt que par un identifiant déposé.
  L'API ne consulte ni CRL ni OCSP : pour bloquer une application, la retirer de la liste blanche et redémarrer.
- **Révocation** : un jeton déjà émis reste valable jusqu'à 5 minutes.
- **HAProxy** : lui donner un certificat reconnu par les navigateurs, ajuster les limites au trafic réel et ne pas publier
  le port 9443. Sous Docker, tous les appelants locaux partagent la même adresse IP, donc la même limite. HAProxy
  garde un accès sortant : le fermer au pare-feu.
- **Keycloak** : la base embarquée `dev-file` ne convient qu'au développement.
- **Hors périmètre** : chiffrement des données au repos, envoi de l'audit vers un SIEM.

## Licence

[MIT](LICENSE)
