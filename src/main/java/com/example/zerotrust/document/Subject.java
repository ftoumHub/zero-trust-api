package com.example.zerotrust.document;

import org.springframework.security.oauth2.jwt.Jwt;

/** Attributs de l'utilisateur, relus dans le jeton à chaque requête. */
public record Subject(String id, String department, Classification clearance) {

    static Subject from(Jwt jwt) {
        return new Subject(jwt.getSubject(), jwt.getClaimAsString("department"), clearance(jwt.getClaimAsString("clearance")));
    }

    /** Habilitation absente ou inconnue : niveau le plus bas. */
    private static Classification clearance(String value) {
        for (var c : Classification.values()) {
            if (c.name().equals(value)) {
                return c;
            }
        }
        return Classification.PUBLIC;
    }
}
