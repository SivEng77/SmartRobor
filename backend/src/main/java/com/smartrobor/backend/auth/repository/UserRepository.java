package com.smartrobor.backend.auth.repository;

import com.smartrobor.backend.auth.model.AccountStatus;
import com.smartrobor.backend.auth.model.User;
import com.smartrobor.backend.auth.model.UserRole;
import jakarta.persistence.LockModeType;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface UserRepository extends JpaRepository<User, UUID> {

    // Matches the case-insensitive unique index idx_users_email_lower.
    Optional<User> findByEmailIgnoreCase(String email);

    // Matches the partial unique index uq_users_verified_phone.
    Optional<User> findByPhoneAndPhoneVerifiedAtIsNotNull(String phone);

    boolean existsByPhoneAndPhoneVerifiedAtIsNotNull(String phone);

    // Row lock serializing password resets with admin user updates.
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select u from User u where u.id = :id")
    Optional<User> findByIdForUpdate(@Param("id") UUID id);

    boolean existsByEmailIgnoreCase(String email);

    long countByRoleAndAccountStatus(UserRole role, AccountStatus accountStatus);
}
