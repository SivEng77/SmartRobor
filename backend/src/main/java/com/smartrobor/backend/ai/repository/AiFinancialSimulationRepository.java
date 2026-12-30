package com.smartrobor.backend.ai.repository;

import com.smartrobor.backend.ai.model.AiFinancialSimulation;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface AiFinancialSimulationRepository extends JpaRepository<AiFinancialSimulation, UUID> {

    List<AiFinancialSimulation> findAllByUserIdOrderByCreatedAtDesc(UUID userId);

    List<AiFinancialSimulation> findAllByUserIdAndProjectIdOrderByCreatedAtDesc(UUID userId, UUID projectId);

    Optional<AiFinancialSimulation> findByIdAndUserId(UUID id, UUID userId);

    Optional<AiFinancialSimulation> findByUserIdAndRequestKey(UUID userId, UUID requestKey);
}
