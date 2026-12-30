package com.smartrobor.backend.ai.repository;

import com.smartrobor.backend.ai.model.AiUserFeedback;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface AiUserFeedbackRepository extends JpaRepository<AiUserFeedback, UUID> {

    List<AiUserFeedback> findAllByUserIdOrderByCreatedAtDesc(UUID userId);
}
