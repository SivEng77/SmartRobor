package com.smartrobor.backend.auth.validation;

import jakarta.validation.Constraint;
import jakarta.validation.Payload;
import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

/**
 * Validates registration contact details so users can sign up with either an email
 * address or a Cambodian phone number according to the requested OTP channel.
 */
@Target(ElementType.TYPE)
@Retention(RetentionPolicy.RUNTIME)
@Constraint(validatedBy = RegisterContactValidator.class)
public @interface ValidRegisterContact {

    String message() default "Email or phone number is required";

    Class<?>[] groups() default {};

    Class<? extends Payload>[] payload() default {};
}
