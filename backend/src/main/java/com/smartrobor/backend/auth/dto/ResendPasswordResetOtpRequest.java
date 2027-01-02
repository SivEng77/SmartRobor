package com.smartrobor.backend.auth.dto;

import com.smartrobor.backend.auth.validation.EmailOrPhoneIdentifier;
import com.smartrobor.backend.auth.validation.IdentifierRequest;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

@EmailOrPhoneIdentifier
public record ResendPasswordResetOtpRequest(
        @NotBlank(message = "Reset ID is required")
        @Size(max = 64, message = "Reset ID must not exceed 64 characters")
        String resetId,

        @Email(message = "Email must be valid")
        @Size(max = 255, message = "Email must not exceed 255 characters")
        String email,

        @Size(max = 30, message = "Phone must not exceed 30 characters")
        String phone
) implements IdentifierRequest {

    /** Backwards-compatible email resend constructor. */
    public ResendPasswordResetOtpRequest(String resetId, String email) {
        this(resetId, email, null);
    }
}
