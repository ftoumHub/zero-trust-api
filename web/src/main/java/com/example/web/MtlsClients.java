package com.example.web;

import com.nimbusds.jwt.JWTParser;
import java.net.http.HttpClient;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.cert.X509Certificate;
import java.text.ParseException;
import java.time.Duration;
import java.time.Instant;
import java.util.Base64;
import java.util.List;
import java.util.stream.Stream;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ssl.SslBundle;
import org.springframework.boot.ssl.SslBundles;
import org.springframework.http.client.ClientHttpRequestFactory;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.stereotype.Component;

/**
 * Clients HTTP mTLS, un par certificat encore valable.
 *
 * <p>Un jeton n'est utilisable qu'avec le certificat auquel il est lié. Quand le certificat est renouvelé, les sessions
 * ouvertes continuent donc avec l'ancien, et les nouvelles connexions prennent le nouveau : personne n'est déconnecté.
 */
@Component
class MtlsClients {

    private record Generation(String thumbprint, Instant expiresAt, ClientHttpRequestFactory factory) {}

    private static final Logger LOG = LoggerFactory.getLogger(MtlsClients.class);

    /** Du plus récent au plus ancien. */
    private volatile List<Generation> generations;

    MtlsClients(SslBundles bundles) {
        generations = List.of(generation(bundles.getBundle("web")));
        bundles.addBundleUpdateHandler("web", this::renew);
    }

    ClientHttpRequestFactory current() {
        return generations.getFirst().factory();
    }

    /** Certificat auquel le jeton est lié ; à défaut le plus récent, et l'API refusera le jeton. */
    ClientHttpRequestFactory boundTo(String token) {
        String thumbprint = thumbprintIn(token);
        return generations.stream().filter(g -> g.thumbprint().equals(thumbprint)).findFirst()
                .map(Generation::factory).orElseGet(this::current);
    }

    private synchronized void renew(SslBundle bundle) {
        var renewed = generation(bundle);
        var now = Instant.now();
        generations = Stream.concat(Stream.of(renewed), generations.stream()
                .filter(g -> g.expiresAt().isAfter(now) && !g.thumbprint().equals(renewed.thumbprint()))).toList();
        LOG.info("Certificat client renouvelé, {} encore utilisable(s)", generations.size());
    }

    private static Generation generation(SslBundle bundle) {
        try {
            KeyStore store = bundle.getStores().getKeyStore();
            var certificate = (X509Certificate) store.getCertificate(store.aliases().nextElement());
            var digest = MessageDigest.getInstance("SHA-256").digest(certificate.getEncoded());
            var client = HttpClient.newBuilder().sslContext(bundle.createSslContext())
                    .connectTimeout(Duration.ofSeconds(3)).build();
            var factory = new JdkClientHttpRequestFactory(client);
            factory.setReadTimeout(Duration.ofSeconds(30)); // Keycloak est lent au premier appel
            return new Generation(Base64.getUrlEncoder().withoutPadding().encodeToString(digest),
                    certificate.getNotAfter().toInstant(), factory);
        } catch (java.security.GeneralSecurityException e) {
            throw new IllegalStateException("Certificat client illisible", e);
        }
    }

    private static String thumbprintIn(String token) {
        try {
            var confirmation = JWTParser.parse(token).getJWTClaimsSet().getJSONObjectClaim("cnf");
            return confirmation == null ? null : (String) confirmation.get("x5t#S256");
        } catch (ParseException e) {
            return null;
        }
    }
}
