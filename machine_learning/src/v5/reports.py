import base64, html, json
from src.directory import ROOT
from src.financial_engine import scenarios
from src.recommendation_engine_v2 import catalog
from src.v5.service import Ranking, Finance
from typing import Literal


class Report(Ranking):
    format: Literal["json", "html", "pdf"] = "json"
    finance: Finance | None = None


def sections(q, result):
    rows = result["recommendations"]
    km = q.language == "km"
    t = lambda a, b: b if km else a
    profile = q.model_dump(
        mode="json",
        exclude={"format", "finance", "allow_external", "use_llm", "use_rag"},
    )

    def per(fn):
        return {r["business_name_km" if km else "business_name"]: fn(r) for r in rows}

    def costs(r):
        return {
            k: catalog[r["category"]][k]
            for k in (
                "equipment_cost",
                "initial_inventory",
                "setup_cost",
                "monthly_rent",
                "monthly_salary",
                "monthly_utilities",
                "other_monthly_cost",
            )
        } | {
            k: r["financial"][k]
            for k in (
                "startup_cost",
                "monthly_fixed_cost",
                "working_capital",
                "total_required",
            )
        }

    cash = scenarios(q.finance) if getattr(q, "finance", None) else None
    return [
        (
            t("Executive summary", "សេចក្ដីសង្ខេប"),
            q.province
            + " · "
            + str(len(rows))
            + t(" eligible simulated options", " ជម្រើសតាមការគណនាសន្មត"),
        ),
        (t("Financial profile", "ព័ត៌មានហិរញ្ញវត្ថុ"), profile),
        (t("Opportunities", "ឱកាសអាជីវកម្ម"), per(lambda r: r["explanation"])),
        (
            t("Budget feasibility", "លទ្ធភាពថវិកា"),
            per(
                lambda r: {
                    k: r["financial"][k]
                    for k in ("remaining_available_budget", "funding_gap")
                }
            ),
        ),
        (t("Simulated costs", "ចំណាយសន្មត"), per(costs)),
        (
            t("Market evidence", "ព័ត៌មានទីផ្សារ"),
            per(lambda r: r["location_evidence"]["selected"]["complements"]),
        ),
        (
            t("Mapped competition", "ការប្រកួតប្រជែង"),
            per(
                lambda r: {
                    k: r["registry"][k] for k in ("mapped_in_radius", "radius_m")
                }
            ),
        ),
        (
            t("MoC registration context", "បរិបទចុះបញ្ជី"),
            per(
                lambda r: {
                    k: r["registry"][k]
                    for k in (
                        "category",
                        "registered",
                        "without_gps",
                        "verified_companies",
                    )
                }
            ),
        ),
        (t("Location", "ទីតាំង"), [q.province, q.latitude, q.longitude]),
        (
            t("SWOT hypotheses", "ការវិភាគ SWOT សន្មត"),
            per(
                lambda r: {
                    t("Strength", "ចំណុចខ្លាំង"): r["reasons"][0],
                    t("Weakness", "ចំណុចខ្សោយ"): r["limitations"][0],
                    t("Opportunity", "ឱកាស"): t(
                        "Test nearby partnerships", "សាកល្បងសហការក្នុងតំបន់"
                    ),
                    t("Threat", "ការគំរាមកំហែង"): t(
                        "Unmeasured competitors", "គូប្រកួតមិនបានកត់ត្រា"
                    ),
                }
            ),
        ),
        (t("Risks", "ហានិភ័យ"), per(lambda r: r["risk"])),
        (
            t("Break-even revenue", "ចំណូលរួចថ្លៃ"),
            per(lambda r: r["financial"]["break_even_revenue"]),
        ),
        (
            t(
                "Cash scenarios for separate user inputs",
                "សេណារីយ៉ូសាច់ប្រាក់តាមទិន្នន័យដាច់ដោយឡែក",
            ),
            cash
            or t(
                "Enter expense, margin and revenue inputs.",
                "សូមបញ្ចូលចំណាយ អត្រាចំណេញ និងចំណូល។",
            ),
        ),
        (
            t("Checklist", "បញ្ជីផ្ទៀងផ្ទាត់"),
            t(
                "Check lease, rent, supplier terms and foot traffic.",
                "ពិនិត្យកិច្ចសន្យា ថ្លៃជួល អ្នកផ្គត់ផ្គង់ និងចំនួនអ្នកដំណើរ។",
            ),
        ),
        (t("Next steps", "ជំហានបន្ទាប់"), per(lambda r: r["recommended_actions"])),
        (
            t("Evidence", "ប្រភព"),
            [r["source"] for r in result.get("citations", [])]
            or ["V4 · MoC · OSM · Census 2022"],
        ),
        (
            t("Assumptions and limitations", "សន្មត និងដែនកំណត់"),
            t(
                "Costs are simulated. Registration does not prove operation. Scores are not profit probabilities.",
                "ចំណាយជាការសន្មត។ ការចុះបញ្ជីមិនបញ្ជាក់ការដំណើរការទេ។ ពិន្ទុមិនមែនជាប្រូបាប៊ីលីតេនៃប្រាក់ចំណេញទេ។",
            ),
        ),
    ]


def render(items, language):
    font = base64.b64encode((ROOT / "web/assets/khmer.woff2").read_bytes()).decode()
    esc = lambda x: html.escape(str(x))

    def block(x):
        if isinstance(x, dict):
            return (
                "<dl>"
                + "".join(
                    "<dt>" + esc(k).replace("_", " ") + "</dt><dd>" + block(v) + "</dd>"
                    for k, v in x.items()
                )
                + "</dl>"
            )
        if isinstance(x, (list, tuple)):
            return "<ul>" + "".join("<li>" + block(v) + "</li>" for v in x) + "</ul>"
        return "—" if x is None else esc(x)

    return (
        '<!doctype html><html lang="'
        + language
        + '"><meta charset="utf-8"><title>SmartRobor V5</title><style>@font-face{font-family:Khmer;src:url(data:font/woff2;base64,'
        + font
        + ")}body{font:14px/1.65 Arial,Khmer,sans-serif;margin:30px auto;max-width:800px;color:#14384a}h1,h2{color:#066c65;break-after:avoid}h2{font-size:18px;border-top:1px solid #bee1dc;padding-top:12px}dt{font-weight:bold;break-after:avoid}dd{margin:0 0 6px 20px;overflow-wrap:anywhere}ul{padding-left:20px}li{break-inside:avoid}</style><body><h1>SmartRobor AI V5</h1>"
        + "".join(
            f"<h2>{i}. {esc(k)}</h2>" + block(v) for i, (k, v) in enumerate(items, 1)
        )
        + "</body></html>"
    )


def pdf(content):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        try:
            page = browser.new_page()
            page.set_content(content)
            page.evaluate("document.fonts.ready")
            return page.pdf(
                format="A4",
                margin={k: "17mm" for k in ["left", "right", "top", "bottom"]},
                print_background=True,
            )
        finally:
            browser.close()
