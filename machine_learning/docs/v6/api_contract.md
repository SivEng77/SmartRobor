# Api Contract

The machine-readable contract is [openapi.json](openapi.json). Use the existing bearer token when configured. Keep the server-issued sr6 cookie between requests. For a minimal flow send PUT /api/v6/profile with {"investment_budget":5000,"currency":"USD","emergency_reserve":800,"province":"Battambang"}, then POST /api/v6/recommend with {"top_n":3}. Select an ID from that result for feedback. The Postman V6 folder contains synthetic examples. Use an isolated session for DELETE requests.

Validation errors return 422 with detail. Missing conversations return 404. Invalid signed identities return 401. Inspect X-Request-ID, X-Engine, X-Provider and Server-Timing. Catalog pagination uses page and size. Supplier pagination uses page. Retrieve the active conversation with id active. Financial routes accept the same scenario and return the full analysis. Feedback export includes only opted-in events and omits free text.

## Verified method and path pairs

- GET /api/v6/health
- GET /api/v6/models/status
- GET /api/v6/business-categories
- GET /api/v6/profile
- PUT /api/v6/profile
- DELETE /api/v6/profile
- PUT /api/v6/memory
- POST /api/v6/profile/completeness
- POST /api/v6/profile/analyze
- POST /api/v6/chat
- POST /api/v6/chat/stream
- POST /api/v6/recommend
- POST /api/v6/recommend/explain
- POST /api/v6/compare
- POST /api/v6/recommend/alternatives
- POST /api/v6/financial/stress-test
- POST /api/v6/financial/simulate
- POST /api/v6/financial/analyze
- POST /api/v6/risk/analyze
- POST /api/v6/suppliers
- POST /api/v6/feedback
- GET /api/v6/feedback/export
- GET /api/v6/conversations
- GET /api/v6/conversations/{id}
- DELETE /api/v6/conversations/{id}
