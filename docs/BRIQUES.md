# Les briques logicielles

À quoi sert chaque logiciel du projet, ce qu'il sait faire, et ce qu'on en utilise ici. Pour voir comment ils
s'assemblent, consulter le [schéma général](https://ftoumhub.github.io/zero-trust-api/ensemble.html).

| Question | Brique qui y répond |
|---|---|
| Cette connexion peut-elle entrer, et à quel rythme ? | HAProxy |
| Qui est cette personne ? | Keycloak |
| Quelle est cette application ? | Vault, qui délivre les certificats |
| A-t-elle le droit de lire ce document ? | L'API, avec Spring Boot |
| Où sont les documents ? | PostgreSQL |

## HAProxy

<img src="logos/haproxy.svg" width="32" alt="">

HAProxy est un répartiteur de charge et un proxy inverse : il reçoit les connexions à la place des serveurs, puis les leur transmet. Il est réputé pour sa rapidité et sa stabilité sur les sites à fort trafic.

**Son rôle ici.** C'est la seule porte d'entrée. Il reconnaît le service demandé à son nom et choisit le traitement : ouvrir et filtrer le trafic des navigateurs, ou relayer celui des programmes sans le déchiffrer.

**Ce qu'on utilise**

- l'aiguillage selon le nom demandé (SNI), avant tout déchiffrement ;
- la limitation de débit par adresse IP, plus stricte pour les mots de passe ;
- le blocage de chemins, comme la console d'administration de Keycloak ;
- le rechiffrement vers les services, avec vérification de leur certificat ;
- le rechargement des certificats sans coupure.

**Ce qu'il sait faire d'autre.** Répartir la charge entre plusieurs serveurs, écarter ceux qui tombent en panne, mettre des réponses en cache, exporter des mesures vers Prometheus.

**Sa limite.** Il ne sait pas à qui appartient un document. Il réduit les abus, mais l'API revérifie tout.

## Vue

<img src="logos/vuedotjs.svg" width="32" alt="">

Vue est un framework JavaScript pour construire des interfaces dans le navigateur. On décrit l'écran sous forme de composants, et il se met à jour tout seul quand les données changent.

**Son rôle ici.** Il affiche les documents, les formulaires et les messages d'erreur. Il est écrit en TypeScript et compilé par Vite en simples fichiers, servis par `web`.

**Ce qu'on utilise**

- les composants et la mise à jour automatique de l'écran ;
- l'échappement automatique des textes, qui empêche un document piégé d'exécuter du code ;
- la vérification des types à la compilation.

**Ce qu'il sait faire d'autre.** Gérer la navigation entre pages (Vue Router), partager un état complexe (Pinia), produire les pages côté serveur (Nuxt). L'application est trop petite pour en avoir besoin.

**Sa limite.** Tout ce qui tourne dans un navigateur peut être modifié par son utilisateur. Masquer un bouton est un confort, jamais une protection.

## Spring Boot

<img src="logos/springboot.svg" width="32" alt="">

Spring Boot est le framework Java le plus courant pour écrire des services web. Il fournit un serveur prêt à l'emploi et des réglages par défaut. Son module Spring Security s'occupe de l'authentification et des autorisations.

**Son rôle ici.** Il porte deux applications distinctes :

- `api` contient les règles métier. Elle vérifie chaque requête et décide de chaque accès, document par document ;
- `web` sert l'application Vue, garde les jetons à l'abri du navigateur et relaie les appels. Elle ne prend aucune décision d'accès.

**Ce qu'on utilise**

- l'exigence d'un certificat client et le rechargement des certificats à chaud ;
- la validation des jetons : signature, émetteur, destinataire, durée, lien avec le certificat ;
- la connexion OAuth 2 avec PKCE et la protection anti-CSRF, dans `web` ;
- la validation des données reçues, les journaux en JSON et le contrôle de santé.

**Ce qu'il sait faire d'autre.** Presque tout ce qu'un service peut demander : messagerie, traitements par lots, tâches planifiées, sessions partagées entre plusieurs serveurs, mesures et traces.

**Sa limite.** Ses réglages par défaut ne suffisent pas au zero-trust. Par exemple, il accepte un jeton qui n'est lié à aucun certificat : le projet ajoute la règle qui l'interdit.

## Keycloak

<img src="logos/keycloak.svg" width="32" alt="">

Keycloak est un serveur d'identité libre. Il gère les comptes et la page de connexion à la place des applications, puis leur remet un jeton signé qui dit qui est l'utilisateur. Il parle les protocoles standards OpenID Connect, OAuth 2 et SAML.

**Son rôle ici.** Il est le seul à voir les mots de passe. Il connaît le département et l'habilitation de chacun, et les inscrit dans des jetons de courte durée.

**Ce qu'on utilise**

- la connexion OpenID Connect et la console d'administration ;
- les attributs d'utilisateur, `department` et `clearance`, modifiables par un administrateur seulement ;
- l'identification des applications par certificat plutôt que par mot de passe ;
- les jetons liés au certificat de l'application qui les demande.

**Ce qu'il sait faire d'autre.** Double authentification, clés d'accès (passkeys), connexion par un annuaire LDAP ou un compte externe, authentification unique entre plusieurs applications. La double authentification est la première à activer en production.

**Sa limite.** Un jeton déjà émis reste valable jusqu'à cinq minutes, même si l'on retire un droit entre-temps.

## PostgreSQL

<img src="logos/postgresql.svg" width="32" alt="">

PostgreSQL est une base de données relationnelle libre, reconnue pour sa fiabilité et son respect du standard SQL.

**Son rôle ici.** Il conserve les documents, avec leur propriétaire, leur département et leur classification. Seule l'API peut le joindre.

**Ce qu'on utilise**

- la connexion par certificat, sans aucun mot de passe sur le réseau ;
- un rôle limité : l'API lit et modifie des lignes, mais ne peut ni changer la structure ni vider la table d'un coup (`TRUNCATE`) ;
- les contraintes, qui refusent une donnée incohérente même si l'API se trompe.

**Ce qu'il sait faire d'autre.** Filtrer lui-même les lignes selon l'utilisateur (row-level security), chercher en texte intégral, stocker du JSON, se répliquer sur d'autres serveurs. Le filtrage par ligne ajouterait une seconde barrière derrière l'API.

**Sa limite.** Il ne chiffre pas ses fichiers. En production, il faut chiffrer le disque ou les données sensibles.

## Vault

<img src="logos/vault.svg" width="32" alt="">

Vault, de HashiCorp, garde les secrets et en fabrique à la demande : mots de passe, clés, certificats. Chaque accès est contrôlé par une politique et journalisé.

**Son rôle ici.** C'est l'autorité qui délivre leur certificat aux services. Un agent placé à côté de chacun le demande, puis le renouvelle avant l'échéance.

**Ce qu'on utilise**

- le moteur PKI, qui signe des certificats valables 24 heures ;
- un rôle et une politique par service : `web` ne peut demander que l'identité de `web` ;
- l'identifiant de départ à usage unique (AppRole) ;
- le journal d'audit de chaque émission.

**Ce qu'il sait faire d'autre.** Conserver des mots de passe, créer des comptes de base de données temporaires, chiffrer des données sans révéler la clé, reconnaître les services grâce à Kubernetes ou au cloud.

**Sa limite.** Il démarre verrouillé, et celui qui détient sa clé d'ouverture et son jeton administrateur peut créer n'importe quelle identité. Le lab garde les deux sur la même machine, ce qu'il ne faut pas faire en production.

## Docker et Docker Compose

<img src="logos/docker.svg" width="32" alt="">

Docker exécute chaque logiciel dans un conteneur isolé, avec tout ce dont il a besoin. Compose décrit l'ensemble dans un fichier et le démarre en une commande.

**Son rôle ici.** Il installe tout le lab à l'identique sur n'importe quelle machine, et sépare les services dans des réseaux distincts.

**Ce qu'on utilise**

- quatre réseaux, dont trois sans accès à Internet ;
- des conteneurs sans privilège et en lecture seule pour les services exposés ;
- des volumes pour les données durables, et d'autres en mémoire pour les clés privées ;
- la limite de taille des journaux.

**Ce qu'il sait faire d'autre.** Limiter la mémoire et le processeur, redémarrer un service en panne, construire des images pour plusieurs types de processeurs.

**Sa limite.** Il ne gère qu'une machine. Pour répartir les services sur plusieurs serveurs, on passe à Kubernetes, qui apporte aussi une preuve d'identité à chaque service.

## Playwright

Playwright pilote un vrai navigateur comme le ferait une personne : il clique, saisit et vérifie ce qui s'affiche.

**Son rôle ici.** Il déroule le parcours complet, tente de contourner les contrôles et prend les captures du [guide illustré](LAB.md). Si une vérification échoue, le guide n'est pas mis à jour.

**Ce qu'il sait faire d'autre.** Tester avec Firefox et WebKit, simuler un téléphone, enregistrer une vidéo ou une trace de chaque essai.

**Sa limite.** Il ne tourne pas en production. C'est un outil de vérification, absent des schémas d'architecture.

---

Icônes tirées de [Simple Icons](https://simpleicons.org). Les logos et les noms sont des marques de leurs propriétaires respectifs ; leur présence n'implique aucun partenariat. Ils ne sont pas couverts par la licence MIT du projet. Le logo de Vue, d'Evan You, est sous licence [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
