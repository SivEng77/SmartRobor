package com.smartrobor.backend.auth.validation;

import jakarta.validation.ConstraintValidator;
import jakarta.validation.ConstraintValidatorContext;

/**
 * Enforces that exactly one of {@code email} or {@code phone} is provided.
 * Missing both attaches the violation to {@code email} so existing email-only
 * tests and field-error consumers keep working unchanged.
 */
public class EmailOrPhoneIdentifierValidator implements ConstraintValidator<EmailOrPhoneIdentifier, IdentifierRequest> {

    @Override
    public boolean isValid(IdentifierRequest request, ConstraintValidatorContext context) {
        if (request == null) {
            return true;
        }

        boolean hasEmail = request.email() != null && !request.email().isBlank();
        boolean hasPhone = request.phone() != null && !request.phone().isBlank();

        if (!hasEmail && !hasPhone) {
            addFieldViolation(context, "email", "Email or phone number is required");
            return false;
        }

        if (hasEmail && hasPhone) {
            addFieldViolation(context, "phone", "Provide either email or phone number, not both");
            return false;
        }

        if (hasPhone && !PhoneNumberNormalizer.isValid(request.phone())) {
            addFieldViolation(context, "phone", "Enter a valid Cambodian phone number");
            return false;
        }

        return true;
    }

    private void addFieldViolation(ConstraintValidatorContext context, String field, String message) {
        context.disableDefaultConstraintViolation();
        context.buildConstraintViolationWithTemplate(message)
                .addPropertyNode(field)
                .addConstraintViolation();
    }
}
