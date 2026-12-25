package com.example.zerotrust;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

@SpringBootApplication
@ConfigurationPropertiesScan
public class ZeroTrustApplication {
    public static void main(String[] args) {
        SpringApplication.run(ZeroTrustApplication.class, args);
    }
}
