package com.smartrobor.backend.ai.repository;

import com.smartrobor.backend.ai.model.AiChatMessage;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface AiChatMessageRepository extends JpaRepository<AiChatMessage, UUID> {

    List<AiChatMessage> findAllByConversationIdOrderByCreatedAtAsc(UUID conversationId);

    Optional<AiChatMessage> findByConversationIdAndRequestKeyAndRole(
            UUID conversationId,
            UUID requestKey,
            String role
    );
}
