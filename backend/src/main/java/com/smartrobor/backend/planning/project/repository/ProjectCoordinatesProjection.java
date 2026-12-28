package com.smartrobor.backend.planning.project.repository;

import java.util.UUID;

public interface ProjectCoordinatesProjection {
    UUID getId();

    Double getLatitude();

    Double getLongitude();
}
