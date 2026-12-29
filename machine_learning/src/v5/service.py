"""Validated tool dispatch. Client-held context avoids global conversation state."""

from concurrent.futures import ThreadPoolExecutor, TimeoutError
from time import perf_counter
import re
from typing import Literal
from pydantic import Field, field_validator
from fastapi import HTTPException
from api import v4
from api.v2 import Category, Compare, risk
from src.financial_engine import Strict, Finance, scenarios
from src.recommendation_engine_v2 import Profile, catalog
from src.geographic_engine import areas, project, Point
from src.v5.intent import extract
from src.v5.screening import preliminary, describe
from src.v5.knowledge import Query, retrieve
from src.v5.llm.providers import plan


class Chat(Strict):
    message: str = Field(min_length=1, max_length=600)
    context: dict = Field(default_factory=dict, max_length=40)
    language: Literal["km", "en", "auto"] | None = None
    allow_external: bool = False
    use_llm: bool = True
    use_rag: bool = True
    finance: Finance | None = None

    @field_validator("context")
    @classmethod
    def check_context(cls, ctx):
        for key, val in ctx.items():
            if val is None:
                continue
            if key in (
                "categories_to_compare",
                "preferred_categories",
                "provinces",
                "secondary_intents",
                "excluded_categories",
            ):
                if (
                    not isinstance(val, list)
                    or len(val) > 25
                    or any(not isinstance(x, str) for x in val)
                ):
                    raise ValueError("Invalid list")
            elif key in (
                "latitude",
                "longitude",
                "investment_budget",
                "emergency_reserve",
                "available_space",
                "max_monthly_rent",
            ):
                import math

                if not isinstance(val, (int, float, str)) or not math.isfinite(
                    float(val)
                ):
                    raise ValueError("Invalid number")
                if key in ("latitude", "longitude"):
                    ctx[key] = float(val)
            elif not isinstance(val, (str, int, float, bool)):
                raise ValueError("Invalid context")
        if ctx.get("language") == "auto":
            ctx.pop("language")
        if ctx.get("language", "en") not in ("km", "en"):
            raise ValueError("Invalid language")
        return {key: value for key, value in ctx.items() if value is not None}


class Ranking(Profile):
    top_n: int = Field(default=5, ge=1, le=10)
    use_llm: bool = True
    use_rag: bool = True
    allow_external: bool = False


class Comparison(Compare):
    use_llm: bool = True
    use_rag: bool = True
    allow_external: bool = False


class Regions(Strict):
    provinces: list[str] = Field(min_length=2, max_length=25)
    category: str | None = None


class Empty(Strict):
    pass


def directory(q, source):
    args = q.model_copy(
        update={
            "source": source,
            **({"registration_status": "REGISTERED"} if source == "MoC" else {}),
        }
    )
    return v4.search(args, near=source == "OSM" and q.latitude is not None)


def suppliers(q):
    args = q.model_copy(
        update={
            "category": "Wholesale",
            "source": "MoC",
            "registration_status": "REGISTERED",
        }
    )
    return v4.search(args) | dict(
        label="Unverified wholesale candidates", product_fit=None
    )


def compare_regions(q):
    if any(p not in areas for p in q.provinces):
        raise ValueError("Unknown province")
    return {
        p: directory(v4.Filters(province=p, category=q.category, page_size=1), "MoC")[
            "total"
        ]
        for p in q.provinces
    }


def rank(q):
    result = v4.recommend(q, getattr(q, "categories_to_compare", None))
    km = q.language == "km"
    for r in result["recommendations"]:
        f = r["financial"]
        r.update(
            emergency_reserve=str(q.emergency_reserve),
            basis="SIMULATED",
            advantages=r["reasons"],
            disadvantages=r["limitations"],
            skills=["គ្រប់គ្រងសាច់ប្រាក់", "សេវាអតិថិជន"]
            if km
            else ["Cash management", "Customer service"],
            explanation=(
                f"លំដាប់ទី {r['rank']} · {r['business_name_km']}។ ទុនត្រូវការ {f['total_required']} USD។ សល់ {f['remaining_available_budget']} USD តាមការគណនាសន្មត។"
                if km
                else f"Rank {r['rank']} · {r['business_name']}. The simulated requirement of USD {f['total_required']} leaves USD {f['remaining_available_budget']} after reserves."
            ),
            sources=[
                "V4 eligibility and ranking",
                "SIMULATED USD profiles",
                "OSM",
                "MoC",
                "Economic Census 2022",
            ],
        )
    return result


def report_tool(q):
    from src.v5.reports import sections

    result = rank(q)
    return result | dict(sections=sections(q, result))


TOOLS = {
    "recommend_business": (Ranking, rank),
    "compare_businesses": (Comparison, rank),
    "generate_business_report": (Ranking, report_tool),
    "analyze_competition": (Category, v4.market),
    "analyze_location": (Category, v4.market),
    "search_moc_companies": (v4.Filters, lambda q: directory(q, "MoC")),
    "search_map_businesses": (v4.Filters, lambda q: directory(q, "OSM")),
    "search_suppliers": (v4.Filters, suppliers),
    "compare_registrations": (Regions, compare_regions),
    "assess_business_risk": (Finance, lambda q: risk(q).model_dump()),
    "retrieve_business_knowledge": (Query, retrieve),
    "retrieve_market_statistics": (Empty, lambda _: v4.statistics()),
    **{
        k: (Finance, scenarios)
        for k in [
            "calculate_cash_flow",
            "calculate_funding_gap",
            "calculate_break_even",
            "analyze_financial_feasibility",
        ]
    },
}
POOL = ThreadPoolExecutor(4)


def execute(tool, args):
    if tool not in TOOLS:
        raise HTTPException(422, "Tool unavailable")
    schema, fn = TOOLS[tool]
    try:
        validated = schema.model_validate(args)
    except ValueError:
        raise HTTPException(
            422, "Check tool parameters, location and financial constraints"
        ) from None
    task = POOL.submit(fn, validated)
    try:
        return task.result(timeout=45)
    except TimeoutError:
        task.cancel()
        raise HTTPException(504, "Tool timed out")


def advice(km):
    return (
        [
            "ពិនិត្យតម្លៃជួលពិតមុនសម្រេចចិត្ត។",
            "សូមស្ទង់មតិអតិថិជននៅទីតាំងផ្ទាល់។",
            "ផ្ទៀងផ្ទាត់ការបើកដំណើរការជាមួយអាជីវកម្មផ្ទាល់។",
            "ផ្ទៀងផ្ទាត់តម្លៃ និងការដឹកជញ្ជូនជាមួយអ្នកផ្គត់ផ្គង់។",
            "ពិនិត្យថវិកាបម្រុង និងចំណាយថេរ។",
        ]
        if km
        else [
            "Check local rent quotes before committing.",
            "Interview prospective customers at the site.",
            "Confirm operating status directly.",
            "Verify supplier prices and delivery terms.",
            "Review reserves and fixed expenses.",
        ]
    )


def guidance(intent, km):
    options = advice(km)
    schema = TOOLS[intent][0]
    if schema == Finance:
        return [
            options[4],
            "សូមផ្ទៀងផ្ទាត់អត្រាចំណេញ និងចំណូល។"
            if km
            else "Check the margin and revenue assumptions.",
        ]
    if schema == Query:
        return [
            "សូមពិនិត្យប្រភព និងដែនកំណត់។" if km else "Check the source and its limitations."
        ]
    if schema in (v4.Filters, Regions, Empty):
        return (
            [options[2], options[3]] if intent == "search_suppliers" else [options[2]]
        )
    if schema in (Ranking, Comparison):
        return [
            "លំដាប់ផ្អែកលើជម្រើសដែលឆ្លងកាត់ការពិនិត្យថវិកា។"
            if km
            else "The ranking considers options that pass the budget checks.",
            options[0],
            options[4],
        ]
    return [options[1], options[2]]


def citations(intent):
    sources = ["datasets/v4/directory.sqlite"]
    if intent in (
        "recommend_business",
        "compare_businesses",
        "generate_business_report",
        "analyze_competition",
        "analyze_location",
    ):
        sources += [
            "datasets/v3/points.csv",
            "datasets/processed/economic_census_clean.csv",
        ]
    if intent in (
        "recommend_business",
        "compare_businesses",
        "generate_business_report",
    ):
        sources += [
            "datasets/processed/business_market_analysis_simulated.csv",
            "config/v4.json",
        ]
    if TOOLS[intent][0] == Finance:
        sources = ["src/financial_engine.py", "User inputs"]
    if intent == "retrieve_business_knowledge":
        sources = []
    return [
        dict(
            id=f"T{i}",
            source=s,
            status="SIMULATED" if "simulated" in s else "DERIVED",
            text=intent,
        )
        for i, s in enumerate(sources)
    ]


def enrich(result, q, message, tool):
    evidence = (
        retrieve(
            Query(
                q=message,
                k=3,
                language=q.language,
                category=q.preferred_categories[0] if q.preferred_categories else None,
                province=None if q.preferred_categories else q.province,
            )
        )
        if q.use_rag
        else []
    )
    evidence = [
        r
        for r in evidence
        if r.get("category") in q.preferred_categories
        or r.get("province") == q.province
    ]
    selected = (
        plan(
            message,
            tool,
            evidence,
            guidance(tool, q.language == "km"),
            q.allow_external,
        )
        if q.use_llm
        else None
    )
    return (
        result
        | dict(
            provider="deterministic",
            model=None,
            tokens=None,
            citations=citations(tool) + evidence,
            tools=[tool],
            explanation=advice(q.language == "km")[0],
        )
        | (selected or {})
    )


def direct(q, tool="recommend_business"):
    start = perf_counter()
    result = execute(tool, q.model_dump(include=set(TOOLS[tool][0].model_fields)))
    message = (
        (
            "អាជីវកម្ម ទុនបង្វិល "
            if q.language == "km"
            else "Business startup costs working capital "
        )
        + q.province
        + " "
        + " ".join(q.preferred_categories)
    )
    return enrich(result, q, message, tool) | dict(
        latency_ms=round((perf_counter() - start) * 1000, 2)
    )


LABELS = {
    "province": "ខេត្ត",
    "latitude": "រយៈទទឹង",
    "longitude": "រយៈបណ្ដោយ",
    "investment_budget": "ដើមទុន",
    "currency": "រូបិយប័ណ្ណ",
    "emergency_reserve": "ប្រាក់បម្រុង",
    "max_monthly_rent": "ថ្លៃជួលអតិបរមា",
    "available_space": "ផ្ទៃក្រឡា (m²)",
    "category": "ប្រភេទអាជីវកម្ម",
    "categories_to_compare": "ប្រភេទអាជីវកម្មពីរ",
    "finance": "ចំណាយ និងអត្រាចំណេញ",
}


def chat(q):
    start = perf_counter()
    ctx = extract(q.message, q.context, q.language)
    intent = ctx["intent"]
    km = ctx["language"] == "km"

    def choose(en, kh):
        return kh if km else en

    def answer(text, **extra):
        return (
            dict(
                context=ctx,
                intent=intent,
                primary_intent=intent,
                secondary_intents=ctx["secondary_intents"],
                answer=text,
                latency_ms=round((perf_counter() - start) * 1000, 2),
                provider="deterministic",
                model=None,
                tokens=None,
                tools=[],
                citations=[],
                missing=[],
            )
            | extra
        )

    if intent == "blocked":
        return answer(
            choose(
                "I can only use approved business tools.",
                "ខ្ញុំអាចប្រើតែឧបករណ៍អាជីវកម្មដែលបានអនុញ្ញាត។",
            )
        )
    if intent == "unsupported":
        return answer(
            choose(
                "Pre-launch profit prediction is disabled.",
                "ការព្យាករណ៍ប្រាក់ចំណេញមុនបើកអាជីវកម្មត្រូវបានបិទ។",
            ),
            citations=[
                dict(id="P", source="reports/v4/city_shift.csv", status="DERIVED")
            ],
        )
    if not isinstance(intent, str) or intent not in TOOLS:
        raise HTTPException(422, "Invalid context")
    schema = TOOLS[intent][0]
    args = {k: v for k, v in ctx.items() if k in schema.model_fields}
    required = []
    if schema in [Ranking, Comparison, Category]:
        if not ctx.get("province") and all(
            ctx.get(k) != None for k in ("latitude", "longitude")
        ):
            point = Point(*project.transform(ctx["longitude"], ctx["latitude"]))
            names = [k for k, v in areas.items() if v.covers(point)]
            if len(names) == 1:
                ctx["province"] = args["province"] = names[0]
        required = ["province", "latitude", "longitude"]
        if schema == Category:
            required += ["category"]
        else:
            required += [
                "investment_budget",
                "currency",
                "emergency_reserve",
                "max_monthly_rent",
                "available_space",
            ]
            if schema == Comparison:
                required += ["categories_to_compare"]
                if len(ctx.get("preferred_categories", [])) >= 2:
                    args["categories_to_compare"] = ctx["preferred_categories"]
    if schema == Finance:
        if q.finance:
            args = q.finance.model_dump()
        else:
            required = ["finance"]
    if schema in [v4.Filters, Regions]:
        args["category"] = ctx.get("group")
        if schema == v4.Filters:
            args.update(page_size=5)
        if intent == "search_suppliers" and ctx.get("category") in [
            "cafe",
            "restaurant",
            "fast_food",
        ]:
            args["subcategory"] = "463"
        if intent == "search_map_businesses" and "near" in q.message.lower():
            required += ["latitude", "longitude"]
    if schema == Query:
        args = dict(
            q=q.message,
            k=4,
            language=ctx["language"],
            province=ctx.get("province"),
            category=ctx.get("category"),
        )
    missing = [k for k in required if args.get(k) is None]

    def follow(fields):
        if fields == ["finance"]:
            return choose(
                "For a numerical assessment, enter your budget, costs, margin and revenue in the financial scenario panel.",
                "សម្រាប់ការគណនា សូមបញ្ចូលថវិកា ចំណាយ អត្រាចំណេញ និងចំណូលក្នុងផ្នែកសេណារីយ៉ូហិរញ្ញវត្ថុ។",
            )
        if schema in (Ranking, Comparison):
            core = [
                k
                for k in fields
                if k
                in (
                    "province",
                    "investment_budget",
                    "currency",
                    "categories_to_compare",
                )
            ]
            if core:
                fields = core
            elif len(fields) == 5:
                return choose(
                    "For a site check, what are the coordinates, reserve, rent limit and floor area?",
                    "ដើម្បីពិនិត្យទីតាំង តើអ្នកអាចផ្តល់កូអរដោនេ ប្រាក់បម្រុង ថ្លៃជួលអតិបរមា និងទំហំហាងបានទេ?",
                )
        keys = [LABELS.get(k, k) if km else k.replace("_", " ") for k in fields]
        return choose(
            "Could you provide " + ", ".join(keys) + "?",
            "សូមបញ្ជាក់" + " និង ".join(keys) + " ដើម្បីឱ្យខ្ញុំអាចវាយតម្លៃបានច្បាស់ជាងនេះ។",
        )

    def select(options, evidence=None):
        return (
            (plan(q.message, intent, evidence or [], options, q.allow_external) or {})
            if q.use_llm
            else {}
        )

    if (
        schema in (Ranking, Comparison)
        and intent != "generate_business_report"
        and (
            not missing
            or (
                all(
                    ctx.get(k) != None
                    for k in ("investment_budget", "currency", "province")
                )
                and "categories_to_compare" not in missing
            )
        )
    ):
        if missing:
            result = preliminary(ctx)
        else:
            result = execute(intent, args)
        text = describe(result, ctx, missing)
        if missing and result["recommendations"]:
            text += "\n" + follow(missing)
        refs = []
        for name in dict.fromkeys(
            n for row in result["recommendations"] for n in row["sources"]
        ):
            refs.append(
                dict(
                    id=f"T{len(refs)}",
                    source=name,
                    status="SIMULATED" if "Simulation" in name else "OBSERVED",
                    text=choose("Financial scenario", "គំរូហិរញ្ញវត្ថុ")
                    if "Simulation" in name
                    else ctx["province"],
                )
            )
        if q.use_rag and result["recommendations"]:
            hits = retrieve(
                Query(
                    q=choose(
                        "Economic Census 2022 establishments",
                        "ជំរឿនសេដ្ឋកិច្ចឆ្នាំ២០២២ មូលដ្ឋានអាជីវកម្ម",
                    ),
                    language=ctx["language"],
                    province=ctx["province"],
                    k=1,
                )
            )
            for hit in hits:
                if (
                    hit["source"].endswith("economic_census_clean.csv")
                    and str(
                        result["recommendations"][0]["market_information"][
                            "census_2022"
                        ]
                    )
                    in hit["text"]
                ):
                    for ref in refs:
                        if ref["source"] == "Cambodia Economic Census 2022":
                            ref.update(
                                id=hit["id"], text=hit["text"], scores=hit["scores"]
                            )
        selected = select(guidance(intent, km), refs)
        if q.finance and set(ctx["secondary_intents"]) & {
            "assess_business_risk",
            "analyze_financial_feasibility",
            "calculate_cash_flow",
            "calculate_break_even",
            "calculate_funding_gap",
        }:
            result["personal_scenario"] = scenarios(q.finance)
            if "assess_business_risk" in ctx["secondary_intents"]:
                result["personal_risk"] = risk(q.finance).model_dump()
            refs.append(
                dict(
                    id="personal",
                    source="User inputs",
                    text=choose("Independent financial scenario", "គំរូហិរញ្ញវត្ថុផ្ទាល់ខ្លួន"),
                    status="USER",
                )
            )

        if (
            selected
            and result["recommendations"]
            and selected["explanation"] not in text
        ):
            text += "\n" + selected["explanation"]
        result["analysis_requested"] = ctx["secondary_intents"]
        return answer(
            text,
            tools=[intent],
            data=result,
            citations=refs,
            missing=missing,
            **selected,
        )
    if missing:
        options = [follow(missing)]
        if (
            schema == Finance
            and intent == "assess_business_risk"
            and ctx.get("category") == "restaurant"
        ):
            options = [
                choose(
                    "Restaurant risks include food spoilage, ingredient price changes and uneven traffic. Check supplier quotes and foot traffic.",
                    "ហានិភ័យរួមមានម្ហូបខូច ការប្រែប្រួលថ្លៃគ្រឿងផ្សំ និងចំនួនភ្ញៀវមិនទៀងទាត់។",
                )
            ]
        selected = select(options)
        text = options[0]
        if schema == Finance and text != follow(missing):
            text += "\n" + follow(missing)
        if schema == Comparison and len(ctx.get("preferred_categories", [])) >= 2:
            from src.recommendation_engine_v2 import km_names

            labels = [
                km_names[k] if km else catalog[k]["business"]
                for k in ctx["preferred_categories"]
                if k in catalog
            ]
            text = (
                choose("Comparison · ", "ប្រៀបធៀប · ") + " / ".join(labels) + "\n" + text
            )
            profiles = []
            for k in ctx["preferred_categories"]:
                if k not in catalog:
                    continue
                row = catalog[k]
                profiles.append(
                    dict(
                        name=km_names[k] if km else row["business"],
                        required=row["total_required"],
                        monthly=row["monthly_fixed_cost"],
                        space=row["minimum_space"],
                    )
                )
            if len(profiles) >= 2:
                text = (
                    choose("## Simulated comparison in USD", "## ប្រៀបធៀបតាមគំរូគិតជាដុល្លារ")
                    + "\n"
                    + "\n".join(
                        choose(
                            f"{r['name']} · capital {r['required']}, monthly fixed costs {r['monthly']}, minimum space {r['space']} m².",
                            f"{r['name']} · ទុន {r['required']} ចំណាយថេរប្រចាំខែ {r['monthly']} ទំហំអប្បបរមា {r['space']} ម៉ែត្រការ៉េ។",
                        )
                        for r in profiles
                    )
                    + "\n"
                    + follow(missing)
                )
                return answer(
                    text,
                    missing=missing,
                    data={"comparison": profiles},
                    citations=[
                        dict(
                            source="SmartRobor Financial Simulation",
                            id="catalog",
                            status="SIMULATED",
                            text=choose("Standard profiles", "គំរូស្តង់ដារ"),
                        )
                    ],
                    **selected,
                )
        return answer(text, missing=missing, **selected)
    if schema == Query and not q.use_rag:
        return answer(choose("Retrieval is disabled.", "ការស្វែងរកឯកសារត្រូវបានបិទ។"))
    evidence = retrieve(Query(**args)) if schema == Query else []
    if schema == Query:
        # Require literal evidence for opaque identifiers, even on high cosine matches.
        identifiers = re.findall(
            r"(?i)\b(?=[a-z0-9-]*[a-z])(?=[a-z0-9-]*[0-9])[a-z0-9-]{4,}\b", q.message
        )
        if identifiers:
            evidence = [
                r
                for r in evidence
                if all(i.casefold() in r["text"].casefold() for i in identifiers)
            ]
    if schema == Query and (
        not evidence
        or max((r.get("scores", {}).get("cosine", 0) for r in evidence), default=0)
        < 0.83
        and max((r.get("scores", {}).get("bm25", 0) for r in evidence), default=0) < 5
    ):
        return answer(
            choose(
                "No matching evidence. Please specify a business topic.",
                "គ្មានភស្តុតាងពាក់ព័ន្ធ។ សូមបញ្ជាក់ប្រធានបទ។",
            )
        )
    selected = (
        plan(q.message, intent, evidence, guidance(intent, km), q.allow_external)
        if q.use_llm
        else None
    )
    data = (
        evidence
        if schema == Query
        else execute((selected or {}).get("request_tool", intent), args)
    )
    if schema == Query:
        hit = next(
            (r for r in evidence if r["id"] == (selected or {}).get("citation")),
            evidence[0],
        )
        text = hit["text"]
        evidence = [hit]
    elif schema == v4.Filters:
        label = choose("registered companies", "ក្រុមហ៊ុនចុះបញ្ជី")
        if intent == "search_map_businesses":
            label = choose("mapped features", "ទីតាំងលើផែនទី")
        if intent == "search_suppliers":
            label = choose(
                "wholesale candidates requiring verification. Product fit unknown",
                "បេក្ខជនលក់ដុំដែលត្រូវផ្ទៀងផ្ទាត់ផលិតផល",
            )
        text = f"{data['total']} {label}. " + choose(
            "Operation unverified.", "មិនបានបញ្ជាក់ការដំណើរការ។"
        )
        if km:
            text = f"រកឃើញ{label}ចំនួន {data['total']}។ មិនទាន់អាចបញ្ជាក់ថាកំពុងប្រតិបត្តិការទេ។"
        if not data["items"]:
            text = choose(
                "No matching records. Try a broader category or another province.",
                "រកមិនឃើញទិន្នន័យត្រូវគ្នាទេ។ សូមសាកល្បងប្រភេទទូលំទូលាយជាងនេះ ឬខេត្តផ្សេង។",
            )
    elif schema == Category:
        r = data["registry"]
        text = (
            choose("Mapped in radius", "ទីតាំងក្នុងរង្វង់")
            + f" {r['mapped_in_radius']} · "
            + choose("Related registrations", "ការចុះបញ្ជីពាក់ព័ន្ធ")
            + f" {r['registered']} ({r['category']})."
        )
    elif schema in (Ranking, Comparison):
        text = (
            choose(
                "Simulated costs. Scores are not success probabilities.",
                "ចំណាយសន្មត។ ពិន្ទុមិនមែនជាប្រូបាប៊ីលីតេនៃជោគជ័យទេ។",
            )
            + " "
            + (
                " ".join(x["explanation"] for x in data["recommendations"])
                or choose("No eligible profiles.", "គ្មានជម្រើសសមស្រប។")
            )
        )
    elif schema == Regions:
        text = " · ".join(f"{k} {v}" for k, v in data.items())
    elif schema == Finance:
        if "risk" in data:
            text = choose("Risk level ", "កម្រិតហានិភ័យ ") + data["risk"]["level"]
        else:
            field = {
                "calculate_cash_flow": "monthly_cash_flow",
                "calculate_funding_gap": "funding_gap",
            }.get(intent, "break_even_revenue")
            value = data["base"][field]
            text = (
                choose(
                    field.replace("_", " "),
                    {
                        "monthly_cash_flow": "លំហូរសាច់ប្រាក់ប្រចាំខែ",
                        "funding_gap": "កង្វះទុន",
                        "break_even_revenue": "ចំណូលរួចថ្លៃ",
                    }[field],
                )
                + " "
                + (
                    str(value) + " " + q.finance.currency
                    if value is not None
                    else choose("unavailable", "មិនមានទិន្នន័យ")
                )
            )
    else:
        text = f"MoC {data['registered']} · OSM {data['mapped']}"
    if selected and schema != Query and (schema != v4.Filters or data["items"]):
        text += " " + selected["explanation"]
    return answer(
        text,
        tools=[intent],
        data=data,
        citations=citations(intent) + evidence,
        **(selected or {}),
    )
