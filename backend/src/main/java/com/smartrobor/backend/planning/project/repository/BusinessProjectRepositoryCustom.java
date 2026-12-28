package com.smartrobor.backend.planning.project.repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Custom repository operations for PostGIS geography coordinates and protected dependent-record checks.
 */
public interface BusinessProjectRepositoryCustom {

    int updateLocationPoint(UUID projectId, double latitude, double longitude);

    int clearLocationPoint(UUID projectId);

    Optional<ProjectCoordinatesProjection> findCoordinatesByProjectId(UUID projectId);

    List<ProjectCoordinatesProjection> findCoordinatesByEntrepreneurId(UUID entrepreneurId);

    boolean lockProjectRowForUpdate(UUID projectId);

    boolean hasProtectedDependentRecords(UUID projectId);
}
