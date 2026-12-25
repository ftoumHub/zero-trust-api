package com.example.web;

import com.example.web.WebApplication.WebProperties;
import java.util.List;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.ClientHttpRequestFactory;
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

    /** Connexion : le jeton obtenu sera lié au certificat le plus récent. */
    @Bean
    OAuth2AccessTokenResponseClient<OAuth2AuthorizationCodeGrantRequest> codeTokenClient(MtlsClients mtls) {
        return request -> {
            var client = new RestClientAuthorizationCodeTokenResponseClient();
            client.setRestClient(tokenRestClient(mtls.current()));
            client.setHeadersConverter(new DefaultOAuth2TokenRequestHeadersConverter<>()); // voir plus bas
            return client.getTokenResponse(request);
        };
    }

    /** Renouvellement du jeton : avec le certificat auquel le précédent est lié. */
    @Bean
    OAuth2AccessTokenResponseClient<OAuth2RefreshTokenGrantRequest> refreshTokenClient(MtlsClients mtls) {
        return request -> {
            var client = new RestClientRefreshTokenTokenResponseClient();
            client.setRestClient(tokenRestClient(mtls.boundTo(request.getAccessToken().getTokenValue())));
            client.setHeadersConverter(new DefaultOAuth2TokenRequestHeadersConverter<>()); // voir plus bas
            return client.getTokenResponse(request);
        };
    }

    @Bean
    JwtDecoderFactory<ClientRegistration> idTokenDecoderFactory(MtlsClients mtls, WebProperties properties) {
        return registration -> {
            var decoder = NimbusJwtDecoder.withJwkSetUri(registration.getProviderDetails().getJwkSetUri())
                    .jwsAlgorithm(SignatureAlgorithm.ES256)
                    .restOperations(new RestTemplate((uri, method) -> mtls.current().createRequest(uri, method)))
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
