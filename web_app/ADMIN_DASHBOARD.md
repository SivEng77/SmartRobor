# SmartRobor Admin Dashboard

Complete administration frontend implemented inside `web_app/` using React 19, Vite 8, Tailwind CSS v4, React Router DOM, TanStack Query, Recharts, Lucide React, Sonner, and i18next (English & Khmer).

## Implemented Pages & Routes

| # | Route | Page | Key Capabilities |
|---|-------|------|------------------|
| 01 | `/admin/dashboard` | Admin Dashboard | 4 KPI sparkline cards, Active Users area chart (Daily/Weekly/Monthly), Projects by Status bar chart, Users by Role donut chart, Recent Projects table, Pending Reviews deep-links, Date range refresh |
| 02 | `/admin/users` | Users | Role KPI cards, search/filter/sort/pagination, Add & Edit User modals, User Detail drawer, Suspend/Reactivate with confirmation & self-suspension / last-admin protection, masked phone numbers |
| 03 | `/admin/business-projects` | Business Projects | Stage KPI cards (Draft/Planning/Ready/Operating), search/province/status/entry-mode filters, Project Detail drawer with business info, selected AI idea, feasibility estimates, quotations & reports |
| 04 | `/admin/ai-business-ideas` | AI Business Ideas | Idea KPI cards, master-detail split panel, search & owner-selection filter, assumptions, risks, validation checklist, clearly labeled AI financial estimates (read-only) |
| 05 | `/admin/provider-stores` | Provider Stores | Store moderation KPI cards, search/province/status filters, Review & Detail drawer, document list, Approve/Reject workflow requiring rejection reason & confirmation |
| 06 | `/admin/marketplace` | Marketplace | Listing KPI cards, product thumbnails with fallback, search/type/status filters, Review & Detail drawer, Approve & Publish / Reject with reason |
| 07 | `/admin/quotations` | Quotations | Quotation KPI cards, search/status/project filters, read-only monitoring Detail drawer displaying entrepreneur, provider, quantities, offered pricing, validity & notes |
| 08 | `/admin/market-benchmarks` | Market Benchmarks | Benchmark KPI cards, search/province/type filters, Add & Edit modal with strict USD validation (`0 <= min <= max`), Khmer name support, source organization & verification date |
| 09 | `/admin/ai-reports` | AI Reports | Report KPI cards, search/type/period filters, full Report Viewer drawer distinguishing AI-Estimated Plans vs Actual Monthly Ledger Reports, Print/PDF & text export |
| 10 | `/admin/settings` | Settings | Two-column Profile Details + Account (read-only Role & Status) + Security cards, live English/Khmer language switcher, Change Password modal with visibility toggles & validation |

Additional routes: `/admin/login`, `/admin/unauthorized`, `/admin/forbidden`, and catch-all 404 page.

## Running with Docker Compose

From the repository root (`D:\Thesis-AUB\SmartRobor`):

```bash
# Start full stack (PostGIS + Spring Boot Backend + React Admin Web App)
docker compose up -d --build

# Or start web_app only
docker compose up -d --build web_app

# Check running services
docker compose ps

# Run frontend lint, tests, and build inside Docker
docker compose exec web_app npm run lint
docker compose exec web_app npm run test
docker compose exec web_app npm run build
```

Access the Admin Dashboard at `http://localhost:5173/admin/dashboard`.

## Switching Between Demo Mode and Live Mode

### Option 1: Environment Variable (`web_app/.env`)
Copy `web_app/.env.example` to `web_app/.env`:

```env
VITE_API_BASE_URL=http://localhost:8080
VITE_APP_MODE=demo   # change to "live" for Spring Boot API
```

### Option 2: Runtime Switch in UI
- Click the administrator profile dropdown (top-right) and choose **Switch to Live Mode** or **Switch to Demo Mode**.
- Or toggle **Demo Mode** / **Live API Mode** directly on `/admin/login`.

**Data Isolation Guarantee:**
- **Demo Mode**: Displays the `Demo data` badge, uses isolated in-memory Cambodian sample data matching the 10 thesis design references, and never reads or modifies PostgreSQL/Supabase.
- **Live Mode**: Removes the `Demo data` badge, authenticates with Spring Boot JWT (`/api/v1/auth/login`), verifies `ADMIN` role on the server, never falls back to fake data, and displays clear API error messages with a Retry button if unavailable.
