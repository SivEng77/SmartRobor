# Documentation

Paths in commands are relative to the project root. Version folders preserve the research methods and results of earlier releases.

| Topic | Guides |
|---|---|
| Getting started | [Orientation](getting_started/start_here.md) · [Run and test](getting_started/run_and_test.md) · [How the AI works](getting_started/how_the_ai_works.md) |
| Architecture | [Overview](architecture/overview.md) · [AI workflow](architecture/ai_workflow.md) · [Runtime files](architecture/runtime_files.md) |
| API and clients | [API reference](integration/SMARTROBOR_AI_API_REFERENCE.md) · [Flutter](integration/flutter_integration.md) · [Laravel](integration/laravel_integration.md) |
| Data | [Dataset guide](datasets/guide.md) · [Registry](datasets/registry.md) · [Data dictionary](data_dictionary.md) |
| Models | [Model guide](machine_learning/guide.md) · [Registry](machine_learning/registry.md) · [Retrieval](llm_rag/) |
| Business planning | [Recommendations](recommendation/) · [Financial calculations](financial/) |
| Research | [Research evaluation](thesis/research_evaluation.md) · [Study materials](thesis/human_evaluation/) · [Defense guide](thesis/defense_guide.md) |
| Maintenance | [Status](project/status.md) · [Progress](project/progress.md) · [Handover](project/handover.md) · [Release notes](project/release_notes.md) |

## Folder conventions

- `api/`, `src/`, `web/`, and `config/` hold application code and configuration.
- [Scripts](../scripts/README.md) use the release and research area, such as `scripts/v4_business_directory/`. Executable filenames start with an action, such as `compare_recommendations.py`.
- [Tests](../tests/) use the `test_*.py` convention. [Notebooks](../notebooks/README.md) retain their research sequence numbers.
- `datasets/`, `models/`, and `reports/` preserve research inputs and results.
- Guides use lowercase names with underscores. Each directory can use `README.md` as its index.
- Some source documents remain directly under `docs/`. The [knowledge indexer](../src/v5/knowledge.py) uses those paths in citations. Generated API snapshots also have fixed paths used by the [smoke checks](../scripts/maintenance/run_api_smoke_tests.py).
