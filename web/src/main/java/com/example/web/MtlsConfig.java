package com.example.web;

import com.example.web.WebApplication.WebProperties;
import java.net.http.HttpClient;
import java.time.Duration;
import java.util.List;
import org.springframework.boot.ssl.SslBundles;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.ClientHttpRequestFactory;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.http.converter.FormHttpMessageConverter;
import org.springframework.security.oauth2.client.endpoint.DefaultOAuth2TokenRequestHeadersConverter;
import org.springframework.security.oauth2.client.endpoint.OAuth2AccessTokenResponseClient;
import org.springframework.security.oauth2.client.endpoint.OAuth2AuthorizationCodeGrantRequest;
import org.springframework.security.oauth2.client.endpoint.OAuth2RefreshTokenGrantRequest;
import org.springframework.security.oauth2.client.endpoint.RestClientAuthorizationCodeTokenResponseClient;
import org.springframework.security.oauth2.client.endpoint.RestClientRefreshTokenTokenResponseClient;
import org.springframework.security.oauth2.client.http.OAuth2ErrorResponseErrorHandler;
import org.springframework.security.oauth2.client.oidc.authentication.OidcIdTokenValidator;
import org.springframework.security.oauth2.client.registration.ClientRegistration;
import org.springframework.security.oauth2.core.DelegatingOAuth2TokenValidator;
import org.springframework.security.oauth2.core.http.converter.OAuth2AccessTokenResponseHttpMessageConverter;
import org.springframework.security.oauth2.jose.jws.SignatureAlgorithm;
import org.springframework.security.oauth2.jwt.JwtDecoderFactory;
import org.springframework.security.oauth2.jwt.JwtValidators;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestTemplate;

/** Tous les appels sortants présentent notre certificat et ne font confiance qu'à notre CA. */
@Configuration
class MtlsConfig {

    @Bean
    ClientHttpRequestFactory mtlsRequestFactory(SslBundles bundles) {
        var client = HttpClient.newBuilder()
                .sslContext(bundles.getBundle("web").createSslContext())
                .connectTimeout(Duration.ofSeconds(3))
                .build();
        var factory = new JdkClientHttpRequestFactory(client);
        factory.setReadTimeout(Duration.ofSeconds(30)); // Keycloak est lent au premier appel
        return factory;
    }

    @Bean
    RestClient apiClient(ClientHttpRequestFactory mtls, WebProperties properties) {
        return RestClient.builder().requestFactory(mtls).baseUrl(properties.apiUrl()).build();
    }

    @Bean
    OAuth2AccessTokenResponseClient<OAuth2AuthorizationCodeGrantRequest> codeTokenClient(ClientHttpRequestFactory mtls) {
        var client = new RestClientAuthorizationCodeTokenResponseClient();
        client.setRestClient(tokenRestClient(mtls));
        client.setHeadersConverter(new DefaultOAuth2TokenRequestHeadersConverter<>()); // voir plus bas
        return client;
    }

    @Bean
    OAuth2AccessTokenResponseClient<OAuth2RefreshTokenGrantRequest> refreshTokenClient(ClientHttpRequestFactory mtls) {
        var client = new RestClientRefreshTokenTokenResponseClient();
        client.setRestClient(tokenRestClient(mtls));
        client.setHeadersConverter(new DefaultOAuth2TokenRequestHeadersConverter<>()); // voir plus bas
        return client;
    }

    @Bean
    JwtDecoderFactory<ClientRegistration> idTokenDecoderFactory(ClientHttpRequestFactory mtls, WebProperties properties) {
        return registration -> {
            var decoder = NimbusJwtDecoder.withJwkSetUri(registration.getProviderDetails().getJwkSetUri())
                    .jwsAlgorithm(SignatureAlgorithm.ES256)
                    .restOperations(new RestTemplate(mtls))
                    .build();
            decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(
                    JwtValidators.createDefaultWithIssuer(properties.issuer()),
                    new OidcIdTokenValidator(registration)));
            return decoder;
        };
    }

    /**
     * L'authentification tls_client_auth se fait dans la poignée de main TLS, donc par ce client HTTP.
     * Spring la refuse tant qu'on ne déclare pas s'en charger, d'où les setHeadersConverter ci-dessus.
     */
    private static RestClient tokenRestClient(ClientHttpRequestFactory mtls) {
        return RestClient.builder()
                .requestFactory(mtls)
                .messageConverters(converters -> {
                    converters.clear();
                    converters.addAll(List.of(new FormHttpMessageConverter(), new OAuth2AccessTokenResponseHttpMessageConverter()));
                })
                .defaultStatusHandler(new OAuth2ErrorResponseErrorHandler())
                .build();
    }
}
