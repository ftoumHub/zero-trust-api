package com.example.zerotrust.security;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import java.time.Duration;
import java.util.List;
import java.util.Set;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

@Validated
@ConfigurationProperties("zero-trust")
public record ZeroTrustProperties(@NotNull @Valid Token token, @NotEmpty List<@Valid Workload> workloads) {

    public record Token(
            @NotBlank @Pattern(regexp = "https://.+") String issuer,
            @NotBlank @Pattern(regexp = "https://.+") String jwkSetUri,
            @NotBlank String audience,
            @NotNull Duration maxLifetime) {}

    /** Application appelante, identifiée par l'URI SPIFFE de son certificat, et ses droits maximaux. */
    public record Workload(@NotBlank @Pattern(regexp = "spiffe://.+") String spiffeId, @NotNull Set<String> scopes) {}
}
