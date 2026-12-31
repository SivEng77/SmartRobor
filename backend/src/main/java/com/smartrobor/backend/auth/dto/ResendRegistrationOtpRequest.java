package com.smartrobor.backend.auth.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record ResendRegistrationOtpRequest(
        @NotBlank(message = "Registration ID is required")
        @Size(max = 64, message = "Registration ID must not exceed 64 characters")
        String registrationId,

        @NotBlank(message = "Email is required")
        @Email(message = "Email must be valid")
        @Size(max = 255, message = "Email must not exceed 255 characters")
        String email
) {
}
