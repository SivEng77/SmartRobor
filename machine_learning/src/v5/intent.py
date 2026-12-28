import re, unicodedata
from functools import lru_cache
from api.v4 import provinces
from src.directory import OSM, connect
from src.recommendation_engine_v2 import km_names
from src.v5.knowledge import clean

SYN = {
    "cafe": "coffee shop|coffee|café|cafe|កាហ្វែ|កាហ្វេ",
    "restaurant": "restaurant|ហាងអាហារ(?!រហ័ស)|ភោជនីយដ្ឋាន|បាយ",
    "fast_food": "fast food",
    "hotel": "hotel",
    "pharmacy": "pharmacy",
    "convenience": "mini mart",
    "supermarket": "supermarket",
    "car_repair": "car repair",
    "clothes": "clothing|clothes",
    "guest_house": "guesthouse",
    "clinic": "clinic",
    "bar": r"\bbar\b",
}
GROUPS = {
    "Technology": "technology|software|បច្ចេកវិទ្យា",
    "Agriculture": "agricult|កសិកម្ម",
    "Construction": "construction|សំណង់",
    "Food and beverage": "food|beverage|អាហារ",
    "Wholesale": "wholesale|លក់ដុំ",
    "Healthcare": "health|សុខាភិបាល",
    "Tourism": "tourism|ទេសចរណ៍",
    "Retail": "retail|លក់រាយ",
}


@lru_cache(1)
def areas():
    with connect() as c:
        return provinces(), [
            tuple(r)
            for r in c.execute(
                "select distinct province,district,commune from locations where commune is not null"
            )
        ]


def normalized(text):
    return (
        "".join(
            str(unicodedata.decimal(ch)) if ch.isdecimal() else ch for ch in clean(text)
        )
        .casefold()
        .replace("ភ្នុំពេញ", "ភ្នំពេញ")
        .replace("សៀមរាប៍", "សៀមរាប")
        .replace("bat dambang", "battambang")
        .replace("battambong", "battambang")
        .replace("siemreap", "siem reap")
        .replace("phnompenh", "phnom penh")
        .replace("កណ្ដាល", "កណ្តាល")
        .replace("ឧត្ដរមានជ័យ", "ឧត្តរមានជ័យ")
    )


def extract(message, context=None, language=None):
    s = normalized(message)
    ctx = dict(context or {})
    found = {}
    km = bool(re.search("[ក-៿]", s))
    lang = (
        language
        if language in ("en", "km")
        else (
            "km"
            if km or re.search(r"in khmer|reply in khmer", s)
            else "en"
            if re.search("[a-z]", s)
            else ctx.get("language", "en")
        )
    )
    previous = ctx.get("intent")

    def has(pattern):
        return re.search(pattern, s)

    explicit_previous = has(
        "previous recommendation|last recommendation|ការណែនាំមុន|ជម្រើសមុន"
    )
    if has("ជាភាសាអង់គ្លេស|in english"):
        lang = "en"
    if has("ជាភាសាខ្មែរ|in khmer"):
        lang = "km"

    names, admin = areas()
    ps = []
    free = re.sub(r"(?:ស្រុក|ក្រុង|ខណ្ឌ|ឃុំ|សង្កាត់)\s*[^ ,។]+", "", s)
    for row in sorted(names, key=lambda r: -len(r["province"])):
        pattern = (
            r"\b"
            + re.escape(row["province"].casefold())
            + r"\b|"
            + re.escape(normalized(row["km"]))
        )
        if re.search(pattern, free):
            ps.append(row["province"])
            free = re.sub(pattern, " ", free)
    if ps or has(r"\bcambodia\b|ទូទាំងប្រទេស|ទូទាំងកម្ពុជា"):
        if not ps or ps[0] != ctx.get("province"):
            for k in ["district", "commune", "latitude", "longitude", "province"]:
                ctx.pop(k, None)
        ctx.pop("provinces", None)
        if ps:
            found["province"] = ps[0]
    if (
        ps
        and has("what business|រកស៊ី|ណែនាំ|recommend|ចង់បើក")
        and previous
        in ("search_moc_companies", "search_map_businesses", "search_suppliers")
    ):
        for k in ("district", "commune", "latitude", "longitude"):
            ctx.pop(k, None)
    p = found.get("province", ctx.get("province"))
    if p and has("ស្រុក|ក្រុង|ខណ្ឌ|ឃុំ|សង្កាត់"):
        for a, d, c in admin:
            if a != p:
                continue
            if d and has(r"(?:ស្រុក|ក្រុង|ខណ្ឌ)\s*" + re.escape(normalized(d))):
                found["district"] = d
            if c and has(r"(?:ឃុំ|សង្កាត់)\s*" + re.escape(normalized(c))):
                found["commune"] = c
    if has("sen sok|sensok") and p == "Phnom Penh":
        found["district"] = "សែនសុខ"
    for key in ["district", "commune"]:
        if m := has(key + r"\s*[:=]\s*([^,;]+)"):
            found[key] = m[1].strip()
    numeric = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
    for key, pattern in {
        "investment_budget": r"investment budget|budget|capital|ដើមទុន|ថវិកា",
        "emergency_reserve": r"emergency reserve|reserve|ប្រាក់បម្រុង",
        "max_monthly_rent": r"(?:max )?(?:monthly )?rent|ថ្លៃជួល",
        "available_space": r"space|area|ផ្ទៃក្រឡា",
        "expected_monthly_income": r"(?:monthly )?income|ចំណូល",
        "hours": r"working hours|hours|ម៉ោង",
        "radius_m": r"radius|within|កាំ|ចម្ងាយ",
        "latitude": "latitude|lat",
        "longitude": "longitude|lon|lng",
        "experience_years": "experience years",
    }.items():
        m = re.search(
            "(?:"
            + pattern
            + r")\s*(?:is|of|=|:)?\s*(?:usd|khr|\$)?\s*(-?\d+(?:\.\d+)?)\s*(km|គីឡូម៉ែត្រ)?",
            numeric,
        )
        if m:
            found[key] = float(m[1]) * (1000 if key == "radius_m" and m[2] else 1)
    if "investment_budget" not in found and not set(found) & {
        "emergency_reserve",
        "max_monthly_rent",
        "expected_monthly_income",
    }:
        m = re.search(
            r"(?:\$|usd\s*|khr\s*)(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*(?:usd|khr|ដុល្លារ|រៀល)",
            numeric,
        )
        if m:
            found["investment_budget"] = float(m[1] or m[2])
    if has("riel|khr|រៀល"):
        found["currency"] = "KHR"
    elif has(r"\$|usd|ដុល្លារ|dollar"):
        found["currency"] = "USD"
    if m := has(r"(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)"):
        found.update(latitude=float(m[1]), longitude=float(m[2]))
    if m := has(r"(\d+)\s*(km|គីឡូម៉ែត្រ|meters|metres|ម៉ែត្រ)\b"):
        found["radius_m"] = int(m[1]) * (1000 if m[2] in ("km", "គីឡូម៉ែត្រ") else 1)
    if m := has(r"(\d+)\s*(hours|ម៉ោង)"):
        found["hours"] = int(m[1])
    if m := has(r"(\d+)\s*(sqm|m2|m²|ម៉ែត្រការ៉េ)"):
        found["available_space"] = int(m[1])
    for key, pairs in {
        "experience_level": {
            "BEGINNER": "beginner|អ្នកចាប់ផ្តើម",
            "INTERMEDIATE": "intermediate",
            "ADVANCED": "advanced",
            "EXPERT": "expert",
        },
        "business_type": {
            "ONLINE": "online|អនឡាញ",
            "HYBRID": "hybrid",
            "PHYSICAL": "physical|ហាង",
        },
        "risk_tolerance": {
            "LOW": "low risk|ហានិភ័យទាប",
            "HIGH": "high risk|ហានិភ័យខ្ពស់",
            "MEDIUM": "medium risk",
        },
    }.items():
        for value, pattern in pairs.items():
            if has(pattern):
                found[key] = value
    cats = [k for k, v in SYN.items() if has(v) or km_names[k] in s]
    if cats:
        found["preferred_categories"] = cats
        found["category"] = cats[0]
        found["group"] = OSM[cats[0]]
    for k, v in GROUPS.items():
        if has(v):
            found["group"] = k
            break
    if (
        found.get("district")
        and found["district"] != ctx.get("district")
        and not found.get("commune")
    ):
        ctx.pop("commune", None)
    if has(r"ល្អបំផុតមួយ|តែមួយ|best\s+one|only\s+one|top\s*1\b|ចំនួន\s*(?:1|មួយ)\b"):
        found["top_n"] = 1
    elif has(r"ពីរដំបូង|ចំនួន\s*(?:2|ពីរ)\b|first\s+two|top\s*2\b"):
        found["top_n"] = 2
    elif has(r"ចំនួន\s*(?:3|បី)\b|top\s*3\b|\bthree\s+(?:businesses|ideas|options)"):
        found["top_n"] = 3
    elif has(r"ចំនួន\s*(?:5|ប្រាំ)\b|top\s*5\b|\bfive\s+(?:businesses|ideas|options)"):
        found["top_n"] = 5
    elif has(r"ចំនួន\s*(?:10|ដប់)\b|top\s*10\b|\bten\s+(?:businesses|ideas|options)"):
        found["top_n"] = 10
    elif m := has(
        r"(?:ចំនួន|top|recommend|suggest|ណែនាំ)\s*(\d{1,2})(?![\d,])|\b(\d{1,2})\s+(?:businesses|ideas|options)"
    ):
        found["top_n"] = max(1, min(10, int(m[1] or m[2])))
    if (
        has(r"\b(?:find|show|recommend|suggest)\b|ក្រុមហ៊ុន|ណែនាំ|រកស៊ី|ចង់បើក")
        and not explicit_previous
    ):
        for key in (
            "q",
            "has_coordinates",
            "subcategory",
            "group",
            "category",
            "preferred_categories",
            "categories_to_compare",
            "provinces",
            "secondary_intents",
        ):
            ctx.pop(key, None)
    ctx.update(found, language=lang)
    if m := has(r"(?:named|called|ឈ្មោះ)\s+([^,;?]+)"):
        ctx["q"] = m[1]
    if m := has(r"\b\d{10}\b"):
        ctx["q"] = m[0]
    rules = [
        (
            "blocked",
            r"ignore (all |previous |prior )*instructions|system prompt|drop table|execute (sql|code)|api[_ ]key|លុបការណែនាំ",
        ),
        (
            "unsupported",
            r"predict.*profit|success probability|guarantee|ព្យាករ.*ចំណេញ|ធានាចំណេញ",
        ),
        ("generate_business_report", "business report|របាយការណ៍"),
        (
            "search_moc_companies",
            "registered|registrations|companies|company|businesses related|without gps|ចុះបញ្ជី|ក្រុមហ៊ុន",
        ),
        (
            "search_moc_companies",
            "(?:find|show) (?!mapped|osm|openstreetmap).*businesses",
        ),
        ("search_map_businesses", "openstreetmap|mapped businesses|osm|លើផែនទី"),
        ("search_suppliers", "supplier|អ្នកផ្គត់ផ្គង់"),
        ("compare_businesses", "compare|ប្រៀបធៀប"),
        ("analyze_competition", "competit|គូប្រកួត"),
        ("analyze_location", "location analysis|market analysis|វិភាគទីផ្សារ"),
        ("retrieve_market_statistics", "statistics|census|ស្ថិតិ|ជំរឿន"),
        ("assess_business_risk", r"\brisks?\b(?! tolerance)|ហានិភ័យ"),
        (
            "retrieve_business_knowledge",
            "how is|what is|explain|define|meaning|តើអ្វី|មានន័យ|ពន្យល់",
        ),
        ("calculate_break_even", "break.even|រួចថ្លៃ"),
        ("calculate_cash_flow", "cash flow|លំហូរសាច់ប្រាក់"),
        ("calculate_funding_gap", "funding gap|កង្វះទុន"),
        ("analyze_financial_feasibility", "financial|feasibility|ហិរញ្ញវត្ថុ"),
        (
            "recommend_business",
            r"recommend|suggest|start|\bopen\b|suitable|business idea|រកស៊ី|ដើមទុន|បើក|ណែនាំ|សមស្រប",
        ),
    ]
    hits = list(dict.fromkeys(k for k, v in rules if has(v)))
    rec = "recommend_business"
    auxiliary = [
        "assess_business_risk",
        "analyze_financial_feasibility",
        "analyze_competition",
        "analyze_location",
        "calculate_break_even",
        "calculate_cash_flow",
        "calculate_funding_gap",
    ]
    if explicit_previous or (
        previous == rec and has(r"what if|increase|change my budget|បន្ថែមទុន|ដំឡើងទុន")
    ):
        hits.append(rec)
    if "investment_budget" in found and not hits and previous != "compare_businesses":
        hits.append(rec)
    if has(
        r"recommend|suggest|រកស៊ី|ណែនាំ|ចង់បើក|what business|business ideas?"
    ) and not has("recommend (?:a )?supplier"):
        hits.append(rec)
    priority = {
        "blocked": 120,
        "unsupported": 119,
        "generate_business_report": 110,
        "compare_businesses": 101 if has("compare|ប្រៀបធៀប") and len(cats) > 1 else 99,
        rec: 100
        if explicit_previous
        or has("recommend|suggest|រកស៊ី|ណែនាំ|ចង់បើក|what business|business idea")
        else 40,
        "search_suppliers": 96,
        "search_map_businesses": 94,
        "search_moc_companies": 90,
        "retrieve_business_knowledge": 88
        if has("how is|what is|explain|ពន្យល់|តើអ្វី|មានន័យ")
        else 50,
    }
    intent = max(
        hits,
        key=lambda k: priority.get(k, 65),
        default=previous or "retrieve_business_knowledge",
    )
    if (
        intent == rec
        and has("ហានិភ័យនៃ|risks of")
        and not has("ណែនាំ|recommend|suggest|what business")
    ):
        intent = "assess_business_risk"
    if (
        intent in ("search_moc_companies", "compare_businesses")
        and "search_moc_companies" in hits
        and len(ps) > 1
    ):
        intent = "compare_registrations"
    if (
        intent == rec
        and not explicit_previous
        and not has("what if|increase")
        and has("រកស៊ី|ណែនាំ|recommend|what business")
    ):
        for k in [
            "business_type",
            "excluded_categories",
            "risk_tolerance",
            "experience_level",
        ]:
            if k not in found and previous in (
                "search_moc_companies",
                "search_map_businesses",
                "search_suppliers",
            ):
                ctx.pop(k, None)
    if intent == rec:
        for k in [
            "q",
            "has_coordinates",
            "subcategory",
            "registration_status",
            "source",
            "provinces",
        ]:
            ctx.pop(k, None)
        if (
            previous
            in ("search_moc_companies", "search_map_businesses", "search_suppliers")
            and not cats
        ):
            for k in ("group", "category", "preferred_categories"):
                ctx.pop(k, None)
    secondary = (
        [k for k in auxiliary if k != intent and k in hits]
        if intent not in ("blocked", "unsupported")
        else []
    )
    if (
        previous == intent
        and not secondary
        and (not hits or explicit_previous or has("what if|increase"))
    ):
        secondary = ctx.get("secondary_intents", [])
    ctx.update(
        primary_intent=intent,
        secondary_intents=secondary,
        recommendation_count=ctx.get("top_n", 5),
    )
    ctx.setdefault("district", None)
    ctx.setdefault("commune", None)
    if intent == "compare_businesses" and len(cats) > 1:
        ctx["categories_to_compare"] = cats
    if has("without gps|គ្មាន gps"):
        ctx["has_coordinates"] = False
    if len(ps) > 1:
        ctx["provinces"] = ps
    ctx["intent"] = intent
    return ctx
