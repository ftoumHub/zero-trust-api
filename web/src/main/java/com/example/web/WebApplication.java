package com.example.web;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

/**
 * Backend du frontend (BFF) : sert l'application Vue, garde les jetons côté serveur
 * et relaie les appels à l'API avec son propre certificat.
 */
@SpringBootApplication
@ConfigurationPropertiesScan
public class WebApplication {

    @ConfigurationProperties("web")
    record WebProperties(String apiUrl, String issuer, String logoutUrl, String publicUrl) {}

    public static void main(String[] args) {
        SpringApplication.run(WebApplication.class, args);
    }
}
