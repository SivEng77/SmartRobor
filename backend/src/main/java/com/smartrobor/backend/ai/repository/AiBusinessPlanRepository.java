package com.smartrobor.backend.ai.repository;

import com.smartrobor.backend.ai.model.AiBusinessPlan;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface AiBusinessPlanRepository extends JpaRepository<AiBusinessPlan, UUID> {

    List<AiBusinessPlan> findAllByUserIdOrderByUpdatedAtDesc(UUID userId);

    List<AiBusinessPlan> findAllByUserIdAndProjectIdOrderByUpdatedAtDesc(UUID userId, UUID projectId);

    Optional<AiBusinessPlan> findByIdAndUserId(UUID id, UUID userId);

    Optional<AiBusinessPlan> findByUserIdAndRequestKey(UUID userId, UUID requestKey);
}
