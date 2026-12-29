# Local HTTP contract

[Full OpenAPI schemas](openapi.json) · [Postman collection](../SmartRobor.postman_collection.json)

Use JSON bodies and retain the anonymous session cookie across advisor calls. Admin, import and knowledge feedback operations require X-Research-Token. A 403 indicates denied access. Inspect 422 details before resubmitting. Keep receipts private. Import confirmation requires a successful preview. Use the server schema for import encodings and streaming responses.

- GET /api/v6_5/health — Healthy
- GET /api/v6_5/datasets — Datasets
- GET /api/v6_5/datasets/sources — Sources
- GET /api/v6_5/datasets/quality — Quality
- GET /api/v6_5/system/status — Coverage
- GET /api/v6_5/datasets/coverage — Coverage
- GET /api/v6_5/categories — Categories
- GET /api/v6_5/categories/financial-coverage — Financial Coverage
- GET /api/v6_5/survey/schema — Schema
- POST /api/v6_5/survey — Collect
- POST /api/v6_5/survey/change — Change
- GET /api/v6_5/admin/survey/responses — Responses
- POST /api/v6_5/admin/survey/review — Review
- GET /api/v6_5/admin/survey/export — Export
- POST /api/v6_5/datasets/import/preview — Preview
- POST /api/v6_5/datasets/import/confirm — Confirm
- GET /api/v6_5/admin/history — History
- GET /api/v6_5/admin/categories — Mapping
- POST /api/v6_5/admin/categories/review — Classify
- POST /api/v6_5/recommend/explain — Recommend
- POST /api/v6_5/recommend — Recommend
- POST /api/v6_5/financial/simulate — Simulate
- POST /api/v6_5/financial/estimate — Simulate
- POST /api/v6_5/knowledge/search — Retrieve
- POST /api/v6_5/knowledge/feedback — Judge
- GET /api/v6_5/models/availability — Available
- GET /api/v6_5/models — Available
- GET /api/v6_5/models/evaluation — Metrics
- POST /api/v6_5/admin/models/benchmark — Benchmark
- POST /api/v6_5/chat — Chat
- POST /api/v6_5/chat/stream — Stream
- POST /api/v6_5/personalized — Personalized

[Release report and replication evidence](../../reports/v6_5/implementation_report.md)
