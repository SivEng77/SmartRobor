# SmartRobor V8.0 — Frontend Integration Guide (Flutter & React)

> **Target Base URL:** `http://127.0.0.1:8080` (Spring Boot Core Backend)  
> **Authentication:** All `/api/v1/ai/**` endpoints require `Authorization: Bearer <accessToken>` obtained from `POST /api/v1/auth/login` or `POST /api/v1/auth/register`.  
> **Never call FastAPI (`:8172`) directly from Flutter or React.**

---

## 1. Standard Response & Error Envelopes

**Success (`200 OK` / `201 Created`):**
```json
{
  "data": { "...": "..." },
  "message": "Optional human-readable message",
  "timestamp": "2026-12-30T09:15:00Z"
}
```

**Error (`400`, `401`, `403`, `404`, `409`, `502`, `503`):**
```json
{
  "timestamp": "2026-12-30T09:15:00Z",
  "status": 400,
  "error": "Bad Request",
  "message": "emergencyReserve cannot exceed investmentBudget",
  "path": "/api/v1/ai/financial/scenarios",
  "fieldErrors": null
}
```

**Recommended Client Error Handling:**
- `400`: Show validation message (`fieldErrors` or `message`).
- `401`: Refresh/redirect to login.
- `403`: Inform user they do not own the requested resource.
- `503`: Show graceful *"AI service temporarily unavailable"* banner with retry button (never fabricate local mock numbers).

---

## 2. Core Request / Response Examples

### 2.1 Save User Business Profile
```http
PUT /api/v1/ai/profile
Authorization: Bearer <JWT>
Content-Type: application/json

{
  "province": "Phnom Penh",
  "latitude": 11.5564,
  "longitude": 104.9282,
  "preferredLanguage": "km",
  "investmentBudget": 3000,
  "emergencyReserve": 500,
  "currency": "USD",
  "premises": "rent",
  "workCommitment": "full_time",
  "availableHoursPerWeek": 48,
  "riskTolerance": "moderate",
  "skills": ["barista", "customer service"],
  "goals": ["stable monthly income"],
  "businessModes": ["physical", "online"]
}
```

### 2.2 Generate & Save Business Recommendations (Idempotent)
```http
POST /api/v1/ai/recommendations
Authorization: Bearer <JWT>
X-Request-Key: 2f60f957-a96c-4a30-8f02-1b80f685a201
Content-Type: application/json

{
  "province": "Phnom Penh",
  "preferredLanguage": "km",
  "investmentBudget": 3000,
  "emergencyReserve": 500,
  "currency": "USD",
  "premises": "rent",
  "riskTolerance": "moderate",
  "businessModes": ["physical", "online"],
  "topN": 3
}
```
Response (`201 Created`):
```json
{
  "data": {
    "id": "8c8d8b74-...",
    "recommendationStatus": "RECOMMENDATIONS_AVAILABLE",
    "returnedCount": 3,
    "aiVersion": "7.5.1",
    "profitabilityPredictionEnabled": false,
    "disclaimer": "Financial estimates are simulated Cambodian ranges...",
    "result": { "recommendations": [ "..." ] }
  }
}
```

### 2.3 Financial Feasibility, Startup Cost & Break-Even Simulation
```http
POST /api/v1/ai/financial/scenarios
Authorization: Bearer <JWT>
Content-Type: application/json

{
  "businessId": "cafe",
  "investmentBudget": 5000,
  "emergencyReserve": 1000,
  "premises": "rent",
  "currency": "USD"
}
```
What-If Stress Scenario (`rent_increase_pct`, `sales_decrease_pct`, `hire_employee`, `reduce_starting_capital`, `own_equipment`, `start_from_home`, `change_location`):
```http
POST /api/v1/ai/financial/what-if
Authorization: Bearer <JWT>
Content-Type: application/json

{
  "whatIfType": "rent_increase_pct",
  "businessId": "cafe",
  "investmentBudget": 5000,
  "emergencyReserve": 1000,
  "premises": "rent",
  "currency": "USD",
  "parameter": 20,
  "language": "km"
}
```

### 2.4 Multi-Turn Khmer / English AI Assistant
1. **Create Conversation:**
```http
POST /api/v1/ai/conversations
Authorization: Bearer <JWT>
Content-Type: application/json

{ "title": "ពិគ្រោះអាជីវកម្មកាហ្វេ", "language": "km" }
```
2. **Send Turn (Idempotent via `X-Request-Key`):**
```http
POST /api/v1/ai/conversations/{conversationId}/messages
Authorization: Bearer <JWT>
X-Request-Key: 7d52e3a1-9b0d-429e-99c1-3f9bb311a904
Content-Type: application/json

{
  "message": "ខ្ញុំមានដើមទុន ៣០០០ ដុល្លារ ទុកបម្រុង ៥០០ ដុល្លារ នៅភ្នំពេញ សូមណែនាំអាជីវកម្ម ៣",
  "language": "km",
  "responseMode": "detailed",
  "useLlm": false,
  "topN": 3
}
```

### 2.5 Business Plan Generation, SWOT, BMC & Binary Exports
1. **Generate 17-Section Business Plan:**
```http
POST /api/v1/ai/plans
Authorization: Bearer <JWT>
Content-Type: application/json

{
  "businessName": "Phnom Penh Coffee Cart",
  "businessCategory": "cafe",
  "province": "Phnom Penh",
  "investmentBudget": 3000,
  "emergencyReserve": 500,
  "currency": "USD",
  "language": "en",
  "applySimulatedTemplate": true,
  "useLlm": false
}
```
2. **Export DOCX / XLSX / JSON (Binary Attachment):**
```http
POST /api/v1/ai/plans/{planId}/export/docx?language=en
Authorization: Bearer <JWT>
```
> Supported in lean Docker: `docx`, `xlsx`, `json`. Formats `pdf`, `canvas`, and `swot` return `503 Service Unavailable` when Playwright/Chromium is not installed.

### 2.6 Mandatory UI Research-Integrity Banners
- Always display `disclaimer` on recommendation, financial, and plan screens.
- Never label `suitability_score` as *"Probability of Profit"* or *"Success Rate"*.
- Always label financial projections as **Simulated Estimates** (`simulatedEstimate: true`).
- When displaying Cambodian directory data, keep **MoC Registered Companies (no GPS)** separate from **OSM Mapped Locations (with GPS)**.
