"""Les échanges du cycle de vie, tels que le code les réalise."""
from activity import Activity

NAV, HA = ("nav", "Navigateur", None), ("ha", "HAProxy", "haproxy")
WEB, API = ("web", "web", "springboot"), ("api", "api", "springboot")
KC, PG, VAULT = ("kc", "Keycloak", "keycloak"), ("pg", "PostgreSQL", "postgresql"), ("va", "Vault", "vault")


def activity_start():
    a = Activity("Activité : démarrer le lab", ("sh", "Script lab.sh", None), VAULT, ("ag", "Agents", "vault"), ("svc", "Services", "docker"))
    a.do("sh", "Créer ce qui manque : autorité racine, certificat de Vault, mots de passe")
    a.do("va", "Démarrer, verrouillé")
    a.do("sh", "Initialiser Vault la première fois, puis le déverrouiller")
    a.check("sh", "Autorité intermédiaire déjà signée ?", jump="roles", guard="oui")
    a.do("va", "Créer la clé intermédiaire, qui ne sortira pas")
    a.do("sh", "Signer l'intermédiaire avec la racine")
    a.do("va", "Fixer un rôle par service", key="roles")
    a.do("sh", "Déposer un identifiant à usage unique par agent")
    a.do("ag", "Lire l'identifiant, puis l'effacer")
    a.check("va", "Identifiant valable et jamais utilisé ?", "refus")
    a.do("va", "Émettre un certificat de 24 h")
    a.do("ag", "Écrire clé et certificat en mémoire")
    a.do("sh", "Démarrer les services une fois tous les certificats présents")
    a.do("svc", "Lire son certificat et ouvrir son port")
    return a


def activity_login():
    a = Activity("Activité : se connecter", NAV, HA, WEB, KC)
    a.do("nav", "Cliquer sur « Se connecter »")
    a.do("web", "Préparer la demande : state, nonce et défi PKCE")
    a.do("nav", "Suivre la redirection vers Keycloak")
    a.do("kc", "Afficher la page de connexion", key="page")
    a.do("nav", "Saisir le nom et le mot de passe")
    a.check("ha", "Au plus 10 essais par minute ?", "429")
    a.check("kc", "Mot de passe correct ?", jump="page")
    a.do("nav", "Revenir vers web avec un code à usage unique")
    a.do("web", "Présenter à Keycloak le code, la preuve PKCE et son certificat")
    a.check("kc", "Les trois sont valables ?", "échec")
    a.do("kc", "Émettre un jeton de 5 minutes, lié au certificat de web")
    a.do("web", "Vérifier le jeton d'identité, garder les jetons en session")
    a.do("nav", "Recevoir seulement un cookie de session")
    return a


def activity_document():
    a = Activity("Activité : modifier un document", NAV, HA, WEB, API, PG, width=1060)
    a.do("nav", "Enregistrer : cookie de session et jeton anti-CSRF")
    a.check("ha", "Au plus 100 requêtes en 10 secondes ?", "429")
    a.check("web", "Jeton anti-CSRF correct ?", "403")
    a.check("web", "Session ouverte ?", "401")
    a.do("web", "Obtenir un jeton encore valable")
    a.do("web", "Appeler l'API avec ce jeton et son certificat")
    a.check("api", "Application dans la liste blanche ?", "403")
    a.check("api", "Jeton valide et lié à ce certificat ?", "401")
    a.check("api", "Écriture permise au jeton et à l'application ?", "403")
    a.do("pg", "Lire le document")
    a.check("api", "Il existe et la personne peut le lire ?", "404")
    a.check("api", "Elle en est propriétaire et habilitée ?", "403")
    a.check("pg", "Version inchangée depuis la lecture ?", "409")
    a.do("pg", "Enregistrer")
    a.do("nav", "Afficher le document à jour")
    return a


def activity_program():
    a = Activity("Activité : appeler l'API depuis un programme", ("prg", "Programme client", None), HA, KC, API)
    a.do("prg", "Demander un jeton, avec son certificat (port 9443)")
    a.do("ha", "Relayer sans déchiffrer")
    a.check("kc", "Certificat et compte valables ?", "401")
    a.do("kc", "Émettre un jeton lié à ce certificat")
    a.do("prg", "Appeler l'API avec le jeton et le même certificat (port 8443)")
    a.check("ha", "Nom demandé connu ?", "coupure")
    a.check("api", "Certificat signé par notre autorité ?", "coupure")
    a.check("api", "Application dans la liste blanche ?", "403")
    a.check("api", "Empreinte du certificat égale à celle du jeton ?", "401")
    a.do("api", "Contrôler les droits, puis le document")
    a.do("prg", "Recevoir la réponse")
    return a


def activity_token():
    a = Activity("Activité : renouveler le jeton d'accès", WEB, KC, API)
    a.do("web", "Recevoir une requête d'une session ouverte")
    a.check("web", "Le jeton est encore valable ?", jump="call", guard="oui")
    a.do("web", "Reprendre le certificat auquel le jeton est lié")
    a.do("web", "Demander un nouveau jeton avec ce certificat")
    a.check("kc", "Session et compte toujours actifs ?", "401")
    a.do("kc", "Relire les rôles, le département et l'habilitation")
    a.do("kc", "Émettre un jeton de 5 minutes")
    a.do("web", "Remplacer l'ancien jeton en session")
    a.do("web", "Appeler l'API", key="call")
    a.do("api", "Décider avec les droits inscrits dans le jeton")
    return a


def activity_certificate():
    a = Activity("Activité : renouveler le certificat d'un service", ("ag", "Agent du service", "vault"), VAULT, ("svc", "Service", "docker"))
    a.do("ag", "Attendre la mi-vie du certificat, soit 12 heures", key="wait")
    a.do("ag", "Demander un nouveau certificat")
    a.check("va", "Ce rôle a-t-il droit à ce nom ?", "refus")
    a.do("va", "Signer pour 24 h et journaliser")
    a.do("ag", "Remplacer la clé et le certificat en mémoire")
    a.do("svc", "Détecter les nouveaux fichiers")
    a.do("svc", "Recharger sans couper le service")
    a.do("svc", "Pour web : garder l'ancien, encore valable, pour les jetons en cours")
    a.loop("wait")
    return a


def activity_logout():
    a = Activity("Activité : se déconnecter", NAV, WEB, KC)
    a.do("nav", "Cliquer sur « Se déconnecter »")
    a.check("web", "Jeton anti-CSRF correct ?", "403")
    a.do("web", "Détruire la session, les jetons et le cookie")
    a.do("web", "Donner l'adresse de déconnexion de Keycloak")
    a.do("nav", "Se rendre à cette adresse")
    a.do("kc", "Fermer la session de connexion unique")
    a.do("nav", "Revenir à la page d'accueil")
    return a


ACTIVITIES = {f.__name__: f for f in (activity_start, activity_login, activity_document, activity_program, activity_token, activity_certificate, activity_logout)}
