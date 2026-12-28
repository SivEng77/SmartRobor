# SmartRobor AI

**V7.7.2** · Business planning and financial feasibility research for Cambodian entrepreneurs

SmartRobor recommends business ideas, estimates startup costs and cash flow, and answers questions in Khmer and English. The evaluation portal collects feedback on these recommendations. Profitability prediction is disabled.

[Start here](docs/getting_started/start_here.md) · [Documentation](docs/README.md) · [Research status](docs/project/status.md) · [Release notes](docs/project/release_notes.md)

## Run locally

From the project root in PowerShell, use the existing Python environment.

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8172
```

Open the [assistant](http://127.0.0.1:8172/ui#assistant66), [participant portal](http://127.0.0.1:8172/evaluation), or [API explorer](http://127.0.0.1:8172/docs). See the [run guide](docs/getting_started/run_and_test.md) for Ollama and researcher access. Keep evaluation in TEST mode for demonstrations.

## Find your work

| Task | Start here |
|---|---|
| Develop the application | [Development workspace](SmartRobor-Development.code-workspace) · [API](api/) · [Python modules](src/) · [Web interface](web/) |
| Understand the system | [Architecture](docs/architecture/overview.md) · [AI workflow](docs/architecture/ai_workflow.md) · [API reference](docs/integration/SMARTROBOR_AI_API_REFERENCE.md) |
| Run an experiment | [Research workspace](SmartRobor-Research.code-workspace) · [Scripts](scripts/README.md) · [Notebook index](notebooks/README.md) |
| Check the evidence | [Dataset registry](docs/datasets/registry.md) · [Model registry](docs/machine_learning/registry.md) · [Reports](reports/) |
| Prepare for evaluation | [Pilot readiness](reports/v7_7_2/FINAL_PILOT_READINESS_REPORT.md) · [Study materials](docs/thesis/human_evaluation/) |

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The workbook recalculation test uses desktop Excel. Live Ollama tests are opt-in. The [testing guide](docs/getting_started/run_and_test.md) includes the commands for both.

Keep `.workbook/` intact. It contains the local evaluation database and model runtime alongside temporary files.
