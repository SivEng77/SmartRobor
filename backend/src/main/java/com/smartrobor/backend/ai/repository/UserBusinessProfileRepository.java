package com.smartrobor.backend.ai.repository;

import com.smartrobor.backend.ai.model.UserBusinessProfile;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface UserBusinessProfileRepository extends JpaRepository<UserBusinessProfile, UUID> {

    Optional<UserBusinessProfile> findByUserId(UUID userId);
}
