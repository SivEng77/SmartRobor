package com.smartrobor.backend.planning.project.repository;

import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import java.util.regex.Pattern;

/**
 * Executes PostGIS spatial queries with dynamic schema qualification so functions and types
 * resolve reliably whether PostGIS is installed in 'extensions' (Supabase) or 'public'.
 */
public class BusinessProjectRepositoryImpl implements BusinessProjectRepositoryCustom {

    private static final Pattern SAFE_SCHEMA_NAME = Pattern.compile("^[a-zA-Z_][a-zA-Z0-9_]*$");

    // Hardcoded whitelist of downstream project tables whose history must not be silently wiped on delete.
    private static final List<String> PROTECTED_PROJECT_TABLES = List.of(
            "financial_entries",
            "ai_reports",
            "quotations",
            "financial_scenarios",
            "project_tasks"
    );

    @PersistenceContext
    private EntityManager entityManager;

    private volatile String cachedPostgisSchema;

    @Override
    public int updateLocationPoint(UUID projectId, double latitude, double longitude) {
        String schema = resolvePostgisSchema();
        // PostGIS ST_MakePoint expects (longitude, latitude) in SRID 4326 (WGS 84).
        String sql = "UPDATE public.business_projects "
                + "SET location_point = " + schema + ".ST_SetSRID("
                + schema + ".ST_MakePoint(:longitude, :latitude), 4326)::" + schema + ".geography "
                + "WHERE id = :projectId";

        return entityManager.createNativeQuery(sql)
                .setParameter("projectId", projectId)
                .setParameter("latitude", latitude)
                .setParameter("longitude", longitude)
                .executeUpdate();
    }

    @Override
    public int clearLocationPoint(UUID projectId) {
        String sql = "UPDATE public.business_projects SET location_point = NULL WHERE id = :projectId";
        return entityManager.createNativeQuery(sql)
                .setParameter("projectId", projectId)
                .executeUpdate();
    }

    @Override
    public Optional<ProjectCoordinatesProjection> findCoordinatesByProjectId(UUID projectId) {
        String schema = resolvePostgisSchema();
        String sql = "SELECT id, "
                + schema + ".ST_Y(location_point::" + schema + ".geometry) AS latitude, "
                + schema + ".ST_X(location_point::" + schema + ".geometry) AS longitude "
                + "FROM public.business_projects "
                + "WHERE id = :projectId AND location_point IS NOT NULL";

        @SuppressWarnings("unchecked")
        List<Object[]> rows = entityManager.createNativeQuery(sql)
                .setParameter("projectId", projectId)
                .getResultList();

        if (rows.isEmpty()) {
            return Optional.empty();
        }
        return Optional.of(toProjection(rows.get(0)));
    }

    @Override
    public List<ProjectCoordinatesProjection> findCoordinatesByEntrepreneurId(UUID entrepreneurId) {
        String schema = resolvePostgisSchema();
        String sql = "SELECT id, "
                + schema + ".ST_Y(location_point::" + schema + ".geometry) AS latitude, "
                + schema + ".ST_X(location_point::" + schema + ".geometry) AS longitude "
                + "FROM public.business_projects "
                + "WHERE entrepreneur_id = :entrepreneurId AND location_point IS NOT NULL";

        @SuppressWarnings("unchecked")
        List<Object[]> rows = entityManager.createNativeQuery(sql)
                .setParameter("entrepreneurId", entrepreneurId)
                .getResultList();

        return rows.stream().map(this::toProjection).toList();
    }

    @Override
    public boolean lockProjectRowForUpdate(UUID projectId) {
        // Explicit PostgreSQL FOR UPDATE (not Hibernate's default FOR NO KEY UPDATE) is required
        // because child FK inserts take FOR KEY SHARE, which conflicts with FOR UPDATE but not FOR NO KEY UPDATE.
        List<?> locked = entityManager
                .createNativeQuery("SELECT id FROM public.business_projects WHERE id = :projectId FOR UPDATE")
                .setParameter("projectId", projectId)
                .getResultList();
        return !locked.isEmpty();
    }

    @Override
    public boolean lockOwnedProjectRowForUpdate(UUID projectId, UUID entrepreneurId) {
        // The entrepreneur_id predicate filters out non-owned rows before PostgreSQL acquires FOR UPDATE,
        // so a non-owner can never hold or wait on a lock for another owner's project.
        List<?> locked = entityManager
                .createNativeQuery("SELECT id FROM public.business_projects "
                        + "WHERE id = :projectId AND entrepreneur_id = :entrepreneurId FOR UPDATE")
                .setParameter("projectId", projectId)
                .setParameter("entrepreneurId", entrepreneurId)
                .getResultList();
        return !locked.isEmpty();
    }

    @Override
    public boolean hasProtectedDependentRecords(UUID projectId) {
        // Check each approved downstream table only if it exists in the target database so Sprint 1
        // remains compatible with both full 14-table schemas and minimal Sprint 1 schemas.
        for (String tableName : PROTECTED_PROJECT_TABLES) {
            Boolean tableExists = (Boolean) entityManager
                    .createNativeQuery("SELECT to_regclass(:qualifiedTable) IS NOT NULL")
                    .setParameter("qualifiedTable", "public." + tableName)
                    .getSingleResult();
            if (Boolean.TRUE.equals(tableExists)) {
                Boolean hasRows = (Boolean) entityManager
                        .createNativeQuery("SELECT EXISTS (SELECT 1 FROM public." + tableName + " WHERE project_id = :projectId)")
                        .setParameter("projectId", projectId)
                        .getSingleResult();
                if (Boolean.TRUE.equals(hasRows)) {
                    return true;
                }
            }
        }
        return false;
    }

    private String resolvePostgisSchema() {
        String schema = this.cachedPostgisSchema;
        if (schema != null) {
            return schema;
        }

        @SuppressWarnings("unchecked")
        List<Object> results = entityManager.createNativeQuery(
                        "SELECT n.nspname "
                                + "FROM pg_extension e "
                                + "JOIN pg_namespace n ON n.oid = e.extnamespace "
                                + "WHERE e.extname = 'postgis'"
                )
                .getResultList();

        if (results.isEmpty() || results.get(0) == null) {
            throw new IllegalStateException(
                    "PostGIS extension is not installed in the configured PostgreSQL database"
            );
        }

        String resolved = results.get(0).toString();
        if (!SAFE_SCHEMA_NAME.matcher(resolved).matches()) {
            throw new IllegalStateException("Unsupported PostGIS schema identifier: " + resolved);
        }

        this.cachedPostgisSchema = resolved;
        return resolved;
    }

    private ProjectCoordinatesProjection toProjection(Object[] row) {
        UUID id = row[0] instanceof UUID uuid ? uuid : UUID.fromString(row[0].toString());
        Double latitude = row[1] != null ? ((Number) row[1]).doubleValue() : null;
        Double longitude = row[2] != null ? ((Number) row[2]).doubleValue() : null;
        return new SimpleProjectCoordinates(id, latitude, longitude);
    }

    private record SimpleProjectCoordinates(UUID id, Double latitude, Double longitude)
            implements ProjectCoordinatesProjection {
        @Override
        public UUID getId() {
            return id;
        }

        @Override
        public Double getLatitude() {
            return latitude;
        }

        @Override
        public Double getLongitude() {
            return longitude;
        }
    }
}
