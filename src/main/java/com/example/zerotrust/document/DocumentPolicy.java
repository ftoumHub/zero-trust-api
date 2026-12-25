package com.example.zerotrust.document;

import java.util.Arrays;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

/**
 * Point de décision unique pour l'accès aux documents. Refuse par défaut et journalise chaque décision.
 *
 * <ul>
 *   <li>Toute action exige une habilitation au moins égale à la classification, propriétaire compris.</li>
 *   <li>Lecture CONFIDENTIAL : propriétaire ou même département.</li>
 *   <li>Modification et suppression : propriétaire uniquement.</li>
 * </ul>
 */
@Component
class DocumentPolicy {

    enum Action { CREATE, READ, UPDATE, DELETE }

    private static final Logger AUDIT = LoggerFactory.getLogger("AUDIT");

    boolean allows(Subject subject, Action action, Document document) {
        String denial = denialReason(subject, action, document);
        AUDIT.atInfo()
                .addKeyValue("subject", subject.id())
                .addKeyValue("action", action)
                .addKeyValue("document", document.id())
                .addKeyValue("decision", denial == null ? "ALLOW" : "DENY")
                .addKeyValue("reason", denial == null ? "-" : denial)
                .log("policy");
        return denial == null;
    }

    /** Classifications accessibles au sujet ; sert au filtrage SQL de la liste. */
    static List<Classification> clearedFor(Subject subject) {
        return Arrays.stream(Classification.values()).filter(c -> c.compareTo(subject.clearance()) <= 0).toList();
    }

    static String denialReason(Subject subject, Action action, Document document) {
        if (!clearedFor(subject).contains(document.classification())) {
            return "insufficient-clearance";
        }
        boolean owner = subject.id().equals(document.ownerId());
        return switch (action) {
            case READ -> owner
                    || document.classification() != Classification.CONFIDENTIAL
                    || (subject.department() != null && subject.department().equals(document.department()))
                    ? null : "no-need-to-know";
            case CREATE, UPDATE, DELETE -> owner ? null : "not-owner";
        };
    }
}
