package com.example.zerotrust.document;

import com.example.zerotrust.document.DocumentPolicy.Action;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
class DocumentService {

    private final DocumentRepository repository;
    private final DocumentPolicy policy;

    DocumentService(DocumentRepository repository, DocumentPolicy policy) {
        this.repository = repository;
        this.policy = policy;
    }

    List<Document> list(Subject subject, int page, int size) {
        return repository.findReadable(subject, size, (long) page * size);
    }

    /** Illisible et inexistant donnent la même réponse, pour ne pas révéler l'existence du document. */
    Document get(Subject subject, UUID id) {
        return repository.find(id)
                .filter(d -> policy.allows(subject, Action.READ, d))
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
    }

    Document create(Subject subject, String title, String content, Classification classification) {
        var document = new Document(UUID.randomUUID(), title, content, classification,
                subject.id(), subject.department(), 0, now());
        require(subject, Action.CREATE, document);
        repository.insert(document);
        return document;
    }

    Document update(Subject subject, UUID id, String title, String content, Classification classification) {
        var current = get(subject, id);
        require(subject, Action.UPDATE, current);
        var updated = new Document(id, title, content, classification,
                current.ownerId(), current.department(), current.version() + 1, now());
        require(subject, Action.UPDATE, updated); // la nouvelle classification doit aussi être autorisée
        if (!repository.update(updated, current.version())) {
            throw new ResponseStatusException(HttpStatus.CONFLICT);
        }
        return updated;
    }

    void delete(Subject subject, UUID id) {
        var current = get(subject, id);
        require(subject, Action.DELETE, current);
        if (!repository.delete(id, current.version())) {
            throw new ResponseStatusException(HttpStatus.CONFLICT);
        }
    }

    private void require(Subject subject, Action action, Document document) {
        if (!policy.allows(subject, action, document)) {
            throw new AccessDeniedException("Denied by document policy");
        }
    }

    private static Instant now() {
        return Instant.now().truncatedTo(ChronoUnit.MICROS); // précision de PostgreSQL
    }
}
