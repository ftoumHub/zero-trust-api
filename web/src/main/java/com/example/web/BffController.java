package com.example.web;

import com.example.web.WebApplication.WebProperties;
import java.util.UUID;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.client.OAuth2AuthorizedClient;
import org.springframework.security.oauth2.client.annotation.RegisteredOAuth2AuthorizedClient;
import org.springframework.security.oauth2.core.OAuth2AuthorizationException;
import org.springframework.security.oauth2.core.oidc.user.OidcUser;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.client.RestClient;

/**
 * Relais vers l'API. Les routes sont déclarées une à une : ce n'est pas un proxy ouvert.
 * Aucune décision d'accès n'est prise ici, l'API revérifie tout.
 */
@RestController
class BffController {

    /** canWrite ne sert qu'à l'affichage : c'est l'API qui refuse. */
    record Me(String id, String name, String department, String clearance, boolean canWrite) {}

    private final MtlsClients mtls;
    private final String apiUrl;

    BffController(MtlsClients mtls, WebProperties properties) {
        this.mtls = mtls;
        this.apiUrl = properties.apiUrl();
    }

    @GetMapping("/bff/me")
    Me me(@AuthenticationPrincipal OidcUser user,
          @RegisteredOAuth2AuthorizedClient("keycloak") OAuth2AuthorizedClient client) {
        return new Me(user.getSubject(), user.getPreferredUsername(),
                user.getClaimAsString("department"), user.getClaimAsString("clearance"),
                client.getAccessToken().getScopes().contains("documents:write"));
    }

    @GetMapping("/api/documents")
    ResponseEntity<byte[]> list(@RegisteredOAuth2AuthorizedClient("keycloak") OAuth2AuthorizedClient client,
                                @RequestParam(defaultValue = "0") int page, @RequestParam(defaultValue = "20") int size) {
        return forward(client, HttpMethod.GET, "/api/documents?page=" + page + "&size=" + size, null);
    }

    @GetMapping("/api/documents/{id}")
    ResponseEntity<byte[]> get(@RegisteredOAuth2AuthorizedClient("keycloak") OAuth2AuthorizedClient client,
                               @PathVariable UUID id) {
        return forward(client, HttpMethod.GET, "/api/documents/" + id, null);
    }

    @PostMapping("/api/documents")
    ResponseEntity<byte[]> create(@RegisteredOAuth2AuthorizedClient("keycloak") OAuth2AuthorizedClient client,
                                  @RequestBody byte[] body) {
        return forward(client, HttpMethod.POST, "/api/documents", body);
    }

    @PutMapping("/api/documents/{id}")
    ResponseEntity<byte[]> update(@RegisteredOAuth2AuthorizedClient("keycloak") OAuth2AuthorizedClient client,
                                  @PathVariable UUID id, @RequestBody byte[] body) {
        return forward(client, HttpMethod.PUT, "/api/documents/" + id, body);
    }

    @DeleteMapping("/api/documents/{id}")
    ResponseEntity<byte[]> delete(@RegisteredOAuth2AuthorizedClient("keycloak") OAuth2AuthorizedClient client,
                                  @PathVariable UUID id) {
        return forward(client, HttpMethod.DELETE, "/api/documents/" + id, null);
    }

    /** Jeton absent, expiré ou refusé par Keycloak : l'utilisateur doit se reconnecter. */
    @ExceptionHandler(OAuth2AuthorizationException.class)
    @ResponseStatus(HttpStatus.UNAUTHORIZED)
    void reauthenticate() {}

    private ResponseEntity<byte[]> forward(OAuth2AuthorizedClient client, HttpMethod method, String path, byte[] body) {
        var token = client.getAccessToken().getTokenValue();
        var api = RestClient.builder().requestFactory(mtls.boundTo(token)).baseUrl(apiUrl).build();
        var request = api.method(method).uri(path)
                .headers(h -> h.setBearerAuth(token));
        if (body != null) {
            request.contentType(MediaType.APPLICATION_JSON).body(body);
        }
        // exchange : les 4xx de l'API sont transmis tels quels au lieu de lever une exception.
        return request.exchange((req, res) -> {
            var response = ResponseEntity.status(res.getStatusCode());
            if (res.getHeaders().getContentType() != null) {
                response.contentType(res.getHeaders().getContentType());
            }
            return response.body(res.getBody().readAllBytes());
        });
    }
}
