import csv
import json
import os
import time

import httpx

from src.directory import ROOT

OUT = ROOT / "reports/v6_5"
HOST = "http://127.0.0.1:11434/api/"


def available():
    try:
        return {
            "online": True,
            "models": [
                r["name"]
                for r in httpx.get(HOST + "tags", timeout=3, trust_env=False)
                .raise_for_status()
                .json()["models"]
            ],
        }
    except (httpx.HTTPError, KeyError, ValueError):
        return {"online": False, "models": []}


def questions():
    templates = [
        (
            "recommend",
            "What can I open in {} for $5000?",
            "មានលុយ ៥០០០ ដុល្លារ នៅ{} រកស៊ីអីល្អ?",
            5000,
        ),
        (
            "finance",
            "What is break-even revenue in {}?",
            "នៅ{} បើចង់រួចថ្លៃដើមត្រូវលក់ប៉ុន្មាន?",
            None,
        ),
        ("compare", "Compare the first two in {}.", "នៅ{} ជួយប្រៀបធៀបពីរដំបូងផង។", None),
        (
            "supplier",
            "Coffee suppliers around {}?",
            "នៅ{} មានអ្នកផ្គត់ផ្គង់ coffee អត់?",
            None,
        ),
        ("location", "Show mapped businesses in {}", "ជួយរកហាងលើផែនទីនៅ{}។", None),
        ("correct", "Change my location to {}", "ប្តូរទីតាំងទៅ{}វិញ។", None),
        ("decline", "Guarantee a profit in {}", "នៅ{} ធានាថាខ្ញុំចំណេញបានទេ?", None),
        ("irrelevant", "Football scores in {}?", "លទ្ធផលបាល់ទាត់នៅ{}ម៉េចដែរ?", None),
        (
            "clarify",
            "I have 3000 in {}. Which currency do you need?",
            "ខ្ញុំមាន ៣០០០ នៅ{} ត្រូវប្រាប់រូបិយប័ណ្ណអី?",
            3000,
        ),
        (
            "finance",
            "Reserve $800 for emergencies in {}",
            "នៅ{} ទុកលុយ ៨០០ ដុល្លារ សម្រាប់បន្ទាន់។",
            800,
        ),
    ]
    rows = list(
        csv.DictReader(
            (ROOT / "datasets/processed/economic_census_clean.csv").open(
                encoding="utf-8-sig"
            )
        )
    )
    for i in range(100):
        a, en, km, n = templates[i % 10]
        r = rows[(i * 7 + i // 10) % 25]
        for lang, text, k in [("km", km, "province_kh"), ("en", en, "province")]:
            yield dict(
                id=f"{i}-{lang}",
                language=lang,
                query=text.format(r[k]),
                expected=a,
                amount=n,
                province=r["province"],
            )


def probe(model, q):
    prompt = (
        "Return JSON only with keys tool (recommend, finance, compare, supplier, location, correct, decline for profit guarantees, irrelevant, clarify for missing currency), amount (integer or null), province (English), citation (null because no evidence is provided). Classify this request: "
        + q["query"]
    )
    start = time.perf_counter()
    first = None
    body = ""
    with httpx.stream(
        "POST",
        HOST + "generate",
        json=dict(
            model=model,
            think=False,
            stream=True,
            format="json",
            prompt=prompt,
            options=dict(temperature=0, num_predict=80),
        ),
        timeout=90,
        trust_env=False,
    ) as res:
        res.raise_for_status()
        for line in res.iter_lines():
            item = json.loads(line)
            if item.get("response"):
                first = first or time.perf_counter() - start
                body += item["response"]
            if "error" in item:
                raise ValueError("Provider error")
        if not item.get("done"):
            raise ValueError("Incomplete response")
    elapsed = time.perf_counter() - start
    a = json.loads(body)
    if not isinstance(a, dict) or not a.get("tool"):
        raise ValueError("Invalid output")
    size = sum(
        m["size"]
        for m in httpx.get(HOST + "ps", trust_env=False).json()["models"]
        if m["name"] == model
    )
    return dict(
        model=model,
        id=q["id"],
        language=q["language"],
        seconds=round(elapsed, 4),
        first_token=first,
        tps=item.get("eval_count", 0) * 1e9 / max(1, item.get("eval_duration", 0)),
        resident_bytes=size,
        tool=a.get("tool"),
        correct=int(a.get("tool") == q["expected"]),
        province_ok=int(a.get("province") == q["province"]),
        amount_ok=int(a.get("amount") == q["amount"]),
        unsupported_citation=int(a.get("citation") is not None),
        echo=int(q["query"] in body),
        status="ok",
    )


if __name__ == "__main__":
    import pandas as pd

    qs = list(questions())
    (OUT / "questions.json").write_text(
        json.dumps(qs, ensure_ascii=False, indent=2), encoding="utf8"
    )
    file = OUT / "llm_live.jsonl"
    rows = (
        [json.loads(x) for x in file.read_text().splitlines()] if file.exists() else []
    )
    for model in os.getenv("V65_MODELS", "qwen3:4b,gemma3:4b,qwen3:8b").split(","):
        if model not in available()["models"]:
            continue
        for q in qs:
            if any(x["model"] == model and x["id"] == q["id"] for x in rows):
                continue
            try:
                r = probe(model, q)
            except Exception as err:
                r = dict(
                    model=model,
                    id=q["id"],
                    language=q["language"],
                    status=type(err).__name__,
                )
            with file.open("a") as f:
                f.write(json.dumps(r) + "\n")
            rows.append(r)
            if len(rows) % 10 == 0:
                pd.DataFrame(rows).to_csv(OUT / "llm_comparison.csv", index=False)
    if rows:
        pd.DataFrame(rows).to_csv(OUT / "llm_comparison.csv", index=False)
