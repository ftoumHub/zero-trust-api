FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /build
COPY pom.xml .
RUN mvn -q -B dependency:go-offline
COPY src src
RUN mvn -q -B package -DskipTests

# Image finale sans shell ni gestionnaire de paquets, utilisateur non root.
FROM gcr.io/distroless/java21-debian13:nonroot
COPY --from=build /build/target/zero-trust-api-*.jar /app.jar
ENTRYPOINT ["java", "-jar", "/app.jar"]
