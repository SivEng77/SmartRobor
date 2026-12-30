package com.smartrobor.backend.ai.dto;

import com.smartrobor.backend.ai.model.AiUserFeedback;
import java.time.Instant;
import java.util.UUID;

public record AiUserFeedbackResponse(
        UUID id,
        UUID userId,
        String targetType,
        UUID targetId,
        Integer rating,
        Boolean helpful,
        String comment,
        String aiVersion,
        String feedbackScope,
        Instant createdAt
) {
    public static AiUserFeedbackResponse from(AiUserFeedback entity) {
        return new AiUserFeedbackResponse(
                entity.getId(),
                entity.getUserId(),
                entity.getTargetType(),
                entity.getTargetId(),
                entity.getRating(),
                entity.getHelpful(),
                entity.getComment(),
                entity.getAiVersion(),
                entity.getFeedbackScope(),
                entity.getCreatedAt()
        );
    }
}
