# Architecture

SmartRobor AI V6 — Personalized Business Intelligence and Adaptive AI Assistant for Cambodian Entrepreneurs

The existing HTML client mounts web/js/v6.js inside the legacy navigation shell. api/main.py retains existing routers and adds api/v6.py. Typed inputs pass through the original validation and bearer middleware. V6 adds timing and provider headers. src/v6/memory.py resolves the owner and isolates changes in a copy before saving. src/v6/advisor.py handles conversation, risks and supplier evidence. src/v6/engine.py owns screening and scenario arithmetic.

V6 uses V5 normalization, the V2 simulated cost catalog, census data and V4 directory. V5 Ollama and RAG remain on their original routes. V6 answers use controlled templates even when a model is online. No existing estimator is retrained. The local server expects the existing dataset tree and a single worker.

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
