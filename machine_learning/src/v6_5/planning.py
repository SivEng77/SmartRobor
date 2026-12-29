import json
from decimal import Decimal as D
from typing import Annotated, Literal

from pydantic import Field

from src.core.runtime_assets import is_valid_runtime_file, require_runtime_assets, resolve_dataset_path
from src.v6.engine import Profile, Scenario, Strict, catalog, rank, simulate

from .data import DATA, ROOT, normalize

_TAXONOMY_REL = "datasets/processed/v6_5/taxonomy.json"
# Defer fatal error until endpoint execution when external taxonomy.json is not mounted yet.
taxonomy = (
    json.loads(resolve_dataset_path(_TAXONOMY_REL).read_bytes())
    if is_valid_runtime_file(_TAXONOMY_REL)
    else []
)
aliases = {
    normalize(s): r["id"]
    for r in taxonomy
    for s in [r["id"], r["name_en"], r["name_km"], *r["synonyms"]]
    if s and not r["id"].isdigit()
}
settings = json.loads((ROOT / "config/v65.json").read_bytes())


class Choice(Strict):
    profile: Profile
    top_n: Literal[1, 2, 3, 5, 10] = 5
    strategy: Literal["balanced", "diverse"] = "balanced"


def canonical(s):
    return aliases.get(normalize(s), normalize(s))


def recommend(q, cheap=False):
    p = q.profile
    fixed = {
        k: [canonical(v) for v in getattr(p, k)]
        for k in ["preferred_categories", "excluded_categories", "interests"]
    }
    p = p.model_copy(update=fixed)
    result = rank(p, 12, w=settings["weights"], cheap=cheap)
    rows = result["recommendations"]
    if q.strategy == "diverse":
        seen = set()
        later = []
        first = []
        for r in rows:
            (later if r["category"] in seen else first).append(r)
            seen.add(r["category"])
        rows = first + later
    for i, r in enumerate(rows, 1):
        r.update(
            rank=i,
            evidence_status="SIMULATED",
            source="datasets/processed/business_market_analysis_simulated.csv",
            engine="6.5",
            coverage_note="Cost assumptions only. No launch outcome labels.",
        )
    for k in p.preferred_categories:
        if k not in catalog:
            result["excluded"][k] = [
                "missing startup evidence"
                if any(r["id"] == k for r in taxonomy)
                else "unsupported category"
            ]
    result.update(recommendations=rows[: q.top_n], engine="6.5", strategy=q.strategy)
    return result


class Seasonal(Scenario):
    business_type: str = Field(min_length=1, max_length=180)
    volume_factors: list[Annotated[D, Field(ge=0, le=5, decimal_places=4)]] = Field(
        default_factory=lambda: [D(1)] * 12, min_length=12, max_length=12
    )


def seasonal(s):
    result = simulate(s)
    if "scenarios" not in result:
        return result
    for name, factor in [
        ("conservative", s.downside),
        ("base", D(1)),
        ("optimistic", s.upside),
    ]:
        row = result["scenarios"][name]
        cash = D(row["cash"])
        series = []
        flows = []
        price = s.price if s.average_transaction is None else s.average_transaction
        for v in s.volume_factors:
            net = (
                (price - s.product_cost) * s.days * s.customers * factor * v
                - row["fixed"]
                - (s.tax_interest or 0)
            )
            flows.append(round(net, 2))
            cash += net
            series.append(round(cash, 2))
        row.update(
            seasonal_closing_cash=series,
            seasonal_net=flows,
            seasonal_shortage=max(0, -min(row["cash"], *series)),
        )
    result.update(
        evidence_status="USER_PROVIDED",
        basis="User assumptions. Monthly metrics use flat volume. Seasonal series apply twelve volume factors. Taxes excluded unless supplied.",
        formulas=[
            "Available = budget − reserve, floored at zero",
            "Startup = setup + net equipment + inventory",
            "Opening cash = available − startup",
            "Operating profit = transactions × (price − unit cost) − fixed",
            "Closing cash = prior cash + operating profit − stated tax and interest",
        ],
    )
    return result
