FROM node:24-alpine AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend .
RUN npm run build

FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /build
COPY pom.xml .
RUN mvn -q -B dependency:go-offline
COPY src src
COPY --from=frontend /build/dist src/main/resources/static
RUN mvn -q -B package

FROM gcr.io/distroless/java21-debian13:nonroot
COPY --from=build /build/target/zero-trust-web-*.jar /app.jar
ENTRYPOINT ["java", "-jar", "/app.jar"]
