package com.smartrobor.backend.planning.project.validation;

import com.smartrobor.backend.planning.project.dto.CreateProjectRequest;
import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.model.ProjectStatus;
import jakarta.validation.ConstraintValidator;
import jakarta.validation.ConstraintValidatorContext;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Validates conditional and cross-field rules on CreateProjectRequest without short-circuiting
 * so clients receive all relevant fieldErrors in a single HTTP 400 response.
 */
public class CreateProjectRequestValidator implements ConstraintValidator<ValidCreateProjectRequest, CreateProjectRequest> {

    @Override
    public boolean isValid(CreateProjectRequest request, ConstraintValidatorContext context) {
        if (request == null) {
            return true;
        }

        Map<String, String> errors = new LinkedHashMap<>();

        // Bridge Hibernate Validator's @NotBlank (which uses trim()) with Java isBlank()
        // so Unicode-only whitespace (e.g., U+2003 EM SPACE) is also rejected on title/province.
        if (request.title() != null && !request.title().trim().isEmpty() && request.title().isBlank()) {
            errors.put("title", "Project title is required");
        }
        if (request.province() != null && !request.province().trim().isEmpty() && request.province().isBlank()) {
            errors.put("province", "Province is required");
        }

        if (request.entryMode() == EntryMode.NEW) {
            // FST-06 WBS 1.2.2: New businesses must provide capital (0 allowed), skills, and goals on creation.
            if (request.budgetAmount() == null) {
                errors.put("budgetAmount", "Budget amount is required for new business projects");
            }
            if (request.skills() == null || request.skills().isBlank()) {
                errors.put("skills", "Skills are required for new business projects");
            }
            if (request.goals() == null || request.goals().isBlank()) {
                errors.put("goals", "Goals are required for new business projects");
            }
        } else {
            // Existing businesses may omit optional planning fields, but blank strings are rejected.
            if (request.skills() != null && request.skills().isBlank()) {
                errors.put("skills", "Skills cannot be blank");
            }
            if (request.goals() != null && request.goals().isBlank()) {
                errors.put("goals", "Goals cannot be blank");
            }
        }

        Double lat = request.latitude();
        Double lon = request.longitude();
        if (lat != null && lon == null) {
            errors.put("longitude", "Longitude is required when latitude is provided");
        } else if (lon != null && lat == null) {
            errors.put("latitude", "Latitude is required when longitude is provided");
        }
        if (lat != null && !Double.isFinite(lat)) {
            errors.put("latitude", "Latitude must be a valid finite number");
        }
        if (lon != null && !Double.isFinite(lon)) {
            errors.put("longitude", "Longitude must be a valid finite number");
        }

        if (request.entryMode() != null) {
            ProjectStatus effectiveStatus = request.status() != null
                    ? request.status()
                    : (request.entryMode() == EntryMode.EXISTING ? ProjectStatus.OPERATING : ProjectStatus.DRAFT);
            if (effectiveStatus == ProjectStatus.OPERATING && request.openedOn() == null) {
                errors.put("openedOn", "openedOn date is required when project status is OPERATING");
            }
        }

        if (errors.isEmpty()) {
            return true;
        }

        context.disableDefaultConstraintViolation();
        for (Map.Entry<String, String> entry : errors.entrySet()) {
            context.buildConstraintViolationWithTemplate(entry.getValue())
                    .addPropertyNode(entry.getKey())
                    .addConstraintViolation();
        }
        return false;
    }
}
