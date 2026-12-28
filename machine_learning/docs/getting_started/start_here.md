# Start Here — SmartRobor AI V7.7.2 (ចាប់ផ្តើមពីទីនេះ)

Welcome back to **SmartRobor AI V7.7.2** (`D:\AI-Research`).  
សូមស្វាគមន៍មកកាន់ **SmartRobor AI V7.7.2** — មគ្គុទ្ទេសក៍សង្ខេបសម្រាប់ជួយអ្នកយល់ ថែទាំ និងការពារនិក្ខេបបទរបស់អ្នកដោយទំនុកចិត្ត។

---

## 1. Why Does This Folder Look So Big? (ហេតុអ្វីបានជាគម្រោងមើលទៅធំ និងមានឯកសារច្រើន?)

This folder preserves earlier research alongside the current application. Start with these files.

| Area | Where to look |
|---|---|
| API entry point | [api/main.py](../../api/main.py) |
| Human evaluation and statistics | [api/v77.py](../../api/v77.py) and [src/v7_7/](../../src/v7_7) |
| Business recommendations and advice | [src/v7_6/](../../src/v7_6) and [src/v7_5/](../../src/v7_5) |
| Browser interface | [web/](../../web) |
| Tests and setup | [tests/](../../tests) and [docs/getting_started/run_and_test.md](run_and_test.md) |

Keep `models/`, `datasets/`, `notebooks/`, and `reports/` for reproducibility. The hidden `.workbook/` folder also contains the local evaluation database and Ollama installation.

---

## 2. Clean Your VS Code Sidebar Immediately (របៀបធ្វើឱ្យ VS Code ស្អាត និងងាយមើល)

Use the two ready-made VS Code workspaces — **nothing is deleted**, irrelevant folders are simply hidden from your sidebar:

| Workspace File | When to Use It | What You See |
|---|---|---|
| [`SmartRobor-Development.code-workspace`](../../SmartRobor-Development.code-workspace) | Coding, debugging, testing API & UI | `api/`, `src/`, `config/`, `web/`, `tests/`, and the guides in `docs/` (hides caches, backups, `.v6-*` temp folders, notebooks, raw datasets) |
| [`SmartRobor-Research.code-workspace`](../../SmartRobor-Research.code-workspace) | Thesis writing, notebooks, datasets, charts | `datasets/`, `models/`, `notebooks/`, `reports/`, `scripts/`, `outputs/`, `docs/` |

**How to switch in VS Code / របៀបប្តូរ Workspace ក្នុង VS Code:**
1. Click **File → Open Workspace from File...** (`Ctrl+K` then `Ctrl+O` or menu).
2. Choose `SmartRobor-Development.code-workspace` for daily coding, or `SmartRobor-Research.code-workspace` for thesis research.
3. Both workspaces keep your existing Python interpreter (`.venv/Scripts/python.exe`) and Jupyter kernel (`smartrobor-ai-research`).

---

## 3. Reading Order — Study These 9 Guides in Order (លំដាប់ឯកសារដែលគួរអានមុនគេ)

1. **[`docs/getting_started/start_here.md`](start_here.md)** *(this file)* — Big picture & VS Code setup.
2. **[`docs/getting_started/how_the_ai_works.md`](how_the_ai_works.md)** — Beginner-friendly explanation (EN + KM) of AI, ML, Qwen3, Ollama, RAG, Embeddings, Scoring, Finance, and Khmer NLU.
3. **[`docs/getting_started/run_and_test.md`](run_and_test.md)** — Exact PowerShell commands to start Ollama, run FastAPI on port `8172`, test chat, and run pytest.
4. **[`docs/architecture/ai_workflow.md`](../architecture/ai_workflow.md)** — Mermaid architecture diagram + real 15-step trace of a Khmer question from browser click to JSON response.
5. **[`docs/architecture/runtime_files.md`](../architecture/runtime_files.md)** — Exact list of files that execute when you run `uvicorn api.main:app --port 8172`.
6. **[`docs/machine_learning/guide.md`](../machine_learning/guide.md)** — Complete transparent inventory of every model (what is running vs. disabled and why).
7. **[`docs/datasets/guide.md`](../datasets/guide.md)** — Complete transparent inventory of every Cambodian dataset and how data flows into recommendations.
8. **[`docs/architecture/structure_audit_v7_3.md`](../architecture/structure_audit_v7_3.md)** — Historical V7.3 folder audit. See the [current layout](../README.md) for updated paths.
9. **[`docs/thesis/defense_guide.md`](../thesis/defense_guide.md)** — Your 14-day study plan + thesis defense demo script & committee Q&A.

---

## 4. Fastest 2-Minute Demo (សាកល្បងដំណើរការលឿនក្នុង ២ នាទី)

Open **2 PowerShell terminals** in `D:\AI-Research`:

**Terminal 1 (Start Local Ollama Qwen3 4B):**
```powershell
Set-Location D:\AI-Research
$env:OLLAMA_MODELS = "$PWD\models\v5\ollama"
$env:OLLAMA_NO_CLOUD = "1"
$env:OLLAMA_HOST = "127.0.0.1:11434"
$env:OLLAMA_NUM_PARALLEL = "1"
.\.workbook\v5\local\ollama.exe serve
```

**Terminal 2 (Start SmartRobor AI V7.7.2 on port 8172):**
```powershell
Set-Location D:\AI-Research
$env:LLM_PROVIDER = "ollama"
$env:OLLAMA_MODEL = "qwen3:4b"
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8172
```

Open in your browser:
- **Participant portal:** `http://127.0.0.1:8172/evaluation`
- **Researcher dashboard:** `http://127.0.0.1:8172/evaluation/admin` (see [admin setup](run_and_test.md))
- **AI Assistant:** `http://127.0.0.1:8172/ui#assistant66`
- **AI Diagnostics:** `http://127.0.0.1:8172/ui#status66`
- **API Docs (Swagger):** `http://127.0.0.1:8172/docs`
