"""Les vues ArchiMate du tutoriel."""
from archimate import View


def motivation():
    v = View(940, 440, "Vue de motivation : des menaces aux exigences du projet")
    v.add("d1", "driver", "Le réseau interne peut être compromis", 40, 34, 250)
    v.add("d2", "driver", "Un jeton ou un compte peut être volé", 345, 34, 250)
    v.add("g", "goal", "Limiter ce qu'un attaquant peut atteindre", 650, 34, 250)
    v.rel("influence", "d2:r", "g:l")
    v.rel("influence", "d1:t", "g:t", via=[(165, 14), (775, 14)])
    v.add("p1", "principle", "Vérifier explicitement", 40, 180, 250)
    v.add("p2", "principle", "Accorder le moindre privilège", 345, 180, 250)
    v.add("p3", "principle", "Supposer la compromission", 650, 180, 250)
    v.rel("realization", "p1:t", "g:b:-60", via=[(165, 126), (715, 126)])
    v.rel("realization", "p2:t", "g:b:-60", via=[(470, 126), (715, 126)])
    v.rel("realization", "p3:t", "g:b")
    x = [12, 160, 317, 474, 631, 788]
    names = ["mTLS sur chaque liaison", "Jeton court et lié au certificat", "Droit exigé de l'application et de l'utilisateur",
             "Décision document par document", "Réseaux et clés cloisonnés", "Audit de chaque décision"]
    for i, name in enumerate(names):
        v.add(f"r{i}", "requirement", name, x[i], 340, 142, 86)
    for i, p, dx in ((0, "p1", -40), (1, "p1", 40), (2, "p2", -40), (3, "p2", 40), (4, "p3", -40), (5, "p3", 40)):
        cx, px = x[i] + 71, v.boxes[p][0] + 125 + dx
        v.rel("realization", f"r{i}:t", f"{p}:b:{dx}", via=[(cx, 292), (px, 292)])
    return v


def layers():
    v = View(940, 610, "Vue en couches : du métier à l'infrastructure")
    v.add("u", "actor", "Alice, Bob, Carol", 30, 10)
    v.add("r", "role", "Propriétaire ou lecteur", 270, 10)
    v.add("p", "business-process", "Gérer des documents classifiés", 520, 10, 190)
    v.add("o", "business-object", "Document", 770, 10, 140)
    v.rel("assignment", "u:r", "r:l")
    v.rel("assignment", "r:r", "p:l")
    v.rel("access", "p:r", "o:l")
    v.add("s1", "application-service", "Connexion", 80, 140, 190)
    v.add("s2", "application-service", "Consultation et édition", 520, 140, 190)
    v.rel("serving", "s1:t", "p:b:-50", via=[(175, 106), (565, 106)])
    v.rel("serving", "s2:t", "p:b")
    v.add("kc", "component", "Keycloak", 80, 280, 190)
    v.add("web", "component", "Application web (Vue et BFF)", 375, 280, 190)
    v.add("api", "component", "API documents", 670, 280, 190)
    v.rel("realization", "kc:t", "s1:b")
    v.rel("realization", "web:t", "s2:b:-50", via=[(470, 242), (565, 242)])
    v.rel("serving", "kc:r", "web:l")
    v.rel("serving", "api:l", "web:r")
    v.add("t1", "technology-service", "Entrée filtrée et limitée", 80, 410, 190)
    v.add("t2", "technology-service", "Exécution de conteneurs", 375, 410, 190)
    v.add("t3", "technology-service", "Stockage relationnel", 670, 410, 190)
    v.rel("serving", "t1:t", "kc:b")
    v.rel("serving", "t1:r", "web:b:-60", via=[(320, 442), (320, 377), (410, 377)])
    v.rel("serving", "t2:t", "web:b")
    v.rel("serving", "t2:r", "api:b:-60", via=[(615, 442), (615, 377), (705, 377)])
    v.rel("serving", "t3:t", "api:b")
    v.add("ha", "system-software", "HAProxy 3.4", 80, 530, 190)
    v.add("n", "node", "Docker et Docker Compose", 375, 530, 190)
    v.add("pg", "system-software", "PostgreSQL 18", 670, 530, 190)
    v.rel("realization", "ha:t", "t1:b")
    v.rel("realization", "n:t", "t2:b")
    v.rel("realization", "pg:t", "t3:b")
    v.rel("serving", "n:l", "ha:r")
    v.rel("serving", "n:r", "pg:l")
    return v


def cooperation():
    v = View(980, 430, "Vue de coopération applicative : qui parle à qui, et avec quelle preuve")
    v.add("vue", "component", "Application Vue (navigateur)", 10, 50, 165, 70)
    v.add("ha", "component", "HAProxy", 285, 50, 130, 70)
    v.add("web", "component", "BFF Spring (web)", 545, 50, 165, 70)
    v.add("api", "component", "API documents", 805, 50, 165, 70)
    v.add("kc", "component", "Keycloak", 545, 300, 165, 70)
    v.add("pg", "system-software", "PostgreSQL", 805, 300, 165, 70)
    v.rel("flow", "vue:r", "ha:l", "cookie,\nanti-CSRF")
    v.rel("flow", "ha:r", "web:l", "rechiffré,\ncertificat")
    v.rel("flow", "web:r", "api:l", "mTLS,\njeton lié")
    v.rel("flow", "ha:b", "kc:l", "page de connexion,\nmot de passe", via=[(350, 335)], at=(350, 220))
    v.rel("flow", "web:b:-40", "kc:t:-40", "code + PKCE,\nmTLS", at=(570, 210))
    v.rel("flow", "kc:t:45", "web:b:45", "jetons", at=(672, 210))
    v.rel("flow", "kc:r", "api:b:-50", "clés publiques", via=[(757, 335), (757, 200), (837, 200)], at=(757, 265))
    v.rel("flow", "api:b:35", "pg:t:35", "mTLS, sans\nmot de passe", at=(915, 235))
    return v


def entry():
    v = View(980, 470, "Vue de l'entrée : ce que HAProxy déchiffre, et ce qu'il relaie sans y toucher")
    v.add("nav", "component", "Navigateur", 10, 130, 165, 64)
    v.add("cli", "component", "Client à certificat", 10, 265, 165, 64)
    v.add("adm", "component", "Poste d'administration", 10, 385, 165, 64)
    v.add("ha", "component", "HAProxy", 285, 10, 420, 450, group=True)
    v.add("sni", "application-function", "Aiguiller selon le nom demandé", 305, 130, 160, 199)
    v.add("filter", "application-function", "Déchiffrer, filtrer, limiter, rechiffrer", 525, 80, 160, 114)
    v.add("pass", "application-function", "Relayer sans déchiffrer", 525, 265, 160, 64)
    v.add("priv", "application-function", "Relayer l'entrée privée", 305, 385, 380, 64)
    v.add("web", "component", "web", 805, 50, 165, 64)
    v.add("kc", "component", "Keycloak", 805, 160, 165, 64)
    v.add("api", "component", "API documents", 805, 265, 165, 64)
    v.rel("flow", "nav:r", "sni:l:-67.5", "port 8443")
    v.rel("flow", "cli:r", "sni:l:67.5", "port 8443")
    v.rel("flow", "adm:r", "priv:l", "port 9443")
    v.rel("triggering", "sni:r:-92.5", "filter:l", "app,\nauth")
    v.rel("triggering", "sni:r:67.5", "pass:l", "api")
    v.rel("flow", "filter:r:-25", "web:l", via=[(745, 112), (745, 82)])
    v.rel("flow", "filter:r:25", "kc:l:-15", via=[(745, 162), (745, 177)])
    v.rel("flow", "pass:r", "api:l", "mTLS", at=(765, 297))
    v.rel("flow", "priv:r", "kc:l:15", via=[(718, 417), (718, 207)])
    return v


def decision():
    v = View(940, 440, "Vue de processus : les contrôles traversés par une requête")
    v.add("api", "component", "API documents", 10, 10, 920, 290, group=True)
    names = [("c1", "1. Vérifier le certificat"), ("c2", "2. Consulter la liste blanche"), ("c3", "3. Valider le jeton"),
             ("c4", "4. Vérifier les scopes"), ("c5", "5. Appliquer la politique"), ("c6", "6. Lire ou modifier")]
    for i, (key, name) in enumerate(names):
        v.add(key, "application-function", name, 40 + (i % 3) * 310, 60 + (i // 3) * 130, 230, 70)
    v.rel("triggering", "c1:r", "c2:l", "valide")
    v.rel("triggering", "c2:r", "c3:l", "connue")
    v.rel("triggering", "c3:b", "c4:t", "lié au certificat", via=[(775, 160), (155, 160)], at=(465, 160))
    v.rel("triggering", "c4:r", "c5:l", "accordés")
    v.rel("triggering", "c5:r", "c6:l", "permis")
    v.add("cert", "data-object", "Certificat client", 40, 350, 180, 60)
    v.add("log", "data-object", "Journal d'audit", 375, 350, 180, 60)
    v.add("doc", "data-object", "Document", 685, 350, 180, 60)
    v.rel("access", "c1:l", "cert:l", via=[(24, 95), (24, 380)])
    v.rel("access", "c5:b", "log:t:0", "écrit")
    v.rel("access", "c6:b", "doc:t", "lit, écrit")
    return v


def deployment():
    v = View(940, 680, "Vue technologique : conteneurs, réseaux et ports")
    v.add("host", "node", "Machine hôte : Docker", 10, 10, 920, 660, group=True)
    v.add("edge", "network", "Réseau edge, relié à l'extérieur", 40, 60, 860, 44)
    v.add("ha", "node", "Conteneur proxy, ports 8443 et 9443", 345, 144, 250, 74)
    v.add("app", "network", "Réseau app, interne", 40, 258, 860, 44)
    v.add("web", "node", "Conteneur web", 60, 342, 190, 74)
    v.add("api", "node", "Conteneur api", 375, 342, 190, 74)
    v.add("kc", "node", "Conteneur keycloak", 690, 342, 190, 74)
    v.add("data", "network", "Réseau data, interne", 40, 456, 600, 44)
    v.add("pg", "node", "Conteneur postgres", 375, 540, 190, 74)
    v.add("vol", "artifact", "Volumes keycloak-data et postgres-data", 690, 540, 190, 74)
    v.rel("association", "edge:b", "ha:t")
    v.rel("association", "ha:b", "app:t")
    v.rel("association", "app:b:-315", "web:t")
    v.rel("association", "app:b", "api:t")
    v.rel("association", "app:b:315", "kc:t")
    v.rel("association", "api:b", "data:t:130")
    v.rel("association", "data:b:130", "pg:t")
    v.rel("access", "pg:r", "vol:l")
    v.rel("access", "kc:b", "vol:t")
    return v


def roadmap():
    v = View(940, 330, "Vue de migration : du lab à la production")
    v.add("a", "plateau", "Lab local", 20, 20, 170, 70)
    v.add("g", "gap", "Écarts à combler", 385, 20, 170, 70)
    v.add("b", "plateau", "Production", 750, 20, 170, 70)
    v.rel("association", "a:r", "g:l")
    v.rel("association", "g:r", "b:l")
    names = ["Activer la MFA, retirer documents-cli", "Déléguer les certificats (SPIRE, Vault)", "Base de production pour Keycloak",
             "Sessions web partagées", "Audit centralisé dans un SIEM"]
    for i, n in enumerate(names):
        v.add(f"w{i}", "work-package", n, 20 + i * 184, 220, 164, 90)
        v.rel("realization", f"w{i}:t", "b:b", via=[(102 + i * 184, 155), (835, 155)])
    return v


VIEWS = {f.__name__: f for f in (motivation, layers, cooperation, decision, deployment, entry, roadmap)}
