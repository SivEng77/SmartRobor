"""Archive generated artifacts before a research rerun."""

from datetime import datetime
from pathlib import Path
from shutil import copy2, copytree

run = Path("backups") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
for folder in ["reports/v2", "docs", "config", "scripts", "src", "api", "tests"]:
    if Path(folder).exists():
        copytree(
            folder,
            run / folder,
            ignore=lambda _, files: [f for f in files if f == "__pycache__"],
        )
for pattern in [
    "reports/*.csv",
    "reports/*.md",
    "datasets/v2/*.csv",
    "notebooks/1[4-9]*ipynb",
    "notebooks/2*ipynb",
    "models/v2/*.json",
]:
    for f in Path(".").glob(pattern):
        (run / f.parent).mkdir(exist_ok=True, parents=True)
        copy2(f, run / f)
print("Archived to", run)
