package com.smartrobor.backend.auth.repository;

import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface UserRepository extends JpaRepository<User, UUID> {

    // Matches the case-insensitive unique index idx_users_email_lower.
    Optional<User> findByEmailIgnoreCase(String email);

    boolean existsByEmailIgnoreCase(String email);

    long countByRoleAndAccountStatus(UserRole role, AccountStatus accountStatus);
}
