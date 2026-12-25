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
    v.add("s1", "application-service", "Connexion", 150, 140, 190)
    v.add("s2", "application-service", "Consultation et édition", 520, 140, 190)
    v.rel("serving", "s1:t", "p:b:-50", via=[(245, 106), (565, 106)])
    v.rel("serving", "s2:t", "p:b")
    v.add("kc", "component", "Keycloak", 150, 280, 190)
    v.add("web", "component", "Application web (Vue et BFF)", 420, 280, 180)
    v.add("api", "component", "API documents", 670, 280, 170)
    v.rel("realization", "kc:t", "s1:b")
    v.rel("realization", "web:t", "s2:b:-50", via=[(510, 242), (565, 242)])
    v.rel("serving", "kc:r", "web:l")
    v.rel("serving", "api:l", "web:r")
    v.add("t1", "technology-service", "Exécution de conteneurs", 280, 410, 190)
    v.add("t2", "technology-service", "Stockage relationnel", 660, 410, 190)
    v.rel("serving", "t1:t:-60", "kc:b:70")
    v.rel("serving", "t1:t:60", "web:b:-55", via=[(435, 380), (455, 380)])
    v.rel("serving", "t1:r", "api:b:-70", via=[(560, 442), (560, 380), (685, 380)])
    v.rel("serving", "t2:t", "api:b")
    v.add("n", "node", "Docker et Docker Compose", 280, 530, 190)
    v.add("pg", "system-software", "PostgreSQL 18", 660, 530, 190)
    v.rel("realization", "n:t", "t1:b")
    v.rel("realization", "pg:t", "t2:b")
    v.rel("serving", "n:r", "pg:l")
    return v


def cooperation():
    v = View(940, 430, "Vue de coopération applicative : qui parle à qui, et avec quelle preuve")
    v.add("vue", "component", "Application Vue (navigateur)", 20, 50, 180, 70)
    v.add("web", "component", "BFF Spring « web »", 385, 50, 180, 70)
    v.add("api", "component", "API documents", 740, 50, 180, 70)
    v.add("kc", "component", "Keycloak", 385, 300, 180, 70)
    v.add("pg", "system-software", "PostgreSQL", 740, 300, 180, 70)
    v.rel("flow", "vue:r", "web:l", "cookie HttpOnly\n+ jeton anti-CSRF")
    v.rel("flow", "web:r", "api:l", "mTLS\n+ jeton lié")
    v.rel("flow", "vue:b", "kc:l", "mot de passe,\nchez Keycloak seulement", via=[(110, 335)], at=(110, 220))
    v.rel("flow", "web:b:-30", "kc:t:-30", "code + PKCE,\nmTLS", at=(415, 210))
    v.rel("flow", "kc:t:50", "web:b:50", "jetons", at=(525, 210))
    v.rel("flow", "kc:r", "api:b:-50", "clés publiques", via=[(650, 335), (650, 200), (780, 200)], at=(650, 265))
    v.rel("flow", "api:b:30", "pg:t:30", "mTLS, sans\nmot de passe", at=(860, 240))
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
    v = View(940, 560, "Vue technologique : conteneurs, réseaux et ports")
    v.add("host", "node", "Machine hôte : Docker", 10, 10, 920, 540, group=True)
    v.add("edge", "network", "Réseau edge", 40, 60, 860, 44)
    v.add("app", "network", "Réseau app", 40, 270, 860, 44)
    v.add("data", "network", "Réseau data", 40, 480, 860, 44)
    v.add("web", "node", "Conteneur web, port 8444", 60, 150, 250, 74)
    v.add("kc", "node", "Conteneur keycloak, port 8543", 400, 150, 250, 74)
    v.add("api", "node", "Conteneur api, port 8443", 60, 360, 250, 74)
    v.add("pg", "node", "Conteneur postgres, port 5433", 400, 360, 250, 74)
    v.add("vol", "artifact", "Volumes keycloak-data et postgres-data", 710, 360, 170, 74)
    for c in ("web", "kc"):
        x = v.boxes[c][0] + 125
        v.rel("association", f"{c}:t", f"edge:b:{x-470}")
        v.rel("association", f"{c}:b", f"app:t:{x-470}")
    v.rel("association", "api:t", f"app:b:{185-470}")
    v.rel("association", "api:b", f"data:t:{185-470}")
    v.rel("association", "pg:b", f"data:t:{525-470}")
    v.rel("access", "pg:r", "vol:l")
    v.rel("access", "kc:r", "vol:t", via=[(795, 187)])
    return v


def roadmap():
    v = View(940, 330, "Vue de migration : du lab à la production")
    v.add("a", "plateau", "Lab local", 20, 20, 170, 70)
    v.add("g", "gap", "Écarts à combler", 385, 20, 170, 70)
    v.add("b", "plateau", "Production", 750, 20, 170, 70)
    v.rel("association", "a:r", "g:l")
    v.rel("association", "g:r", "b:l")
    names = ["Activer la MFA, retirer documents-cli", "Déléguer les certificats (SPIRE, Vault)", "Base de production pour Keycloak",
             "Sessions web partagées", "Audit vers un SIEM, débit limité"]
    for i, n in enumerate(names):
        v.add(f"w{i}", "work-package", n, 20 + i * 184, 220, 164, 90)
        v.rel("realization", f"w{i}:t", "b:b", via=[(102 + i * 184, 155), (835, 155)])
    return v


VIEWS = {f.__name__: f for f in (motivation, layers, cooperation, decision, deployment, roadmap)}
