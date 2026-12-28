# Local verification

Use PowerShell from D:\AI-Research. The prepared database and reports already exist. The environment has Python 3.12, RapidFuzz and Playwright. Chrome is required for the optional browser scripts.

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip check
python -m pytest -q -p no:cacheprovider --basetemp=".workbook/pytest-$([guid]::NewGuid())"
python -m uvicorn api.main:app --reload
```

Visit http://127.0.0.1:8000/ui#directory and http://127.0.0.1:8000/docs. For UI smoke tests use a local test instance without the optional service token. In another activated terminal run the following.

```powershell
python tests/browser/verify_business_directory_v4.py
python -m tests.browser.verify_directory_review_v4
python tests/browser/verify_location_search.py
python tests/browser/verify_dashboard.py
```

## Offline research rebuild

Stop writers. Back up datasets/v4, reports/v4, models/v4 and notebooks 37–48 before regenerating. Preserve independent labels separately. Keep the original snapshots and V2 and V3 inputs in place. Use an activated environment. Generated V4 filenames are deterministic and will be refreshed.

```powershell
$env:PYTHONUTF8='1'
python -m scripts.v4_business_directory.extract_osm_businesses
python -m scripts.v4_business_directory.build_directory
python -m scripts.v4_business_directory.audit_sources_and_search
python -m scripts.v4_business_directory.train_models
python -m scripts.v4_business_directory.evaluate_activity_similarity
python -m scripts.v4_business_directory.compare_recommendations
python -m scripts.v4_business_directory.build_notebooks
```

Check that the counts agree with the audit and that no new activity rows are counted as additional companies. Browser verification should show no pin for M1000000083. Review endpoints must return 403 without a separate review token. Keep the database and reports private.