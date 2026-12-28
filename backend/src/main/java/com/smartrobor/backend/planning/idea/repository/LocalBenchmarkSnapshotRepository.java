package com.smartrobor.backend.planning.idea.repository;

import com.smartrobor.backend.planning.idea.dto.LocalBenchmarkCitation;
import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import java.math.BigDecimal;
import java.sql.Date;
import java.time.LocalDate;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;
import org.springframework.stereotype.Repository;

/**
 * Reads local market benchmarks from PostgreSQL joined with the approved public.product_categories
 * hierarchy so relevance matching relies on real database category relationships rather than
 * province-only filtering or invented keyword mappings.
 */
@Repository
public class LocalBenchmarkSnapshotRepository {

    private static final int MAX_BENCHMARKS_PER_PROVINCE = 200;
    private static final String LINEAGE_DELIMITER = "\u001f";

    @PersistenceContext
    private EntityManager entityManager;

    public List<ProvincialBenchmarkRow> findByProvinceWithCategory(String rawProvince, String canonicalProvince) {
        if ((rawProvince == null || rawProvince.isBlank())
                && (canonicalProvince == null || canonicalProvince.isBlank())) {
            return List.of();
        }

        Boolean benchmarksTableExists = (Boolean) entityManager
                .createNativeQuery("SELECT to_regclass('public.market_benchmarks') IS NOT NULL")
                .getSingleResult();
        if (!Boolean.TRUE.equals(benchmarksTableExists)) {
            return List.of();
        }

        Boolean categoriesTableExists = (Boolean) entityManager
                .createNativeQuery("SELECT to_regclass('public.product_categories') IS NOT NULL")
                .getSingleResult();
        if (!Boolean.TRUE.equals(categoriesTableExists)) {
            return List.of();
        }

        String normalizedRaw = rawProvince != null && !rawProvince.isBlank()
                ? rawProvince.trim()
                : canonicalProvince.trim();
        String normalizedCanonical = canonicalProvince != null && !canonicalProvince.isBlank()
                ? canonicalProvince.trim()
                : normalizedRaw;

        // Traverse the acyclic product_categories tree (protected by trg_prevent_category_cycle)
        // so benchmarks under a child category inherit their active parent category names.
        String sql = "WITH RECURSIVE category_lineage AS ("
                + "  SELECT id, parent_id, name_en, name_km, is_active, "
                + "         ARRAY[name_en::text, name_km::text] AS lineage_names, "
                + "         is_active AS path_active "
                + "  FROM public.product_categories "
                + "  WHERE parent_id IS NULL "
                + "  UNION ALL "
                + "  SELECT c.id, c.parent_id, c.name_en, c.name_km, c.is_active, "
                + "         cl.lineage_names || ARRAY[c.name_en::text, c.name_km::text], "
                + "         (cl.path_active AND c.is_active) AS path_active "
                + "  FROM public.product_categories c "
                + "  JOIN category_lineage cl ON c.parent_id = cl.id "
                + ") "
                + "SELECT mb.id, mb.category_id, cl.name_en, cl.name_km, cl.path_active, "
                + "       array_to_string(cl.lineage_names, chr(31)), "
                + "       mb.benchmark_type, mb.item_name, mb.province, "
                + "       mb.min_cost_usd, mb.max_cost_usd, mb.unit_label, "
                + "       mb.source_org, mb.last_verified_at "
                + "FROM public.market_benchmarks mb "
                + "LEFT JOIN category_lineage cl ON cl.id = mb.category_id "
                + "WHERE lower(trim(mb.province)) = lower(trim(:rawProvince)) "
                + "   OR lower(trim(mb.province)) = lower(trim(:canonicalProvince)) "
                + "ORDER BY mb.last_verified_at DESC, mb.item_name ASC "
                + "LIMIT :limit";

        @SuppressWarnings("unchecked")
        List<Object[]> rows = entityManager.createNativeQuery(sql)
                .setParameter("rawProvince", normalizedRaw)
                .setParameter("canonicalProvince", normalizedCanonical)
                .setParameter("limit", MAX_BENCHMARKS_PER_PROVINCE)
                .getResultList();

        return rows.stream().map(this::toProvincialRow).toList();
    }

    private ProvincialBenchmarkRow toProvincialRow(Object[] row) {
        UUID id = toUuid(row[0]);
        UUID categoryId = toUuid(row[1]);
        String categoryNameEn = row[2] != null ? row[2].toString() : null;
        String categoryNameKm = row[3] != null ? row[3].toString() : null;
        boolean pathActive = Boolean.TRUE.equals(row[4]);
        List<String> lineageNames = parseLineageNames(row[5]);

        LocalBenchmarkCitation citation = new LocalBenchmarkCitation(
                id,
                categoryId,
                categoryNameEn,
                categoryNameKm,
                row[6] != null ? row[6].toString() : null,
                row[7] != null ? row[7].toString() : null,
                row[8] != null ? row[8].toString() : null,
                toBigDecimal(row[9]),
                toBigDecimal(row[10]),
                row[11] != null ? row[11].toString() : null,
                row[12] != null ? row[12].toString() : null,
                toLocalDate(row[13])
        );
        return new ProvincialBenchmarkRow(citation, pathActive, lineageNames);
    }

    private List<String> parseLineageNames(Object raw) {
        if (raw == null) {
            return List.of();
        }
        String joined = raw.toString();
        if (joined.isBlank()) {
            return List.of();
        }
        return Arrays.stream(joined.split(LINEAGE_DELIMITER))
                .map(String::trim)
                .filter(name -> !name.isEmpty())
                .distinct()
                .toList();
    }

    private UUID toUuid(Object val) {
        if (val == null) {
            return null;
        }
        return val instanceof UUID uuid ? uuid : UUID.fromString(val.toString());
    }

    private BigDecimal toBigDecimal(Object val) {
        if (val == null) {
            return null;
        }
        return val instanceof BigDecimal bd ? bd : new BigDecimal(val.toString());
    }

    private LocalDate toLocalDate(Object val) {
        if (val == null) {
            return null;
        }
        if (val instanceof LocalDate ld) {
            return ld;
        }
        if (val instanceof Date sqlDate) {
            return sqlDate.toLocalDate();
        }
        return LocalDate.parse(val.toString());
    }

    /**
     * Internal benchmark row combining provenance fields with active category-tree ancestry.
     */
    public record ProvincialBenchmarkRow(
            LocalBenchmarkCitation citation,
            boolean categoryPathActive,
            List<String> categoryLineageNames
    ) {
    }
}
