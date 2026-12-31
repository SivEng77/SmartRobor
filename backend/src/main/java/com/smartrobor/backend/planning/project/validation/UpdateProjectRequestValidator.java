package com.smartrobor.backend.planning.project.validation;

import com.smartrobor.backend.planning.project.dto.UpdateProjectRequest;
import jakarta.validation.ConstraintValidator;
import jakarta.validation.ConstraintValidatorContext;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Validates partial PATCH rules on UpdateProjectRequest: omitted (null) fields stay untouched,
 * while explicitly supplied strings cannot be blank and location flags cannot conflict.
 */
public class UpdateProjectRequestValidator implements ConstraintValidator<ValidUpdateProjectRequest, UpdateProjectRequest> {

    @Override
    public boolean isValid(UpdateProjectRequest request, ConstraintValidatorContext context) {
        if (request == null) {
            return true;
        }

        Map<String, String> errors = new LinkedHashMap<>();

        if (request.title() != null && request.title().isBlank()) {
            errors.put("title", "Project title cannot be blank");
        }
        if (request.province() != null && request.province().isBlank()) {
            errors.put("province", "Province cannot be blank");
        }
        // Reject blank strings instead of erasing existing persisted skills or goals on partial PATCH.
        if (request.skills() != null && request.skills().isBlank()) {
            errors.put("skills", "Skills cannot be blank");
        }
        if (request.goals() != null && request.goals().isBlank()) {
            errors.put("goals", "Goals cannot be blank");
        }

        Double lat = request.latitude();
        Double lon = request.longitude();
        if (Boolean.TRUE.equals(request.clearLocation()) && (lat != null || lon != null)) {
            errors.put("clearLocation", "Cannot set coordinates and clearLocation=true in the same request");
        }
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
