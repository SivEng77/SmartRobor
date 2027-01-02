package com.smartrobor.backend.auth.dto;

import com.smartrobor.backend.auth.model.OtpChannel;
import com.smartrobor.backend.auth.model.UserRole;
import com.smartrobor.backend.auth.validation.MaxUtf8Bytes;
import com.smartrobor.backend.auth.validation.PasswordPolicy;
import com.smartrobor.backend.auth.validation.ValidRegisterContact;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

@ValidRegisterContact
public record RegisterRequest(
        @Email(message = "Email must be valid")
        @Size(max = 255, message = "Email must not exceed 255 characters")
        String email,

        @NotBlank(message = "Password is required")
        @Size(min = PasswordPolicy.MIN_CHARACTERS, message = "Password must be at least 8 characters")
        // Enforce BCrypt's 72 UTF-8 byte ceiling (not character count) so Khmer/Unicode inputs never fail with 500.
        @MaxUtf8Bytes(max = PasswordPolicy.MAX_UTF8_BYTES, message = "Password must not exceed 72 UTF-8 bytes")
        String password,

        @NotBlank(message = "Full name is required")
        @Size(max = 150, message = "Full name must not exceed 150 characters")
        String fullName,

        @Size(max = 30, message = "Phone must not exceed 30 characters")
        String phone,

        UserRole role,

        @Pattern(regexp = "^(km|en)$", message = "Language preference must be 'km' or 'en'")
        String languagePreference,

        OtpChannel verificationChannel
) {

    /** Backwards-compatible constructor defaulting verificationChannel to EMAIL. */
    public RegisterRequest(
            String email,
            String password,
            String fullName,
            String phone,
            UserRole role,
            String languagePreference
    ) {
        this(email, password, fullName, phone, role, languagePreference, OtpChannel.EMAIL);
    }
}
