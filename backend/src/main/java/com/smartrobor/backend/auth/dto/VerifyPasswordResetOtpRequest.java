package com.smartrobor.backend.auth.dto;

import com.smartrobor.backend.auth.validation.EmailOrPhoneIdentifier;
import com.smartrobor.backend.auth.validation.IdentifierRequest;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

@EmailOrPhoneIdentifier
public record VerifyPasswordResetOtpRequest(
        @NotBlank(message = "Reset ID is required")
        @Size(max = 64, message = "Reset ID must not exceed 64 characters")
        String resetId,

        @Email(message = "Email must be valid")
        @Size(max = 255, message = "Email must not exceed 255 characters")
        String email,

        @Size(max = 30, message = "Phone must not exceed 30 characters")
        String phone,

        @NotBlank(message = "Verification code is required")
        @Pattern(regexp = "^\\d{6}$", message = "Verification code must be 6 digits")
        String otpCode
) implements IdentifierRequest {

    /** Backwards-compatible email verify constructor. */
    public VerifyPasswordResetOtpRequest(String resetId, String email, String otpCode) {
        this(resetId, email, null, otpCode);
    }
}
