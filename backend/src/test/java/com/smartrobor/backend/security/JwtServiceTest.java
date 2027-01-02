package com.smartrobor.backend.security;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.nimbusds.jose.JOSEException;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.MACSigner;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.SignedJWT;
import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.Date;
import java.util.Properties;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.core.io.ClassPathResource;

class JwtServiceTest {

    private static final String VALID_SECRET = "test-smartrobor-secret-key-with-at-least-32-bytes";
    private static final String OTHER_SECRET = "another-different-secret-key-with-at-least-32-bytes";
    private static final Instant BASE_TIME = Instant.parse("2026-12-28T10:00:00Z");

    @Test
    void generateAndExtractUserIdWorksForValidToken() {
        JwtService jwtService = new JwtService(validProperties(60_000L), Clock.fixed(BASE_TIME, ZoneOffset.UTC));
        User user = buildUser(UUID.randomUUID(), UserRole.ENTREPRENEUR);
        user.setTokenVersion(3L);

        String token = jwtService.generateToken(user);

        assertThat(jwtService.extractTokenClaims(token))
                .contains(new JwtService.VerifiedToken(user.getId(), 3L));
        assertThat(jwtService.extractUserId(token)).contains(user.getId());
        assertThat(jwtService.extractTokenClaims(token + "tampered")).isEmpty();
        assertThat(jwtService.extractUserId("not-a-jwt")).isEmpty();
        assertThat(jwtService.extractUserId("")).isEmpty();
        assertThat(jwtService.extractUserId(null)).isEmpty();
    }

    @Test
    void generateAndExtractWorksForPhoneOnlyUserAndRejectsMissingBothEmailAndPhone() {
        JwtService jwtService = new JwtService(validProperties(60_000L), Clock.fixed(BASE_TIME, ZoneOffset.UTC));
        User phoneOnlyUser = new User();
        phoneOnlyUser.setId(UUID.randomUUID());
        phoneOnlyUser.setEmail(null);
        phoneOnlyUser.setPhone("85512345678");
        phoneOnlyUser.setPhoneVerifiedAt(BASE_TIME);
        phoneOnlyUser.setRole(UserRole.ENTREPRENEUR);
        phoneOnlyUser.setAccountStatus(AccountStatus.ACTIVE);
        phoneOnlyUser.setTokenVersion(1L);

        String token = jwtService.generateToken(phoneOnlyUser);
        assertThat(jwtService.extractTokenClaims(token))
                .contains(new JwtService.VerifiedToken(phoneOnlyUser.getId(), 1L));

        String missingBoth = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(phoneOnlyUser.getId().toString())
                .claim("role", "ENTREPRENEUR")
                .claim("ver", 1L)
                .build());
        assertThat(jwtService.extractTokenClaims(missingBoth)).isEmpty();
    }

    @Test
    void rejectsExpiredToken() {
        JwtService issuerService = new JwtService(validProperties(60_000L), Clock.fixed(BASE_TIME, ZoneOffset.UTC));
        JwtService laterVerifier = new JwtService(
                validProperties(60_000L),
                Clock.fixed(BASE_TIME.plusSeconds(61), ZoneOffset.UTC)
        );

        String token = issuerService.generateToken(buildUser(UUID.randomUUID(), UserRole.ENTREPRENEUR));

        assertThat(laterVerifier.extractUserId(token)).isEmpty();
    }

    @Test
    void rejectsTokenSignedWithDifferentSecret() {
        JwtService verifier = new JwtService(validProperties(60_000L), Clock.fixed(BASE_TIME, ZoneOffset.UTC));
        String wrongSigToken = signRawJwt(OTHER_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(UUID.randomUUID().toString())
                .claim("email", "owner@smartrobor.test")
                .claim("role", "ENTREPRENEUR")
                .build());

        assertThat(verifier.extractUserId(wrongSigToken)).isEmpty();
    }

    @Test
    void rejectsInvalidIssuerInvalidSubjectAndMissingRequiredClaims() {
        JwtService verifier = new JwtService(validProperties(60_000L), Clock.fixed(BASE_TIME, ZoneOffset.UTC));
        String validSubject = UUID.randomUUID().toString();

        // Wrong issuer
        String wrongIssuer = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("other-service")
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(validSubject)
                .claim("email", "owner@smartrobor.test")
                .claim("role", "ENTREPRENEUR")
                .claim("ver", 0L)
                .build());
        assertThat(verifier.extractUserId(wrongIssuer)).isEmpty();

        // Missing issuer
        String missingIssuer = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(validSubject)
                .claim("email", "owner@smartrobor.test")
                .claim("role", "ENTREPRENEUR")
                .claim("ver", 0L)
                .build());
        assertThat(verifier.extractUserId(missingIssuer)).isEmpty();

        // Non-UUID subject
        String invalidSubject = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject("not-a-uuid")
                .claim("email", "owner@smartrobor.test")
                .claim("role", "ENTREPRENEUR")
                .claim("ver", 0L)
                .build());
        assertThat(verifier.extractUserId(invalidSubject)).isEmpty();

        // Missing exp claim
        String missingExp = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .issueTime(Date.from(BASE_TIME))
                .subject(validSubject)
                .claim("email", "owner@smartrobor.test")
                .claim("role", "ENTREPRENEUR")
                .claim("ver", 0L)
                .build());
        assertThat(verifier.extractUserId(missingExp)).isEmpty();

        // Missing iat claim (signed directly with Nimbus so iat is genuinely omitted)
        String missingIat = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(validSubject)
                .claim("email", "owner@smartrobor.test")
                .claim("role", "ENTREPRENEUR")
                .claim("ver", 0L)
                .build());
        assertThat(verifier.extractUserId(missingIat)).isEmpty();

        // Missing email claim
        String missingEmail = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(validSubject)
                .claim("role", "ENTREPRENEUR")
                .claim("ver", 0L)
                .build());
        assertThat(verifier.extractUserId(missingEmail)).isEmpty();

        // Missing role claim
        String missingRole = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(validSubject)
                .claim("email", "owner@smartrobor.test")
                .claim("ver", 0L)
                .build());
        assertThat(verifier.extractUserId(missingRole)).isEmpty();

        // Unsupported role claim
        String invalidRole = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(validSubject)
                .claim("email", "owner@smartrobor.test")
                .claim("role", "SUPERADMIN")
                .claim("ver", 0L)
                .build());
        assertThat(verifier.extractUserId(invalidRole)).isEmpty();

        // Missing ver claim
        String missingVer = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(validSubject)
                .claim("email", "owner@smartrobor.test")
                .claim("role", "ENTREPRENEUR")
                .build());
        assertThat(verifier.extractTokenClaims(missingVer)).isEmpty();

        // Negative ver claim
        String negativeVer = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(validSubject)
                .claim("email", "owner@smartrobor.test")
                .claim("role", "ENTREPRENEUR")
                .claim("ver", -1L)
                .build());
        assertThat(verifier.extractTokenClaims(negativeVer)).isEmpty();

        // String ver claim
        String stringVer = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(validSubject)
                .claim("email", "owner@smartrobor.test")
                .claim("role", "ENTREPRENEUR")
                .claim("ver", "0")
                .build());
        assertThat(verifier.extractTokenClaims(stringVer)).isEmpty();

        // Fractional ver claim
        String fractionalVer = signRawJwt(VALID_SECRET, new JWTClaimsSet.Builder()
                .issuer("smartrobor-backend")
                .issueTime(Date.from(BASE_TIME))
                .expirationTime(Date.from(BASE_TIME.plusSeconds(60)))
                .subject(validSubject)
                .claim("email", "owner@smartrobor.test")
                .claim("role", "ENTREPRENEUR")
                .claim("ver", 1.5)
                .build());
        assertThat(verifier.extractTokenClaims(fractionalVer)).isEmpty();
    }

    @Test
    void rejectsMissingBlankAndShortSecretKeys() {
        JwtProperties missing = new JwtProperties();
        missing.setSecret(null);
        assertThatThrownBy(() -> new JwtService(missing))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("JWT_SECRET");

        JwtProperties blank = new JwtProperties();
        blank.setSecret(" ".repeat(40));
        assertThatThrownBy(() -> new JwtService(blank))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("blank");

        JwtProperties shortSecret = new JwtProperties();
        shortSecret.setSecret("too-short-31-bytes-012345678901");
        assertThat(shortSecret.getSecret().getBytes(StandardCharsets.UTF_8)).hasSize(31);
        assertThatThrownBy(() -> new JwtService(shortSecret))
                .isInstanceOf(IllegalStateException.class)
                .hasMessageContaining("32");

        // Exactly 32 UTF-8 bytes must succeed
        JwtProperties exact32 = new JwtProperties();
        exact32.setSecret("exact-32-byte-hs256-secret-key!!");
        assertThat(exact32.getSecret().getBytes(StandardCharsets.UTF_8)).hasSize(32);
        assertThat(new JwtService(exact32)).isNotNull();
    }

    @Test
    void productionApplicationPropertiesHasNoHardcodedJwtFallbackSecret() throws IOException {
        Properties props = new Properties();
        try (var stream = new ClassPathResource("application.properties").getInputStream()) {
            props.load(stream);
        }

        String rawProperty = props.getProperty("app.jwt.secret");
        assertThat(rawProperty).isEqualTo("${JWT_SECRET:}");
    }

    private JwtProperties validProperties(long expirationMs) {
        JwtProperties properties = new JwtProperties();
        properties.setSecret(VALID_SECRET);
        properties.setIssuer("smartrobor-backend");
        properties.setExpirationMs(expirationMs);
        return properties;
    }

    private User buildUser(UUID id, UserRole role) {
        User user = new User();
        user.setId(id);
        user.setEmail("owner@smartrobor.test");
        user.setRole(role);
        user.setAccountStatus(AccountStatus.ACTIVE);
        return user;
    }

    private String signRawJwt(String secret, JWTClaimsSet claims) {
        try {
            SignedJWT jwt = new SignedJWT(new JWSHeader(JWSAlgorithm.HS256), claims);
            jwt.sign(new MACSigner(secret.getBytes(StandardCharsets.UTF_8)));
            return jwt.serialize();
        } catch (JOSEException ex) {
            throw new IllegalStateException("Failed to sign test JWT", ex);
        }
    }
}
