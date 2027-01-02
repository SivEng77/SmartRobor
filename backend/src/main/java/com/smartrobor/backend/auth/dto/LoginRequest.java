package com.smartrobor.backend.auth.dto;

import com.smartrobor.backend.auth.validation.EmailOrPhoneIdentifier;
import com.smartrobor.backend.auth.validation.IdentifierRequest;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

@EmailOrPhoneIdentifier
public record LoginRequest(
        @Email(message = "Email must be valid")
        @Size(max = 255, message = "Email must not exceed 255 characters")
        String email,

        @Size(max = 30, message = "Phone must not exceed 30 characters")
        String phone,

        // Oversized (>72 UTF-8 byte) passwords are rejected uniformly as invalid credentials in AuthService
        // before reaching BCrypt, avoiding 500 errors and preventing account existence leaks.
        @NotBlank(message = "Password is required")
        String password
) implements IdentifierRequest {

    /** Backwards-compatible email login constructor. */
    public LoginRequest(String email, String password) {
        this(email, null, password);
    }
}
