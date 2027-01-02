package com.smartrobor.backend.auth.dto;

import com.smartrobor.backend.auth.validation.EmailOrPhoneIdentifier;
import com.smartrobor.backend.auth.validation.IdentifierRequest;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

@EmailOrPhoneIdentifier
public record VerifyRegistrationOtpRequest(
        @NotBlank(message = "Registration ID is required")
        @Size(max = 64, message = "Registration ID must not exceed 64 characters")
        String registrationId,

        @Email(message = "Email must be valid")
        @Size(max = 255, message = "Email must not exceed 255 characters")
        String email,

        @Size(max = 30, message = "Phone must not exceed 30 characters")
        String phone,

        @NotBlank(message = "Verification code is required")
        @Pattern(regexp = "^\\d{6}$", message = "Verification code must be 6 digits")
        String otpCode
) implements IdentifierRequest {

    /** Backwards-compatible constructor for email registration OTP verification. */
    public VerifyRegistrationOtpRequest(String registrationId, String email, String otpCode) {
        this(registrationId, email, null, otpCode);
    }
}
