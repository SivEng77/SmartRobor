package com.smartrobor.backend.planning.project.repository;

import com.smartrobor.backend.planning.project.model.BusinessProject;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface BusinessProjectRepository
        extends JpaRepository<BusinessProject, UUID>, BusinessProjectRepositoryCustom {

    List<BusinessProject> findAllByEntrepreneurIdOrderByCreatedAtDesc(UUID entrepreneurId);
}
