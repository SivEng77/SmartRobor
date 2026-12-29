param([ValidateSet('prepare','train','evaluate','reports','tests','serve','all','baseline','smoke')][string]$Task='tests')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$env:OMP_NUM_THREADS='2'
$env:PYTHONIOENCODING='utf8'
$env:PATH="$PSScriptRoot\.venv\Scripts;$env:PATH"
function Invoke-ResearchPython {
    & "$PSScriptRoot\.venv\Scripts\python.exe" @args
    if ($LASTEXITCODE -ne 0) { throw "Python step failed $args" }
}
if ($Task -in 'prepare','train','evaluate','reports','all') { Invoke-ResearchPython -m scripts.maintenance.archive_research_outputs }
if ($Task -in 'prepare','all') { Invoke-ResearchPython -m scripts.v2_market_analysis.audit_datasets; Invoke-ResearchPython -m scripts.v2_market_analysis.cluster_market_areas }
if ($Task -in 'train','all') { Invoke-ResearchPython -m scripts.v2_market_analysis.train_models }
if ($Task -in 'baseline','all') { Invoke-ResearchPython -m scripts.v2_market_analysis.evaluate_baseline }
if ($Task -in 'tests','all') { Invoke-ResearchPython -m pytest -q }
if ($Task -in 'evaluate','all') { Invoke-ResearchPython -m scripts.v2_market_analysis.benchmark_api }
if ($Task -in 'reports','all') { Invoke-ResearchPython -m scripts.v2_market_analysis.generate_figures; Invoke-ResearchPython -m scripts.v2_market_analysis.build_notebooks }
if ($Task -in 'smoke','all') { Invoke-ResearchPython -m scripts.maintenance.run_api_smoke_tests }
if ($Task -eq 'serve') { Invoke-ResearchPython -m uvicorn api.main:app --host 127.0.0.1 --port 8000 }
