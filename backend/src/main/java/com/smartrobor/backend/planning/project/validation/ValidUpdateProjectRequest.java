package com.smartrobor.backend.planning.project.validation;

import jakarta.validation.Constraint;
import jakarta.validation.Payload;
import java.lang.annotation.Documented;
import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

/**
 * Cross-field and non-blank partial-update validation for UpdateProjectRequest.
 */
@Documented
@Constraint(validatedBy = UpdateProjectRequestValidator.class)
@Target(ElementType.TYPE)
@Retention(RetentionPolicy.RUNTIME)
public @interface ValidUpdateProjectRequest {

    String message() default "Invalid business project update request";

    Class<?>[] groups() default {};

    Class<? extends Payload>[] payload() default {};
}
