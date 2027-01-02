package com.smartrobor.backend.support;

import java.util.Optional;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.DockerImageName;
import org.testcontainers.utility.MountableFile;

/**
 * Shared base class for real PostgreSQL + PostGIS integration tests.
 * Uses a disposable Testcontainers PostGIS 16 instance by default, or an explicitly configured
 * and strictly validated isolated local loopback PostGIS test database (SMARTROBOR_TEST_DB_*).
 * Never targets shared Supabase, remote hosts, or ordinary development databases.
 */
@ActiveProfiles("test")
public abstract class AbstractPostgisIntegrationTest {

    private static final DockerImageName POSTGIS_IMAGE = DockerImageName
            .parse("postgis/postgis:16-3.4")
            .asCompatibleSubstituteFor("postgres");

    private static volatile PostgreSQLContainer postgisContainer;

    @DynamicPropertySource
    static void registerIsolatedPostgisProperties(DynamicPropertyRegistry registry) {
        // Validate any external test database override BEFORE datasource creation or DB mutation,
        // and never fall back to application.properties or backend/.env datasource settings.
        Optional<IsolatedTestDatabaseValidator.ValidatedExternalTestDb> externalDb =
                IsolatedTestDatabaseValidator.resolveAndValidate(
                        System.getenv("SMARTROBOR_TEST_DB_URL"),
                        System.getenv("SMARTROBOR_TEST_DB_USERNAME"),
                        System.getenv("SMARTROBOR_TEST_DB_PASSWORD")
                );

        if (externalDb.isPresent()) {
            IsolatedTestDatabaseValidator.ValidatedExternalTestDb validated = externalDb.get();
            registry.add("spring.datasource.url", validated::jdbcUrl);
            registry.add("spring.datasource.username", validated::username);
            registry.add("spring.datasource.password", validated::password);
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
                                MountableFile.forClasspathResource("db/migration/V2__v8_ai_integration_tables.sql"),
                                "/fixtures/V2__v8_ai_integration_tables.sql"
                        )
                        .withCopyFileToContainer(
                                MountableFile.forClasspathResource("db/migration/V3__registration_email_otp.sql"),
                                "/fixtures/V3__registration_email_otp.sql"
                        )
                        .withCopyFileToContainer(
                                MountableFile.forClasspathResource("db/migration/V4__password_reset_otps.sql"),
                                "/fixtures/V4__password_reset_otps.sql"
                        )
                        .withCopyFileToContainer(
                                MountableFile.forClasspathResource("db/migration/V5__phone_otp_plasgate.sql"),
                                "/fixtures/V5__phone_otp_plasgate.sql"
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
