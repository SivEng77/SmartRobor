package com.smartrobor.backend.planning.project.validation;

import jakarta.validation.Constraint;
import jakarta.validation.Payload;
import java.lang.annotation.Documented;
import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

/**
 * Cross-field validation for CreateProjectRequest aligned with FST-06 FR-02 and WBS 1.2.2.
 */
@Documented
@Constraint(validatedBy = CreateProjectRequestValidator.class)
@Target(ElementType.TYPE)
@Retention(RetentionPolicy.RUNTIME)
public @interface ValidCreateProjectRequest {

    String message() default "Invalid business project creation request";

    Class<?>[] groups() default {};

    Class<? extends Payload>[] payload() default {};
}
