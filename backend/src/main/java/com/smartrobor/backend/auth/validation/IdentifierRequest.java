package com.smartrobor.backend.auth.validation;

/** Common accessor contract for auth DTOs that accept either email or phone. */
public interface IdentifierRequest {

    String email();

    String phone();
}
