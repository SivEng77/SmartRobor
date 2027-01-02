package com.smartrobor.backend.admin.repository;

import com.smartrobor.backend.admin.dto.AdminPageResponse;
import com.smartrobor.backend.admin.dto.AdminRequests.UpsertBenchmarkRequest;
import com.smartrobor.backend.admin.dto.AdminRequests.UpsertCategoryRequest;
import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import jakarta.persistence.Query;
import java.math.BigDecimal;
import java.sql.Date;
import java.sql.Timestamp;
import java.time.Instant;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.springframework.stereotype.Repository;

/**
 * Parameterized native SQL repository aligned strictly with V1__initial_smartrobor_schema.sql
 * so Hibernate ddl-auto=validate remains 100% compatible with PostGIS and custom constraints.
 */
@Repository
public class AdminQueryRepository {

    @PersistenceContext
    private EntityManager em;

    public Map<String, Object> loadDashboardSummary() {
        long totalUsers = count("SELECT COUNT(*) FROM public.users");
        long entrepreneurs = count("SELECT COUNT(*) FROM public.users WHERE role = 'ENTREPRENEUR'");
        long providers = count("SELECT COUNT(*) FROM public.users WHERE role = 'PROVIDER'");
        long admins = count("SELECT COUNT(*) FROM public.users WHERE role = 'ADMIN'");

        long totalProjects = count("SELECT COUNT(*) FROM public.business_projects");
        long draftProjects = count("SELECT COUNT(*) FROM public.business_projects WHERE status = 'DRAFT'");
        long planningProjects = count("SELECT COUNT(*) FROM public.business_projects WHERE status = 'PLANNING'");
        long readyProjects = count("SELECT COUNT(*) FROM public.business_projects WHERE status = 'READY'");
        long operatingProjects = count("SELECT COUNT(*) FROM public.business_projects WHERE status = 'OPERATING'");

        long totalStores = count("SELECT COUNT(*) FROM public.provider_stores");
        long totalListings = count("SELECT COUNT(*) FROM public.marketplace_listings");

        Map<String, Object> kpis = new LinkedHashMap<>();
        kpis.put("totalUsers", totalUsers);
        kpis.put("usersChange", "Live");
        kpis.put("businessProjects", totalProjects);
        kpis.put("projectsChange", "Live");
        kpis.put("providerStores", totalStores);
        kpis.put("storesChange", "Live");
        kpis.put("marketplaceListings", totalListings);
        kpis.put("listingsChange", "Live");
        kpis.put("comparisonLabel", "real-time database totals");

        // Recent projects
        @SuppressWarnings("unchecked")
        List<Object[]> recentRows = em.createNativeQuery(
                "SELECT bp.id, bp.title, u.full_name, bp.province, bp.status, bp.budget_amount, bp.entry_mode, bp.created_at "
                        + "FROM public.business_projects bp "
                        + "JOIN public.users u ON u.id = bp.entrepreneur_id "
                        + "ORDER BY bp.created_at DESC LIMIT 4"
        ).getResultList();

        List<Map<String, Object>> recentProjects = recentRows.stream().map(r -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(r[0]));
            m.put("title", str(r[1]));
            m.put("ownerName", str(r[2]));
            m.put("province", str(r[3]));
            m.put("status", str(r[4]));
            m.put("budgetAmount", r[5]);
            m.put("entryMode", str(r[6]));
            m.put("createdAt", iso(r[7]));
            return m;
        }).toList();

        // Pending reviews (stores + listings)
        List<Map<String, Object>> pendingReviews = new ArrayList<>();
        @SuppressWarnings("unchecked")
        List<Object[]> pendingStores = em.createNativeQuery(
                "SELECT id, store_name FROM public.provider_stores WHERE moderation_status = 'PENDING' LIMIT 2"
        ).getResultList();
        for (Object[] s : pendingStores) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(s[0]));
            m.put("title", str(s[1]));
            m.put("subtitle", "Provider store");
            m.put("icon", "store");
            m.put("link", "/admin/provider-stores?review=" + str(s[0]));
            pendingReviews.add(m);
        }

        @SuppressWarnings("unchecked")
        List<Object[]> pendingListings = em.createNativeQuery(
                "SELECT id, title FROM public.marketplace_listings WHERE publication_status = 'PENDING' ORDER BY created_at DESC LIMIT 2"
        ).getResultList();
        for (Object[] l : pendingListings) {
            if (pendingReviews.size() >= 3) break;
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(l[0]));
            m.put("title", str(l[1]));
            m.put("subtitle", "Listing");
            m.put("icon", "box");
            m.put("link", "/admin/marketplace?review=" + str(l[0]));
            pendingReviews.add(m);
        }

        // Daily user registrations trend over last 10 dates (or single summary point if empty)
        @SuppressWarnings("unchecked")
        List<Object[]> activityRows = em.createNativeQuery(
                "SELECT to_char(date_trunc('day', created_at), 'Mon DD') AS lbl, "
                        + "to_char(date_trunc('day', created_at), 'Mon DD, YYYY') AS full_lbl, "
                        + "COUNT(*) AS cnt "
                        + "FROM public.users "
                        + "GROUP BY date_trunc('day', created_at) "
                        + "ORDER BY date_trunc('day', created_at) ASC LIMIT 14"
        ).getResultList();

        List<Map<String, Object>> activeUsersSeries = activityRows.stream().map(r -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("label", str(r[0]));
            m.put("fullDate", str(r[1]));
            m.put("value", num(r[2]));
            return m;
        }).toList();

        List<Map<String, Object>> projectsByStatus = List.of(
                Map.of("name", "Draft", "value", draftProjects),
                Map.of("name", "Planning", "value", planningProjects),
                Map.of("name", "Ready", "value", readyProjects),
                Map.of("name", "Operating", "value", operatingProjects)
        );

        List<Map<String, Object>> usersByRole = List.of(
                Map.of("name", "Entrepreneurs", "value", entrepreneurs),
                Map.of("name", "Providers", "value", providers),
                Map.of("name", "Admins", "value", admins)
        );

        Map<String, Object> result = new LinkedHashMap<>();
        result.put("kpis", kpis);
        result.put("activeUsersSeries", activeUsersSeries);
        result.put("projectsByStatus", projectsByStatus);
        result.put("usersByRole", usersByRole);
        result.put("recentProjects", recentProjects);
        result.put("pendingReviews", pendingReviews);
        return result;
    }

    public AdminPageResponse<Map<String, Object>> listUsers(
            String search,
            String role,
            String status,
            String language,
            String sortDir,
            int page,
            int size
    ) {
        StringBuilder where = new StringBuilder(" WHERE 1=1 ");
        Map<String, Object> params = new LinkedHashMap<>();
        if (hasText(search)) {
            where.append(" AND (lower(full_name) LIKE :search OR lower(coalesce(email, '')) LIKE :search OR coalesce(phone, '') LIKE :search) ");
            params.put("search", "%" + search.trim().toLowerCase() + "%");
        }
        if (hasText(role)) {
            where.append(" AND role = :role ");
            params.put("role", role.trim().toUpperCase());
        }
        if (hasText(status)) {
            where.append(" AND account_status = :status ");
            params.put("status", status.trim().toUpperCase());
        }
        if (hasText(language)) {
            where.append(" AND language_preference = :language ");
            params.put("language", language.trim().toLowerCase());
        }

        long totalElements = countWithParams("SELECT COUNT(*) FROM public.users" + where, params);
        String direction = "asc".equalsIgnoreCase(sortDir) ? "ASC" : "DESC";

        Query q = em.createNativeQuery(
                "SELECT id, full_name, email, phone, role, language_preference, account_status, created_at "
                        + "FROM public.users" + where
                        + " ORDER BY created_at " + direction
                        + " LIMIT :limit OFFSET :offset"
        );
        params.forEach(q::setParameter);
        q.setParameter("limit", size);
        q.setParameter("offset", page * size);

        @SuppressWarnings("unchecked")
        List<Object[]> rows = q.getResultList();
        List<Map<String, Object>> items = rows.stream().map(r -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(r[0]));
            m.put("fullName", str(r[1]));
            m.put("email", str(r[2]));
            m.put("phone", str(r[3]));
            m.put("role", str(r[4]));
            m.put("languagePreference", str(r[5]));
            m.put("accountStatus", str(r[6]));
            m.put("createdAt", iso(r[7]));
            return m;
        }).toList();

        Map<String, Object> metrics = Map.of(
                "total", count("SELECT COUNT(*) FROM public.users"),
                "entrepreneurs", count("SELECT COUNT(*) FROM public.users WHERE role = 'ENTREPRENEUR'"),
                "providers", count("SELECT COUNT(*) FROM public.users WHERE role = 'PROVIDER'"),
                "admins", count("SELECT COUNT(*) FROM public.users WHERE role = 'ADMIN'")
        );

        return new AdminPageResponse<>(items, totalElements, page, size, metrics);
    }

    public AdminPageResponse<Map<String, Object>> listProjects(
            String search,
            String province,
            String status,
            String entryMode,
            int page,
            int size
    ) {
        StringBuilder where = new StringBuilder(" WHERE 1=1 ");
        Map<String, Object> params = new LinkedHashMap<>();
        if (hasText(search)) {
            where.append(" AND (lower(bp.title) LIKE :search OR lower(u.full_name) LIKE :search) ");
            params.put("search", "%" + search.trim().toLowerCase() + "%");
        }
        if (hasText(province)) {
            where.append(" AND lower(bp.province) = :province ");
            params.put("province", province.trim().toLowerCase());
        }
        if (hasText(status)) {
            where.append(" AND bp.status = :status ");
            params.put("status", status.trim().toUpperCase());
        }
        if (hasText(entryMode)) {
            where.append(" AND bp.entry_mode = :entryMode ");
            params.put("entryMode", entryMode.trim().toUpperCase());
        }

        String from = " FROM public.business_projects bp "
                + "JOIN public.users u ON u.id = bp.entrepreneur_id "
                + "LEFT JOIN public.ai_business_ideas idea ON idea.id = bp.selected_idea_id ";

        long totalElements = countWithParams("SELECT COUNT(*)" + from + where, params);

        Query q = em.createNativeQuery(
                "SELECT bp.id, bp.title, u.full_name, u.email, bp.province, bp.budget_amount, bp.currency, "
                        + "bp.entry_mode, bp.status, bp.skills, bp.goals, bp.opened_on, bp.created_at, idea.title "
                        + from + where
                        + " ORDER BY bp.created_at DESC LIMIT :limit OFFSET :offset"
        );
        params.forEach(q::setParameter);
        q.setParameter("limit", size);
        q.setParameter("offset", page * size);

        @SuppressWarnings("unchecked")
        List<Object[]> rows = q.getResultList();
        List<Map<String, Object>> items = rows.stream().map(r -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(r[0]));
            m.put("title", str(r[1]));
            m.put("ownerName", str(r[2]));
            m.put("ownerEmail", str(r[3]));
            m.put("province", str(r[4]));
            m.put("budgetAmount", r[5]);
            m.put("currency", str(r[6]));
            m.put("entryMode", str(r[7]));
            m.put("status", str(r[8]));
            m.put("skills", str(r[9]));
            m.put("goals", str(r[10]));
            m.put("openedOn", dateStr(r[11]));
            m.put("createdAt", iso(r[12]));
            m.put("selectedIdeaTitle", str(r[13]));
            return m;
        }).toList();

        Map<String, Object> metrics = Map.of(
                "total", count("SELECT COUNT(*) FROM public.business_projects"),
                "draft", count("SELECT COUNT(*) FROM public.business_projects WHERE status = 'DRAFT'"),
                "planning", count("SELECT COUNT(*) FROM public.business_projects WHERE status = 'PLANNING'"),
                "ready", count("SELECT COUNT(*) FROM public.business_projects WHERE status = 'READY'"),
                "operating", count("SELECT COUNT(*) FROM public.business_projects WHERE status = 'OPERATING'")
        );

        return new AdminPageResponse<>(items, totalElements, page, size, metrics);
    }

    public AdminPageResponse<Map<String, Object>> listBusinessIdeas(
            String search,
            Boolean selected,
            String sortDir,
            int page,
            int size
    ) {
        StringBuilder where = new StringBuilder(" WHERE 1=1 ");
        Map<String, Object> params = new LinkedHashMap<>();
        if (hasText(search)) {
            where.append(" AND (lower(i.title) LIKE :search OR lower(bp.title) LIKE :search) ");
            params.put("search", "%" + search.trim().toLowerCase() + "%");
        }
        if (selected != null) {
            if (selected) {
                where.append(" AND bp.selected_idea_id = i.id ");
            } else {
                where.append(" AND (bp.selected_idea_id IS NULL OR bp.selected_idea_id <> i.id) ");
            }
        }

        String from = " FROM public.ai_business_ideas i JOIN public.business_projects bp ON bp.id = i.project_id ";
        long totalElements = countWithParams("SELECT COUNT(*)" + from + where, params);
        String direction = "asc".equalsIgnoreCase(sortDir) ? "ASC" : "DESC";

        Query q = em.createNativeQuery(
                "SELECT i.id, i.title, i.summary, bp.id, bp.title, bp.province, "
                        + "(bp.selected_idea_id = i.id) AS is_selected, "
                        + "i.assumptions_json::text, i.risks_json::text, i.validation_checklist_json::text, i.created_at "
                        + from + where
                        + " ORDER BY i.created_at " + direction
                        + " LIMIT :limit OFFSET :offset"
        );
        params.forEach(q::setParameter);
        q.setParameter("limit", size);
        q.setParameter("offset", page * size);

        @SuppressWarnings("unchecked")
        List<Object[]> rows = q.getResultList();
        List<Map<String, Object>> items = rows.stream().map(r -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(r[0]));
            m.put("title", str(r[1]));
            m.put("summary", str(r[2]));
            m.put("projectId", str(r[3]));
            m.put("projectTitle", str(r[4]));
            m.put("province", str(r[5]));
            m.put("selectedByOwner", Boolean.TRUE.equals(r[6]));
            m.put("assumptions", str(r[7]));
            m.put("risks", str(r[8]));
            m.put("validationChecklist", str(r[9]));
            m.put("createdAt", iso(r[10]));
            return m;
        }).toList();

        long totalIdeas = count("SELECT COUNT(*) FROM public.ai_business_ideas");
        long projectsWithIdeas = count("SELECT COUNT(DISTINCT project_id) FROM public.ai_business_ideas");
        long selectedIdeas = count("SELECT COUNT(*) FROM public.business_projects WHERE selected_idea_id IS NOT NULL");
        double ideasPerProject = projectsWithIdeas > 0 ? (double) totalIdeas / projectsWithIdeas : 0.0;

        Map<String, Object> metrics = Map.of(
                "total", totalIdeas,
                "projectsWithIdeas", projectsWithIdeas,
                "selectedIdeas", selectedIdeas,
                "ideasPerProject", Math.round(ideasPerProject * 10.0) / 10.0
        );

        return new AdminPageResponse<>(items, totalElements, page, size, metrics);
    }

    public AdminPageResponse<Map<String, Object>> listProviderStores(
            String search,
            String province,
            String status,
            int page,
            int size
    ) {
        StringBuilder where = new StringBuilder(" WHERE 1=1 ");
        Map<String, Object> params = new LinkedHashMap<>();
        if (hasText(search)) {
            where.append(" AND (lower(ps.store_name) LIKE :search OR lower(u.full_name) LIKE :search) ");
            params.put("search", "%" + search.trim().toLowerCase() + "%");
        }
        if (hasText(province)) {
            where.append(" AND lower(ps.province) = :province ");
            params.put("province", province.trim().toLowerCase());
        }
        if (hasText(status)) {
            where.append(" AND ps.moderation_status = :status ");
            params.put("status", status.trim().toUpperCase());
        }

        String from = " FROM public.provider_stores ps JOIN public.users u ON u.id = ps.provider_id ";
        long totalElements = countWithParams("SELECT COUNT(*)" + from + where, params);

        Query q = em.createNativeQuery(
                "SELECT ps.id, ps.store_name, u.full_name, u.email, ps.province, ps.contact_phone, "
                        + "ps.address_text, ps.moderation_status, ps.moderation_note, ps.verified_at "
                        + from + where
                        + " ORDER BY CASE ps.moderation_status WHEN 'PENDING' THEN 0 WHEN 'APPROVED' THEN 1 ELSE 2 END, ps.store_name ASC "
                        + " LIMIT :limit OFFSET :offset"
        );
        params.forEach(q::setParameter);
        q.setParameter("limit", size);
        q.setParameter("offset", page * size);

        @SuppressWarnings("unchecked")
        List<Object[]> rows = q.getResultList();
        List<Map<String, Object>> items = rows.stream().map(r -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(r[0]));
            m.put("storeName", str(r[1]));
            m.put("providerName", str(r[2]));
            m.put("providerEmail", str(r[3]));
            m.put("province", str(r[4]));
            m.put("contactPhone", str(r[5]));
            m.put("addressText", str(r[6]));
            m.put("moderationStatus", str(r[7]));
            m.put("moderationNote", str(r[8]));
            m.put("verifiedAt", iso(r[9]));
            return m;
        }).toList();

        Map<String, Object> metrics = Map.of(
                "total", count("SELECT COUNT(*) FROM public.provider_stores"),
                "pending", count("SELECT COUNT(*) FROM public.provider_stores WHERE moderation_status = 'PENDING'"),
                "approved", count("SELECT COUNT(*) FROM public.provider_stores WHERE moderation_status = 'APPROVED'"),
                "rejected", count("SELECT COUNT(*) FROM public.provider_stores WHERE moderation_status = 'REJECTED'")
        );

        return new AdminPageResponse<>(items, totalElements, page, size, metrics);
    }

    public int updateStoreModeration(UUID storeId, UUID adminId, String decision, String note) {
        return em.createNativeQuery(
                "UPDATE public.provider_stores "
                        + "SET moderation_status = :decision, moderation_note = :note, verified_by = :adminId, verified_at = now() "
                        + "WHERE id = :storeId"
        )
                .setParameter("decision", decision)
                .setParameter("note", note)
                .setParameter("adminId", adminId)
                .setParameter("storeId", storeId)
                .executeUpdate();
    }

    public AdminPageResponse<Map<String, Object>> listMarketplaceListings(
            String search,
            String type,
            String status,
            int page,
            int size
    ) {
        StringBuilder where = new StringBuilder(" WHERE 1=1 ");
        Map<String, Object> params = new LinkedHashMap<>();
        if (hasText(search)) {
            where.append(" AND (lower(ml.title) LIKE :search OR lower(ps.store_name) LIKE :search) ");
            params.put("search", "%" + search.trim().toLowerCase() + "%");
        }
        if (hasText(type)) {
            where.append(" AND ml.listing_type = :type ");
            params.put("type", type.trim().toUpperCase());
        }
        if (hasText(status)) {
            where.append(" AND ml.publication_status = :status ");
            params.put("status", status.trim().toUpperCase());
        }

        String from = " FROM public.marketplace_listings ml "
                + "JOIN public.provider_stores ps ON ps.id = ml.store_id "
                + "JOIN public.users u ON u.id = ps.provider_id "
                + "LEFT JOIN public.product_categories pc ON pc.id = ml.category_id ";
        long totalElements = countWithParams("SELECT COUNT(*)" + from + where, params);

        Query q = em.createNativeQuery(
                "SELECT ml.id, ml.title, ml.description, ps.store_name, u.full_name, ps.province, "
                        + "pc.name_en, ml.listing_type, ml.unit_price, ml.unit_label, "
                        + "ml.quantity_available, ml.min_order_quantity, ml.image_url, ml.publication_status, ml.created_at "
                        + from + where
                        + " ORDER BY CASE ml.publication_status WHEN 'PENDING' THEN 0 WHEN 'PUBLISHED' THEN 1 ELSE 2 END, ml.created_at DESC "
                        + " LIMIT :limit OFFSET :offset"
        );
        params.forEach(q::setParameter);
        q.setParameter("limit", size);
        q.setParameter("offset", page * size);

        @SuppressWarnings("unchecked")
        List<Object[]> rows = q.getResultList();
        List<Map<String, Object>> items = rows.stream().map(r -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(r[0]));
            m.put("title", str(r[1]));
            m.put("description", str(r[2]));
            m.put("storeName", str(r[3]));
            m.put("providerName", str(r[4]));
            m.put("province", str(r[5]));
            m.put("categoryName", str(r[6]));
            m.put("listingType", str(r[7]));
            m.put("unitPrice", r[8]);
            m.put("unitLabel", str(r[9]));
            m.put("quantityAvailable", r[10]);
            m.put("minOrderQuantity", r[11]);
            m.put("imageUrl", str(r[12]));
            m.put("publicationStatus", str(r[13]));
            m.put("createdAt", iso(r[14]));
            return m;
        }).toList();

        Map<String, Object> metrics = Map.of(
                "total", count("SELECT COUNT(*) FROM public.marketplace_listings"),
                "pending", count("SELECT COUNT(*) FROM public.marketplace_listings WHERE publication_status = 'PENDING'"),
                "published", count("SELECT COUNT(*) FROM public.marketplace_listings WHERE publication_status = 'PUBLISHED'"),
                "rejected", count("SELECT COUNT(*) FROM public.marketplace_listings WHERE publication_status = 'REJECTED'")
        );

        return new AdminPageResponse<>(items, totalElements, page, size, metrics);
    }

    public int updateListingModeration(UUID listingId, UUID adminId, String decision) {
        return em.createNativeQuery(
                "UPDATE public.marketplace_listings "
                        + "SET publication_status = :decision, reviewed_by = :adminId "
                        + "WHERE id = :listingId"
        )
                .setParameter("decision", decision)
                .setParameter("adminId", adminId)
                .setParameter("listingId", listingId)
                .executeUpdate();
    }

    public AdminPageResponse<Map<String, Object>> listQuotations(
            String search,
            String status,
            String project,
            int page,
            int size
    ) {
        StringBuilder where = new StringBuilder(" WHERE 1=1 ");
        Map<String, Object> params = new LinkedHashMap<>();
        if (hasText(search)) {
            where.append(" AND (lower(bp.title) LIKE :search OR lower(ml.title) LIKE :search) ");
            params.put("search", "%" + search.trim().toLowerCase() + "%");
        }
        if (hasText(status)) {
            where.append(" AND q.status = :status ");
            params.put("status", status.trim().toUpperCase());
        }
        if (hasText(project)) {
            where.append(" AND lower(bp.title) = :project ");
            params.put("project", project.trim().toLowerCase());
        }

        String from = " FROM public.quotations q "
                + "JOIN public.business_projects bp ON bp.id = q.project_id "
                + "JOIN public.users eu ON eu.id = bp.entrepreneur_id "
                + "JOIN public.marketplace_listings ml ON ml.id = q.listing_id "
                + "JOIN public.provider_stores ps ON ps.id = ml.store_id "
                + "JOIN public.users pu ON pu.id = ps.provider_id ";
        long totalElements = countWithParams("SELECT COUNT(*)" + from + where, params);

        Query q = em.createNativeQuery(
                "SELECT q.id, bp.title, eu.full_name, ml.title, ps.store_name, pu.full_name, "
                        + "q.requested_quantity, ml.unit_label, q.offered_unit_price, q.offered_total_price, "
                        + "q.valid_until, q.status, q.entrepreneur_note, q.provider_terms_note, q.created_at, q.decided_at "
                        + from + where
                        + " ORDER BY q.created_at DESC LIMIT :limit OFFSET :offset"
        );
        params.forEach(q::setParameter);
        q.setParameter("limit", size);
        q.setParameter("offset", page * size);

        @SuppressWarnings("unchecked")
        List<Object[]> rows = q.getResultList();
        List<Map<String, Object>> items = rows.stream().map(r -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(r[0]));
            m.put("projectTitle", str(r[1]));
            m.put("entrepreneurName", str(r[2]));
            m.put("listingTitle", str(r[3]));
            m.put("storeName", str(r[4]));
            m.put("providerName", str(r[5]));
            m.put("requestedQuantity", r[6]);
            m.put("unitLabel", str(r[7]));
            m.put("offeredUnitPrice", r[8]);
            m.put("offeredTotalPrice", r[9]);
            m.put("validUntil", dateStr(r[10]));
            m.put("status", str(r[11]));
            m.put("entrepreneurNote", str(r[12]));
            m.put("providerTermsNote", str(r[13]));
            m.put("createdAt", iso(r[14]));
            m.put("decidedAt", iso(r[15]));
            return m;
        }).toList();

        Map<String, Object> metrics = Map.of(
                "total", count("SELECT COUNT(*) FROM public.quotations"),
                "pending", count("SELECT COUNT(*) FROM public.quotations WHERE status = 'PENDING'"),
                "offered", count("SELECT COUNT(*) FROM public.quotations WHERE status = 'OFFERED'"),
                "accepted", count("SELECT COUNT(*) FROM public.quotations WHERE status = 'ACCEPTED'")
        );

        return new AdminPageResponse<>(items, totalElements, page, size, metrics);
    }

    public AdminPageResponse<Map<String, Object>> listBenchmarks(
            String search,
            String province,
            String type,
            int page,
            int size
    ) {
        StringBuilder where = new StringBuilder(" WHERE 1=1 ");
        Map<String, Object> params = new LinkedHashMap<>();
        if (hasText(search)) {
            where.append(" AND (lower(mb.item_name) LIKE :search OR lower(mb.province) LIKE :search OR lower(mb.source_org) LIKE :search) ");
            params.put("search", "%" + search.trim().toLowerCase() + "%");
        }
        if (hasText(province)) {
            where.append(" AND lower(mb.province) = :province ");
            params.put("province", province.trim().toLowerCase());
        }
        if (hasText(type)) {
            where.append(" AND mb.benchmark_type = :type ");
            params.put("type", type.trim().toUpperCase());
        }

        long totalElements = countWithParams("SELECT COUNT(*) FROM public.market_benchmarks mb" + where, params);

        Query q = em.createNativeQuery(
                "SELECT mb.id, mb.item_name, mb.benchmark_type, mb.province, mb.min_cost_usd, mb.max_cost_usd, "
                        + "mb.unit_label, mb.source_org, mb.last_verified_at, mb.category_id, pc.name_en, pc.name_km "
                        + "FROM public.market_benchmarks mb "
                        + "LEFT JOIN public.product_categories pc ON pc.id = mb.category_id"
                        + where
                        + " ORDER BY mb.last_verified_at DESC, mb.item_name ASC LIMIT :limit OFFSET :offset"
        );
        params.forEach(q::setParameter);
        q.setParameter("limit", size);
        q.setParameter("offset", page * size);

        @SuppressWarnings("unchecked")
        List<Object[]> rows = q.getResultList();
        List<Map<String, Object>> items = rows.stream().map(r -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(r[0]));
            m.put("itemName", str(r[1]));
            m.put("benchmarkType", str(r[2]));
            m.put("province", str(r[3]));
            m.put("minCostUsd", r[4]);
            m.put("maxCostUsd", r[5]);
            m.put("unitLabel", str(r[6]));
            m.put("sourceOrg", str(r[7]));
            m.put("lastVerifiedAt", dateStr(r[8]));
            m.put("categoryId", str(r[9]));
            m.put("categoryNameEn", str(r[10]));
            m.put("categoryNameKm", str(r[11]));
            return m;
        }).toList();

        Map<String, Object> metrics = Map.of(
                "total", count("SELECT COUNT(*) FROM public.market_benchmarks"),
                "marketPrices", count("SELECT COUNT(*) FROM public.market_benchmarks WHERE benchmark_type = 'MARKET_PRICE'"),
                "regulatoryFees", count("SELECT COUNT(*) FROM public.market_benchmarks WHERE benchmark_type = 'REGULATORY_FEE'"),
                "provinces", count("SELECT COUNT(DISTINCT province) FROM public.market_benchmarks")
        );

        return new AdminPageResponse<>(items, totalElements, page, size, metrics);
    }

    public UUID insertBenchmark(UUID adminId, UpsertBenchmarkRequest req) {
        UUID id = UUID.randomUUID();
        em.createNativeQuery(
                "INSERT INTO public.market_benchmarks "
                        + "(id, category_id, updated_by, benchmark_type, item_name, province, min_cost_usd, max_cost_usd, unit_label, source_org, last_verified_at) "
                        + "VALUES (:id, :categoryId, :updatedBy, :type, :itemName, :province, :minCost, :maxCost, :unit, :sourceOrg, :verifiedAt)"
        )
                .setParameter("id", id)
                .setParameter("categoryId", req.categoryId())
                .setParameter("updatedBy", adminId)
                .setParameter("type", req.benchmarkType().trim().toUpperCase())
                .setParameter("itemName", req.itemName().trim())
                .setParameter("province", req.province().trim())
                .setParameter("minCost", req.minCostUsd())
                .setParameter("maxCost", req.maxCostUsd())
                .setParameter("unit", req.unitLabel().trim())
                .setParameter("sourceOrg", req.sourceOrg().trim())
                .setParameter("verifiedAt", req.lastVerifiedAt())
                .executeUpdate();
        return id;
    }

    public int updateBenchmark(UUID id, UUID adminId, UpsertBenchmarkRequest req) {
        return em.createNativeQuery(
                "UPDATE public.market_benchmarks "
                        + "SET category_id = :categoryId, updated_by = :updatedBy, benchmark_type = :type, item_name = :itemName, "
                        + "province = :province, min_cost_usd = :minCost, max_cost_usd = :maxCost, "
                        + "unit_label = :unit, source_org = :sourceOrg, last_verified_at = :verifiedAt "
                        + "WHERE id = :id"
        )
                .setParameter("id", id)
                .setParameter("categoryId", req.categoryId())
                .setParameter("updatedBy", adminId)
                .setParameter("type", req.benchmarkType().trim().toUpperCase())
                .setParameter("itemName", req.itemName().trim())
                .setParameter("province", req.province().trim())
                .setParameter("minCost", req.minCostUsd())
                .setParameter("maxCost", req.maxCostUsd())
                .setParameter("unit", req.unitLabel().trim())
                .setParameter("sourceOrg", req.sourceOrg().trim())
                .setParameter("verifiedAt", req.lastVerifiedAt())
                .executeUpdate();
    }

    public List<Map<String, Object>> listCategories() {
        @SuppressWarnings("unchecked")
        List<Object[]> rows = em.createNativeQuery(
                "SELECT id, parent_id, name_km, name_en, listing_type, is_active "
                        + "FROM public.product_categories "
                        + "ORDER BY name_en ASC"
        ).getResultList();

        List<Map<String, Object>> items = new ArrayList<>(rows.size());
        for (Object[] r : rows) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(r[0]));
            m.put("parentId", str(r[1]));
            m.put("nameKm", str(r[2]));
            m.put("nameEn", str(r[3]));
            m.put("listingType", str(r[4]));
            m.put("isActive", r[5]);
            items.add(m);
        }
        return items;
    }

    public boolean existsCategory(UUID categoryId) {
        return countWithParams(
                "SELECT COUNT(*) FROM public.product_categories WHERE id = :id",
                Map.of("id", categoryId)
        ) > 0;
    }

    public boolean existsActiveCategory(UUID categoryId) {
        return countWithParams(
                "SELECT COUNT(*) FROM public.product_categories WHERE id = :id AND is_active = true",
                Map.of("id", categoryId)
        ) > 0;
    }

    public UUID insertCategory(UpsertCategoryRequest req) {
        UUID id = UUID.randomUUID();
        boolean active = req.isActive() == null || req.isActive();
        em.createNativeQuery(
                "INSERT INTO public.product_categories (id, parent_id, name_km, name_en, listing_type, is_active) "
                        + "VALUES (:id, :parentId, :nameKm, :nameEn, :listingType, :isActive)"
        )
                .setParameter("id", id)
                .setParameter("parentId", req.parentId())
                .setParameter("nameKm", req.nameKm().trim())
                .setParameter("nameEn", req.nameEn().trim())
                .setParameter("listingType", req.listingType().trim().toUpperCase())
                .setParameter("isActive", active)
                .executeUpdate();
        return id;
    }

    public int updateCategory(UUID id, UpsertCategoryRequest req) {
        return em.createNativeQuery(
                "UPDATE public.product_categories "
                        + "SET parent_id = :parentId, name_km = :nameKm, name_en = :nameEn, "
                        + "listing_type = :listingType, is_active = COALESCE(:isActive, is_active) "
                        + "WHERE id = :id"
        )
                .setParameter("id", id)
                .setParameter("parentId", req.parentId())
                .setParameter("nameKm", req.nameKm().trim())
                .setParameter("nameEn", req.nameEn().trim())
                .setParameter("listingType", req.listingType().trim().toUpperCase())
                .setParameter("isActive", req.isActive())
                .executeUpdate();
    }

    public AdminPageResponse<Map<String, Object>> listReports(
            String search,
            String type,
            int page,
            int size
    ) {
        StringBuilder where = new StringBuilder(" WHERE 1=1 ");
        Map<String, Object> params = new LinkedHashMap<>();
        if (hasText(search)) {
            where.append(" AND lower(bp.title) LIKE :search ");
            params.put("search", "%" + search.trim().toLowerCase() + "%");
        }
        if (hasText(type)) {
            where.append(" AND r.report_type = :type ");
            params.put("type", type.trim().toUpperCase());
        }

        String from = " FROM public.ai_reports r JOIN public.business_projects bp ON bp.id = r.project_id ";
        long totalElements = countWithParams("SELECT COUNT(*)" + from + where, params);

        Query q = em.createNativeQuery(
                "SELECT r.id, bp.id, bp.title, bp.province, r.report_type, r.version_no, r.period_month, "
                        + "r.generated_at, r.executive_summary "
                        + from + where
                        + " ORDER BY r.generated_at DESC LIMIT :limit OFFSET :offset"
        );
        params.forEach(q::setParameter);
        q.setParameter("limit", size);
        q.setParameter("offset", page * size);

        @SuppressWarnings("unchecked")
        List<Object[]> rows = q.getResultList();
        List<Map<String, Object>> items = rows.stream().map(r -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", str(r[0]));
            m.put("projectId", str(r[1]));
            m.put("projectTitle", str(r[2]));
            m.put("province", str(r[3]));
            m.put("reportType", str(r[4]));
            m.put("versionNo", r[5]);
            m.put("periodMonth", dateStr(r[6]));
            m.put("generatedAt", iso(r[7]));
            m.put("executiveSummary", str(r[8]));
            return m;
        }).toList();

        Map<String, Object> metrics = Map.of(
                "total", count("SELECT COUNT(*) FROM public.ai_reports"),
                "businessPlans", count("SELECT COUNT(*) FROM public.ai_reports WHERE report_type = 'PLAN'"),
                "monthlyReports", count("SELECT COUNT(*) FROM public.ai_reports WHERE report_type = 'MONTHLY'"),
                "projects", count("SELECT COUNT(DISTINCT project_id) FROM public.ai_reports")
        );

        return new AdminPageResponse<>(items, totalElements, page, size, metrics);
    }

    private long count(String sql) {
        Object result = em.createNativeQuery(sql).getSingleResult();
        return result instanceof Number n ? n.longValue() : 0L;
    }

    private long countWithParams(String sql, Map<String, Object> params) {
        Query q = em.createNativeQuery(sql);
        params.forEach(q::setParameter);
        Object result = q.getSingleResult();
        return result instanceof Number n ? n.longValue() : 0L;
    }

    private boolean hasText(String s) {
        return s != null && !s.isBlank();
    }

    private String str(Object o) {
        return o == null ? null : o.toString();
    }

    private long num(Object o) {
        return o instanceof Number n ? n.longValue() : 0L;
    }

    private String iso(Object o) {
        if (o == null) return null;
        if (o instanceof Instant inst) return inst.toString();
        if (o instanceof Timestamp ts) return ts.toInstant().toString();
        return o.toString();
    }

    private String dateStr(Object o) {
        if (o == null) return null;
        if (o instanceof LocalDate ld) return ld.toString();
        if (o instanceof Date d) return d.toLocalDate().toString();
        return o.toString();
    }
}
