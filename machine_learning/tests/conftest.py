import os
from uuid import uuid4

import pytest


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    """Isolate runs even when Windows sessions share a username but have different permissions."""
    # Inherit workspace permissions instead of pytest's private temporary-directory ACL.
    if os.name == "nt" and config.getini("cache_dir") == ".workbook/pytest-cache-shared":
        (config.rootpath / config.getini("cache_dir")).mkdir(parents=True, exist_ok=True)

    if not config.option.basetemp and not os.environ.get("PYTEST_DEBUG_TEMPROOT"):
        root = config.rootpath / ".workbook" / "pytest-tmp"
        root.mkdir(parents=True, exist_ok=True)
        run_dir = root / uuid4().hex
        config.option.basetemp = str(run_dir)

        def remove_empty_run():
            if run_dir.is_dir() and not any(run_dir.iterdir()):
                run_dir.rmdir()

        config.add_cleanup(remove_empty_run)


@pytest.fixture(autouse=True)
def isolated_token(monkeypatch):
    """Keep local TestClient cases independent of the host service secret."""
    monkeypatch.delenv("SMARTROBOR_TOKEN", raising=False)
