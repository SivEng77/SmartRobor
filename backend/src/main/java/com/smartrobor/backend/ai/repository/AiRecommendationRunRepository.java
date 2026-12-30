package com.smartrobor.backend.ai.repository;

import com.smartrobor.backend.ai.model.AiRecommendationRun;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface AiRecommendationRunRepository extends JpaRepository<AiRecommendationRun, UUID> {

    List<AiRecommendationRun> findAllByUserIdOrderByCreatedAtDesc(UUID userId);

    List<AiRecommendationRun> findAllByUserIdAndProjectIdOrderByCreatedAtDesc(UUID userId, UUID projectId);

    Optional<AiRecommendationRun> findByIdAndUserId(UUID id, UUID userId);

    Optional<AiRecommendationRun> findByUserIdAndRequestKey(UUID userId, UUID requestKey);
}
