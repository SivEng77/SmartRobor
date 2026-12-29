From the existing local installation, use a free loopback port. The current instance already occupies 8167. To restart after it exits, run

~~~powershell
Set-Location D:\AI-Research
if (Get-NetTCPConnection -State Listen -LocalPort 8167 -ErrorAction SilentlyContinue) { throw 'Port 8167 is occupied' }
& .\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8167
~~~

For researcher access, set the following variable in that PowerShell session before starting the server. Enter a private random ASCII token of at least 32 characters. Use the same value in the dashboard. Leave it unset for public-only mode.

~~~powershell
$env:SMARTROBOR_RESEARCH_TOKEN = [Net.NetworkCredential]::new('', (Read-Host 'Research token' -AsSecureString)).Password
~~~

Open [dashboard](http://127.0.0.1:8167/ui#overview65), [survey](http://127.0.0.1:8167/ui#collect65) or [API](http://127.0.0.1:8167/docs). Ollama is optional for planning. For the live probe follow docs/v5/installation.md and use the installed qwen3:4b.
