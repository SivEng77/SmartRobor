# Implementation Report

SmartRobor AI V6 — Personalized Business Intelligence and Adaptive AI Assistant for Cambodian Entrepreneurs

## Delivered scope

The existing service now includes typed optional profiles, guided Khmer and English conversation, profile corrections, scoped session and opt-in SQLite memory, saved IDs, conversation archives, preference feedback, deterministic financial analysis, risk prompts, supplier search and personalized screening. The dashboard adds eight screens and a cash chart. Earlier routes, datasets, trained artifacts and notebooks 01–65 remain in place.

New source files are api/v6.py, src/v6/{engine,advisor,memory}.py, config/v6.json, web/js/v6.js, web/css/v6.css, tests/test_v6.py and scripts/v6_{eval,research,browser,delivery}.py. Generated work is under notebooks/66–80, docs/v6 and reports/v6. Modified originals are api/main.py, api/dashboard.py, web/index.html, web/js/app.js, README.md, PROJECT_PROGRESS.md, requirements.txt, .env.example and docs/SmartRobor.postman_collection.json. Restore individual originals from backups/pre-v6. The app.js backup is under backups/pre-v6/web.

## Evidence

The catalog includes 62 mapped tags with location data and 53 MoC activity codes. Only 12 templates can be financially screened. None has verified profitability. The 200 synthetic cases span 25 jurisdictions. V6 returned 763 results for 169 cases. All methods respected budget and reserve in these tests. Changing two weights altered 12 ordered lists. Preferred types appeared in 97 baseline V6 cases and 103 with higher preference weight.

| Method | Preferred type present | Median ms | P95 ms |
|---|---:|---:|---:|
| V4 site |85|24.776|50.431|
| V5.1 preliminary |89|3.790|30.496|
| V6 |97|0.925|3.901|

These are in-process measurements with a shared peak RSS of 216.77 MB. V4 used reference sites, V5.1 used the province path, and V6 recognized property ownership. Direct V5.1 site routing reuses V4. These timings and counts do not establish general superiority. See performance_results.csv and engine_comparison.csv.

The two live Qwen3 4B probes selected the intended tool and extracted the structured entities. The Khmer reply preserved 5,000 in Khmer digits. The English reply switched to Khmer and stated 50,000. Elapsed times were 10.09 and 1.47 seconds respectively. No exact full-query repeats occurred. A model residency reading of 3,178,149,969 bytes came from Ollama. Neither probe establishes general accuracy, grounding or fluency. The model cannot alter V6 calculations. Gemma comparison and human review remain pending.

## Verification

The final live-enabled suite passed 317 tests in 18.27 seconds with one Pandas warning. This includes 34 V6 cases and the opt-in live V5 Ollama test. The baseline had 282 passing and one skipped. All 25 V6 operations were exercised through FastAPI TestClient. Chrome ran 16 screen/width checks at 1440 and 390 px with no page errors or document overflow. The tests exercised chat, profile changes, saving, simulation, risk, supplier search and filtering. All 15 notebooks executed using smartrobor-ai-research. Saved code cells, outputs and 300 DPI files were checked. See test_results.json, suite.xml, browser.json and local_models.json.

Use expert_evaluation_workbook.html locally for independent reviews and docs/v6/uat.md for the bilingual questionnaire. The workbook presents 200 synthetic cases, all 12 financial templates and the two language probes. Ratings start blank. It exports JSON locally. Review remaining_limitations.md before interpreting these results.

## Startup

From PowerShell, when port 8000 is free, run

~~~powershell
Set-Location D:\AI-Research
.\.venv\Scripts\Activate.ps1
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
~~~

Open http://127.0.0.1:8000/ui or /docs. On this machine the existing V5.1 process was listening on port 8000. It was left untouched. The V6 verification instance used http://127.0.0.1:8166/ui. To launch it again when 8166 is free, use the following command in the activated environment.

~~~powershell
python -m uvicorn api.main:app --host 127.0.0.1 --port 8166
~~~

## Reproduction

Run the following from the activated project environment. The research commands regenerate only V6 research outputs. Use a fresh test directory.

~~~powershell
$env:V5_LIVE='1'
python -m pytest -q -rs -p no:cacheprovider --basetemp=".workbook/pytest-$([guid]::NewGuid())" --junitxml=reports/v6/suite.xml
python -m scripts.v6_browser
python -m scripts.v6_eval
python -m scripts.v6_eval models
python -m scripts.v6_research
python -m scripts.v6_delivery
~~~

The delivery script reconstructs the Postman collection from its pre-V6 backup. Preserve subsequent collection edits separately before regenerating.
