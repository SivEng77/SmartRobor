import re

from src.v5.intent import SYN, extract, normalized

from .engine import (
    OSM,
    Profile,
    catalog,
    connect,
    evidence,
    financial,
    questions,
    rank,
    summary,
)


def risks(p, f=None, category=None):
    f = f or {}
    fixed = f.get("fixed", f.get("monthly_fixed_cost"))
    revenue = f.get("revenue")
    rows = []

    def check(key, value, high, action, why):
        level = "Unknown" if value is None else "High" if high else "Low"
        rows.append(
            dict(
                category=key,
                severity=level,
                evidence=value,
                explanation=why,
                mitigation=action,
                missing=[key] if value is None else [],
            )
        )

    check(
        "capital",
        f.get("funding_gap"),
        f.get("funding_gap", 0) > 0,
        "Reduce setup cost",
        "Positive financing gap",
    )
    check(
        "reserve",
        p.emergency_reserve if p.living_expenses else None,
        (p.emergency_reserve or 0) < 3 * (p.living_expenses or 0),
        "Protect household expenses",
        "Flag below three months",
    )
    check(
        "fixed burden",
        fixed if revenue is not None else None,
        2 * (fixed or 0) > (revenue or 0),
        "Negotiate recurring expenses",
        "Flag over half of sales",
    )
    check(
        "working capital",
        f.get("working_capital"),
        f.get("working_capital", 0) < 3 * (fixed or 0),
        "Extend cash buffer",
        "Flag under three months of fixed costs",
    )
    check(
        "break even",
        f.get("operating_profit"),
        (f.get("operating_profit") or 0) <= 0,
        "Test price and volume",
        "Flag no operating surplus",
    )
    check(
        "experience",
        p.experience_years,
        (p.experience_years or 0) < 1,
        "Seek mentoring",
        "Flag under one year reported",
    )
    check("demand", None, None, "Survey buyers", "No validated buyer observations")
    check(
        "concentration",
        None,
        None,
        "Survey nearby operators",
        "Mapped records alone cannot establish concentration",
    )
    rows[-1]["mapped_records"] = (
        evidence(p.province, p.district).get(category)
        if category and p.province
        else None
    )
    check("location", p.province, False, "Verify site", "Province coverage")
    if p.province and p.latitude is None:
        rows[-1].update(severity="Medium", missing=["site"])
    check(
        "single supplier",
        p.single_supplier,
        p.single_supplier,
        "Obtain a second quote",
        "Flag one supplier",
    )
    check(
        "financial inputs",
        len(f) or None,
        False,
        "Supply budget, currency and reserve",
        "Scenario field count",
    )
    return rows


def suppliers(p, key, keyword="", page=1):
    words = (
        [keyword]
        if keyword
        else {
            "cafe": [
                "coffee",
                "កាហ្វេ",
                "ទឹកដោះគោ",
                "packaging",
                "វេចខ្ចប់",
                "furniture",
                "គ្រឿងសង្ហារិម",
                "maintenance",
            ],
            "restaurant": ["food", "ម្ហូប", "vegetable"],
            "clothes": ["fabric", "textile", "ក្រណាត់"],
            "car_repair": ["spare parts", "គ្រឿងបន្លាស់"],
        }.get(key, [key.replace("_", " ")])
    )
    if not any(words):
        return {}
    result = {}
    with connect() as c:
        for source in ["MoC", "OSM"]:
            sql = """select b.id,b.source,b.registration_status,b.source_url,b.operating_status,l.province,l.district,l.location_precision,
   (select name from names where id=b.id and language='km' limit 1) name_km,
   (select name from names where id=b.id and language='en' limit 1) name_en,
   (select group_concat(description) from activities where id=b.id) activities,
   (select group_concat(subcategory) from categories where id=b.id) tags
   from businesses b join locations l on b.id=l.id where b.source=?"""
            args = [source]
            for k in ["province", "district"]:
                if getattr(p, k):
                    sql += " and l." + k + "=?"
                    args.append(getattr(p, k))
            sql += (
                " and b.id in ("
                + " union ".join(
                    "select id from "
                    + t
                    + " where "
                    + " or ".join("instr(lower(" + col + "),lower(?))>0" for _ in words)
                    for t, col in [
                        ("names", "name"),
                        ("activities", "description"),
                        ("categories", "subcategory"),
                    ]
                )
                + ") order by b.id limit 10 offset ?"
            )
            result[source] = [
                dict(r)
                | dict(
                    matched=[
                        w
                        for w in words
                        if any(
                            w.lower() in str(r[a]).lower()
                            for a in ["name_km", "name_en", "activities", "tags"]
                        )
                    ],
                    verification="Potential candidate only. Verify product and availability.",
                )
                for r in c.execute(sql, args + words * 3 + [(page - 1) * 10])
            ]
    return result


def patch(old, delta):
    old = old.copy()
    if "province" in delta and delta["province"] != old.get("province"):
        for k in ["district", "commune", "latitude", "longitude", "radius_m"]:
            old.pop(k, None)
    if (
        delta.get("currency")
        and old.get("currency")
        and delta["currency"] != old["currency"]
    ):
        for k in financial + ["exchange_rate"]:
            old.pop(k, None)
    return Profile(**(old | delta))


def extract_requested_count(text: str) -> tuple[int | None, bool]:
    """Extract requested recommendation count (1, 2, 3, 5, 10) and compare flag from Khmer/English text."""
    s = normalized(text).replace(",", "")
    is_compare = bool(re.search(r"\bcompare\b|ប្រៀបធៀប", s))
    if is_compare:
        return 2, True
    if re.search(
        r"ល្អបំផុតមួយ|តែមួយ|តែ\s*1\s*(?:មុខ|ជម្រើស|អាជីវកម្ម)?|only\s+one|just\s+one|best\s+one|top\s*1\b|ចំនួន\s*1\b|\b1\s*(?:business|option|idea|អាជីវកម្ម|មុខ)\b",
        s,
    ):
        return 1, False
    if re.search(
        r"ពីរដំបូង|ចំនួន\s*ពីរ|ចំនួន\s*2\b|តែ\s*2\s*(?:មុខ|ជម្រើស|អាជីវកម្ម)?|top\s*2\b|first\s+two|two\s+(?:businesses|options|ideas)|2\s+(?:businesses|options|ideas|អាជីវកម្ម|មុខ)",
        s,
    ):
        return 2, False
    word_map = [
        (10, r"ចំនួន\s*(?:10|ដប់)|តែ\s*(?:10|ដប់)\s*(?:មុខ|ជម្រើស)?|top\s*10\b|\b(?:10|ten)\s+(?:businesses|options|ideas|recommendations|អាជីវកម្ម|មុខ)"),
        (5, r"ចំនួន\s*(?:5|ប្រាំ)|តែ\s*(?:5|ប្រាំ)\s*(?:មុខ|ជម្រើស)?|top\s*5\b|\b(?:5|five)\s+(?:businesses|options|ideas|recommendations|អាជីវកម្ម|មុខ)|ណែនាំ\s*(?:តែ\s*)?(?:5|ប្រាំ)"),
        (3, r"ចំនួន\s*(?:3|បី)|តែ\s*(?:3|បី)\s*(?:មុខ|ជម្រើស)?|top\s*3\b|\b(?:3|three)\s+(?:businesses|options|ideas|recommendations|អាជីវកម្ម|មុខ)|ណែនាំ\s*(?:តែ\s*)?(?:3|បី)"),
    ]
    for count, pattern in word_map:
        if re.search(pattern, s):
            return count, False
    m = re.search(
        r"(?:ចំនួន|top|recommend|suggest|show|only|just|ណែនាំ|បង្ហាញ|តែ)\s*(?:me\s*|តែ\s*)?(\d{1,2})\s*(?:មុខ|ជម្រើស|អាជីវកម្ម|businesses|options|ideas)?\b(?!\s*(?:usd|khr|\$|៛|ដុល្លារ|រៀល|លាន|សែន|ម៉ឺន|ពាន់|%|years|ឆ្នាំ|hours|ម៉ោង|months|ខែ))",
        s,
    )
    if m:
        raw_n = int(m[1])
        allowed = (1, 2, 3, 5, 10)
        if raw_n in allowed:
            return raw_n, False
        clamped = max(1, min(10, raw_n))
        return clamped, False
    return None, False


def respond(state, message, lang=None, rank=rank):
    s = normalized(message).replace(",", "")
    km = (
        lang == "km"
        if lang
        else bool(re.search("[ក-៿]|in khmer", s))
        or state.get("profile", {}).get("language") == "km"
        and "in english" not in s
    )

    def t(en, kh):
        return kh if km else en

    if re.search("new conversation|ការសន្ទនាថ្មី", s) and "start over" not in s:
        import uuid

        if state.get("history"):
            archives = state.setdefault("archives", {})
            archives[uuid.uuid4().hex] = {
                k: state.get(k, []) for k in ("history", "scenarios", "last")
            }
            if len(archives) > 10:
                archives.pop(next(iter(archives)))
        for k in (
            "history",
            "scenarios",
            "last",
            "profile",
            "pending",
            "skips",
            "previous_ids",
        ):
            state.pop(k, None)
        if (
            not state.get("archives")
            and not state.get("bookmarks")
            and not state.get("feedback")
            and not state.get("remember")
        ):
            state.clear()
        return dict(answer=t("New conversation.", "ការសន្ទនាថ្មី។"))
    if re.search("start over|ចាប់ផ្តើមថ្មី|clear all memory", s):
        state.clear()
        return dict(answer=t("New conversation.", "ការសន្ទនាថ្មី។"))
    if re.search("forget.*financ|ភ្លេច.*ហិរញ្ញ", s):
        for k in financial + ["exchange_rate"]:
            state.get("profile", {}).pop(k, None)
        for k in [
            "archives",
            "history",
            "last",
            "scenarios",
            "saved",
            "previous_ids",
            "feedback",
            "pending",
            "skips",
            "financial_consent",
        ]:
            state.pop(k, None)
        return dict(answer=t("Financial information cleared.", "បានលុបព័ត៌មានហិរញ្ញវត្ថុ។"))
    old = state.get("profile", {})
    ctx = extract(message)
    delta = dict(language="km" if km else "en")
    if len(ctx.get("provinces", [])) > 1:
        return dict(answer=t("Choose one province.", "សូមជ្រើសរើសខេត្តមួយ។"))
    if ctx.get("province"):
        delta["province"] = ctx["province"]
    if re.search("skip|រំលង", s):
        state.setdefault("skips", []).append(state.get("pending"))
    usd = r"\$|usd|ដុល្លារ|ដុល្លា|dollar"
    khr = "khr|រៀល|៛"
    if re.search(usd, s) and re.search(khr, s):
        return dict(answer=t("Use one currency per profile.", "សូមប្រើរូបិយប័ណ្ណតែមួយ។"))
    if re.search(usd, s):
        delta["currency"] = "USD"
    if re.search(khr, s):
        delta["currency"] = "KHR"
    amounts = list(
        re.finditer(
            r"(?:[$៛]|usd\s*|khr\s*)\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*(?:"
            + usd
            + "|"
            + khr
            + ")",
            s,
        )
    )
    for i, m in enumerate(amounts):
        part = s[amounts[i - 1].end() if i else 0 : m.start()]
        if len(amounts) == 1:
            part = s
        field = (
            "emergency_reserve"
            if re.search("reserve|protect|បម្រុង", part)
            else "expected_monthly_income"
            if re.search("income|earn|ចំណូល", part)
            else "investment_budget"
        )
        delta[field] = m[1] or m[2]
    if (
        len(amounts) == 1
        and state.get("pending") == "emergency_reserve"
        and not re.search("budget|ទុន|income|ចំណូល|មាន|have", s)
        and "investment_budget" in delta
    ):
        delta["emergency_reserve"] = delta.pop("investment_budget")
    if not amounts:
        n = re.search(r"(?:budget|ទុន|reserve|បម្រុង)\D{0,16}(\d+)", s) or re.fullmatch(
            r"(\d+)", s
        )
        if n:
            field = (
                "emergency_reserve"
                if re.search("reserve|បម្រុង", s)
                else state.get("pending")
                if s.isdigit()
                and state.get("pending") in questions
                and state["pending"] not in ("province", "currency", "premises")
                else "investment_budget"
            )
            delta[field] = n[1]
    if re.search("own (the |my |a )?(building|property|space)|ផ្ទាល់ខ្លួន", s):
        delta["premises"] = "own"
    elif re.search("rent|ជួល", s):
        delta["premises"] = "rent"
    if re.search("no experience|beginner|មិន.*បទពិសោធន៍", s):
        delta["experience_years"] = 0
    if m := re.search(r"(\d+) *(?:years|ឆ្នាំ)", s):
        delta["experience_years"] = int(m[1])
    if m := re.search(r"(\d+) *(?:hours|ម៉ោង)", s):
        delta["hours_per_week"] = int(m[1])
    if re.search("evening|ពេលល្ងាច", s):
        delta.update(schedule="part-time evening")
    if re.search("online|អនឡាញ", s):
        delta["business_type"] = "ONLINE"
    if re.search("physical|ផ្ទាល់ហាង", s):
        delta["business_type"] = "PHYSICAL"
    exclude = re.search("exclude|not want|don't want|មិនចង់", s)
    cats = [k for k, v in SYN.items() if re.search(v, s)]
    if exclude and "food" in s:
        cats += [k for k in catalog if OSM[k] == "Food and beverage"]
    if cats:
        opposite = "preferred_categories" if exclude else "excluded_categories"
        delta[opposite] = [c for c in old.get(opposite, []) if c not in cats]
        field = "excluded_categories" if exclude else "preferred_categories"
        delta[field] = sorted(set(cats + old.get(field, [])))
    p = patch(old, delta)
    state["profile"] = p.model_dump(mode="json", exclude_none=True)
    info = summary(p)
    todo = [k for k in info["missing"] if k not in state.get("skips", [])]
    if re.search("increase.*budget", s) and not amounts:
        todo = ["investment_budget"]
    state["pending"] = todo[0] if todo else None
    requested_count, is_compare = extract_requested_count(message)
    effective_top = requested_count if requested_count is not None else 5
    api_top = effective_top if effective_top in (1, 2, 3, 5, 10) else min(
        (n for n in (1, 2, 3, 5, 10) if n >= effective_top), default=10
    )
    try:
        result = rank(p, top=api_top, cheap=bool(re.search("cheap|ថោក", s)))
    except TypeError:
        result = rank(p, cheap=bool(re.search("cheap|ថោក", s)))
    rows = result["recommendations"][:effective_top]
    if is_compare:
        base_rows = state.get("last", rows) if set(delta) == {"language"} else rows
        rows = base_rows[: (requested_count or 2)]
    result["recommendations"] = rows
    result["requested_count"] = requested_count
    result["returned_count"] = len(rows)
    state["last"] = rows
    answer = []
    if rows:
        answer.append(
            t(
                "Illustrative USD costs. Unspecified reserve modeled at zero.",
                "ចំណាយសន្មតជាដុល្លារ។ បើមិនទាន់កំណត់ប្រាក់បម្រុង ការគណនានេះមិនទាន់ដកប្រាក់បម្រុងទេ។",
            )
        )
        if requested_count is not None and len(rows) < requested_count:
            answer.append(
                t(
                    f"Only {len(rows)} eligible simulated option(s) match your constraints out of {requested_count} requested.",
                    f"មានអាជីវកម្មសមស្របតាមលក្ខខណ្ឌតែ {len(rows)} ក្នុងចំណោម {requested_count} ដែលបានស្នើសុំ។",
                )
            )
        answer.extend(
            f"{i}. {r['business_name_km' if km else 'business_name']} · USD {r['financial']['total_required']:,.2f}"
            for i, r in enumerate(rows, 1)
        )
    elif p.investment_budget is not None:
        answer.append(
            t(
                "No matching physical USD plan. Review exclusions or explore categories.",
                "គ្មានជម្រើសសមស្របតាមលក្ខខណ្ឌគំរូទេ។ សូមពិនិត្យប្រភេទអាជីវកម្ម។",
            )
        )
    if re.search("risk|ហានិភ័យ", s):
        result["risks"] = risks(p, rows[0]["financial"] if rows else None)
        answer.append(
            t(
                "Costs are simulated and customer demand is unknown.",
                "ចំណាយជាតម្លៃសន្មត ហើយមិនទាន់មានទិន្នន័យតម្រូវការអតិថិជនទេ។",
            )
        )
    if re.search("3 *ខែ|three months", s):
        k = next(iter(p.preferred_categories), None)
        row = next(
            (r for r in rank(p, 10)["recommendations"] if r["business_id"] == k), None
        )
        if row:
            f = row["financial"]
            answer.append(
                t(
                    "After setup and three months of fixed costs with zero sales, USD remaining",
                    "បន្ទាប់ពីចំណាយចាប់ផ្តើម និងចំណាយថេរ ៣ ខែ បើគ្មានការលក់ ប្រាក់សល់ជាដុល្លារ",
                )
                + f" {f['remaining_available_budget']:.2f}"
            )
    if re.search("supplier|អ្នកផ្គត់ផ្គង់", s):
        result["suppliers"] = suppliers(
            p,
            next(iter(p.preferred_categories), rows[0]["business_id"] if rows else ""),
        )
        answer.append(
            t("Verify every candidate independently.", "សូមផ្ទៀងផ្ទាត់អ្នកផ្គត់ផ្គង់ដោយផ្ទាល់។")
        )
    if re.search("alternative|ជម្រើសផ្សេង", s):
        prior = state.get("previous_ids", [])
        alt = rank(
            p.model_copy(update={"excluded_categories": p.excluded_categories + prior})
        )
        result.update(alt)
        state["last"] = alt["recommendations"]
        answer = [t("Other simulated options", "ជម្រើសសន្មតផ្សេងទៀត")] + [
            r["business_name_km" if km else "business_name"] for r in state["last"]
        ]
    state["previous_ids"] = [r["business_id"] for r in state["last"]]
    if todo:
        answer.append(questions[todo[0]][int(km)])
    result["answer"] = "\n".join(answer) or t(
        "Review the profile.", "សូមពិនិត្យព័ត៌មានរបស់អ្នក។"
    )
    state.setdefault("history", []).append(
        dict(question=message, answer=result["answer"])
    )
    state["history"] = state["history"][-30:]
    return result
