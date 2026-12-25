# Synthèse du projet zero-trust-api

Gestion de documents classifiés : une API REST Spring Boot 4.2.1 (Java 21) et une application web Vue 3, construites
selon les principes du zero-trust. Cette page résume l'ensemble ; pour le pas à pas illustré, voir [LAB.md](LAB.md).

## Démarrer

```bash
./scripts/lab.sh up      # construire et démarrer
./scripts/lab.sh         # idem, puis parcours Playwright qui régénère le guide
./scripts/lab.sh stop    # arrêter en gardant les données
./scripts/lab.sh down    # tout arrêter et effacer les données
```

| Adresse | Service | Comptes |
|---|---|---|
| <https://app.localhost:8443> | Application web | `alice`, `bob`, `diane` en lecture seule (`DEMO_PASSWORD`) |
| <https://admin.localhost:9443/admin> | Console Keycloak | `admin` (`KEYCLOAK_ADMIN_PASSWORD`) |
| <https://api.localhost:8443> | API, certificat client obligatoire | voir `scripts/demo.sh` |

Les mots de passe sont dans `~/.zero-trust-api/.env`. Le navigateur affiche un avertissement de certificat, normal ici
car l'autorité de certification est locale.

## Architecture

Le rôle et les capacités de chaque logiciel sont détaillés dans [BRIQUES.md](BRIQUES.md).

| Service | Rôle |
|---|---|
| `proxy` | HAProxy, seule entrée : aiguille selon le nom demandé, filtre et limite le débit |
| `web` | Sert l'application Vue, garde les jetons et relaie les appels à l'API (BFF) |
| `api` | Vérifie chaque requête et décide de l'accès à chaque document |
| `keycloak` | Connexion des utilisateurs et émission des jetons |
| `postgres` | Stockage, joignable par l'API seulement |
| `vault` | Autorité de certification des services, avec un agent par service qui renouvelle son certificat |

Vue ne parle pas directement à l'API : un navigateur ne peut pas porter proprement un certificat client, et y stocker
des jetons les exposerait. Il ne reçoit donc qu'un cookie de session illisible en JavaScript. La connexion passe par
Keycloak (authorization code + PKCE).

HAProxy déchiffre le trafic des navigateurs pour le filtrer, puis le rechiffre. Celui de l'API est relayé tel quel :
le certificat du client doit lui parvenir intact. Les réseaux internes n'ont aucun accès à Internet.

Les certificats des services durent 24 heures et sont renouvelés à mi-vie, sans interruption ni déconnexion. Leurs clés
restent en mémoire. Chaque service ne peut demander que sa propre identité.

Le [tutoriel](https://ftoumhub.github.io/zero-trust-api/flux.html) contient la carte des onze flux réseau et sept
[diagrammes d'activité](https://ftoumhub.github.io/zero-trust-api/activites.html), du démarrage à la déconnexion.

## Ce qui est contrôlé à chaque requête

1. **L'application appelante** : certificat client (mTLS, TLS 1.3) et présence dans une liste blanche.
2. **L'utilisateur** : jeton de 5 minutes au plus, lié au certificat de l'application. Volé et rejoué depuis une autre
   application, il est refusé (401).
3. **Le droit d'agir** : le jeton et l'application doivent tous deux avoir le droit demandé. Keycloak ne met le droit
   d'écrire que dans le jeton des personnes ayant le rôle `redacteur`.
4. **Le document** : habilitation, propriétaire et département. Un document interdit répond 404, pour ne pas révéler
   qu'il existe.

Toute route non déclarée est refusée. L'API journalise en JSON chaque requête et chaque décision d'accès à un document.
Elle se connecte à la base par certificat, avec un rôle qui ne peut ni vider la table ni modifier le schéma.

### Règles d'accès aux documents

| Action | Condition, en plus d'une habilitation au moins égale à la classification |
|---|---|
| Lire un document public ou interne | aucune |
| Lire un document confidentiel | être propriétaire ou du même département |
| Créer | avoir le rôle `redacteur` |
| Modifier, supprimer | être propriétaire et avoir le rôle `redacteur` |

## Vérifications

| Commande | Ce qu'elle couvre |
|---|---|
| `mvn test` | 20 tests de l'API : mTLS, jetons falsifiés ou volés, droits, validation. Sans Docker |
| `./scripts/lab.sh` | Parcours complet dans le navigateur, dont 10 tentatives de contournement |
| `./scripts/demo.sh` | API appelée directement avec curl, lab démarré |
| `./scripts/test-rotation.sh` | Renouvellement des cinq certificats sans déconnexion, usurpation d'identité refusée |

Le serveur `web` n'a pas de tests unitaires : seul le parcours Playwright le couvre.

`LAB.md` et ses 23 captures sont générés par ce parcours, et seulement s'il réussit. Pour changer le texte, modifier
`lab/lab.spec.ts`.

## À savoir

- **Docker Compose** : la version 1.29 plante parfois en recréant des conteneurs. `lab.sh`
  contourne le problème, mais la version 2 est préférable. Avec la 1.29, écrire `docker-compose` là où les autres
  documents indiquent `docker compose`.
- **Secrets hors du projet** : sous WSL, `/mnt/c` ignore les permissions et rendrait les clés privées lisibles par tous.
- **Après une mise en veille prolongée** : les agents perdent leur accès à Vault au bout d'une heure sans contact.
  Relancer `./scripts/lab.sh up`, sans perte de données.
- **Entretien** : sauvegardes, mises à jour et calendrier sont dans [MAINTENANCE.md](MAINTENANCE.md).
- **Retrait d'un droit** : effectif sans déconnexion, au renouvellement du jeton, soit 5 minutes au plus.
- **Blocage d'une application** : la retirer de la liste blanche dans `application.yml`, puis redémarrer l'API.

## Avant la production

- Activer la MFA dans Keycloak et supprimer le client de démonstration `documents-cli`.
- Ne plus garder la clé d'ouverture de Vault, son jeton root et la CA racine sur la même machine.
- Donner à Keycloak une vraie base de données à la place de `dev-file`.
- Partager les sessions web (Spring Session) s'il y a plusieurs instances de `web`.
- Donner à HAProxy un certificat reconnu, et ne pas publier l'entrée d'administration (port 9443).
- Ajouter le chiffrement des données au repos et l'envoi de l'audit vers un SIEM.

Le [README](../README.md) détaille ces points.
