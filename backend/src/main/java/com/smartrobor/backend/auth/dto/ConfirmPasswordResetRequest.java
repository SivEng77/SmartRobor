package com.smartrobor.backend.auth.dto;

import com.smartrobor.backend.auth.validation.EmailOrPhoneIdentifier;
import com.smartrobor.backend.auth.validation.IdentifierRequest;
import com.smartrobor.backend.auth.validation.MaxUtf8Bytes;
import com.smartrobor.backend.auth.validation.PasswordPolicy;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

@EmailOrPhoneIdentifier
public record ConfirmPasswordResetRequest(
        @NotBlank(message = "Reset ID is required")
        @Size(max = 64, message = "Reset ID must not exceed 64 characters")
        String resetId,

        @Email(message = "Email must be valid")
        @Size(max = 255, message = "Email must not exceed 255 characters")
        String email,

        @Size(max = 30, message = "Phone must not exceed 30 characters")
        String phone,

        @NotBlank(message = "Reset token is required")
        @Size(max = 128, message = "Reset token must not exceed 128 characters")
        String resetToken,

        @NotBlank(message = "New password is required")
        @Size(min = PasswordPolicy.MIN_CHARACTERS, message = "Password must be at least 8 characters")
        @MaxUtf8Bytes(max = PasswordPolicy.MAX_UTF8_BYTES, message = "Password must not exceed 72 UTF-8 bytes")
        String newPassword
) implements IdentifierRequest {

    /** Backwards-compatible email confirm constructor. */
    public ConfirmPasswordResetRequest(String resetId, String email, String resetToken, String newPassword) {
        this(resetId, email, null, resetToken, newPassword);
    }
}
