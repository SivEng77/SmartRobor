package com.smartrobor.backend.auth.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record LoginRequest(
        @NotBlank(message = "Email is required")
        @Email(message = "Email must be valid")
        @Size(max = 255, message = "Email must not exceed 255 characters")
        String email,

        // Oversized (>72 UTF-8 byte) passwords are rejected uniformly as invalid credentials in AuthService
        // before reaching BCrypt, avoiding 500 errors and preventing account existence leaks.
        @NotBlank(message = "Password is required")
        String password
) {
}
