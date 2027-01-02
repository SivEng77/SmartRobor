package com.smartrobor.backend.security;

import com.nimbusds.jose.jwk.source.ImmutableSecret;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import javax.crypto.SecretKey;
import javax.crypto.spec.SecretKeySpec;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.core.convert.converter.Converter;
import org.springframework.security.oauth2.core.DelegatingOAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2Error;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidatorResult;
import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.oauth2.jwt.JwsHeader;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtClaimsSet;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtEncoder;
import org.springframework.security.oauth2.jwt.JwtEncoderParameters;
import org.springframework.security.oauth2.jwt.JwtException;
import org.springframework.security.oauth2.jwt.JwtIssuerValidator;
import org.springframework.security.oauth2.jwt.JwtTimestampValidator;
import org.springframework.security.oauth2.jwt.MappedJwtClaimSetConverter;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.security.oauth2.jwt.NimbusJwtEncoder;
import org.springframework.stereotype.Service;

@Service
public class JwtService {

    public record VerifiedToken(UUID userId, long tokenVersion) {
    }

    private static final int MIN_HS256_SECRET_BYTES = 32;
    private static final OAuth2Error INVALID_CLAIMS_ERROR = new OAuth2Error(
            "invalid_token",
            "Token is missing required claims or contains malformed values",
            null
    );

    private final JwtProperties properties;
    private final String issuer;
    private final Clock clock;
    private final JwtEncoder jwtEncoder;
    private final JwtDecoder jwtDecoder;

    @Autowired
    public JwtService(JwtProperties properties) {
        this(properties, Clock.systemUTC());
    }

    // Package-private constructor allows deterministic expiration tests without sleeping.
    JwtService(JwtProperties properties, Clock clock) {
        this.properties = properties;
        this.clock = clock;

        String rawSecret = properties != null ? properties.getSecret() : null;
        if (rawSecret == null || rawSecret.isBlank()) {
            throw new IllegalStateException(
                    "JWT_SECRET (app.jwt.secret) must be configured externally and cannot be blank"
            );
        }

        byte[] keyBytes = rawSecret.getBytes(StandardCharsets.UTF_8);
        // HS256 requires a 256-bit (32-byte) minimum key to prevent weak HMAC signatures.
        if (keyBytes.length < MIN_HS256_SECRET_BYTES) {
            throw new IllegalStateException(
                    "JWT_SECRET (app.jwt.secret) must be at least 32 UTF-8 bytes for HS256"
            );
        }

        String configuredIssuer = properties.getIssuer();
        if (configuredIssuer == null || configuredIssuer.isBlank()) {
            throw new IllegalStateException("app.jwt.issuer must not be blank");
        }
        this.issuer = configuredIssuer.trim();

        if (properties.getExpirationMs() <= 0) {
            throw new IllegalStateException("app.jwt.expiration-ms must be greater than zero");
        }

        SecretKey secretKey = new SecretKeySpec(keyBytes, "HmacSHA256");
        this.jwtEncoder = new NimbusJwtEncoder(new ImmutableSecret<>(secretKey));

        NimbusJwtDecoder decoder = NimbusJwtDecoder.withSecretKey(secretKey)
                .macAlgorithm(MacAlgorithm.HS256)
                .build();

        // Reject missing 'iat' or 'exp' on raw claims before Spring's Jwt.Builder synthesizes a default 'iat'.
        Converter<Map<String, Object>, Map<String, Object>> defaultClaimConverter =
                MappedJwtClaimSetConverter.withDefaults(Collections.emptyMap());
        decoder.setClaimSetConverter(rawClaims -> {
            if (rawClaims.get("iat") == null || rawClaims.get("exp") == null) {
                throw new JwtException("Token is missing required iat or exp claim");
            }
            return defaultClaimConverter.convert(rawClaims);
        });

        // Enforce zero clock skew because this service is both the token issuer and verifier.
        JwtTimestampValidator timestampValidator = new JwtTimestampValidator(Duration.ZERO);
        timestampValidator.setClock(this.clock);

        OAuth2TokenValidator<Jwt> validator = new DelegatingOAuth2TokenValidator<>(List.of(
                new JwtIssuerValidator(this.issuer),
                timestampValidator,
                this::validateRequiredClaims
        ));
        decoder.setJwtValidator(validator);
        this.jwtDecoder = decoder;
    }

    public String generateToken(User user) {
        boolean hasEmail = user != null && user.getEmail() != null && !user.getEmail().isBlank();
        boolean hasPhone = user != null && user.getPhone() != null && !user.getPhone().isBlank();
        if (user == null || user.getId() == null || user.getRole() == null || (!hasEmail && !hasPhone)) {
            throw new IllegalArgumentException("User id, role, and email or phone are required to issue a JWT");
        }

        Instant now = Instant.now(clock);
        Instant expiresAt = now.plusMillis(properties.getExpirationMs());

        JwtClaimsSet.Builder claimsBuilder = JwtClaimsSet.builder()
                .issuer(issuer)
                .issuedAt(now)
                .expiresAt(expiresAt)
                .subject(user.getId().toString())
                .claim("role", user.getRole().name())
                .claim("ver", user.getTokenVersion());
        // Include whichever verified contact identifiers exist so phone-only accounts get valid JWTs.
        if (hasEmail) {
            claimsBuilder.claim("email", user.getEmail());
        }
        if (hasPhone) {
            claimsBuilder.claim("phone", user.getPhone());
        }

        JwsHeader header = JwsHeader.with(MacAlgorithm.HS256).build();
        return jwtEncoder.encode(JwtEncoderParameters.from(header, claimsBuilder.build())).getTokenValue();
    }

    /** Parses and verifies HS256 JWT, returning subject UUID and token version. */
    public Optional<VerifiedToken> extractTokenClaims(String token) {
        if (token == null || token.isBlank()) {
            return Optional.empty();
        }
        try {
            Jwt jwt = jwtDecoder.decode(token);
            Long tokenVersion = parseTokenVersion(jwt.getClaim("ver"));
            if (tokenVersion == null) {
                return Optional.empty();
            }
            return Optional.of(new VerifiedToken(UUID.fromString(jwt.getSubject()), tokenVersion));
        } catch (JwtException | IllegalArgumentException ex) {
            return Optional.empty();
        }
    }

    public Optional<UUID> extractUserId(String token) {
        return extractTokenClaims(token).map(VerifiedToken::userId);
    }

    public long getExpirationMs() {
        return properties.getExpirationMs();
    }

    public String getIssuer() {
        return issuer;
    }

    /**
     * Spring's default timestamp validator skips null exp/iat claims and Jwt.getIssuedAt()
     * synthesizes a timestamp when 'iat' is absent, so verify raw claim presence explicitly.
     */
    private OAuth2TokenValidatorResult validateRequiredClaims(Jwt jwt) {
        if (!jwt.hasClaim("iat") || jwt.getIssuedAt() == null
                || !jwt.hasClaim("exp") || jwt.getExpiresAt() == null) {
            return OAuth2TokenValidatorResult.failure(INVALID_CLAIMS_ERROR);
        }

        String subject = jwt.getSubject();
        if (subject == null || subject.isBlank()) {
            return OAuth2TokenValidatorResult.failure(INVALID_CLAIMS_ERROR);
        }
        try {
            UUID.fromString(subject);
        } catch (IllegalArgumentException ex) {
            return OAuth2TokenValidatorResult.failure(INVALID_CLAIMS_ERROR);
        }

        String email = jwt.getClaimAsString("email");
        String phone = jwt.getClaimAsString("phone");
        String role = jwt.getClaimAsString("role");
        boolean hasEmail = email != null && !email.isBlank();
        boolean hasPhone = phone != null && !phone.isBlank();
        if ((!hasEmail && !hasPhone) || role == null || role.isBlank()) {
            return OAuth2TokenValidatorResult.failure(INVALID_CLAIMS_ERROR);
        }
        try {
            UserRole.valueOf(role);
        } catch (IllegalArgumentException ex) {
            return OAuth2TokenValidatorResult.failure(INVALID_CLAIMS_ERROR);
        }

        if (parseTokenVersion(jwt.getClaim("ver")) == null) {
            return OAuth2TokenValidatorResult.failure(INVALID_CLAIMS_ERROR);
        }

        return OAuth2TokenValidatorResult.success();
    }

    // Reject missing, negative, non-numeric, or fractional credential versions.
    private Long parseTokenVersion(Object rawVersion) {
        if (rawVersion instanceof Long l) {
            return l >= 0L ? l : null;
        }
        if (rawVersion instanceof Integer i) {
            return i >= 0 ? i.longValue() : null;
        }
        if (rawVersion instanceof Short s) {
            return s >= 0 ? s.longValue() : null;
        }
        if (rawVersion instanceof Byte b) {
            return b >= 0 ? b.longValue() : null;
        }
        if (rawVersion instanceof java.math.BigInteger bi) {
            if (bi.signum() < 0) return null;
            try {
                return bi.longValueExact();
            } catch (ArithmeticException ex) {
                return null;
            }
        }
        if (rawVersion instanceof Number n && !(rawVersion instanceof Double) && !(rawVersion instanceof Float)) {
            long val = n.longValue();
            return val >= 0L ? val : null;
        }
        return null;
    }
}
