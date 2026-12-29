package com.smartrobor.backend.support;

import java.net.URI;
import java.net.URISyntaxException;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * Validates optional external PostGIS integration test database overrides before any JDBC
 * connection, schema initialization, or test mutation can occur.
 *
 * Safeguard policy:
 * - Default mode (all three env vars unset/blank) uses a disposable Testcontainers PostGIS container.
 * - External mode requires explicit URL, username, and password targeting an approved loopback host
 *   and an explicitly named isolated test database, rejecting Supabase, remote hosts, multi-host
 *   failover URLs, ordinary dev/prod database names, and unsafe JDBC connection parameter overrides.
 * - Error messages never echo raw credentials or full sensitive JDBC URLs.
 */
public final class IsolatedTestDatabaseValidator {

    private static final String JDBC_POSTGRES_PREFIX = "jdbc:postgresql://";

    private static final Set<String> APPROVED_LOOPBACK_HOSTS = Set.of(
            "localhost",
            "127.0.0.1",
            "[::1]",
            "::1"
    );

    private static final Set<String> FORBIDDEN_EXACT_DB_NAMES = Set.of(
            "postgres",
            "template0",
            "template1",
            "smartrobor",
            "defaultdb",
            "main",
            "app"
    );

    private static final Set<String> FORBIDDEN_DB_TOKENS = Set.of(
            "prod",
            "production",
            "staging",
            "stage",
            "live",
            "supabase",
            "dev",
            "development"
    );

    private static final Set<String> ALLOWED_SSL_MODES = Set.of("disable", "allow", "prefer", "require");

    private static final Pattern SAFE_DB_NAME = Pattern.compile("^[a-zA-Z0-9_]+$");
    private static final Pattern SAFE_SCHEMA_LIST = Pattern.compile("^[a-zA-Z_][a-zA-Z0-9_]*(,[a-zA-Z_][a-zA-Z0-9_]*)*$");
    private static final Pattern SAFE_APP_NAME = Pattern.compile("^[a-zA-Z0-9._-]{1,64}$");
    private static final Pattern SAFE_PARAM_KEY_FOR_ERROR = Pattern.compile("^[a-zA-Z0-9_.-]{1,40}$");

    private IsolatedTestDatabaseValidator() {
    }

    public record ValidatedExternalTestDb(String jdbcUrl, String username, String password) {
    }

    /**
     * Resolves and validates external integration test database settings.
     *
     * @return empty when no external override is configured (signaling Testcontainers default),
     *         or a strictly validated external local loopback test database configuration.
     */
    public static Optional<ValidatedExternalTestDb> resolveAndValidate(
            String rawUrl,
            String rawUsername,
            String rawPassword
    ) {
        boolean hasUrl = hasText(rawUrl);
        boolean hasUsername = hasText(rawUsername);
        boolean hasPassword = hasText(rawPassword);

        if (!hasUrl && !hasUsername && !hasPassword) {
            return Optional.empty();
        }

        // Fail fast on partial overrides instead of falling back to defaults or application.properties.
        if (!hasUrl || !hasUsername || !hasPassword) {
            throw new IllegalStateException(
                    "External integration test database override is incomplete: "
                            + "SMARTROBOR_TEST_DB_URL, SMARTROBOR_TEST_DB_USERNAME, and "
                            + "SMARTROBOR_TEST_DB_PASSWORD must all be non-blank when overriding Testcontainers"
            );
        }

        String trimmedUrl = rawUrl.trim();
        validateJdbcUrl(trimmedUrl);

        return Optional.of(new ValidatedExternalTestDb(
                trimmedUrl,
                rawUsername.trim(),
                rawPassword
        ));
    }

    static void validateJdbcUrl(String url) {
        if (containsUnsafeCharacters(url)) {
            throw new IllegalStateException(
                    "SMARTROBOR_TEST_DB_URL rejected: URL contains whitespace, control characters, backslashes, or fragments"
            );
        }

        if (!url.startsWith(JDBC_POSTGRES_PREFIX)) {
            throw new IllegalStateException(
                    "SMARTROBOR_TEST_DB_URL rejected: URL must use the 'jdbc:postgresql://' protocol"
            );
        }

        String postgresUriPart = url.substring("jdbc:".length());
        URI uri;
        try {
            uri = new URI(postgresUriPart);
        } catch (URISyntaxException ex) {
            throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: malformed PostgreSQL JDBC URL");
        }

        if (!"postgresql".equals(uri.getScheme())) {
            throw new IllegalStateException(
                    "SMARTROBOR_TEST_DB_URL rejected: URL must use the 'jdbc:postgresql://' protocol"
            );
        }

        String rawAuthority = uri.getRawAuthority();
        if (rawAuthority == null || rawAuthority.isBlank()) {
            throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: missing database host");
        }

        // Reject embedded credentials in the JDBC URL; credentials must be passed via dedicated env vars.
        if (uri.getRawUserInfo() != null || rawAuthority.contains("@")) {
            throw new IllegalStateException(
                    "SMARTROBOR_TEST_DB_URL rejected: embedded credentials in JDBC URL are not allowed"
            );
        }

        // Reject PostgreSQL multi-host failover/load-balanced JDBC URLs that could reach a secondary remote host.
        if (rawAuthority.contains(",")) {
            throw new IllegalStateException(
                    "SMARTROBOR_TEST_DB_URL rejected: multi-host JDBC URLs are not allowed for integration tests"
            );
        }

        String lowerAuthority = rawAuthority.toLowerCase(Locale.ROOT);
        if (lowerAuthority.contains("supabase.co") || lowerAuthority.contains("supabase.com")) {
            throw new IllegalStateException(
                    "SMARTROBOR_TEST_DB_URL rejected: shared Supabase databases cannot be targeted by integration tests"
            );
        }

        String host = uri.getHost();
        if (host == null || host.isBlank()) {
            throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: ambiguous or invalid database authority");
        }

        String normalizedHost = host.toLowerCase(Locale.ROOT);
        if (!APPROVED_LOOPBACK_HOSTS.contains(normalizedHost)) {
            throw new IllegalStateException(
                    "SMARTROBOR_TEST_DB_URL rejected: only approved local loopback hosts "
                            + "(localhost, 127.0.0.1, or ::1) are allowed"
            );
        }

        // Confirm authority contains only the verified single loopback host and an optional valid TCP port.
        validateExactAuthorityFormat(rawAuthority, host, uri.getPort());

        validateDatabasePath(uri.getRawPath());
        validateQueryParameters(uri.getRawQuery());
    }

    private static void validateExactAuthorityFormat(String rawAuthority, String host, int port) {
        if (rawAuthority.contains("%")) {
            throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: percent-encoded host authority is not allowed");
        }
        if (port == -1) {
            if (!rawAuthority.equalsIgnoreCase(host)) {
                throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: invalid or empty port specification");
            }
            return;
        }
        if (port < 1 || port > 65_535) {
            throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: port must be between 1 and 65535");
        }
        String expectedAuthority = host + ":" + port;
        if (!rawAuthority.equalsIgnoreCase(expectedAuthority)) {
            throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: ambiguous host:port authority format");
        }
    }

    private static void validateDatabasePath(String rawPath) {
        if (rawPath == null || !rawPath.startsWith("/") || rawPath.length() < 2) {
            throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: missing database name");
        }
        if (rawPath.indexOf('/', 1) != -1 || rawPath.contains("%")) {
            throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: invalid or multi-segment database path");
        }

        String dbName = rawPath.substring(1);
        if (!SAFE_DB_NAME.matcher(dbName).matches()) {
            throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: database name contains unsupported characters");
        }

        String lowerDb = dbName.toLowerCase(Locale.ROOT);
        if (FORBIDDEN_EXACT_DB_NAMES.contains(lowerDb)) {
            throw new IllegalStateException(
                    "SMARTROBOR_TEST_DB_URL rejected: ordinary development or system database names cannot be used for tests"
            );
        }

        List<String> tokens = List.of(lowerDb.split("_"));
        for (String token : tokens) {
            if (FORBIDDEN_DB_TOKENS.contains(token)) {
                throw new IllegalStateException(
                        "SMARTROBOR_TEST_DB_URL rejected: database name suggests a non-test environment"
                );
            }
        }
        // Also catch concatenated names like 'smartroborprod' or 'supabase123'.
        if (lowerDb.contains("prod") || lowerDb.contains("staging") || lowerDb.contains("supabase")) {
            throw new IllegalStateException(
                    "SMARTROBOR_TEST_DB_URL rejected: database name suggests a non-test environment"
            );
        }

        if (!tokens.contains("test")) {
            throw new IllegalStateException(
                    "SMARTROBOR_TEST_DB_URL rejected: database name must explicitly identify a test database "
                            + "(for example, 'smartrobor_test')"
            );
        }
    }

    private static void validateQueryParameters(String rawQuery) {
        if (rawQuery == null) {
            return;
        }
        if (rawQuery.isEmpty()) {
            throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: empty query string is not allowed");
        }

        // Strict allowlist prevents PostgreSQL JDBC driver overrides such as socketFactory, service,
        // pgpassfile, host, port, dbname, user, password, or targetServerType from hijacking the target.
        Set<String> seenKeys = new HashSet<>();
        String[] pairs = rawQuery.split("&", -1);
        for (String pair : pairs) {
            int eq = pair.indexOf('=');
            if (eq <= 0 || eq == pair.length() - 1 || pair.indexOf('=', eq + 1) != -1) {
                throw new IllegalStateException("SMARTROBOR_TEST_DB_URL rejected: malformed JDBC query parameter");
            }
            String key = pair.substring(0, eq);
            String value = pair.substring(eq + 1);
            if (key.contains("%") || value.contains("%")) {
                throw new IllegalStateException(
                        "SMARTROBOR_TEST_DB_URL rejected: percent-encoded JDBC query parameters are not allowed"
                );
            }

            String lowerKey = key.toLowerCase(Locale.ROOT);
            if (!seenKeys.add(lowerKey)) {
                throw new IllegalStateException(
                        "SMARTROBOR_TEST_DB_URL rejected: duplicate JDBC query parameter '" + safeKeyLabel(key) + "'"
                );
            }

            switch (lowerKey) {
                case "sslmode" -> {
                    if (!ALLOWED_SSL_MODES.contains(value.toLowerCase(Locale.ROOT))) {
                        throw new IllegalStateException(
                                "SMARTROBOR_TEST_DB_URL rejected: unsupported sslmode value for local test database"
                        );
                    }
                }
                case "currentschema" -> {
                    if (!SAFE_SCHEMA_LIST.matcher(value).matches()) {
                        throw new IllegalStateException(
                                "SMARTROBOR_TEST_DB_URL rejected: invalid currentSchema query parameter"
                        );
                    }
                }
                case "connecttimeout", "sockettimeout" -> validateTimeoutSeconds(lowerKey, value);
                case "applicationname" -> {
                    if (!SAFE_APP_NAME.matcher(value).matches()) {
                        throw new IllegalStateException(
                                "SMARTROBOR_TEST_DB_URL rejected: invalid ApplicationName query parameter"
                        );
                    }
                }
                case "rewritebatchedinserts" -> {
                    if (!"true".equalsIgnoreCase(value) && !"false".equalsIgnoreCase(value)) {
                        throw new IllegalStateException(
                                "SMARTROBOR_TEST_DB_URL rejected: reWriteBatchedInserts must be true or false"
                        );
                    }
                }
                default -> throw new IllegalStateException(
                        "SMARTROBOR_TEST_DB_URL rejected: unsupported or unsafe JDBC query parameter '"
                                + safeKeyLabel(key) + "'"
                );
            }
        }
    }

    private static void validateTimeoutSeconds(String key, String rawValue) {
        try {
            int seconds = Integer.parseInt(rawValue);
            if (seconds < 1 || seconds > 300) {
                throw new IllegalStateException(
                        "SMARTROBOR_TEST_DB_URL rejected: " + key + " must be between 1 and 300 seconds"
                );
            }
        } catch (NumberFormatException ex) {
            throw new IllegalStateException(
                    "SMARTROBOR_TEST_DB_URL rejected: " + key + " must be a positive integer"
            );
        }
    }

    private static boolean containsUnsafeCharacters(String value) {
        for (int i = 0; i < value.length(); i++) {
            char c = value.charAt(i);
            if (Character.isWhitespace(c) || c < 32 || c == 127 || c == '\\' || c == '#') {
                return true;
            }
        }
        return false;
    }

    private static String safeKeyLabel(String key) {
        return SAFE_PARAM_KEY_FOR_ERROR.matcher(key).matches() ? key : "<invalid>";
    }

    private static boolean hasText(String value) {
        return value != null && !value.isBlank();
    }
}
