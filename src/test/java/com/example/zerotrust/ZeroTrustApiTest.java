package com.example.zerotrust;

import static com.example.zerotrust.TestPki.dns;
import static com.example.zerotrust.TestPki.uri;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.example.zerotrust.TestPki.Identity;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.ECDSASigner;
import com.nimbusds.jose.crypto.MACSigner;
import com.nimbusds.jose.jwk.Curve;
import com.nimbusds.jose.jwk.ECKey;
import com.nimbusds.jose.jwk.JWKSet;
import com.nimbusds.jose.jwk.gen.ECKeyGenerator;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.PlainJWT;
import com.nimbusds.jwt.SignedJWT;
import com.sun.net.httpserver.HttpsConfigurator;
import com.sun.net.httpserver.HttpsServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.util.Date;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Consumer;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

/** Tests de bout en bout : vrai serveur, vrai mTLS, vrais JWT signés, JWKS servi en HTTPS. */
@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
class ZeroTrustApiTest {

    private static final String ISSUER = "https://idp.test";
    private static final TestPki PKI;
    private static final Identity CLI, REPORTING, UNKNOWN, NO_SPIFFE;
    private static final ECKey SIGNING_KEY;

    static {
        try {
            PKI = new TestPki();
            CLI = PKI.issue("documents-cli", uri("spiffe://sandbox.local/documents-cli"));
            REPORTING = PKI.issue("reporting", uri("spiffe://sandbox.local/reporting"));
            UNKNOWN = PKI.issue("unknown", uri("spiffe://sandbox.local/unknown"));
            NO_SPIFFE = PKI.issue("documents-cli", dns("documents-cli"));
            SIGNING_KEY = new ECKeyGenerator(Curve.P_256).keyID("test").generate();
        } catch (Exception e) {
            throw new ExceptionInInitializerError(e);
        }
    }

    @DynamicPropertySource
    static void properties(DynamicPropertyRegistry registry) throws Exception {
        Path certs = Files.createTempDirectory("zero-trust-test");
        certs.toFile().deleteOnExit();
        PKI.ca.write(certs, "ca");
        PKI.issue("documents-api", dns("localhost")).write(certs, "service");

        var jwks = HttpsServer.create(new InetSocketAddress("localhost", 0), 0);
        jwks.setHttpsConfigurator(new HttpsConfigurator(PKI.sslContext(PKI.issue("idp", dns("localhost")))));
        byte[] body = new JWKSet(SIGNING_KEY.toPublicJWK()).toString().getBytes();
        jwks.createContext("/jwks", exchange -> {
            exchange.getResponseHeaders().add("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        jwks.start();

        registry.add("certs-dir", certs::toString);
        registry.add("ca-file", () -> certs.resolve("ca.crt").toString());
        registry.add("zero-trust.token.issuer", () -> ISSUER);
        registry.add("zero-trust.token.jwk-set-uri", () -> "https://localhost:" + jwks.getAddress().getPort() + "/jwks");
        registry.add("spring.datasource.url", () -> "jdbc:h2:mem:api;MODE=PostgreSQL;DB_CLOSE_DELAY=-1");
        registry.add("spring.datasource.username", () -> "sa");
        registry.add("spring.sql.init.schema-locations", () -> "file:infra/schema.sql");
    }

    @Value("${local.server.port}")
    int port;

    // --- Identité de l'application (mTLS) ---

    @Test
    void refusesConnectionWithoutClientCertificate() {
        assertThatThrownBy(() -> send(null, token(CLI, "alice"), "GET", "/api/documents", null))
                .isInstanceOf(IOException.class);
    }

    @Test
    void refusesCertificateFromAnotherCa() throws Exception {
        var forged = new TestPki().issue("documents-cli", uri("spiffe://sandbox.local/documents-cli"));
        assertThatThrownBy(() -> send(forged, token(forged, "alice"), "GET", "/api/documents", null))
                .isInstanceOf(IOException.class);
    }

    @Test
    void refusesWorkloadsOutsideTheAllowList() throws Exception {
        assertThat(send(UNKNOWN, token(UNKNOWN, "alice"), "GET", "/api/documents", null).statusCode()).isEqualTo(403);
        assertThat(send(NO_SPIFFE, token(NO_SPIFFE, "alice"), "GET", "/api/documents", null).statusCode()).isEqualTo(403);
        assertThat(send(UNKNOWN, null, "GET", "/actuator/health", null).statusCode()).isEqualTo(403);
    }

    // --- Identité de l'utilisateur (jeton) ---

    @Test
    void acceptsValidTokenAndRefusesMissingOne() throws Exception {
        assertThat(send(CLI, token(CLI, "alice"), "GET", "/api/documents", null).statusCode()).isEqualTo(200);
        assertThat(send(CLI, null, "GET", "/api/documents", null).statusCode()).isEqualTo(401);
    }

    @Test
    void refusesTokenStolenByAnotherWorkload() throws Exception {
        assertThat(send(REPORTING, token(CLI, "alice"), "GET", "/api/documents", null).statusCode()).isEqualTo(401);
    }

    @ParameterizedTest
    @ValueSource(strings = {"unbound", "audience", "issuer", "expired", "long-lived", "no-expiry", "no-subject"})
    void refusesInvalidClaims(String defect) throws Exception {
        String token = token(CLI, "alice", c -> {
            var now = Instant.now();
            switch (defect) {
                case "unbound" -> c.claim("cnf", null);
                case "audience" -> c.audience("other-api");
                case "issuer" -> c.issuer("https://evil.test");
                case "expired" -> c.issueTime(Date.from(now.minusSeconds(500))).expirationTime(Date.from(now.minusSeconds(250)));
                case "long-lived" -> c.expirationTime(Date.from(now.plusSeconds(3600)));
                case "no-expiry" -> c.expirationTime(null);
                case "no-subject" -> c.subject(null);
                default -> throw new IllegalArgumentException(defect);
            }
        });
        assertThat(send(CLI, token, "GET", "/api/documents", null).statusCode()).isEqualTo(401);
    }

    @Test
    void refusesForgedSignatures() throws Exception {
        var claims = claims(CLI, "alice", c -> {});
        var wrongKey = new SignedJWT(new JWSHeader.Builder(JWSAlgorithm.ES256).keyID("test").build(), claims);
        wrongKey.sign(new ECDSASigner(new ECKeyGenerator(Curve.P_256).generate()));
        // Confusion d'algorithme : clé publique utilisée comme secret HMAC.
        var hmac = new SignedJWT(new JWSHeader.Builder(JWSAlgorithm.HS256).keyID("test").build(), claims);
        hmac.sign(new MACSigner(SIGNING_KEY.toECPublicKey().getEncoded()));

        for (String token : List.of(wrongKey.serialize(), hmac.serialize(), new PlainJWT(claims).serialize())) {
            assertThat(send(CLI, token, "GET", "/api/documents", null).statusCode()).isEqualTo(401);
        }
    }

    // --- Autorisations ---

    @Test
    void scopeMustBeGrantedToBothUserAndWorkload() throws Exception {
        String readOnlyUser = token(CLI, "alice", c -> c.claim("scope", "documents:read"));
        assertThat(send(CLI, readOnlyUser, "POST", "/api/documents", document("INTERNAL")).statusCode()).isEqualTo(403);
        // Jeton avec documents:write, mais l'application reporting n'a droit qu'à la lecture.
        assertThat(send(REPORTING, token(REPORTING, "alice"), "POST", "/api/documents", document("INTERNAL")).statusCode())
                .isEqualTo(403);
        assertThat(send(REPORTING, token(REPORTING, "alice"), "GET", "/api/documents", null).statusCode()).isEqualTo(200);
    }

    @Test
    void deniesUnknownRoutesAndExposesOnlyHealth() throws Exception {
        assertThat(send(CLI, token(CLI, "alice"), "GET", "/other", null).statusCode()).isEqualTo(403);
        assertThat(send(CLI, token(CLI, "alice"), "GET", "/actuator/env", null).statusCode()).isEqualTo(403);
        assertThat(send(CLI, null, "GET", "/actuator/health", null).statusCode()).isEqualTo(200);
    }

    @Test
    void ownerManagesDocumentAndOthersAreRestricted() throws Exception {
        String alice = token(CLI, "alice");
        String bob = token(CLI, "bob", c -> c.claim("department", "it").claim("clearance", "INTERNAL"));

        var created = send(CLI, alice, "POST", "/api/documents", document("INTERNAL"));
        assertThat(created.statusCode()).isEqualTo(201);
        assertThat(created.body()).contains("\"ownerId\":\"alice\"");
        String path = created.headers().firstValue("Location").orElseThrow();

        // INTERNAL : bob lit mais ne modifie pas.
        assertThat(send(CLI, bob, "GET", path, null).statusCode()).isEqualTo(200);
        assertThat(send(CLI, bob, "PUT", path, document("PUBLIC")).statusCode()).isEqualTo(403);
        assertThat(send(CLI, bob, "DELETE", path, null).statusCode()).isEqualTo(403);

        // CONFIDENTIAL : pour bob, le document n'existe plus.
        assertThat(send(CLI, alice, "PUT", path, document("CONFIDENTIAL")).statusCode()).isEqualTo(200);
        assertThat(send(CLI, bob, "GET", path, null).statusCode()).isEqualTo(404);
        assertThat(send(CLI, bob, "DELETE", path, null).statusCode()).isEqualTo(404);
        assertThat(send(CLI, bob, "GET", "/api/documents", null).body()).doesNotContain(path.substring(15));

        assertThat(send(CLI, alice, "DELETE", path, null).statusCode()).isEqualTo(204);
        assertThat(send(CLI, alice, "GET", path, null).statusCode()).isEqualTo(404);
    }

    @Test
    void cannotClassifyAboveOwnClearance() throws Exception {
        String bob = token(CLI, "bob", c -> c.claim("clearance", "INTERNAL"));
        String unknownClearance = token(CLI, "eve", c -> c.claim("clearance", "ROOT"));
        assertThat(send(CLI, bob, "POST", "/api/documents", document("CONFIDENTIAL")).statusCode()).isEqualTo(403);
        assertThat(send(CLI, unknownClearance, "POST", "/api/documents", document("INTERNAL")).statusCode()).isEqualTo(403);
    }

    @Test
    void rejectsInvalidInput() throws Exception {
        String alice = token(CLI, "alice");
        assertThat(send(CLI, alice, "POST", "/api/documents", """
                {"title":"x","content":"x","classification":"PUBLIC","ownerId":"bob"}""").statusCode()).isEqualTo(400);
        assertThat(send(CLI, alice, "POST", "/api/documents", """
                {"title":" ","content":"x","classification":"PUBLIC"}""").statusCode()).isEqualTo(400);
        assertThat(send(CLI, alice, "GET", "/api/documents?size=100000", null).statusCode()).isEqualTo(400);
        assertThat(send(CLI, alice, "GET", "/api/documents/not-a-uuid", null).statusCode()).isEqualTo(400);
    }

    // --- Outils ---

    private static String document(String classification) {
        return "{\"title\":\"Budget\",\"content\":\"...\",\"classification\":\"%s\"}".formatted(classification);
    }

    private static String token(Identity holder, String subject) throws Exception {
        return token(holder, subject, c -> {});
    }

    private static String token(Identity holder, String subject, Consumer<JWTClaimsSet.Builder> customizer) throws Exception {
        var jwt = new SignedJWT(new JWSHeader.Builder(JWSAlgorithm.ES256).keyID("test").build(),
                claims(holder, subject, customizer));
        jwt.sign(new ECDSASigner(SIGNING_KEY));
        return jwt.serialize();
    }

    private static JWTClaimsSet claims(Identity holder, String subject, Consumer<JWTClaimsSet.Builder> customizer)
            throws Exception {
        var now = Instant.now();
        var builder = new JWTClaimsSet.Builder().issuer(ISSUER).subject(subject).audience("documents-api")
                .issueTime(Date.from(now)).expirationTime(Date.from(now.plusSeconds(300))).jwtID(UUID.randomUUID().toString())
                .claim("scope", "documents:read documents:write")
                .claim("department", "finance").claim("clearance", "CONFIDENTIAL")
                .claim("cnf", Map.of("x5t#S256", holder.thumbprint()));
        customizer.accept(builder);
        return builder.build();
    }

    private HttpResponse<String> send(Identity identity, String token, String method, String path, String body)
            throws Exception {
        try (var client = HttpClient.newBuilder().sslContext(PKI.sslContext(identity)).build()) {
            var request = HttpRequest.newBuilder(URI.create("https://localhost:" + port + path))
                    .header("Content-Type", "application/json")
                    .method(method, body == null ? BodyPublishers.noBody() : BodyPublishers.ofString(body));
            if (token != null) {
                request.header("Authorization", "Bearer " + token);
            }
            return client.send(request.build(), BodyHandlers.ofString());
        }
    }
}
