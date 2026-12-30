package com.smartrobor.backend.support;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

/**
 * Pure unit tests verifying integration test database safeguards without contacting any remote host.
 */
class IsolatedTestDatabaseValidatorTest {

    private static final String TEST_USER = "smartrobor_test_user";
    private static final String TEST_SECRET = "synthetic-local-test-pass-987654";

    @Test
    void returnsEmptyForTestcontainersDefaultWhenNoExternalOverrideConfigured() {
        assertThat(IsolatedTestDatabaseValidator.resolveAndValidate(null, null, null)).isEmpty();
        assertThat(IsolatedTestDatabaseValidator.resolveAndValidate("   ", "", null)).isEmpty();
    }

    @Test
    void acceptsApprovedLocalLoopbackTestDatabases() {
        Optional<IsolatedTestDatabaseValidator.ValidatedExternalTestDb> localhost =
                IsolatedTestDatabaseValidator.resolveAndValidate(
                        "jdbc:postgresql://localhost:5433/smartrobor_test?sslmode=disable&currentSchema=public,extensions",
                        TEST_USER,
                        TEST_SECRET
                );
        assertThat(localhost).isPresent();
        assertThat(localhost.get().jdbcUrl())
                .isEqualTo("jdbc:postgresql://localhost:5433/smartrobor_test?sslmode=disable&currentSchema=public,extensions");
        assertThat(localhost.get().username()).isEqualTo(TEST_USER);

        Optional<IsolatedTestDatabaseValidator.ValidatedExternalTestDb> ipv4 =
                IsolatedTestDatabaseValidator.resolveAndValidate(
                        "jdbc:postgresql://127.0.0.1:5432/test_smartrobor",
                        TEST_USER,
                        TEST_SECRET
                );
        assertThat(ipv4).isPresent();

        Optional<IsolatedTestDatabaseValidator.ValidatedExternalTestDb> ipv6 =
                IsolatedTestDatabaseValidator.resolveAndValidate(
                        "jdbc:postgresql://[::1]:5433/smartrobor_it_test?sslmode=disable&connectTimeout=10&socketTimeout=30&ApplicationName=smartrobor-it&reWriteBatchedInserts=true",
                        TEST_USER,
                        TEST_SECRET
                );
        assertThat(ipv6).isPresent();
    }

    @Test
    void rejectsIncompleteExternalConfigurationAndNeverLeaksCredentials() {
        assertThatThrownBy(() -> IsolatedTestDatabaseValidator.resolveAndValidate(
                "jdbc:postgresql://127.0.0.1:5433/smartrobor_test",
                null,
                TEST_SECRET
        ))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("incomplete")
                .hasMessageNotContaining(TEST_SECRET)
                .hasMessageNotContaining("smartrobor_test");

        assertThatThrownBy(() -> IsolatedTestDatabaseValidator.resolveAndValidate(
                "jdbc:postgresql://127.0.0.1:5433/smartrobor_test",
                TEST_USER,
                "   "
        ))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("incomplete")
                .hasMessageNotContaining(TEST_USER);

        assertThatThrownBy(() -> IsolatedTestDatabaseValidator.resolveAndValidate(
                null,
                TEST_USER,
                TEST_SECRET
        ))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("incomplete")
                .hasMessageNotContaining(TEST_SECRET);
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "jdbc:mysql://localhost:3306/smartrobor_test",
            "jdbc:h2:mem:smartrobor_test",
            "postgresql://localhost:5432/smartrobor_test",
            "jdbc:postgresql:smartrobor_test",
            "jdbc:tc:postgresql:16-3.4:///smartrobor_test"
    })
    void rejectsInvalidJdbcProtocols(String invalidProtocolUrl) {
        assertRejectedWithoutLeakingUrlOrSecret(invalidProtocolUrl);
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "jdbc:postgresql://localhost:5432",
            "jdbc:postgresql://localhost:5432/",
            "jdbc:postgresql://localhost:5432/smartrobor_test/extra",
            "jdbc:postgresql://localhost:/smartrobor_test",
            "jdbc:postgresql://localhost:99999/smartrobor_test",
            "jdbc:postgresql://localhost:5432/smartrobor_test#fragment",
            "jdbc:postgresql://user:pass@localhost:5432/smartrobor_test",
            "jdbc:postgresql://localhost:5432/smartrobor_test?",
            "jdbc:postgresql://localhost:5432/smartrobor test",
            "jdbc:postgresql://localhost:5432\\smartrobor_test"
    })
    void rejectsMalformedAndAmbiguousJdbcUrls(String malformedUrl) {
        assertRejectedWithoutLeakingUrlOrSecret(malformedUrl);
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "jdbc:postgresql://localhost:5433/postgres",
            "jdbc:postgresql://localhost:5433/smartrobor",
            "jdbc:postgresql://localhost:5433/smartrobor_dev",
            "jdbc:postgresql://localhost:5433/development",
            "jdbc:postgresql://localhost:5433/dev_test",
            "jdbc:postgresql://localhost:5433/template0",
            "jdbc:postgresql://localhost:5433/template1",
            "jdbc:postgresql://127.0.0.1:5433/production",
            "jdbc:postgresql://127.0.0.1:5433/smartrobor_prod",
            "jdbc:postgresql://127.0.0.1:5433/prod_test",
            "jdbc:postgresql://127.0.0.1:5433/staging_test",
            "jdbc:postgresql://127.0.0.1:5433/supabase_test",
            "jdbc:postgresql://127.0.0.1:5433/my_custom_db"
    })
    void rejectsOrdinaryDevelopmentSystemAndProductionDatabaseNames(String unsafeDbNameUrl) {
        assertRejectedWithoutLeakingUrlOrSecret(unsafeDbNameUrl);
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "jdbc:postgresql://db.syntheticprojectref.supabase.co:5432/postgres?sslmode=require",
            "jdbc:postgresql://db.syntheticprojectref.supabase.co:5432/smartrobor_test?sslmode=require",
            "jdbc:postgresql://aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres?sslmode=require",
            "jdbc:postgresql://aws-0-ap-southeast-1.pooler.supabase.com:6543/smartrobor_test",
            "jdbc:postgresql://db.example.com:5432/smartrobor_test",
            "jdbc:postgresql://10.0.0.15:5432/smartrobor_test",
            "jdbc:postgresql://192.168.1.25:5432/smartrobor_test",
            "jdbc:postgresql://0.0.0.0:5432/smartrobor_test",
            "jdbc:postgresql://postgis:5432/smartrobor_test"
    })
    void rejectsSupabaseAndRemoteDatabaseHostnames(String remoteHostUrl) {
        assertRejectedWithoutLeakingUrlOrSecret(remoteHostUrl);
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "jdbc:postgresql://localhost:5432,db.synthetic.supabase.co:5432/smartrobor_test",
            "jdbc:postgresql://127.0.0.1:5433,127.0.0.1:5434/smartrobor_test"
    })
    void rejectsMultiHostJdbcUrls(String multiHostUrl) {
        assertRejectedWithoutLeakingUrlOrSecret(multiHostUrl);
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "jdbc:postgresql://localhost:5433/smartrobor_test?socketFactory=com.evil.RedirectSocketFactory",
            "jdbc:postgresql://localhost:5433/smartrobor_test?host=db.synthetic.supabase.co",
            "jdbc:postgresql://localhost:5433/smartrobor_test?dbname=postgres",
            "jdbc:postgresql://localhost:5433/smartrobor_test?user=postgres&password=leaked",
            "jdbc:postgresql://localhost:5433/smartrobor_test?service=shared_supabase",
            "jdbc:postgresql://localhost:5433/smartrobor_test?pgpassfile=/tmp/pgpass",
            "jdbc:postgresql://localhost:5433/smartrobor_test?targetServerType=primary",
            "jdbc:postgresql://localhost:5433/smartrobor_test?sslmode=bogus",
            "jdbc:postgresql://localhost:5433/smartrobor_test?sslmode=disable&sslmode=require",
            "jdbc:postgresql://localhost:5433/smartrobor_test?connectTimeout=0",
            "jdbc:postgresql://localhost:5433/smartrobor_test?sslmode=disable%26host=evil.example",
            "jdbc:postgresql://localhost:5433/smartrobor_test?malformedParamWithoutValue"
    })
    void rejectsUnsafeOrInvalidConnectionParameterOverrides(String unsafeParamUrl) {
        assertRejectedWithoutLeakingUrlOrSecret(unsafeParamUrl);
    }

    private void assertRejectedWithoutLeakingUrlOrSecret(String candidateUrl) {
        assertThatThrownBy(() -> IsolatedTestDatabaseValidator.resolveAndValidate(
                candidateUrl,
                TEST_USER,
                TEST_SECRET
        ))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageNotContaining(candidateUrl)
                .hasMessageNotContaining(TEST_USER)
                .hasMessageNotContaining(TEST_SECRET);
    }
}
