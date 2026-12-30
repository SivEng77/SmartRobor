package com.smartrobor.backend.ai.repository;

import com.smartrobor.backend.ai.model.AiRiskAssessment;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface AiRiskAssessmentRepository extends JpaRepository<AiRiskAssessment, UUID> {

    List<AiRiskAssessment> findAllByUserIdOrderByCreatedAtDesc(UUID userId);

    List<AiRiskAssessment> findAllByUserIdAndProjectIdOrderByCreatedAtDesc(UUID userId, UUID projectId);

    Optional<AiRiskAssessment> findByIdAndUserId(UUID id, UUID userId);
}
