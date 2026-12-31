package com.smartrobor.backend.planning.project.dto;

import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.model.ProjectStatus;
import com.smartrobor.backend.planning.project.validation.ValidCreateProjectRequest;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Digits;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDate;

@ValidCreateProjectRequest
public record CreateProjectRequest(
        @NotBlank(message = "Project title is required")
        @Size(max = 200, message = "Title must not exceed 200 characters")
        String title,

        @NotNull(message = "Entry mode is required (NEW or EXISTING)")
        EntryMode entryMode,

        @NotBlank(message = "Province is required")
        @Size(max = 100, message = "Province must not exceed 100 characters")
        String province,

        @DecimalMin(value = "0.00", message = "Budget amount must be non-negative")
        @Digits(integer = 12, fraction = 2, message = "Budget amount supports up to 12 integer digits and 2 decimals")
        BigDecimal budgetAmount,

        String skills,

        String goals,

        // Optional on creation; defaults to DRAFT for NEW and OPERATING for EXISTING.
        ProjectStatus status,

        // Required whenever the resulting project status is OPERATING (chk_business_projects_opened_on).
        LocalDate openedOn,

        @DecimalMin(value = "-90.0", message = "Latitude must be between -90 and 90")
        @DecimalMax(value = "90.0", message = "Latitude must be between -90 and 90")
        Double latitude,

        @DecimalMin(value = "-180.0", message = "Longitude must be between -180 and 180")
        @DecimalMax(value = "180.0", message = "Longitude must be between -180 and 180")
        Double longitude
) {
}
