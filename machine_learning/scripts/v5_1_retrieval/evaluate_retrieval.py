"""Eight controlled label checks. Use a separate read copy of the built local index."""

from src.v5 import knowledge as kb
from pathlib import Path
import json, shutil, tempfile

out = Path("reports/v5_1")
copy = Path(tempfile.mkdtemp(dir=".workbook/v51")) / "index"
source = Path(".workbook/v5/eval-index")
if (
    not source.exists()
    or (source / "records.json").read_bytes()
    != (kb.INDEX / "records.json").read_bytes()
):
    source = kb.INDEX
shutil.copytree(source, copy, ignore=shutil.ignore_patterns(".lock"))
kb.INDEX = copy
results = []
for q in json.loads((kb.BASE / "questions.json").read_bytes()):
    if "reference" not in q:
        continue
    for mode in ["keyword", "vector", "hybrid"]:
        rows = kb.retrieve(kb.Query(q=q["message"], language=q["language"], mode=mode))
        results.append(
            dict(
                id=q["id"],
                mode=mode,
                expected=q["reference"],
                ids=[x["record_id"] for x in rows],
                first=bool(rows and rows[0]["record_id"] == q["reference"]),
                unique=len({x["document_id"] for x in rows}) == len(rows),
            )
        )
(out / "retrieval.json").write_text(json.dumps(results, indent=2))
