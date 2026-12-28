package com.smartrobor.backend.planning.idea.repository;

import com.smartrobor.backend.planning.idea.model.AiBusinessIdea;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface AiBusinessIdeaRepository extends JpaRepository<AiBusinessIdea, UUID> {

    // Tie-break by id descending so batch-created ideas with identical timestamps keep deterministic order.
    List<AiBusinessIdea> findAllByProjectIdOrderByCreatedAtDescIdDesc(UUID projectId);

    // financial_scenarios.idea_id uses ON DELETE SET NULL, so check explicitly to avoid silently unlinking history.
    @Query(value = "SELECT EXISTS (SELECT 1 FROM public.financial_scenarios WHERE idea_id = :ideaId)", nativeQuery = true)
    boolean isReferencedByFinancialScenarios(@Param("ideaId") UUID ideaId);
}
