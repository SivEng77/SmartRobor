package com.smartrobor.backend.auth.dto;

import com.smartrobor.backend.auth.validation.EmailOrPhoneIdentifier;
import com.smartrobor.backend.auth.validation.IdentifierRequest;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

@EmailOrPhoneIdentifier
public record RequestPasswordResetOtpRequest(
        @Email(message = "Email must be valid")
        @Size(max = 255, message = "Email must not exceed 255 characters")
        String email,

        @Size(max = 30, message = "Phone must not exceed 30 characters")
        String phone,

        @Pattern(regexp = "^(km|en)$", message = "Language preference must be 'km' or 'en'")
        String languagePreference
) implements IdentifierRequest {

    /** Backwards-compatible email password-reset constructor. */
    public RequestPasswordResetOtpRequest(String email, String languagePreference) {
        this(email, null, languagePreference);
    }
}
