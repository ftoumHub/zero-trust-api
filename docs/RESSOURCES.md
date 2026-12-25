# Ressources pour aller plus loin

De quoi comprendre chaque technologie du projet, en commençant par les explications les plus accessibles. Les pages en
français sont marquées (fr), les autres sont en anglais. Pour le rôle de chaque logiciel dans ce projet, voir
[BRIQUES.md](BRIQUES.md).

**Par où commencer ?** Quatre lectures suffisent pour suivre le tutoriel : les Essentiels de l'ANSSI, l'article sur
SPIFFE, l'introduction à OAuth 2.0 et l'article sur le BFF.

## Zero trust

- [Les Essentiels : modèle Zero Trust](https://messervices.cyber.gouv.fr/guides/modele-zero-trust), ANSSI (fr). La synthèse, pour débuter.
- [Les Fondamentaux : modèle Zero Trust](https://messervices.cyber.gouv.fr/guides/zero-trust), ANSSI (fr). Plus complet. Rappelle que ce modèle complète la défense périmétrique, sans la remplacer.
- [SP 800-207, Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final), NIST. Le document de référence.

## SPIFFE et mTLS

- [SPIFFE et mTLS avec cert-manager](https://une-tasse-de.cafe/blog/spiffe/), Une tasse de café (fr). Explique l'identité des applications, puis la met en pratique sur Kubernetes. Ici, le principe est le même, mais c'est Vault qui délivre les certificats.
- [SPIFFE Concepts](https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/), documentation officielle. Le vocabulaire : identifiant SPIFFE, SVID, domaine de confiance.
- [The Illustrated TLS 1.3 Connection](https://tls13.xargs.org/). Une connexion TLS expliquée octet par octet.

## OAuth 2.0, OpenID Connect et jetons

- [Qu'est-ce qu'OAuth 2.0 ?](https://auth0.com/fr/intro-to-iam/what-is-oauth-2), Auth0 (fr). Les rôles, les scopes et les jetons.
- [Qu'est-ce que PKCE ?](https://blog.logto.io/fr/how-pkce-protects-the-authorization-code-flow-for-native-apps), Logto (fr). Pourquoi un code d'autorisation volé ne suffit pas.
- [How OpenID Connect Works](https://openid.net/developers/how-connect-works/), OpenID Foundation. Ce qu'OpenID Connect ajoute à OAuth.
- [JSON Web Token Introduction](https://www.jwt.io/introduction). La structure d'un JWT.
- [The Backend for Frontend Pattern](https://auth0.com/blog/the-backend-for-frontend-pattern-bff/), Auth0. Pourquoi le navigateur ne reçoit pas de jeton. C'est le rôle du service `web`.
- [RFC 8705](https://datatracker.ietf.org/doc/html/rfc8705), IETF. Les jetons liés à un certificat.
- [RFC 9700](https://datatracker.ietf.org/doc/html/rfc9700), IETF. Les bonnes pratiques de sécurité d'OAuth 2.0.

## Décider des accès

- [Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), OWASP. Moindre privilège, refus par défaut, tests.
- [SP 800-162, ABAC](https://csrc.nist.gov/pubs/sp/800/162/upd2/final), NIST. Le contrôle d'accès par attributs, comme `clearance` et `department`.
- [OWASP Top 10 API Security Risks](https://api-security.owasp.org/editions/2023/en/0x11-t10/), OWASP. Les failles les plus courantes des API.

## Keycloak

- [Découverte de Keycloak avec Docker](https://www.it-connect.fr/tuto-keycloak-installation-avec-docker/), IT-Connect (fr). Présentation, installation et premiers pas dans la console.
- [Client scopes permissions](https://www.keycloak.org/docs/latest/server_admin/index.html#client-scopes-permissions), documentation officielle. Le lien entre un rôle et un scope, utilisé ici pour `redacteur`.
- [Evaluating Client Scopes](https://www.keycloak.org/docs/latest/server_admin/index.html#client_scopes_evaluate), documentation officielle. Voir le jeton qu'une personne recevrait.

## Spring Boot et Spring Security

- [OAuth 2.0 Resource Server JWT](https://docs.spring.io/spring-security/reference/servlet/oauth2/resource-server/jwt.html), documentation officielle. La validation des jetons par l'API.
- [SSL](https://docs.spring.io/spring-boot/reference/features/ssl.html), documentation officielle. Les SSL bundles et leur rechargement à chaud.

## HAProxy

- [Configurer un reverse proxy HAProxy](https://www.it-connect.fr/mise-en-place-dun-serveur-haproxy/), IT-Connect (fr). Les notions de frontend, de backend et d'ACL.
- [Introduction to HAProxy stick tables](https://www.haproxy.com/blog/introduction-to-haproxy-stick-tables), HAProxy. Le mécanisme de la limite de débit.
- [Configuration Manual 3.4](https://docs.haproxy.org/3.4/configuration.html), documentation officielle.

## Vault

- [Vault de A à Y](https://une-tasse-de.cafe/blog/vault/), Une tasse de café (fr). Les grandes notions, puis la pratique : moteurs, authentification, politiques.
- [Build your own certificate authority](https://developer.hashicorp.com/vault/tutorials/pki/pki-engine), HashiCorp. Le moteur PKI, utilisé ici pour tous les certificats.
- [What is Vault Agent?](https://developer.hashicorp.com/vault/docs/agent-and-proxy/agent), HashiCorp. Le renouvellement automatique.

## PostgreSQL

- [Authentification de certificat](https://docs.postgresql.fr/current/auth-cert.html), documentation officielle (fr). La connexion de l'API sans mot de passe.

## Vue

- [Introduction](https://fr.vuejs.org/guide/introduction.html), documentation officielle (fr).
- [Content Security Policy](https://developer.mozilla.org/fr/docs/Web/HTTP/Guides/CSP), MDN (fr). Limiter les scripts qu'une page peut exécuter.
- [Cross-Site Request Forgery Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html), OWASP. À quoi sert le jeton anti-CSRF.

## Docker et réseau

- [Au final... qu'est-ce qu'un conteneur ?](https://une-tasse-de.cafe/blog/conteneur/), Une tasse de café (fr). Ce qui isole vraiment un conteneur.
- [Networking in Compose](https://docs.docker.com/compose/how-tos/networking/), documentation officielle. Les réseaux et les noms de services.

## Tests et diagrammes

- [Playwright : Locators](https://playwright.dev/docs/locators), documentation officielle. Trouver un élément comme le ferait un utilisateur.
- [Archi](https://www.archimatetool.com/). Un éditeur libre pour dessiner ses propres diagrammes ArchiMate.
