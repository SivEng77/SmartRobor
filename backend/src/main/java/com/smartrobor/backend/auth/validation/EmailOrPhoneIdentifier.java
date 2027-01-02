package com.smartrobor.backend.auth.validation;

import jakarta.validation.Constraint;
import jakarta.validation.Payload;
import java.lang.annotation.Documented;
import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

/** Validates that a request supplies either a valid email or a valid Cambodian phone number. */
@Documented
@Constraint(validatedBy = EmailOrPhoneIdentifierValidator.class)
@Target(ElementType.TYPE)
@Retention(RetentionPolicy.RUNTIME)
public @interface EmailOrPhoneIdentifier {

    String message() default "Provide either a valid email or a valid Cambodian phone number";

    Class<?>[] groups() default {};

    Class<? extends Payload>[] payload() default {};
}
