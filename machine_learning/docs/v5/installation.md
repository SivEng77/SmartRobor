# Run the existing Windows installation
Use the existing Python 3.12.10 environment and local model directories. Keep .workbook/v5/local with the project. Check whether Ollama is already listening with `Invoke-RestMethod http://127.0.0.1:11434/api/tags`. When it is offline, start it in a separate PowerShell window.

```powershell
Set-Location D:\AI-Research
$env:OLLAMA_MODELS="$PWD\models\v5\ollama"
$env:OLLAMA_NO_CLOUD="1"
$env:OLLAMA_HOST="127.0.0.1:11434"
$env:OLLAMA_NUM_PARALLEL="1"
.\.workbook\v5\local\ollama.exe serve
```

Start one API worker in another window.

```powershell
Set-Location D:\AI-Research
$env:LLM_PROVIDER="ollama"
$env:OLLAMA_MODEL="qwen3:4b"
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ui#assistant or /docs. The dashboard and API share one origin. Stop each foreground process with Ctrl+C. The local Qdrant store requires exclusive process access. Stop the API before offline indexing or running live tests.

For a fresh checkout install requirements.txt, requirements-service.txt and requirements-v5.txt with python -m pip install -r for each file in a 3.12 virtual environment. Supply the previous V4 data, E5 weights and local runtime separately. Chrome is required for PDF and browser tests. Use python -m src.v5.knowledge to build or refresh, then python -m pytest -q. Set V5_LIVE=1 to exercise the installed local model. Use python -m ipykernel install --user --name smartrobor-ai-research if moving the virtual environment. No production deployment was performed.