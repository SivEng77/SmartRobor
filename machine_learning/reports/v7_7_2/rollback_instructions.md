# SmartRobor AI V7.7.2 — Rollback Instructions to V7.7.1

A verified pre-V7.7.2 snapshot is stored at `backups/pre-v7_7_2/` with manifest `backups/pre-v7_7_2/backup_manifest.json`.

## PowerShell Rollback Commands
```powershell
Copy-Item -Recurse -Force backups\pre-v7_7_2\src\v7_7 src\
Copy-Item -Force backups\pre-v7_7_2\api\v77.py api\v77.py
Copy-Item -Force backups\pre-v7_7_2\config\v77.json config\v77.json
Copy-Item -Force backups\pre-v7_7_2\web\evaluation.html web\evaluation.html
Copy-Item -Force backups\pre-v7_7_2\web\evaluation_admin.html web\evaluation_admin.html
Copy-Item -Force backups\pre-v7_7_2\web\js\eval_portal.js web\js\eval_portal.js
Copy-Item -Force backups\pre-v7_7_2\web\js\eval_admin.js web\js\eval_admin.js
Copy-Item -Force backups\pre-v7_7_2\web\css\eval_v77.css web\css\eval_v77.css
```
*Note: The V7.7.2 SQLite schema migration is strictly additive (`response_status`, `simulated_disclaimer_choice`) and non-destructive; existing records remain readable.*
