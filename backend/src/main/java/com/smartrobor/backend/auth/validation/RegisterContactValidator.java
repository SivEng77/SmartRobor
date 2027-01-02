package com.smartrobor.backend.auth.validation;

import com.smartrobor.backend.auth.dto.RegisterRequest;
import com.smartrobor.backend.auth.model.OtpChannel;
import jakarta.validation.ConstraintValidator;
import jakarta.validation.ConstraintValidatorContext;

/**
 * Enforces email/phone requirements for {@link RegisterRequest} while preserving
 * compatibility with legacy requests supplying both email and optional phone.
 */
public class RegisterContactValidator implements ConstraintValidator<ValidRegisterContact, RegisterRequest> {

    @Override
    public boolean isValid(RegisterRequest request, ConstraintValidatorContext context) {
        if (request == null) {
            return true;
        }

        boolean hasEmail = request.email() != null && !request.email().isBlank();
        boolean hasPhone = request.phone() != null && !request.phone().isBlank();
        OtpChannel channel = request.verificationChannel();

        if (!hasEmail && !hasPhone) {
            // Attach to "email" so existing email-only validation tests receive the violation there.
            addFieldViolation(context, "email", "Email or phone number is required");
            return false;
        }

        if (channel == OtpChannel.EMAIL && !hasEmail) {
            addFieldViolation(context, "email", "Email is required for email verification");
            return false;
        }

        if (channel == OtpChannel.SMS) {
            boolean valid = true;
            context.disableDefaultConstraintViolation();
            // Reject mixed email + SMS signup so SMS verification can never bind an unverified email.
            if (hasEmail) {
                context.buildConstraintViolationWithTemplate(
                                "Email cannot be included when registering with SMS verification")
                        .addPropertyNode("email")
                        .addConstraintViolation();
                valid = false;
            }
            if (!hasPhone) {
                context.buildConstraintViolationWithTemplate("Phone number is required for SMS verification")
                        .addPropertyNode("phone")
                        .addConstraintViolation();
                valid = false;
            } else if (!PhoneNumberNormalizer.isValid(request.phone())) {
                context.buildConstraintViolationWithTemplate("Enter a valid Cambodian phone number")
                        .addPropertyNode("phone")
                        .addConstraintViolation();
                valid = false;
            }
            return valid;
        }

        // Validate Cambodian phone format for phone-only signup when verificationChannel is omitted.
        if (hasPhone && !hasEmail && !PhoneNumberNormalizer.isValid(request.phone())) {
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
