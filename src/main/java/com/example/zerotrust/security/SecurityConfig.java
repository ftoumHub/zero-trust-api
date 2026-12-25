package com.example.zerotrust.security;

import com.example.zerotrust.security.ZeroTrustProperties.Workload;
import jakarta.servlet.DispatcherType;
import java.net.http.HttpClient;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import org.springframework.boot.ssl.SslBundles;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.security.authorization.AuthorityAuthorizationManager;
import org.springframework.security.authorization.AuthorizationDecision;
import org.springframework.security.authorization.AuthorizationManager;
import org.springframework.security.authorization.AuthorizationManagers;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.oauth2.core.DelegatingOAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2Error;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidatorResult;
import org.springframework.security.oauth2.jose.jws.SignatureAlgorithm;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtClaimValidator;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtValidators;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.access.intercept.RequestAuthorizationContext;
import org.springframework.security.web.context.SecurityContextHolderFilter;
import org.springframework.web.client.RestTemplate;

@Configuration
class SecurityConfig {

    @Bean
    SecurityFilterChain api(HttpSecurity http, ZeroTrustProperties properties) throws Exception {
        return http
                .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
                .csrf(c -> c.disable()) // ni cookie ni session : le CSRF est sans objet
                .requestCache(c -> c.disable())
                .logout(l -> l.disable())
                .addFilterAfter(new WorkloadFilter(properties.workloads()), SecurityContextHolderFilter.class)
                .addFilterBefore(new AuditFilter(), WorkloadFilter.class)
                .oauth2ResourceServer(o -> o.jwt(Customizer.withDefaults()))
                .authorizeHttpRequests(a -> a
                        .dispatcherTypeMatchers(DispatcherType.ERROR).permitAll()
                        // Sans jeton, mais mTLS et liste blanche s'appliquent quand même.
                        .requestMatchers(HttpMethod.GET, "/actuator/health").permitAll()
                        .requestMatchers(HttpMethod.GET, "/api/documents/**").access(scope("documents:read"))
                        .requestMatchers("/api/documents/**").access(scope("documents:write"))
                        .anyRequest().denyAll())
                .build();
    }

    /** Le scope doit être détenu par l'utilisateur (jeton) ET par l'application (liste blanche). */
    private static AuthorizationManager<RequestAuthorizationContext> scope(String scope) {
        AuthorizationManager<RequestAuthorizationContext> user = AuthorityAuthorizationManager.hasAuthority("SCOPE_" + scope);
        AuthorizationManager<RequestAuthorizationContext> workload = (authentication, context) ->
                new AuthorizationDecision(context.getRequest().getAttribute(WorkloadFilter.WORKLOAD) instanceof Workload w
                        && w.scopes().contains(scope));
        return AuthorizationManagers.allOf(user, workload);
    }

    @Bean
    JwtDecoder jwtDecoder(ZeroTrustProperties properties, SslBundles sslBundles) {
        var token = properties.token();
        var client = HttpClient.newBuilder()
                .sslContext(sslBundles.getBundle("api").createSslContext())
                .connectTimeout(Duration.ofSeconds(2))
                .build();
        var requestFactory = new JdkClientHttpRequestFactory(client);
        requestFactory.setReadTimeout(Duration.ofSeconds(2));

        var decoder = NimbusJwtDecoder.withJwkSetUri(token.jwkSetUri())
                .jwsAlgorithm(SignatureAlgorithm.ES256) // algorithme imposé, jamais choisi par le jeton
                .restOperations(new RestTemplate(requestFactory))
                .build();
        decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(
                // Dates, émetteur, et concordance de cnf.x5t#S256 avec le certificat mTLS (RFC 8705)
                JwtValidators.createDefaultWithIssuer(token.issuer()),
                // Spring ignore l'absence de cnf ; ici un jeton non lié à un certificat est refusé.
                new JwtClaimValidator<Object>("cnf", cnf -> cnf instanceof Map<?, ?> m && m.get("x5t#S256") instanceof String),
                new JwtClaimValidator<List<String>>("aud", aud -> aud != null && aud.contains(token.audience())),
                new JwtClaimValidator<String>("sub", sub -> sub != null && !sub.isBlank()),
                maxLifetime(token.maxLifetime())));
        return decoder;
    }

    /** Une durée de vie courte borne la fenêtre pendant laquelle des droits révoqués restent utilisables. */
    private static OAuth2TokenValidator<Jwt> maxLifetime(Duration max) {
        var error = new OAuth2Error("invalid_token", "Token lifetime is missing or too long", null);
        return jwt -> jwt.getIssuedAt() != null && jwt.getExpiresAt() != null
                && Duration.between(jwt.getIssuedAt(), jwt.getExpiresAt()).compareTo(max) <= 0
                ? OAuth2TokenValidatorResult.success()
                : OAuth2TokenValidatorResult.failure(error);
    }
}
