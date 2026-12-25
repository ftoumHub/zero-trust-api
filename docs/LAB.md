<!-- Fichier généré par lab/lab.spec.ts : modifier la source, pas ce fichier. -->
# Lab : une application zero-trust de bout en bout

Ce guide montre comment démarrer le projet, comprendre sa configuration et utiliser l'application.
Il est produit par le parcours Playwright `lab/lab.spec.ts` : chaque capture vient d'une exécution réussie.

## Ce que contient le lab

```mermaid
flowchart LR
  N[Navigateur<br>application Vue] -- "cookie HttpOnly" --> H[HAProxy :8443<br>filtre et limite]
  C[Client à certificat] -- "mTLS" --> H
  H -- "TLS rechiffré" --> W[web<br>BFF Spring]
  H -- "connexion" --> K[keycloak]
  H -- "relais sans déchiffrer" --> A
  W -- "mTLS, code + PKCE" --> K
  W -- "mTLS + jeton lié" --> A[api<br>Spring Boot]
  A -- "clés publiques" --> K
  A -- "mTLS, sans mot de passe" --> P[(postgres)]
```

Le navigateur ne reçoit jamais de jeton d'accès. Le service `web` les garde côté serveur et les relaie à l'API avec
son propre certificat. L'API revérifie tout : l'application, l'utilisateur, puis le document demandé.

## 1. Démarrer

Prérequis : Docker avec Compose, OpenSSL et environ 4 Go de mémoire libre.

```bash
./scripts/lab.sh up
```

Le script génère les certificats et les mots de passe dans `~/.zero-trust-api`, puis construit et démarre les services
avec Docker Compose. Vault délivre à chacun son certificat. Keycloak met une à deux minutes à être prêt. Pour afficher les mots de passe :

```bash
cat ~/.zero-trust-api/.env
```

| Compte | Mot de passe | Département | Habilitation |
|---|---|---|---|
| `alice` | `DEMO_PASSWORD` | finance | CONFIDENTIAL |
| `bob` | `DEMO_PASSWORD` | it | INTERNAL |
| `diane`, lecture seule | `DEMO_PASSWORD` | finance | CONFIDENTIAL |
| `admin` (console Keycloak) | `KEYCLOAK_ADMIN_PASSWORD` | | |

Ouvrir <https://app.localhost:8443>. Les noms en `.localhost` désignent votre machine, sans rien configurer. Le navigateur affiche un avertissement, car l'autorité de certification est locale :
l'accepter pour ce lab, ici puis sur la page de Keycloak.

![Page d'accueil. Sans session, l'application n'affiche aucune donnée.](images/01-accueil.png)

*Page d'accueil. Sans session, l'application n'affiche aucune donnée.*

## 2. Comprendre la configuration de Keycloak

Tout est importé au démarrage depuis `infra/realm.json` : il n'y a rien à saisir dans cette partie. Elle montre les
réglages à reproduire sur un autre serveur.

Ouvrir <https://admin.localhost:9443/admin>, se connecter avec `admin`, choisir le royaume **zero-trust** puis **Clients**.
`documents-web` est l'application web ; `documents-cli` sert à `scripts/demo.sh`.

![Clients du royaume zero-trust.](images/02-keycloak-clients.png)

*Clients du royaume zero-trust.*

### Adresses de retour et flux autorisés

Dans `documents-web`, onglet **Settings**. Une adresse de retour trop large permettrait de détourner une connexion.

![Une seule adresse de retour, sans joker.](images/03-keycloak-redirections.png)

*Une seule adresse de retour, sans joker.*

![Standard flow uniquement, avec PKCE obligatoire (S256).](images/04-keycloak-flux.png)

*Standard flow uniquement, avec PKCE obligatoire (S256).*

### Authentification du client

Onglet **Credentials**. Il n'y a aucun secret partagé : Keycloak reconnaît l'application à son certificat.

![Le client est reconnu par son certificat X.509.](images/05-keycloak-certificat.png)

*Le client est reconnu par son certificat X.509.*

### Jetons liés au certificat

Onglet **Advanced**. Keycloak inscrit l'empreinte du certificat dans le jeton. Volé, il est inutilisable sans la clé
privée correspondante.

![Jetons liés au certificat (RFC 8705).](images/06-keycloak-jeton-lie.png)

*Jetons liés au certificat (RFC 8705).*

### Réserver l'écriture à un rôle

Menu **Client scopes**, `documents:write`, onglet **Scope**. Sans rôle dans cette liste, Keycloak accorderait le droit
d'écrire à tout le monde. Avec `redacteur`, seules les personnes ayant ce rôle le reçoivent dans leur jeton.
Pour le refaire : **Realm roles** > **Create role**, puis ici **Assign role** > **Realm roles**.

![Le scope documents:write est réservé au rôle redacteur.](images/07-keycloak-role-scope.png)

*Le scope documents:write est réservé au rôle redacteur.*

### Attributs de l'utilisateur

**Realm settings**, onglet **User profile**. Les décisions d'accès reposent sur `department` et `clearance`.
Si l'utilisateur pouvait les modifier lui-même, il choisirait ses propres droits.

![L'attribut clearance n'est modifiable que par un administrateur.](images/08-keycloak-attribut.png)

*L'attribut clearance n'est modifiable que par un administrateur.*

## 3. Créer une utilisatrice

Menu **Users**, bouton **Add user**. L'habilitation accepte `PUBLIC`, `INTERNAL` ou `CONFIDENTIAL`.

![Création de carol, département finance, habilitation CONFIDENTIAL.](images/09-creer-carol.png)

*Création de carol, département finance, habilitation CONFIDENTIAL.*

Une fois carol créée, onglet **Credentials**, bouton **Set password**. Désactiver **Temporary** pour éviter un
changement de mot de passe à la première connexion.

![Mot de passe de carol, avec Temporary désactivé.](images/10-mot-de-passe-carol.png)

*Mot de passe de carol, avec Temporary désactivé.*

## 4. Utiliser l'application

Sur <https://app.localhost:8443>, cliquer sur **Se connecter**. Le mot de passe est saisi chez Keycloak, jamais dans
l'application.

![Connexion d'alice. L'adresse est celle de Keycloak (auth.localhost).](images/11-connexion.png)

*Connexion d'alice. L'adresse est celle de Keycloak (auth.localhost).*

### Créer un document

Cliquer sur **Nouveau document**. Le propriétaire et le département ne sont pas demandés : l'API les lit dans le jeton.

![Création d'un document confidentiel.](images/12-nouveau-document.png)

*Création d'un document confidentiel.*

![Alice est propriétaire : elle peut modifier et supprimer.](images/13-document-cree.png)

*Alice est propriétaire : elle peut modifier et supprimer.*

## 5. Comparer les droits de chacun

Utiliser une fenêtre privée par utilisateur pour garder plusieurs sessions ouvertes.

| | alice (propriétaire) | carol (finance, CONFIDENTIAL) | bob (it, INTERNAL) |
|---|---|---|---|
| Lire un document confidentiel d'alice | oui | oui, même département | non, il ne le voit pas |
| Le modifier ou le supprimer | oui | non | non |

![Bob (it, INTERNAL) : le document d'alice n'apparaît pas.](images/14-bob-liste.png)

*Bob (it, INTERNAL) : le document d'alice n'apparaît pas.*

L'interface laisse bob choisir « Confidentiel ». Elle n'est pas une barrière : c'est l'API qui décide, et elle refuse.

![L'API refuse à bob un niveau supérieur à son habilitation.](images/15-bob-refus.png)

*L'API refuse à bob un niveau supérieur à son habilitation.*

Carol, créée à l'étape 3, partage le département d'alice et a l'habilitation requise.
Elle n'a pas encore le rôle `redacteur` : l'application ne lui propose pas d'écrire, et l'API le refuserait.

![Carol lit le document. Sans le rôle redacteur, elle ne peut rien créer ni modifier.](images/16-carol-lecture.png)

*Carol lit le document. Sans le rôle redacteur, elle ne peut rien créer ni modifier.*

### Donner le droit d'écrire

Dans Keycloak, menu **Users**, ouvrir carol, onglet **Role mapping**, puis **Assign role** > **Realm roles**. Un rôle
ajouté prend effet à la connexion suivante : carol se déconnecte, puis se reconnecte.

![Attribution du rôle redacteur à carol.](images/17-attribuer-role.png)

*Attribution du rôle redacteur à carol.*

![Carol peut créer des documents, mais pas modifier celui d'alice.](images/18-carol-redactrice.png)

*Carol peut créer des documents, mais pas modifier celui d'alice.*

## 6. Tenter de contourner les contrôles

Le parcours exécute ces tentatives et échoue si l'une d'elles réussit.

| Tentative | Résultat |
|---|---|
| Sans le rôle `redacteur`, carol envoie elle-même une requête de création | 403 |
| Avec ce rôle, elle envoie une requête de modification du document d'alice | 403 |
| Bob demande le document par son identifiant | 404, comme s'il n'existait pas |
| Requête de suppression sans jeton anti-CSRF | 403 |
| Appel sans session | 401 |
| Recherche d'un jeton dans la page (cookies lisibles, stockage local) | rien, hormis le jeton anti-CSRF |
| Appel de l'API sans certificat client, par HAProxy ou directement | connexion TLS refusée |
| Appel de `web` sans passer par HAProxy | connexion TLS refusée |
| Console d'administration par l'entrée publique | 404 |
| Douze envois de mot de passe à la suite | 429 à partir du onzième en une minute |
| Recherche de la base depuis le réseau du frontend | hôte introuvable |

Chaque décision est journalisée par l'API :

```bash
docker compose --env-file ~/.zero-trust-api/.env logs api | grep AUDIT
```

### Limite de débit

HAProxy accepte 100 requêtes par adresse IP en 10 secondes, puis répond 429. L'accès revient seul quand le débit baisse.

![Après 150 requêtes simultanées, alice est freinée quelques secondes.](images/19-limite-debit.png)

*Après 150 requêtes simultanées, alice est freinée quelques secondes.*

## 7. Retirer un droit

Dans Keycloak, menu **Users**, ouvrir carol et abaisser son habilitation.

![L'habilitation de carol passe à INTERNAL.](images/20-retirer-habilitation.png)

*L'habilitation de carol passe à INTERNAL.*

![Après reconnexion, carol n'a plus accès au document.](images/21-carol-sans-acces.png)

*Après reconnexion, carol n'a plus accès au document.*

Sans déconnexion, le changement s'applique au renouvellement du jeton, soit 5 minutes au plus. L'habilitation affichée
en haut de page reste celle de la connexion.

## 8. Modifier et supprimer

Alice ouvre son document, clique sur **Modifier** et le passe en « Interne ». Bob clique sur **Actualiser**.

![Le document est devenu interne : bob peut maintenant le lire.](images/22-bob-lecture.png)

*Le document est devenu interne : bob peut maintenant le lire.*

Alice supprime enfin son document. Une confirmation est demandée.

![Confirmation avant suppression.](images/23-suppression.png)

*Confirmation avant suppression.*

## 9. Rejouer ou arrêter

```bash
./scripts/lab.sh         # rejoue ce parcours et régénère ce guide
./scripts/lab.sh stop    # arrête en gardant les données
./scripts/lab.sh down    # arrête tout et efface les données
```

## En cas de problème

| Symptôme | Cause probable |
|---|---|
| `KeyError: 'ContainerConfig'` | Ancien `docker-compose` 1.x : passer par `./scripts/lab.sh up`, qui contourne le problème |
| Page Keycloak injoignable juste après le démarrage | Keycloak n'a pas fini de démarrer, attendre une à deux minutes |
| « La connexion a échoué » | Voir `docker compose --env-file ~/.zero-trust-api/.env logs web` |
| Port déjà utilisé | Libérer 8443 ou 9443 |
| « Trop de requêtes » | Limite de débit de HAProxy : attendre 10 secondes, ou une minute pour la connexion |
| `app.localhost` introuvable | Navigateur qui ne gère pas `.localhost` : ajouter `127.0.0.1 app.localhost auth.localhost admin.localhost api.localhost` au fichier hosts |
| Certificats renouvelés mais refusés | `./scripts/lab.sh up` recrée les conteneurs sans toucher aux données |

Sauvegardes, certificats et mises à jour : voir [MAINTENANCE.md](MAINTENANCE.md).
