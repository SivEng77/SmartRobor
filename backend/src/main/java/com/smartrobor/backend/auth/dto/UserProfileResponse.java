package com.smartrobor.backend.auth.dto;

import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import java.time.Instant;
import java.util.UUID;

public record UserProfileResponse(
        UUID id,
        String email,
        String fullName,
        String phone,
        boolean phoneVerified,
        UserRole role,
        AccountStatus accountStatus,
        String languagePreference,
        Instant createdAt
) {

    /** Backwards-compatible constructor defaulting phoneVerified to false. */
    public UserProfileResponse(
            UUID id,
            String email,
            String fullName,
            String phone,
            UserRole role,
            AccountStatus accountStatus,
            String languagePreference,
            Instant createdAt
    ) {
        this(id, email, fullName, phone, false, role, accountStatus, languagePreference, createdAt);
    }

    public static UserProfileResponse from(User user) {
        return new UserProfileResponse(
                user.getId(),
                user.getEmail(),
                user.getFullName(),
                user.getPhone(),
                user.isPhoneVerified(),
                user.getRole(),
                user.getAccountStatus(),
                user.getLanguagePreference(),
                user.getCreatedAt()
        );
    }
}
