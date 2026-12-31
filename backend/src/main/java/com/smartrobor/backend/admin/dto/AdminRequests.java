package com.smartrobor.backend.admin.dto;

import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.UserRole;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.UUID;

public final class AdminRequests {

    private AdminRequests() {
    }

    public record CreateUserRequest(
            @NotBlank @Size(max = 150) String fullName,
            @NotBlank @Email @Size(max = 255) String email,
            @Size(max = 30) String phone,
            @NotBlank @Size(min = 8, max = 72) String password,
            @NotNull UserRole role,
            @Size(max = 5) String languagePreference
    ) {
    }

    public record UpdateUserRequest(
            @NotBlank @Size(max = 150) String fullName,
            @Size(max = 30) String phone,
            UserRole role,
            @Size(max = 5) String languagePreference
    ) {
    }

    public record UpdateUserStatusRequest(
            @NotNull AccountStatus accountStatus
    ) {
    }

    public record ModerationDecisionRequest(
            @NotBlank String decision,
            @Size(max = 1000) String moderationNote
    ) {
    }

    public record UpsertBenchmarkRequest(
            @NotNull UUID categoryId,
            @NotBlank @Size(max = 200) String itemName,
            @NotBlank @Size(max = 30) String benchmarkType,
            @NotBlank @Size(max = 100) String province,
            @NotNull @DecimalMin("0.00") BigDecimal minCostUsd,
            @NotNull @DecimalMin("0.00") BigDecimal maxCostUsd,
            @NotBlank @Size(max = 40) String unitLabel,
            @NotBlank @Size(max = 200) String sourceOrg,
            @NotNull LocalDate lastVerifiedAt
    ) {
    }

    public record UpsertCategoryRequest(
            UUID parentId,
            @NotBlank @Size(max = 120) String nameKm,
            @NotBlank @Size(max = 120) String nameEn,
            @NotBlank @Size(max = 20) String listingType,
            Boolean isActive
    ) {
    }

    public record UpdateAdminProfileRequest(
            @NotBlank @Size(max = 150) String fullName,
            @Size(max = 30) String phone,
            @NotBlank @Size(max = 5) String languagePreference
    ) {
    }

    public record ChangePasswordRequest(
            @NotBlank String currentPassword,
            @NotBlank @Size(min = 8, max = 72) String newPassword
    ) {
    }
}
