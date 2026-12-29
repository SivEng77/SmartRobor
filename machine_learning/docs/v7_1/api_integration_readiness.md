# SmartRobor AI V7.1 — Spring Boot & Flutter API Integration Readiness (Phase 13)

**Target Production Topology (V8 — NOT implemented in V7.1):**
```
Flutter Mobile App (Dio)  ──HTTPS+JWT──▶  Spring Boot Backend (WebClient + PostgreSQL)  ──Internal HTTP/mTLS──▶  FastAPI AI Microservice (SmartRobor V7.1)
```

---

## 1. Existing API Audit Findings & Remediation

| Audit Finding | Scope | V7.1 Action Taken |
|---|---|---|
| Synchronous-only plan generation risks HTTP timeout on live LLM runs | `/api/v7/projects/{id}/generate` | Added async `/api/v7_1/projects/{id}/jobs/generate` (HTTP 202) + `/api/v7_1/jobs/{job_id}` polling + `/cancel`. |
| Empty recommendation responses lacked structured fallback guidance | `/api/v6_6/recommend` | Added `/api/v7_1/recommend` returning `outcome_status`, `empty_result_reasons`, and structured `alternatives` with 0% hard-gate bypass. |
| Missing document quality-score endpoint | V7.0 | Added `GET`/`POST /api/v7_1/projects/{id}/quality-score` with configurable 10-criterion breakdown. |
| Missing Khmer terminology & SWOT PNG endpoints | V7.0 | Added `GET /api/v7_1/khmer/glossary` and `POST /api/v7_1/projects/{id}/export/swot`. |
| Duplicate legacy routes preserved for thesis reproducibility | `/recommend` .. `/api/v7/*` | Kept all V1–V7.0 endpoints intact; Spring Boot gateway should target ONLY `/api/v6_6/*`, `/api/v7/*`, and `/api/v7_1/*`. |
| Production auth & PostgreSQL persistence | Local SQLite research DB | Keep `X-V7-Token` HMAC boundary in V7.1; Spring Boot owns OAuth2/JWT + PostgreSQL in V8 and forwards verified internal service identity. |

---

## 2. Standard Error Response Contract

All V6.6 / V7 / V7.1 validation and authorization failures return structured JSON with `X-Request-ID` header:
```json
{
  "detail": "Emergency reserve (5001) exceeds total investment budget (5000)."
}
```
- `401 Unauthorized` — missing or tampered signature token
- `403 Forbidden` — authenticated user attempting to access another user's project
- `404 Not Found` — unknown project or job ID
- `409 Conflict` — optimistic concurrency `expected_version` mismatch
- `422 Unprocessable Entity` — invalid financial input, reserve > budget, non-finite number, invalid weights
- `503 Service Unavailable` — downstream resource unavailable (LLM endpoints fall back safely to deterministic mode rather than 500)

---

## 3. Spring Boot (Java 21) DTO & WebClient Examples

### Java Record DTOs
```java
package kh.smartrobor.ai.dto;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

public record ProjectCreateRequest(
    String project_name,
    String business_name,
    String business_category,
    String province,
    BigDecimal investment_budget,
    BigDecimal emergency_reserve,
    String currency,
    String available_premises,
    String business_type,
    String preferred_language
) {}

public record GenerationJobResponse(
    String job_id,
    String project_id,
    String status,
    int progress_pct,
    String current_stage,
    List<String> completed_stages,
    Map<String, Object> result_summary,
    String error
) {}

public record QualityScoreResponse(
    String project_id,
    double overall_quality_score,
    String quality_tier,
    Map<String, Double> summary_pillars,
    List<String> improvement_suggestions,
    String disclaimer
) {}
```

### Spring Boot WebClient Service (Timeouts & Non-Blocking Job Polling)
```java
package kh.smartrobor.ai.client;

import kh.smartrobor.ai.dto.*;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;
import java.time.Duration;
import java.util.Map;

@Service
public class SmartRoborAiClient {
    private final WebClient webClient;

    public SmartRoborAiClient(WebClient.Builder builder) {
        this.webClient = builder
            .baseUrl("http://127.0.0.1:8170")
            .build();
    }

    public Mono<GenerationJobResponse> startPlanJob(String v7Token, String projectId, String lang, boolean useLlm) {
        return webClient.post()
            .uri("/api/v7_1/projects/{id}/jobs/generate", projectId)
            .header("X-V7-Token", v7Token)
            .contentType(MediaType.APPLICATION_JSON)
            .bodyValue(Map.of("language", lang, "use_llm", useLlm))
            .retrieve()
            .bodyToMono(GenerationJobResponse.class)
            .timeout(Duration.ofSeconds(10));
    }

    public Mono<GenerationJobResponse> pollJob(String v7Token, String jobId) {
        return webClient.get()
            .uri("/api/v7_1/jobs/{jobId}", jobId)
            .header("X-V7-Token", v7Token)
            .retrieve()
            .bodyToMono(GenerationJobResponse.class)
            .timeout(Duration.ofSeconds(5));
    }
}
```

---

## 4. Flutter (Dart) Models & Dio Client Examples

### Dart Models
```dart
class GenerationJob {
  final String jobId;
  final String status;
  final int progressPct;
  final String currentStage;
  final List<String> completedStages;

  GenerationJob({
    required this.jobId,
    required this.status,
    required this.progressPct,
    required this.currentStage,
    required this.completedStages,
  });

  factory GenerationJob.fromJson(Map<String, dynamic> j) => GenerationJob(
        jobId: j['job_id'] as String,
        status: j['status'] as String,
        progressPct: (j['progress_pct'] as num).toInt(),
        currentStage: j['current_stage'] as String,
        completedStages: List<String>.from(j['completed_stages'] ?? const []),
      );
}
```

### Flutter Dio Repository
```dart
import 'package:dio/dio.dart';

class SmartRoborGatewayClient {
  final Dio _dio;
  SmartRoborGatewayClient(String springBootBaseUrl, String bearerJwt)
      : _dio = Dio(BaseOptions(
          baseUrl: springBootBaseUrl,
          connectTimeout: const Duration(seconds: 8),
          receiveTimeout: const Duration(seconds: 30),
          headers: {'Authorization': 'Bearer $bearerJwt'},
        ));

  Future<GenerationJob> startPlanGeneration(String projectId, {String lang = 'km', bool useLlm = true}) async {
    final res = await _dio.post('/api/v7_1/projects/$projectId/jobs/generate', data: {
      'language': lang,
      'use_llm': useLlm,
    });
    return GenerationJob.fromJson(res.data as Map<String, dynamic>);
  }

  Future<GenerationJob> getJobStatus(String jobId) async {
    final res = await _dio.get('/api/v7_1/jobs/$jobId');
    return GenerationJob.fromJson(res.data as Map<String, dynamic>);
  }

  Future<void> cancelJob(String jobId) async {
    await _dio.post('/api/v7_1/jobs/$jobId/cancel');
  }
}
```

---

## 5. Security & Boundary Rules

1. **AI provider credentials & Ollama host stay server-side** inside FastAPI; Flutter never calls Ollama or FastAPI admin routes directly.
2. **Spring Boot owns production user identity** (JWT/OAuth2) and PostgreSQL storage; FastAPI remains a stateless/scoped AI computation microservice.
3. **Unrestricted internal diagnostics & SQLite files are never exposed** to mobile clients.
4. **Timeout strategy:** Fast sync endpoints (`5–10s`), PDF/DOCX/XLSX export downloads (`30s`), LLM business plan generation always uses async `202 Accepted` background jobs + polling (`500–1000ms` interval) + explicit `/cancel`.
