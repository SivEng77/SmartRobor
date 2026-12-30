package com.smartrobor.backend;

import static org.assertj.core.api.Assertions.assertThat;

import com.smartrobor.backend.support.AbstractPostgisIntegrationTest;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;

/**
 * Verifies the full Spring Boot application context starts cleanly with Hibernate ddl-auto=validate
 * against all 22 approved PostgreSQL/PostGIS tables (14 V1 core + 8 V2 V8.0 AI tables; never shared Supabase).
 */
@SpringBootTest
class BackendApplicationTests extends AbstractPostgisIntegrationTest {

    private static final List<String> APPROVED_TABLES = List.of(
            "ai_business_ideas",
            "ai_business_plans",
            "ai_chat_messages",
            "ai_conversations",
            "ai_financial_simulations",
            "ai_recommendation_runs",
            "ai_recommendations",
            "ai_reports",
            "ai_risk_assessments",
            "ai_user_feedback",
            "business_projects",
            "financial_entries",
            "financial_scenarios",
            "market_benchmarks",
            "marketplace_listings",
            "product_categories",
            "project_tasks",
            "provider_stores",
            "quotations",
            "scenario_cost_items",
            "user_business_profiles",
            "users"
    );

    @Autowired
    private JdbcTemplate jdbcTemplate;

    @Test
    void contextLoadsAgainstApprovedPostgisSchema() {
        List<String> actualTables = jdbcTemplate.queryForList(
                "SELECT table_name FROM information_schema.tables "
                        + "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
                        + "ORDER BY table_name",
                String.class
        );
        assertThat(actualTables).containsExactlyElementsOf(APPROVED_TABLES);

        String postgisSchema = jdbcTemplate.queryForObject(
                "SELECT n.nspname FROM pg_extension e "
                        + "JOIN pg_namespace n ON n.oid = e.extnamespace "
                        + "WHERE e.extname = 'postgis'",
                String.class
        );
        assertThat(postgisSchema).isEqualTo("extensions");
    }
}
