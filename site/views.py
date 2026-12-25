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


def overview():
    v = View(1000, 590, "Schéma général : les briques du projet et ce qu'elles s'échangent")
    v.add("host", "node", "Machine hôte : Docker Compose", 225, 10, 765, 570, group=True, logos=["docker"])
    v.add("svc", "node", "Services", 250, 56, 715, 400, group=True)
    v.add("adm", "actor", "Administrateur", 10, 105, 150, 74)
    v.add("usr", "actor", "Utilisateur, avec un navigateur", 10, 225, 150, 74)
    v.add("cli", "component", "Programme client", 10, 345, 150, 74)
    v.add("ha", "system-software", "HAProxy : entrée unique, filtre et limite", 275, 95, 150, 334, logos=["haproxy"])
    v.add("kc", "component", "Keycloak : connecte les personnes", 525, 105, 200, 74, logos=["keycloak"])
    v.add("web", "component", "web : écrans Vue et session", 525, 225, 200, 74, logos=["vuedotjs", "springboot"])
    v.add("api", "component", "api : décide de chaque accès", 525, 345, 200, 74, logos=["springboot"])
    v.add("pg", "system-software", "PostgreSQL : garde les documents", 795, 345, 160, 74, logos=["postgresql"])
    v.add("va", "system-software", "Vault : autorité qui délivre les certificats", 460, 496, 330, 64, logos=["vault"])
    v.rel("flow", "adm:r", "ha:l:-120", "gère")
    v.rel("flow", "usr:r", "ha:l", "utilise")
    v.rel("flow", "cli:r", "ha:l:120", "appelle")
    v.rel("flow", "ha:r:-120", "kc:l", "connexion")
    v.rel("flow", "ha:r", "web:l", "pages")
    v.rel("flow", "ha:r:120", "api:l", "mTLS")
    v.rel("flow", "web:t", "kc:b", "obtient un jeton")
    v.rel("flow", "web:b", "api:t", "jeton et certificat")
    v.rel("flow", "api:r", "pg:l", "SQL")
    v.rel("serving", "va:t", "svc:b:17.5", "une identité de 24 h par service", at=(625, 476))
    return v


def layers():
    v = View(1130, 640, "Vue en couches : du métier à l'infrastructure")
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
    v.add("kc", "component", "Keycloak", 80, 280, 190, logos=["keycloak"])
    v.add("web", "component", "Application web (Vue et BFF)", 375, 280, 190, logos=["vuedotjs", "springboot"])
    v.add("api", "component", "API documents", 670, 280, 190, logos=["springboot"])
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
    v.add("t4", "technology-service", "Certificats de 24 heures", 925, 410, 190)
    v.rel("serving", "t4:t", "api:b:60", via=[(1020, 377), (825, 377)])
    v.add("va", "system-software", "Vault 2.2", 925, 530, 190, logos=["vault"])
    v.rel("realization", "va:t", "t4:b")
    v.add("ha", "system-software", "HAProxy 3.4", 80, 530, 190, logos=["haproxy"])
    v.add("n", "node", "Docker et Docker Compose", 375, 530, 190, logos=["docker"])
    v.add("pg", "system-software", "PostgreSQL 18", 670, 530, 190, logos=["postgresql"])
    v.rel("realization", "ha:t", "t1:b")
    v.rel("realization", "n:t", "t2:b")
    v.rel("realization", "pg:t", "t3:b")
    v.rel("serving", "n:l", "ha:r")
    v.rel("serving", "n:r", "pg:l")
    v.rel("serving", "n:b", "va:b", via=[(470, 624), (1020, 624)])
    return v


def cooperation():
    v = View(980, 430, "Vue de coopération applicative : qui parle à qui, et avec quelle preuve")
    v.add("vue", "component", "Application Vue (navigateur)", 10, 50, 165, 70, logos=["vuedotjs"])
    v.add("ha", "component", "HAProxy", 285, 50, 130, 70, logos=["haproxy"])
    v.add("web", "component", "BFF Spring (web)", 545, 50, 165, 70, logos=["springboot"])
    v.add("api", "component", "API documents", 805, 50, 165, 70, logos=["springboot"])
    v.add("kc", "component", "Keycloak", 545, 300, 165, 70, logos=["keycloak"])
    v.add("pg", "system-software", "PostgreSQL", 805, 300, 165, 70, logos=["postgresql"])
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
    v.add("nav", "component", "Navigateur", 10, 130, 165, 64, note=["sans certificat", "client"])
    v.add("cli", "component", "Client à certificat", 10, 265, 165, 64, note=["documents-cli.crt"])
    v.add("adm", "component", "Poste d'administration", 10, 385, 165, 64)
    v.add("ha", "component", "HAProxy", 285, 10, 420, 450, group=True, logos=["haproxy"])
    v.add("sni", "application-function", "Aiguiller selon le nom demandé", 305, 130, 160, 199)
    v.add("filter", "application-function", "Déchiffrer, filtrer, limiter, rechiffrer", 525, 80, 160, 114, note=["/certs/service.crt"])
    v.add("pass", "application-function", "Relayer sans déchiffrer", 525, 265, 160, 64)
    v.add("priv", "application-function", "Relayer l'entrée privée", 305, 385, 380, 64)
    v.add("web", "component", "web", 805, 50, 165, 64, logos=["springboot"], note=["/certs/"])
    v.add("kc", "component", "Keycloak", 805, 160, 165, 64, logos=["keycloak"], note=["/certs/"])
    v.add("api", "component", "API documents", 805, 265, 165, 64, logos=["springboot"], note=["/certs/"])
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
    v.add("api", "component", "API documents", 10, 10, 920, 290, group=True, logos=["springboot"])
    names = [("c1", "1. Vérifier le certificat"), ("c2", "2. Consulter la liste blanche"), ("c3", "3. Valider le jeton"),
             ("c4", "4. Vérifier les scopes"), ("c5", "5. Appliquer la politique"), ("c6", "6. Lire ou modifier")]
    for i, (key, name) in enumerate(names):
        v.add(key, "application-function", name, 40 + (i % 3) * 310, 60 + (i // 3) * 130, 230, 70)
    v.rel("triggering", "c1:r", "c2:l", "valide")
    v.rel("triggering", "c2:r", "c3:l", "connue")
    v.rel("triggering", "c3:b", "c4:t", "lié au certificat", via=[(775, 160), (155, 160)], at=(465, 160))
    v.rel("triggering", "c4:r", "c5:l", "accordés")
    v.rel("triggering", "c5:r", "c6:l", "permis")
    v.add("cert", "data-object", "Certificat client", 40, 350, 180, 60, note=["X.509, reçu en TLS"])
    v.add("log", "data-object", "Journal d'audit", 375, 350, 180, 60)
    v.add("doc", "data-object", "Document", 685, 350, 180, 60)
    v.rel("access", "c1:l", "cert:l", via=[(24, 95), (24, 380)])
    v.rel("access", "c5:b", "log:t:0", "écrit")
    v.rel("access", "c6:b", "doc:t", "lit, écrit")
    return v


def role():
    v = View(980, 400, "Vue des droits d'écriture : du rôle de la personne au scope du jeton")
    v.add("u", "actor", "Alice et Bob", 10, 80, 160, 70)
    v.add("d", "actor", "Diane", 10, 290, 160, 70)
    v.add("kc", "component", "Keycloak", 230, 10, 480, 380, group=True, logos=["keycloak"])
    v.add("r", "role", "Rôle redacteur", 255, 80, 170, 70)
    v.add("s", "data-object", "Scope", 515, 80, 170, 70, note=["documents:write"])
    v.add("i", "application-function", "Émettre le jeton", 385, 290, 170, 70)
    v.add("api", "component", "API documents", 800, 185, 170, 70, logos=["springboot"])
    v.rel("assignment", "u:r", "r:l")
    v.rel("association", "r:r", "s:l", "ouvre")
    v.rel("access", "i:t:-40", "r:b:20", "l'a-t-elle ?", via=[(430, 220), (360, 220)], at=(372, 205))
    v.rel("access", "i:t:40", "s:b:-20", "si oui, l'inclut", via=[(510, 220), (580, 220)], at=(590, 205))
    v.rel("flow", "d:r", "i:l", "se connecte")
    v.rel("flow", "i:r", "api:b", "jeton sans documents:write", via=[(885, 325)], at=(840, 350))
    return v


def deployment():
    v = View(1240, 520, "Vue technologique : conteneurs, réseaux et ports")
    v.add("host", "node", "Machine hôte : Docker", 5, 5, 1230, 510, group=True, logos=["docker"])
    v.add("edge", "network", "Réseau edge, relié à l'extérieur", 25, 46, 840, 38)
    v.add("ha", "node", "Conteneur proxy, ports 8443 et 9443", 320, 112, 250, 68, logos=["haproxy"], note=["/certs/service.*"])
    v.add("app", "network", "Réseau app, interne", 25, 208, 840, 38)
    v.add("web", "node", "Conteneur web", 45, 274, 190, 68, logos=["springboot"], note=["/certs/service.*"])
    v.add("api", "node", "Conteneur api", 350, 274, 190, 68, logos=["springboot"], note=["/certs/service.*"])
    v.add("kc", "node", "Conteneur keycloak", 655, 274, 190, 68, logos=["keycloak"], note=["/certs/service.*"])
    v.add("data", "network", "Réseau data, interne", 25, 370, 590, 38)
    v.add("pg", "node", "Conteneur postgres", 350, 436, 190, 68, logos=["postgresql"], note=["/tls/service.*"])
    v.add("vol", "artifact", "Volumes keycloak-data et postgres-data", 655, 436, 190, 68)
    v.rel("association", "edge:b", "ha:t")
    v.rel("association", "ha:b", "app:t")
    v.rel("association", "app:b:-305", "web:t")
    v.rel("association", "app:b", "api:t")
    v.rel("association", "app:b:305", "kc:t")
    v.rel("association", "api:b", "data:t:125")
    v.rel("association", "data:b:125", "pg:t")
    v.rel("access", "pg:r", "vol:l")
    v.rel("access", "kc:b", "vol:t")
    v.add("vn", "network", "Réseau vault, interne et isolé", 910, 46, 305, 38)
    v.add("va", "node", "Conteneur vault", 930, 112, 200, 68, logos=["vault"], note=["/tls/vault.*"])
    v.add("ag", "node", "Cinq agents, un par service", 930, 274, 200, 68, logos=["vault"], note=["écrivent /certs"])
    v.add("tls", "artifact", "Volumes tls-*, un par service", 930, 436, 200, 68, note=["tmpfs, PEM"])
    v.rel("association", "vn:b:-32.5", "va:t")
    v.rel("association", "vn:b:120", "ag:r", via=[(1182.5, 308)])
    v.rel("access", "ag:b", "tls:t")
    return v


def certificates():
    v = View(980, 480, "Vue des certificats : comment web obtient et renouvelle son identité")
    v.add("root", "artifact", "Autorité racine, hors de Vault", 10, 66, 185, 100, note=["~/.zero-trust-api/", "ca.crt  ca.key"])
    v.add("va", "system-software", "Vault", 300, 10, 460, 172, group=True, logos=["vault"])
    v.add("inter", "artifact", "Clé intermédiaire, ne sort jamais", 320, 66, 180, 100, note=["volume vault-data", "chiffrée par Vault"])
    v.add("role", "technology-service", "Émettre selon le rôle", 560, 66, 180, 100, note=["X.509, EC P-256"])
    v.add("log", "artifact", "Journal des émissions", 815, 66, 155, 100, note=["JSON, sortie", "du conteneur"])
    v.add("id", "artifact", "Identifiant de départ", 10, 330, 185, 100, note=["/bootstrap/role-id", "/bootstrap/secret-id"])
    v.add("ag", "system-software", "Agent Vault de web", 320, 330, 180, 100, logos=["vault"])
    v.add("vol", "artifact", "Certificat et clé, en mémoire", 560, 330, 180, 100, note=["/certs/service.crt", "/certs/service.key"])
    v.add("web", "node", "Conteneur web", 815, 330, 155, 100, logos=["springboot"])
    v.rel("flow", "root:r", "inter:l", "signe", at=(245, 116))
    v.rel("serving", "inter:r", "role:l")
    v.rel("access", "role:r", "log:l", "écrit", at=(786, 116))
    v.rel("access", "ag:l", "id:r", "lit, puis\nefface", at=(257, 380))
    v.rel("flow", "ag:t:-40", "role:b:-50", "demande un certificat", via=[(370, 230), (600, 230)], at=(480, 230))
    v.rel("flow", "role:b:20", "ag:t:40", "certificat de 24 h, PEM", via=[(670, 280), (450, 280)], at=(565, 280))
    v.rel("access", "ag:r", "vol:l")
    v.rel("access", "web:l", "vol:r", "relit", at=(780, 380))
    return v


def files():
    v = View(1000, 480, "Vue des fichiers : où se trouvent les certificats, et sous quel nom")
    v.add("host", "node", "Votre machine : ~/.zero-trust-api", 10, 10, 270, 460, group=True)
    v.add("root", "artifact", "Autorité racine, 365 jours", 30, 66, 230, 100, note=["ca.crt", "ca.key"])
    v.add("vc", "artifact", "Certificat de Vault, 30 jours", 30, 206, 230, 100, note=["vault.crt", "vault.key"])
    v.add("cli", "artifact", "Clients de démonstration, 30 jours", 30, 346, 230, 104, note=["documents-cli  .crt .key", "reporting      .crt .key", "unknown        .crt .key"])
    v.add("vol", "artifact", "Un volume en mémoire par service, 24 heures", 395, 150, 210, 110, note=["service.crt", "service.key"])
    v.add("svc", "node", "proxy, web, api, keycloak", 720, 66, 270, 114, logos=["haproxy", "springboot", "keycloak"], note=["/certs/service.crt", "/certs/service.key", "/infra/ca.crt"])
    v.add("pg", "node", "postgres", 720, 210, 270, 106, logos=["postgresql"], note=["/tls/service.crt", "/tls/service.key", "/tls/ca.crt"])
    v.add("va", "node", "vault", 720, 346, 270, 104, logos=["vault"], note=["/tls/vault.crt", "/tls/vault.key"])
    v.rel("access", "svc:l:-35", "root:r:-28", "ca.crt seul, dans chaque conteneur", at=(490, 88))
    v.rel("access", "svc:l:35", "vol:r:-30", "lit", via=[(660, 158), (660, 175)], at=(690, 158))
    v.rel("access", "pg:l", "vol:r:30", "copie", via=[(660, 263), (660, 235)], at=(690, 263))
    v.rel("access", "va:l", "vc:r", "copie au démarrage", via=[(330, 398), (330, 256)], at=(520, 398))
    return v


def flows():
    v = View(1000, 640, "Vue des flux réseau : qui ouvre une connexion vers qui, et sur quel port")
    v.add("napp", "network", "Réseau app, interne", 355, 10, 420, 455, group=True)
    v.add("ndata", "network", "Réseau data, interne", 790, 300, 200, 165, group=True)
    v.add("nv", "network", "Réseau vault, interne et isolé", 355, 490, 635, 140, group=True)
    v.add("nav", "component", "Navigateur", 10, 70, 165, 70, note=["sans certificat", "client"])
    v.add("cli", "component", "Client à certificat", 10, 210, 165, 70, note=["documents-cli.crt"])
    v.add("adm", "component", "Administrateur", 10, 350, 165, 70, note=["sans certificat", "client"])
    v.add("ha", "node", "proxy", 290, 60, 130, 370, logos=["haproxy"], note=["/certs/", "service.crt"])
    v.add("web", "node", "web", 560, 70, 150, 70, logos=["springboot"], note=["/certs/"])
    v.add("kc", "node", "keycloak", 560, 210, 150, 70, logos=["keycloak"], note=["/certs/"])
    v.add("api", "node", "api", 560, 350, 150, 70, logos=["springboot"], note=["/certs/"])
    v.add("pg", "node", "postgres", 820, 350, 150, 70, logos=["postgresql"], note=["/tls/"])
    v.add("ag", "node", "Cinq agents", 420, 540, 150, 70, logos=["vault"], note=["/bootstrap/"])
    v.add("va", "node", "vault", 820, 540, 150, 70, logos=["vault"], note=["/tls/"])
    v.rel("flow", "nav:r", "ha:l:-140", "1 : 8443")
    v.rel("flow", "cli:r", "ha:l", "2 : 8443")
    v.rel("flow", "adm:r", "ha:l:140", "3 : 9443")
    v.rel("flow", "ha:r:-140", "web:l", "4 : 8444")
    v.rel("flow", "ha:r", "kc:l", "5 : 8543")
    v.rel("flow", "ha:r:140", "api:l", "6 : 8443")
    v.rel("flow", "web:b", "kc:t", "7 : 8543")
    v.rel("flow", "api:t", "kc:b", "8 : 8543")
    v.rel("flow", "web:r", "api:r:-20", "9 : 8443", via=[(742, 105), (742, 365)], at=(742, 172))
    v.rel("flow", "api:r:10", "pg:l:10", "10 : 5432", at=(765, 395))
    v.rel("flow", "ag:r", "va:l", "11 : 8200")
    return v


def roadmap():
    v = View(940, 330, "Vue de migration : du lab à la production")
    v.add("a", "plateau", "Lab local", 20, 20, 170, 70)
    v.add("g", "gap", "Écarts à combler", 385, 20, 170, 70)
    v.add("b", "plateau", "Production", 750, 20, 170, 70)
    v.rel("association", "a:r", "g:l")
    v.rel("association", "g:r", "b:l")
    names = ["Activer la MFA, retirer documents-cli", "Protéger la clé de Vault et la CA racine", "Base de production pour Keycloak",
             "Sessions web partagées", "Audit centralisé dans un SIEM"]
    for i, n in enumerate(names):
        v.add(f"w{i}", "work-package", n, 20 + i * 184, 220, 164, 90)
        v.rel("realization", f"w{i}:t", "b:b", via=[(102 + i * 184, 155), (835, 155)])
    return v


VIEWS = {f.__name__: f for f in (motivation, overview, layers, cooperation, role, decision, deployment, entry, certificates, files, flows, roadmap)}
