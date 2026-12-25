package com.example.zerotrust;

import java.io.IOException;
import java.io.StringWriter;
import java.math.BigInteger;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.cert.X509Certificate;
import java.time.Duration;
import java.time.Instant;
import java.util.Base64;
import java.util.Date;
import javax.net.ssl.KeyManagerFactory;
import javax.net.ssl.SSLContext;
import javax.net.ssl.TrustManagerFactory;
import org.bouncycastle.asn1.x500.X500Name;
import org.bouncycastle.asn1.x509.BasicConstraints;
import org.bouncycastle.asn1.x509.Extension;
import org.bouncycastle.asn1.x509.GeneralName;
import org.bouncycastle.asn1.x509.GeneralNames;
import org.bouncycastle.cert.jcajce.JcaX509CertificateConverter;
import org.bouncycastle.cert.jcajce.JcaX509v3CertificateBuilder;
import org.bouncycastle.openssl.jcajce.JcaPEMWriter;
import org.bouncycastle.openssl.jcajce.JcaPKCS8Generator;
import org.bouncycastle.operator.jcajce.JcaContentSignerBuilder;

/** Autorité de certification jetable, recréée à chaque exécution des tests. */
final class TestPki {

    record Identity(X509Certificate certificate, KeyPair keys) {
        String thumbprint() throws Exception {
            var digest = MessageDigest.getInstance("SHA-256").digest(certificate.getEncoded());
            return Base64.getUrlEncoder().withoutPadding().encodeToString(digest);
        }

        void write(Path dir, String name) throws IOException {
            Files.writeString(dir.resolve(name + ".crt"), pem(certificate));
            Files.writeString(dir.resolve(name + ".key"), pem(new JcaPKCS8Generator(keys.getPrivate(), null)));
        }
    }

    private static final X500Name ISSUER = new X500Name("CN=test CA");
    private long serial = 1;
    final Identity ca;

    TestPki() throws Exception {
        var keys = newKeys();
        ca = sign(ISSUER, keys, keys, null);
    }

    Identity issue(String name, GeneralName... sans) throws Exception {
        return sign(new X500Name("CN=" + name), newKeys(), ca.keys(), new GeneralNames(sans));
    }

    static GeneralName uri(String value) {
        return new GeneralName(GeneralName.uniformResourceIdentifier, value);
    }

    static GeneralName dns(String value) {
        return new GeneralName(GeneralName.dNSName, value);
    }

    /** Contexte TLS qui ne fait confiance qu'à cette CA ; {@code identity} null = sans certificat client. */
    SSLContext sslContext(Identity identity) throws Exception {
        var trust = emptyStore();
        trust.setCertificateEntry("ca", ca.certificate());
        var tmf = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
        tmf.init(trust);
        var store = emptyStore();
        if (identity != null) {
            store.setKeyEntry("id", identity.keys().getPrivate(), new char[0], new X509Certificate[] {identity.certificate()});
        }
        var kmf = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());
        kmf.init(store, new char[0]);
        var context = SSLContext.getInstance("TLS");
        context.init(kmf.getKeyManagers(), tmf.getTrustManagers(), null);
        return context;
    }

    private Identity sign(X500Name subject, KeyPair keys, KeyPair signer, GeneralNames sans) throws Exception {
        var now = Instant.now();
        var builder = new JcaX509v3CertificateBuilder(ISSUER, BigInteger.valueOf(serial++),
                Date.from(now.minusSeconds(60)), Date.from(now.plus(Duration.ofHours(1))), subject, keys.getPublic());
        builder.addExtension(Extension.basicConstraints, true, new BasicConstraints(sans == null));
        if (sans != null) {
            builder.addExtension(Extension.subjectAlternativeName, false, sans);
        }
        var holder = builder.build(new JcaContentSignerBuilder("SHA256withECDSA").build(signer.getPrivate()));
        return new Identity(new JcaX509CertificateConverter().getCertificate(holder), keys);
    }

    private static KeyPair newKeys() throws Exception {
        var generator = KeyPairGenerator.getInstance("EC");
        generator.initialize(256);
        return generator.generateKeyPair();
    }

    private static KeyStore emptyStore() throws Exception {
        var store = KeyStore.getInstance("PKCS12");
        store.load(null, null);
        return store;
    }

    private static String pem(Object object) throws IOException {
        var out = new StringWriter();
        try (var writer = new JcaPEMWriter(out)) {
            writer.writeObject(object);
        }
        return out.toString();
    }
}
