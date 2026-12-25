package com.example.web;

import com.example.web.WebApplication.WebProperties;
import jakarta.servlet.DispatcherType;
import jakarta.servlet.http.HttpServletResponse;
import java.nio.charset.StandardCharsets;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.oauth2.core.oidc.user.OidcUser;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.HttpStatusEntryPoint;
import org.springframework.security.web.authentication.logout.LogoutSuccessHandler;
import org.springframework.web.util.UriComponentsBuilder;

@Configuration
class SecurityConfig {

    private static final Logger LOG = LoggerFactory.getLogger(SecurityConfig.class);
    private static final String CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
            + "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'";

    @Bean
    SecurityFilterChain web(HttpSecurity http, WebProperties properties) throws Exception {
        return http
                // Le navigateur s'authentifie par cookie : le jeton CSRF est indispensable ici.
                .csrf(c -> c.spa())
                .requestCache(c -> c.disable())
                .headers(h -> h.contentSecurityPolicy(c -> c.policyDirectives(CSP)))
                .oauth2Login(o -> o.loginPage("/").defaultSuccessUrl("/", true).failureHandler((request, response, e) -> {
                            LOG.warn("Connexion refusée : {}", e.toString(), e.getCause());
                            response.sendRedirect("/?erreur=connexion");
                        }))
                .oauth2Client(o -> {})
                .logout(l -> l.logoutUrl("/bff/logout").deleteCookies("__Host-session")
                        .logoutSuccessHandler(keycloakLogout(properties)))
                .exceptionHandling(e -> e.authenticationEntryPoint(new HttpStatusEntryPoint(HttpStatus.UNAUTHORIZED)))
                .authorizeHttpRequests(a -> a
                        .dispatcherTypeMatchers(DispatcherType.ERROR).permitAll()
                        .requestMatchers(HttpMethod.GET, "/", "/index.html", "/favicon.svg", "/assets/**").permitAll()
                        .requestMatchers("/bff/me", "/api/documents", "/api/documents/*").authenticated()
                        .anyRequest().denyAll())
                .build();
    }

    /** Renvoie à l'application l'adresse où terminer aussi la session Keycloak. */
    private static LogoutSuccessHandler keycloakLogout(WebProperties properties) {
        return (request, response, authentication) -> {
            var url = UriComponentsBuilder.fromUriString(properties.logoutUrl())
                    .queryParam("post_logout_redirect_uri", properties.publicUrl() + "/");
            if (authentication != null && authentication.getPrincipal() instanceof OidcUser user) {
                url.queryParam("id_token_hint", user.getIdToken().getTokenValue());
            }
            response.setStatus(HttpServletResponse.SC_OK);
            response.setContentType("text/plain");
            response.setCharacterEncoding(StandardCharsets.UTF_8.name());
            response.getWriter().write(url.encode().toUriString());
        };
    }
}
