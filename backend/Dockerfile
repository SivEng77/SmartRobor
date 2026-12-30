# syntax=docker/dockerfile:1
# Pin JDK 21 across all team machines to match backend/pom.xml (<java.version>21</java.version>).
FROM eclipse-temurin:21-jdk AS build
WORKDIR /workspace

# Copy Maven wrapper and POM first, normalizing Windows CRLF line endings before Linux execution.
COPY .mvn .mvn
COPY mvnw pom.xml ./
RUN sed -i 's/\r$//' mvnw && chmod +x mvnw

COPY src src
# Persist /root/.m2 in BuildKit cache so rebuilds skip re-downloading dependencies and survive flaky networks.
# Limiting download concurrency and enabling retries prevents truncated Maven Central transfers.
RUN --mount=type=cache,target=/root/.m2 \
    ./mvnw -B -Daether.transport.http.retryHandler.count=5 -Daether.connector.basic.threads=2 package -DskipTests \
    && find target -maxdepth 1 -type f -name '*.jar' ! -name '*.original' -exec cp {} /workspace/app.jar \; \
    && test -s /workspace/app.jar

FROM eclipse-temurin:21-jre AS runtime
WORKDIR /app

# Run as non-root UID 10001 to match machine_learning/Dockerfile hardening.
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser
COPY --from=build --chown=10001:10001 /workspace/app.jar /app/app.jar

USER 10001
EXPOSE 8080

# Spring Boot returns HTTP 401 on /api/v1/auth/me only after Tomcat, Hibernate ddl-auto=validate,
# JWT secret validation, and the Spring Security filter chain have all initialized cleanly.
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
    CMD ["sh", "-c", "test \"$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:${SERVER_PORT:-8080}/api/v1/auth/me)\" = 401"]

ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75.0", "-jar", "/app/app.jar"]
