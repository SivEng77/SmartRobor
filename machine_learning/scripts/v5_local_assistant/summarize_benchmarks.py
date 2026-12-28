"""Publish observed results from the completed local benchmark."""

from pathlib import Path
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

out = Path("reports/v5")
a = json.loads((out / "evaluation.json").read_bytes())
assert all(a[k]["attempted"] == 114 for k in "ABCD")
fig, ax = plt.subplots(figsize=(8, 3.8), layout="constrained")
for offset, key, color in [
    (-0.17, "median_ms", "#116B6D"),
    (0.17, "p95_ms", "#D18739"),
]:
    bars = ax.barh(
        [i + offset for i in range(4)],
        [a[k][key] / 1000 for k in "ABCD"],
        height=0.32,
        color=color,
        label=key.split("_")[0],
    )
    ax.bar_label(bars, fmt="%.2f", padding=4)
ax.set_yticks(
    range(4),
    [
        f"{v} ({a[k]['executed']})"
        for k, v in zip("ABCD", ["V4 profiles", "Qwen", "Qwen + retrieval", "Hybrid"])
    ],
)
ax.set_xlim(0, max(a[k]["p95_ms"] for k in "ABCD") * 0.0013)
ax.legend(frameon=False)
ax.set_xlabel("Seconds per successful request")
ax.set_title("Local response time by architecture", loc="left", weight="bold")
ax.spines[["right", "top", "left"]].set_visible(False)
fig.savefig(out / "latency.png", dpi=300)
table = "| Arm | Executed | Errors | Median ms | P95 ms | Sampled RSS MB | Parsed intent accuracy |\n|---|---:|---:|---:|---:|---:|---:|\n"
for k in "ABCD":
    r = a[k]
    table += f"| {k} | {r['executed']} | {r['errors']} | {r['median_ms']} | {r['p95_ms']} | {r['peak_sampled_rss_mb']} | {r.get('intent_accuracy', 'N/A')} |\n"
d = a["D"]
counts = []
for key in ["tool_correct", "citation_exists", "financial_equal"]:
    r = d[key]
    counts.append(f"{r['matched']}/{r['tested']}")
(out / "implementation_report.md").write_text(
    f"""# SmartRobor V5 · local verification
24 December 2026 · Windows · D:/AI-Research

## Scope and preservation
The [audit](existing_system_audit.md) describes the inspected code, data and earlier tests. See [file inventory](files.csv) and [source usage](dataset_usage_inventory.csv). The pre-V5 snapshots are in backups/pre-v5-20261224. Of 277 paths on the earlier protected-file list, only api/main.py and api/dashboard.py changed. All 70 existing notebook copies matched the original cells, including stored outputs. Eight active notebook kernel names had reverted to python3 and were restored. The 48 previous active notebooks and 22 archived copies passed their earlier isolated kernel verification after retries. The new series 49–65 ran on the registered smartrobor-ai-research kernel using Python 3.12.10. There are 65 active notebooks.

## Runtime and coverage
[Hardware audit](hardware_analysis.md) records the tested configuration. Local Qwen3 4B ran on the GTX 1660 Ti. CPU intfloat/multilingual-e5-small produced 384-dimensional embeddings for 163 document IDs and 211 chunks. The persistent index combines Qdrant and BM25. Registration and mapped locations remain separate. The model selects approved wording, evidence and an allowed tool. Financial quantities come from Python.

The 226-test baseline expanded to 252 passing tests with one pandas Excel-engine warning. All 18 V5 routes received API checks. The two protected routes also completed two full builds and one unchanged refresh on a separate index, as recorded in [admin checks](admin_checks.json). Chrome at 1440 and 390 pixels exercised V4 pages, V5 pages, streamed chat, new and cleared conversations, report previews and JSON downloads. HTML, JSON and PDF passed API tests. The Khmer PDF received a first-page visual check. Remaining controls have partial coverage.

## Generated diagnostics
Each arm received 114 scenario IDs. A is structured V4 with no native chat for 104 cases. B is Qwen alone. C adds retrieved text. D combines deterministic tools, V4 ranking, neural retrieval and constrained explanation selection. The research classifier is excluded from startup decisions.

{table}
B and C produced 15 invalid JSON responses in total. Those failures remain in the logs. D recorded {d["model_calls"]} successful model selections, {counts[0]} correct tool routes, {counts[1]} resolvable selected citation IDs and {counts[2]} matching financial results. Remaining turns include clarifications and refusals. The first run included two irrelevant answers for unknown identifiers. The follow-up run uses stricter evidence matching. All timing figures are local observations on successful calls with variable background activity.

In eight bilingual target lookups, keyword and hybrid retrieval placed the intended passage first eight times each. Vector search placed it first seven times and second once. No exhaustive relevance labels or independent expert ratings exist. See [protocol](../../docs/v5/evaluation_methodology.md), [results](evaluation.json), [ML table](ml.csv) and [research discussion](../../docs/v5/thesis_results_english.md). Geographic transfer deteriorated sharply. Pre-launch profitability prediction remains disabled.

In the full hybrid run, 30 of 86 tool responses used deterministic fallback. We subsequently corrected the selection prompt to illustrate a valid single-option response. All 30 [targeted retries](prompt_followup.jsonl) used Ollama. This selected retest remains separate from the full benchmark, workbook and timings. Optional document citations may be null. Company counts still require the directory source.

## Reuse
Follow the [exact PowerShell commands](../../docs/v5/installation.md). Use a single API process. Preserve .workbook/v5/local and models/v5. The local service requires no cloud key. Optional Gemini, deployment security, production database, Spring and Flutter integration and external review require further setup. See [limitations](../../docs/v5/limitations.md) and [API contract](../../docs/v5/api_contract.md).
""",
    "utf8",
)
