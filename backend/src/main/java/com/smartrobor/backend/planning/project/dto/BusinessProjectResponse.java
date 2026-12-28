package com.smartrobor.backend.planning.project.dto;

import com.smartrobor.backend.planning.project.model.BusinessProject;
import com.smartrobor.backend.planning.project.model.EntryMode;
import com.smartrobor.backend.planning.project.model.ProjectStatus;
import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

public record BusinessProjectResponse(
        UUID id,
        UUID entrepreneurId,
        UUID selectedIdeaId,
        String title,
        BigDecimal budgetAmount,
        String currency,
        String province,
        Double latitude,
        Double longitude,
        String skills,
        String goals,
        ProjectStatus status,
        EntryMode entryMode,
        LocalDate openedOn,
        Instant createdAt
) {
    public static BusinessProjectResponse from(BusinessProject project, Double latitude, Double longitude) {
        return new BusinessProjectResponse(
                project.getId(),
                project.getEntrepreneurId(),
                project.getSelectedIdeaId(),
                project.getTitle(),
                project.getBudgetAmount(),
                project.getCurrency(),
                project.getProvince(),
                latitude,
                longitude,
                project.getSkills(),
                project.getGoals(),
                project.getStatus(),
                project.getEntryMode(),
                project.getOpenedOn(),
                project.getCreatedAt()
        );
    }
}
