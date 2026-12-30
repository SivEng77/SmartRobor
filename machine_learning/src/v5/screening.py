"""Province-level planning without invented site coordinates."""

import csv
from functools import lru_cache
from fastapi import HTTPException
from src.core.runtime_assets import require_runtime_assets, resolve_dataset_path
from src.directory import CONFIG, OSM, ROOT, connect
from src.financial_engine import Budget, Finance, calculate
from src.recommendation_engine_v2 import catalog, km_names, score


@lru_cache(1)
def census():
    require_runtime_assets("Economic Census 2022 dataset", ("datasets/processed/economic_census_clean.csv",))
    with resolve_dataset_path("datasets/processed/economic_census_clean.csv").open(
        encoding="utf-8-sig"
    ) as f:
        return {r["province"]: r for r in csv.DictReader(f)}


def preliminary(ctx):
    try:
        b = Budget.model_validate(
            {k: v for k, v in ctx.items() if k in Budget.model_fields}
        )
        limit = int(ctx.get("top_n", 5))
        rent = float(ctx.get("max_monthly_rent", float("inf")))
        space = float(ctx.get("available_space", float("inf")))
        if (
            not 1 <= limit <= 10
            or rent < 0
            or space <= 0
            or ctx["province"] not in census()
        ):
            raise ValueError()
    except (ValueError, TypeError, OverflowError):
        raise HTTPException(
            422, "Check budget, reserve, province, space and rent"
        ) from None
    province = ctx["province"]
    result = dict(
        mode="PRELIMINARY",
        engine_version="5.1",
        province=province,
        currency=b.currency,
        profitability_enabled=False,
        recommendations=[],
        excluded={},
        total_recommendations=0,
    )
    if b.currency != "USD" or ctx.get("business_type", "PHYSICAL") != "PHYSICAL":
        return result | dict(reason="USD_PHYSICAL")
    preferred = ctx.get("preferred_categories", [])
    choices = (
        ctx.get("categories_to_compare") or preferred
        if ctx["intent"] == "compare_businesses"
        else catalog
    )
    rows = []
    for cat in dict.fromkeys(choices):
        if cat not in catalog or cat in ctx.get("excluded_categories", []):
            continue
        r = catalog[cat]
        if r["data_source"] != "SIMULATED" or r["currency"] != b.currency:
            continue
        f = calculate(
            Finance(
                **b.model_dump(),
                **{
                    k: r[k]
                    for k in Finance.model_fields
                    if k in r and k not in Budget.model_fields
                },
            )
        )
        failures = [
            k
            for k, v in [
                ("budget", f["funding_gap"] > 0),
                ("rent", r["monthly_rent"] > rent),
                ("space", r["minimum_space"] > space),
            ]
            if v
        ]
        if failures:
            result["excluded"][cat] = failures
            continue
        available = float(b.investment_budget - b.emergency_reserve)
        values = dict.fromkeys(CONFIG["weights"])
        values["budget"] = (
            100 * float(f["remaining_available_budget"]) / available if available else 0
        )
        if preferred:
            values["preference"] = 100 * int(cat in preferred)
        points, coverage, weights = score(values, CONFIG["weights"])
        rows.append(
            dict(
                category=cat,
                business_name=r["business"],
                business_name_km=km_names[cat],
                financial=f,
                basis="SIMULATED",
                emergency_reserve=str(b.emergency_reserve),
                suitability_score=points,
                evidence_coverage_pct=coverage,
                effective_weights=weights,
                score_breakdown=values,
            )
        )
    rows.sort(
        key=lambda r: (
            -r["suitability_score"],
            r["financial"]["total_required"],
            r["category"],
        )
    )
    with connect() as c:
        for i, row in enumerate(rows[:limit], 1):
            cat = row["category"]
            mapped = c.execute(
                """select count(distinct id) from locations join categories using(id) where province=? and subcategory=? and location_precision in ('MAPPED_LOCATION','VERIFIED_GPS') and id not in (select id from possible_duplicates)""",
                (province, cat),
            ).fetchone()[0]
            registered = c.execute(
                "select count(*) from registry_context where province=? and category=?",
                (province, OSM[cat]),
            ).fetchone()[0]
            row.update(
                rank=i,
                registry=dict(
                    category=OSM[cat],
                    province=province,
                    mapped_in_province=mapped,
                    registered=registered,
                    mapped_in_radius=None,
                    radius_m=None,
                ),
            )
            result["recommendations"].append(row)
    result["total_recommendations"] = len(result["recommendations"])
    return result


def describe(data, ctx, missing):
    km = ctx["language"] == "km"

    def t(en, kh):
        return kh if km else en

    province = data["province"]
    meta = census().get(province, {})
    name = meta.get("province_kh", province) if km else province
    pre = data.get("mode") == "PRELIMINARY"
    rows = data["recommendations"]
    total = meta.get("total_establishments")
    lines = ["## " + t("Options in ", "ជម្រើសអាជីវកម្មនៅ") + name]
    if (
        data.get("reason") == "USD_PHYSICAL"
        or ctx.get("currency") != "USD"
        or ctx.get("business_type", "PHYSICAL") != "PHYSICAL"
    ):
        return t(
            "Only physical shops with USD estimates are available. Please confirm a USD budget and a physical site.",
            "បច្ចុប្បន្នមានតែគំរូហាងផ្ទាល់ដែលគិតជាដុល្លារ។ សូមបញ្ជាក់ថវិកាជាដុល្លារ និងទីតាំងហាង។",
        )
    if not rows:
        return t(
            "No eligible options for these constraints. Check the required capital, rent ceiling, space and local evidence before relaxing a limit.",
            "គ្មានជម្រើសសមស្របតាមលក្ខខណ្ឌនេះទេ។ សូមពិនិត្យដើមទុន កម្រិតថ្លៃជួល ទំហំហាង និងទិន្នន័យទីតាំងឡើងវិញ។",
        )
    reserve = ctx.get("emergency_reserve", 0)
    months = ctx.get("working_capital_months", 3)
    budget = ctx["investment_budget"]
    lines.append(
        t(
            f"Simulated USD estimates for a budget of {budget:g} with {months} months of working capital and a reserve of {reserve}.",
            f"នេះជាការប៉ាន់ស្មានតាមគំរូសម្រាប់ដើមទុន {budget:g} ដុល្លារ ដោយគិតទុនបង្វិល {months} ខែ និងប្រាក់បម្រុង {reserve} ដុល្លារ។",
        )
        if isinstance(budget, (int, float))
        else t("Simulated estimates in USD.", "តម្លៃប៉ាន់ស្មានជាដុល្លារតាមគំរូ។")
    )
    if pre:
        lines.append(
            t(
                "Preliminary scores reflect budget headroom and any stated category preference. Site suitability remains unverified.",
                "ពិន្ទុបឋមផ្អែកលើប្រាក់នៅសល់ និងប្រភេទអាជីវកម្មដែលអ្នកពេញចិត្ត។ ត្រូវពិនិត្យទីតាំងជាក់ស្តែងបន្ថែម។",
            )
        )
    if total:
        lines.append(
            t(
                f"The 2022 census counted {total} establishments across all sectors. This does not measure current demand.",
                f"ជំរឿនឆ្នាំ២០២២ រាប់បានមូលដ្ឋានអាជីវកម្មចំនួន {total} ក្នុងគ្រប់វិស័យ។ ចំនួននេះមិនបញ្ជាក់តម្រូវការបច្ចុប្បន្នទេ។",
            )
        )
    for row in rows:
        f = row["financial"]
        reg = row["registry"]
        cat = row["category"]
        mapped = reg.get("mapped_in_province") if pre else reg["mapped_in_radius"]
        scope = (
            t("in the province", "ក្នុងខេត្ត")
            if pre
            else t(f"within {reg['radius_m']} m", f"ក្នុងរង្វង់ {reg['radius_m']} ម៉ែត្រ")
        )
        title = row["business_name_km" if km else "business_name"]
        risk = t(
            "Slow sales may leave fixed costs uncovered.",
            "ការលក់យឺតអាចធ្វើឱ្យចំណូលមិនគ្រប់ចំណាយថេរ។",
        )
        if cat in ("restaurant", "cafe", "fast_food", "convenience"):
            risk = t(
                "Spoilage and rising input costs can reduce the margin.",
                "ទំនិញខូច និងថ្លៃវត្ថុធាតុដើមកើនអាចកាត់បន្ថយចំណេញ។",
            )
        if cat == "clothes":
            risk = t(
                "Unsold sizes and styles tie up cash.", "ទំហំ និងម៉ូដដែលលក់មិនអស់អាចធ្វើឱ្យកប់ទុន។"
            )
        if cat in ("hotel", "guest_house"):
            risk = t(
                "Low occupancy can strain cash flow.", "បន្ទប់ទំនេរច្រើនអាចធ្វើឱ្យខ្វះសាច់ប្រាក់។"
            )
        next_step = t(
            "Get local rent quotes and count visitors before signing a lease.",
            "សួរថ្លៃជួល និងរាប់អ្នកឆ្លងកាត់មុនចុះកិច្ចសន្យា។",
        )
        advantage = t(
            f"Fits the budget with USD {f['remaining_available_budget']} left.",
            f"សមនឹងថវិកា និងសល់ {f['remaining_available_budget']} ដុល្លារ។",
        )
        downside = t(
            f"Monthly fixed commitment of USD {f['monthly_fixed_cost']}.",
            f"ត្រូវចំណាយថេរ {f['monthly_fixed_cost']} ដុល្លាររាល់ខែ។",
        )
        evidence = t(
            f"{mapped} mapped {row['business_name']} features {scope}. {reg['registered']} broader sector registrations in scope. Registration does not confirm operation.",
            f"ផែនទីបង្ហាញទីតាំង{title}ចំនួន {mapped} {scope}។ មានការចុះបញ្ជីក្នុងក្រុមវិស័យពាក់ព័ន្ធចំនួន {reg['registered']}។ ការចុះបញ្ជីមិនបញ្ជាក់ថាកំពុងប្រតិបត្តិការទេ។",
        )
        row.update(
            market_information=dict(census_2022=total, province=province),
            competition_evidence=evidence,
            risk_factors=[risk],
            sources=[
                "SmartRobor Financial Simulation",
                "OpenStreetMap",
                "Ministry of Commerce Cambodia",
            ]
            + (["Cambodia Economic Census 2022"] if total else []),
        )
        for k, v in [
            ("advantages", advantage),
            ("disadvantages", downside),
            ("recommended_actions", next_step),
        ]:
            row.setdefault(k, [v])
        row["explanation"] = t(
            f"Requires USD {f['total_required']}. Break-even sales are USD {f['break_even_revenue']} per month.",
            f"ត្រូវការទុន {f['total_required']} ដុល្លារ។ ត្រូវលក់បាន {f['break_even_revenue']} ដុល្លារក្នុងមួយខែដើម្បីរួចថ្លៃ។",
        )
        lines.extend(
            [
                f"### {row['rank']}. {title} · {row['suitability_score']}/100",
                row["explanation"],
                advantage,
                downside,
                evidence,
                t("Risk · ", "ហានិភ័យ · ") + risk,
            ]
        )
    if len(rows) < int(ctx.get("top_n", 5)) and ctx["intent"] != "compare_businesses":
        lines.append(
            t(
                "Fewer options passed the budget, rent, space and available profile checks.",
                "មានតែជម្រើសខាងលើដែលឆ្លងកាត់ការពិនិត្យថវិកា ថ្លៃជួល ទំហំ និងទិន្នន័យដែលមាន។",
            )
        )
    lines += ["## " + t("Next steps", "ជំហានបន្ទាប់"), next_step]
    return "\n".join(lines)
