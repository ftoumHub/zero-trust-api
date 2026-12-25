package com.example.zerotrust.document;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.net.URI;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/documents")
class DocumentController {

    /** Propriétaire et département viennent du jeton : le client ne peut pas les fournir. */
    record DocumentRequest(@NotBlank @Size(max = 200) String title,
                           @NotNull @Size(max = 10_000) String content,
                           @NotNull Classification classification) {}

    private final DocumentService service;

    DocumentController(DocumentService service) {
        this.service = service;
    }

    @GetMapping
    List<Document> list(@AuthenticationPrincipal Jwt jwt,
                        @RequestParam(defaultValue = "0") @Min(0) int page,
                        @RequestParam(defaultValue = "20") @Min(1) @Max(100) int size) {
        return service.list(Subject.from(jwt), page, size);
    }

    @GetMapping("/{id}")
    Document get(@AuthenticationPrincipal Jwt jwt, @PathVariable UUID id) {
        return service.get(Subject.from(jwt), id);
    }

    @PostMapping
    ResponseEntity<Document> create(@AuthenticationPrincipal Jwt jwt, @Valid @RequestBody DocumentRequest r) {
        var created = service.create(Subject.from(jwt), r.title(), r.content(), r.classification());
        return ResponseEntity.created(URI.create("/api/documents/" + created.id())).body(created);
    }

    @PutMapping("/{id}")
    Document update(@AuthenticationPrincipal Jwt jwt, @PathVariable UUID id, @Valid @RequestBody DocumentRequest r) {
        return service.update(Subject.from(jwt), id, r.title(), r.content(), r.classification());
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    void delete(@AuthenticationPrincipal Jwt jwt, @PathVariable UUID id) {
        service.delete(Subject.from(jwt), id);
    }
}
