"""Comparable evidence policy over the existing financial gates."""

import math

from src.directory import CONFIG, OSM, connect
from src.recommendation_engine_v2 import score
from src.recommendation_engine_v3 import Profile
from src.recommendation_engine_v3 import recommend as previous


def context(q, cat, province):
    group = OSM[cat]
    result = dict(
        category=group,
        province=province,
        district=q.district,
        commune=q.commune,
        limitations="Broad provisional activities. Registration does not establish operation or demand.",
    )
    with connect() as c:
        delta = q.radius_m / 110000
        points = c.execute(
            """select latitude,longitude from locations join categories using(id)
   where latitude between ? and ? and subcategory=? and location_precision in ('MAPPED_LOCATION','VERIFIED_GPS')
   and id not in (select id from possible_duplicates)""",
            (q.latitude - delta, q.latitude + delta, cat),
        )
        rad = math.radians
        mapped = sum(
            12742000
            * math.asin(
                math.sqrt(
                    math.sin(rad(y - q.latitude) / 2) ** 2
                    + math.cos(rad(y))
                    * math.cos(rad(q.latitude))
                    * math.sin(rad(x - q.longitude) / 2) ** 2
                )
            )
            <= q.radius_m
            for y, x in points
        )
        result.update(
            mapped_in_radius=mapped,
            mapped_density_km2=mapped / (math.pi * (q.radius_m / 1000) ** 2),
            radius_m=q.radius_m,
        )
        where = "province=?"
        args = [province]
        for key, val in [
            ("province", province),
            ("district", q.district),
            ("commune", q.commune),
        ]:
            if key != "province":
                if not val:
                    result["registered_in_" + key] = None
                    continue
                where += " and " + key + "=?"
                args.append(val)
            result["registered_in_" + key] = c.execute(
                "select count(*) from registry_context where category=? and " + where,
                [group, *args],
            ).fetchone()[0]
        scope = c.execute(
            "select count(distinct id) from registry_context where " + where, args
        ).fetchone()[0]
        scoped = " from registry_context where category=? and " + where
        n, gps = c.execute(
            "select count(*),count(latitude)" + scoped, [group, *args]
        ).fetchone()
        verified, potential = c.execute(
            """select count(distinct case when status='VERIFIED_MATCH' then moc end),count(distinct case when status in ('MANUAL_REVIEW','HIGH_CONFIDENCE_CANDIDATE') then moc end) from matches where moc in (select id"""
            + scoped
            + ")",
            [group, *args],
        ).fetchone()
        result.update(
            registered=n,
            with_gps=gps,
            without_gps=n - gps,
            verified_companies=verified,
            pending_companies=potential,
            concentration=n / scope if scope else None,
            scope_total=scope,
            registration_years=dict(
                c.execute(
                    "select year,count(*)" + scoped + " group by 1", [group, *args]
                )
            ),
        )
    return result


def recommend(q: Profile, compare=None, weights=None):
    weights = weights or CONFIG["weights"]
    data = previous(q.model_copy(update={"top_n": 12}), compare)
    data.update(
        engine_version="4.0.0", financial_basis="SIMULATED", profitability_enabled=False
    )
    pool = data["recommendations"]
    reasons = dict(
        profitability="No validated launch cohort",
        demand="No buyer observations",
        supplier="No verified offers",
        experience="No category-specific history",
        registry="Partial registration counts have no directional interpretation",
        competition="Insufficient comparable mapped evidence",
        proximity="Insufficient comparable complementary sites",
        preference="No preference supplied",
    )
    for k in weights:
        if k not in ["budget", "competition", "proximity", "preference"] or not all(
            r["score_breakdown"].get(k) is not None for r in pool
        ):
            continue
        reasons.pop(k, None)
    for r in pool:
        values = {k: None if k in reasons else r["score_breakdown"][k] for k in weights}
        s, coverage, active = score(values, weights)
        r.update(
            suitability_score=s,
            effective_weights=active,
            score_breakdown=values,
            evidence_coverage_pct=coverage,
            missing_factors=list(reasons),
            missing_reasons=reasons,
            data_confidence="EXPLORATORY",
            verification_checklist=[
                "Confirm rent and setup quotes",
                "Visit mapped competitors",
                "Verify supplier terms",
                "Interview prospective customers",
            ],
        )
    pool.sort(
        key=lambda r: (
            -r["suitability_score"],
            r["financial"]["total_required"],
            r["category"],
        )
    )
    selected = pool if compare else pool[: q.top_n]
    for i, r in enumerate(selected, 1):
        r.update(rank=i, registry=context(q, r["category"], data["province"]))
    return data | dict(recommendations=selected, total_recommendations=len(selected))
