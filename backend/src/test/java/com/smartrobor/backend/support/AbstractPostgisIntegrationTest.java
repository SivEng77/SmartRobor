package com.smartrobor.backend.support;

import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.DockerImageName;
import org.testcontainers.utility.MountableFile;

/**
 * Shared base class for real PostgreSQL + PostGIS integration tests.
 * Uses either an explicitly configured isolated local PostGIS database (SMARTROBOR_TEST_DB_URL)
 * or a disposable Testcontainers PostGIS 16 instance initialized with the reviewed thesis SQL fixture.
 * Never targets the shared Supabase database from backend/.env.
 */
@ActiveProfiles("test")
public abstract class AbstractPostgisIntegrationTest {

    private static final String EXTERNAL_TEST_DB_URL = System.getenv("SMARTROBOR_TEST_DB_URL");
    private static final String EXTERNAL_TEST_DB_USER = System.getenv("SMARTROBOR_TEST_DB_USERNAME");
    private static final String EXTERNAL_TEST_DB_PASS = System.getenv("SMARTROBOR_TEST_DB_PASSWORD");

    private static final DockerImageName POSTGIS_IMAGE = DockerImageName
            .parse("postgis/postgis:16-3.4")
            .asCompatibleSubstituteFor("postgres");

    private static volatile PostgreSQLContainer postgisContainer;

    @DynamicPropertySource
    static void registerIsolatedPostgisProperties(DynamicPropertyRegistry registry) {
        if (EXTERNAL_TEST_DB_URL != null && !EXTERNAL_TEST_DB_URL.isBlank()) {
            // Allow teammates with a local disposable PostGIS database to run integration tests without Docker.
            registry.add("spring.datasource.url", () -> EXTERNAL_TEST_DB_URL);
            registry.add("spring.datasource.username", () -> EXTERNAL_TEST_DB_USER != null ? EXTERNAL_TEST_DB_USER : "postgres");
            registry.add("spring.datasource.password", () -> EXTERNAL_TEST_DB_PASS != null ? EXTERNAL_TEST_DB_PASS : "");
            return;
        }

        PostgreSQLContainer container = getOrStartContainer();
        // Connect to smartrobor_test created by init_test_db.sql where PostGIS lives in the 'extensions' schema.
        String testDbUrl = container.getJdbcUrl().replaceFirst("/[^/?]+(\\?|$)", "/smartrobor_test$1");
        registry.add("spring.datasource.url", () -> testDbUrl);
        registry.add("spring.datasource.username", container::getUsername);
        registry.add("spring.datasource.password", container::getPassword);
    }

    private static PostgreSQLContainer getOrStartContainer() {
        PostgreSQLContainer current = postgisContainer;
        if (current != null && current.isRunning()) {
            return current;
        }
        synchronized (AbstractPostgisIntegrationTest.class) {
            if (postgisContainer == null || !postgisContainer.isRunning()) {
                PostgreSQLContainer container = new PostgreSQLContainer(POSTGIS_IMAGE)
                        .withDatabaseName("postgres")
                        .withUsername("smartrobor_test")
                        .withPassword("smartrobor_test_pass")
                        .withCopyFileToContainer(
                                MountableFile.forClasspathResource("db/migration/V1__initial_smartrobor_schema.sql"),
                                "/fixtures/V1__initial_smartrobor_schema.sql"
                        )
                        .withCopyFileToContainer(
                                MountableFile.forClasspathResource("fixtures/init_test_db.sql"),
                                "/docker-entrypoint-initdb.d/99_smartrobor_init.sql"
                        );
                container.start();
                postgisContainer = container;
            }
            return postgisContainer;
        }
    }
}
