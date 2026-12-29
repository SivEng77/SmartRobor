# Dataset Transparency Guide — SmartRobor AI V7.3 (មគ្គុទ្ទេសក៍ទិន្នន័យកម្ពុជា)

Full automated file-by-file matrix: [`reports/v7_3/dataset_usage_matrix.csv`](../../reports/v7_3/dataset_usage_matrix.csv) (84 files audited across `datasets/`).

---

## 1. Master Inventory of Cambodian Data Sources

| Dataset / Source | Records | Key Columns / Tables | Year | Geographic Coverage | Python Loader | API Endpoint(s) | Used in Live Recommendations? | Limitations (ដែនកំណត់សំខាន់) |
|---|---:|---|---|---|---|---|---|---|
| **Ministry of Commerce (MoC) Registry** (`datasets/v4/directory.sqlite`, `source='MoC'` + `.workbook/v7_3/moc_fts.sqlite`) | **30,874** companies; **120,009** activities | `businesses`, `names` (EN/KM), `locations` (province/district/commune), `categories`, `activities` | 2024–2025 extract | All 25 Cambodian jurisdictions | `src/directory.py`, `src/v7_2/datasets_audit.py`, `src/v7_3/data_intelligence.py` | `/api/v7_3/data/moc/search`, `/api/v7_2/moc/discover`, `/api/v4/directory/*`, `/api/v6/suppliers` | **Descriptive context & supplier discovery only** (never treated as customer demand) | **No GPS coordinates**; administrative filings do not prove active operations. Never summed with OSM. |
| **OpenStreetMap (OSM) Cambodia POIs** (`datasets/v4/directory.sqlite`, `source='OSM'` & `datasets/raw/` PBF) | **18,134** mapped businesses | `businesses`, `names`, `locations` (`latitude`, `longitude`), `categories` | 2025 PBF extract | 25 jurisdictions (urban-skewed) | `src/directory.py`, `src/geographic_engine.py`, `src/v6_6/scoring.py` | `/api/v7_3/recommend`, `/api/v4/directory/*`, `/api/v7/projects/{id}/market` | **Yes — Competition context** (neutral mapped peer count) | Volunteer-mapped; rural areas are under-mapped. Low OSM count does **NOT** mean high demand! |
| **Cambodia POI Extracts** (`datasets/processed/`, `datasets/v3/`) | Derived POI layers | `category`, `province`, `lat`, `lon` | 2024–2025 | National (urban-heavy) | `src/geographic_engine.py`, `src/recommendation_engine_v2.py` | `/api/v2/*`, `/api/v3/*` | Legacy V2/V3 spatial context; V4/V7.3 prefer unified `directory.sqlite` | Same volunteer mapping bias as OSM. |
| **NIS Cambodia Economic Census 2022** (`datasets/v3/economic_census_2022.csv`) | **25** provinces (**753,670** total establishments) | `province`, `province_kh`, `total_establishments`, sector counts | 2022 | All 25 Cambodian provinces/municipality | `src/recommendation_engine.py`, `src/v6/engine.py`, `src/v6_6/scoring.py` | `/provinces`, `/ui-data/map`, `/api/v7_3/recommend`, `/api/v7_3/rag/search` | **Yes — Macro market context** (neutral provincial scale) | Provincial aggregates only; cannot measure street-level demand or startup survival. |
| **World Bank ISBS 2024** (`datasets/v2/analytic.csv`, `datasets/raw/isbs/`) | **1,448** interviews with monetary amounts (`1,237` deduplicated) | `city`, operating revenue, operating costs, wages, business age, surplus proxy | 2024 | **4 cities only** (Phnom Penh, Siem Reap, Battambang, Preah Sihanouk) | `src/v6_6/finance.py`, `src/v7_2/ml_audit.py` | `/api/v6_6/financial/coverage`, `/api/v7_3/ml/inventory` | **Research & coverage audit only** (ML profitability model **DISABLED**) | Existing informal firms only (NOT startup costs); severe 4-city label shift (`City 3=8.8%` vs `City 4=95.5%`). |
| **World Bank Enterprise Surveys (Historical Panel)** (`datasets/v3/`, `datasets/raw/`) | Panel firm waves (`101` temporal holdout firms) | `panelid`, sector, employment, firm characteristics | Historical waves | Selected Cambodian provinces | V3 research notebooks (`25`–`36`) | `/api/v3/datasets` | **Research-only** | Historical established formal firms; not startup launch costs. |
| **Business Taxonomy & Financial Templates** (`datasets/v6_5/business_taxonomy.json`, `config/v6.json`) | **115** categories (**12** `SIMULATED` templates; **0** `VERIFIED`; **103** `UNKNOWN`) | `equipment_cost`, `initial_inventory`, `setup_cost`, `monthly_rent`, `monthly_salary`, `working_capital`, `contribution_margin` | 2025–2026 prototype | Illustrative USD baseline | `src/v6/engine.py`, `src/v6_5/planning.py`, `src/v7_3/catalog.py` | `/api/v7_3/catalog`, `/api/v7_3/recommend`, `/api/v7_3/financial/what-if` | **Yes — Hard budget gate & simulated cost screening** | Strictly labeled **`SIMULATED`** (illustrative USD only). Users must verify local quotes. |
| **User-Provided Financial Assumptions** (Interactive Simulator & V7 Wizard) | Dynamic per user session/project | Equipment, inventory, setup, rent, salaries, products, prices, daily sales | Live user input | Any of 25 provinces | `src/v7/financial/engine.py`, `src/v7_3/catalog.py`, `src/v7_3/financial_qa.py` | `/api/v7_3/catalog/calculate`, `/api/v7_3/financial/scenarios`, `/api/v7/projects` | **Yes — Powers all 115 categories** | Strictly labeled **`USER_PROVIDED`** — never presented as verified market data. |
| **MoC ↔ OSM Entity Matching Table** (`datasets/v4/directory.sqlite` table `matches`) | **166** pending candidate pairs | `moc_id`, `osm_id`, similarity score, `review_state` | 2025 | Multi-province | `src/v7_3/data_intelligence.py`, `api/v4.py` | `/api/v7_3/data/entity-matches`, `/api/v4/matches` | **Pending human review (`0` auto-approvals)** | Requires independent 2-annotator verification before merging MoC and OSM records. |

---

## 2. How Data Moves From Raw Files to Final Recommendations

```mermaid
flowchart LR
    A["Raw Sources<br/>MoC Registry (30,874)<br/>OSM PBF (18,134)<br/>Economic Census 2022<br/>ISBS 2024 (4 cities)"] --> B["Cleaned Research DBs<br/>datasets/v4/directory.sqlite<br/>datasets/v3/economic_census_2022.csv<br/>datasets/v5/index-v1/ + vectors.npy"]
    B --> C1["FTS5 Sidecar Index<br/>.workbook/v7_3/moc_fts.sqlite<br/>(MoC fast search, NO GPS)"]
    B --> C2["Hybrid RAG Index<br/>BM25 + E5-Small 384-dim<br/>(Clean readable citations)"]
    B --> C3["15-Factor Scorer<br/>src/v7_3/recommendations.py<br/>(Census + OSM neutral context)"]
    D["12 Simulated Templates<br/>+ 115-Category Catalog<br/>+ User Assumptions"] --> C3
    D --> C4["Deterministic Decimal Engine<br/>src/v7/financial/engine.py<br/>src/v7_3/financial_qa.py"]
    C1 --> E["V7.3 FastAPI + Self-Checker<br/>api/v73.py -> web/js/v66.js"]
    C2 --> E
    C3 --> E
    C4 --> E
```

> **Thesis Defense Rule (ច្បាប់ការពារនិក្ខេបបទ):** Never say *"MoC counts show high customer demand"* or *"the 12 startup costs are real Cambodian market prices."* Always state: *"MoC shows administrative registrations without GPS, OSM shows urban-skewed mapped locations, and the 12 startup cost templates are illustrative `SIMULATED` baselines while the remaining 103 categories use `USER_PROVIDED` assumption calculators."*
