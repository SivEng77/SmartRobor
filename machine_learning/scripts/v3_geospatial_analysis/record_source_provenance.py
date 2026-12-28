"""Record recursive archive provenance without running embedded scripts."""

import io
import zipfile
from hashlib import sha256
from pathlib import Path

import pandas as pd

root = Path("datasets/v3/source")
out = Path("reports/v3")
for p in (root, out):
    p.mkdir(parents=True, exist_ok=True)
rows = []


def visit(name, data, extract):
    h = sha256(data).hexdigest()
    rows.append((name, len(data), h))
    if name.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for i in z.infolist():
                if not i.is_dir():
                    visit(name + "/" + i.filename, z.read(i), extract)
    elif extract and Path(name).suffix.lower() in [
        ".dta",
        ".sqlite",
        ".csv",
        ".xlsx",
        ".txt",
        ".pdf",
        ".pbf",
    ]:
        target = root / Path(name).name
        if target.exists() and sha256(target.read_bytes()).hexdigest() != h:
            target = root / (h[:10] + "_" + target.name)
        target.write_bytes(data)


files = sorted(
    {
        p
        for d in [
            Path.home() / "Downloads",
            Path("."),
            Path.home() / ".codex/attachments",
        ]
        for p in d.rglob("SmartRobor*.zip")
    }
)
primary = next(
    (
        p
        for n in [
            "SmartRobor-Cambodia-All (1)(1).zip",
            "SmartRobor-Cambodia-All (1).zip",
        ]
        for p in files
        if p.name == n
    ),
    None,
)
if not primary:
    raise FileNotFoundError("SmartRobor source archive")
for p in files:
    visit(p.name, p.read_bytes(), p == primary)
pd.DataFrame(rows, columns=["member", "bytes", "sha256"]).to_csv(
    out / "archive_manifest.csv", index=False
)
print(primary, len(rows))
