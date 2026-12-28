import csv
import json
import math
import os
import secrets
import sqlite3
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field

from api.v2 import Category, Compare
from src.directory import OUT, connect, norm, rows
from src.geographic_engine import Location
from src.geographic_engine import province as validate
from src.opportunity import opportunity
from src.recommendation_engine_v4 import Profile, context, recommend

router = APIRouter(prefix="/api/v4", tags=["SmartRobor V4"])


class Filters(BaseModel):
    q: str = Field("", max_length=140)
    registration_id: str | None = None
    province: str | None = None
    district: str | None = None
    commune: str | None = None
    category: str | None = None
    subcategory: str | None = None
    source: str | None = None
    registration_status: str | None = None
    location_precision: str | None = None
    verification_status: str | None = None
    match_status: str | None = None
    registered_from: date | None = None
    registered_to: date | None = None
    has_coordinates: bool | None = None
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    radius_m: int = Field(1000, ge=1, le=50000)
    page: int = Field(1, ge=1, le=1000000)
    page_size: int = Field(20, ge=1, le=100)
    sort_by: Literal["id", "name", "registered_date", "distance_m", "province"] = "id"
    sort_order: Literal["asc", "desc"] = "asc"
    fuzzy: bool = False


def search(f, near=False, exclude=None):
    w = []
    a = []

    def add(sql, *args):
        w.append(sql)
        a.extend(args)

    for k in [
        "registration_id",
        "province",
        "district",
        "commune",
        "source",
        "registration_status",
        "location_precision",
        "match_status",
    ]:
        if v := getattr(f, k):
            add("d." + k + "=? collate nocase", v)
    if f.verification_status:
        if f.verification_status == "VERIFIED_MATCH":
            add("match_status='VERIFIED_MATCH'")
        else:
            add("operating_status=?", f.verification_status)
    if exclude:
        add("d.id<>?", exclude)
    if f.has_coordinates is not None:
        add("latitude is " + ("not " if f.has_coordinates else "") + "null")
    if f.registered_from:
        add("registered_date>=?", f.registered_from.isoformat())
    if f.registered_to:
        add("registered_date<=?", f.registered_to.isoformat())
    keys = [k for k in ("category", "subcategory") if getattr(f, k)]
    if keys:
        add(
            "d.id in (select id from categories where "
            + " and ".join(k + "=?" for k in keys)
            + ")",
            *[getattr(f, k) for k in keys],
        )
    s = norm(f.q)
    if f.q.strip():
        if not s:
            s = f.q.strip().casefold()
        fuzzy = f.fuzzy and len(s) >= 4
        indexed = False
        if not fuzzy and len(s) >= 3 and norm(f.q) and "\x00" not in s:
            with connect() as db:
                indexed = bool(
                    db.execute(
                        "select 1 from sqlite_master where name='name_index'"
                    ).fetchone()
                )
        if indexed:
            add(
                "(d.id in (select id from businesses where registration_id=? union select id from name_index where name_index match ?))",
                s,
                chr(34) + s + chr(34),
            )
        else:
            add(
                "(registration_id=? or d.id in (select id from names where instr(normalized,?)>0"
                + (" or similarity(normalized,?)>=82" if fuzzy else "")
                + "))",
                s,
                s,
                *([s] if fuzzy else []),
            )
    origin = f.latitude is not None and f.longitude is not None
    if (
        near
        or f.latitude is not None
        or f.longitude is not None
        or f.sort_by == "distance_m"
    ) and not origin:
        raise HTTPException(422, "Provide latitude and longitude")
    distance = "null"
    with connect() as c:
        if origin:
            if f.province:
                validate(
                    Location(
                        **{
                            k: getattr(f, k)
                            for k in ["province", "latitude", "longitude"]
                        }
                    )
                )
            else:
                from src.geographic_engine import Point, areas, project

                point = Point(*project.transform(f.longitude, f.latitude))
                if not any(g.covers(point) for g in areas.values()):
                    raise HTTPException(422, "Outside census boundaries")

            def meters(y, x):
                if y is None:
                    return None
                r = math.radians
                return 12742000 * math.asin(
                    math.sqrt(
                        math.sin(r(y - f.latitude) / 2) ** 2
                        + math.cos(r(y))
                        * math.cos(r(f.latitude))
                        * math.sin(r(x - f.longitude) / 2) ** 2
                    )
                )

            c.create_function("meters", 2, meters)
            distance = "meters(latitude,longitude)"
            if near:
                delta = f.radius_m / 110000
                add(
                    "latitude between ? and ? and location_precision in ('VERIFIED_GPS','MAPPED_LOCATION') and meters(latitude,longitude)<=?",
                    f.latitude - delta,
                    f.latitude + delta,
                    f.radius_m,
                )
        where = " from directory d where " + (" and ".join(w) or "1")
        total = c.execute("select count(*)" + where, a).fetchone()[0]
        order = {
            "name": "coalesce(name_en,local_name,name_km)",
            "id": "d.id",
            "distance_m": "distance_m",
            "province": "province",
            "registered_date": "registered_date",
        }[f.sort_by]
        if near and f.sort_by == "id":
            order = "distance_m"
        items = rows(
            c,
            "select d.*,"
            + distance
            + " distance_m"
            + where
            + " order by "
            + order
            + " "
            + f.sort_order
            + " nulls last,d.id limit ? offset ?",
            a + [f.page_size, (f.page - 1) * f.page_size],
        )
        for r in items:
            r["verification_status"] = (
                "VERIFIED_MATCH"
                if r["match_status"] == "VERIFIED_MATCH"
                else "UNVERIFIED"
            )
            r["highlight"] = [
                n for n in ["name_km", "name_en", "local_name"] if s and s in norm(r[n])
            ]
        return dict(
            items=items,
            total=total,
            page=f.page,
            page_size=f.page_size,
            suggestions=[
                r["name_en"] or r["local_name"] or r["name_km"] for r in items[:5]
            ]
            if s
            else [],
        )


@router.get("/businesses")
@router.get("/businesses/search")
def businesses(f: Annotated[Filters, Query()]):
    return search(f)


@router.get("/businesses/nearby")
def nearby(f: Annotated[Filters, Query()]):
    return search(f, True)


@router.get("/businesses/statistics")
def statistics():
    with connect() as c:
        data = rows(
            c,
            """select count(*) total,sum(source='MoC') companies,sum(registration_status='REGISTERED') registered,sum(source='OSM') mapped,sum(source='MoC' and latitude is null) companies_without_gps,sum(province is not null) known_province,sum(match_status='UNMATCHED') unmatched from directory""",
        )[0]
        data["possible_osm_duplicates"] = c.execute(
            "select count(*) from possible_duplicates"
        ).fetchone()[0]
        data["verified_matches"] = c.execute(
            "select count(*) from branches"
        ).fetchone()[0]
        data["potential_matches"] = c.execute(
            "select count(*) from matches where status in ('HIGH_CONFIDENCE_CANDIDATE','MANUAL_REVIEW')"
        ).fetchone()[0]
        for k, q in dict(
            provinces="province,count(*) from locations",
            categories="category,count(distinct id) from categories",
            years="substr(registered_date,1,4),count(*) from businesses where registration_status='REGISTERED'",
            precision="location_precision,count(*) from locations",
        ).items():
            data[k] = dict(c.execute("select " + q + " group by 1 order by 1"))
        return data


def record(c, i):
    d = rows(c, "select * from directory where id=?", [i])
    if not d:
        raise HTTPException(404, "Unknown business")
    return d[0]


@router.get("/businesses/{business_id}/activities")
def activities(business_id: str):
    with connect() as c:
        record(c, business_id)
        return rows(
            c,
            "select role,code,description,category,subcategory,method,confidence,review_status from activities join mappings using(code,description) where id=?",
            [business_id],
        )


@router.get("/businesses/{business_id}/locations")
def locations(business_id: str):
    with connect() as c:
        record(c, business_id)
        return rows(
            c,
            "select locations.*,source from locations join businesses using(id) where id=? or id in (select location_id from branches where company_id=?)",
            [business_id] * 2,
        )


@router.get("/businesses/{business_id}/similar")
def similar(business_id: str):
    with connect() as c:
        r = record(c, business_id)
        return rows(
            c,
            """select d.*,count(distinct c.category) shared_categories from categories c join directory d using(id) where c.category in (select category from categories where id=? and category!='Unclassified') and d.id<>? group by d.id order by (d.province=?) desc,shared_categories desc,d.id limit 12""",
            [business_id, business_id, r["province"]],
        )


@router.get("/businesses/{business_id}")
def detail(business_id: str):
    with connect() as c:
        r = record(c, business_id)
        r.update(
            activities=activities(business_id),
            locations=locations(business_id),
            quality=[
                k
                for k in [
                    "province",
                    "latitude",
                    "registered_date",
                    "name_en",
                    "name_km",
                ]
                if r[k] is None
            ],
        )
        return r


@router.get("/business-categories")
def categories():
    with connect() as c:
        return rows(
            c,
            "select category,count(distinct id) records from categories group by category",
        )


@router.get("/business-subcategories")
def subs(category: str | None = None):
    with connect() as c:
        return rows(
            c,
            "select category,subcategory,count(*) records from categories where subcategory<>'' and (? is null or category=?) group by 1,2",
            [category] * 2,
        )


@router.get("/business-sources")
def sources():
    with connect() as c:
        return rows(c, "select source,count(*) records from businesses group by source")


@router.get("/locations/provinces")
def provinces():
    with connect() as c:
        return rows(c, "select * from provinces order by province")


@router.get("/locations/districts")
def districts(province: str | None = None):
    with connect() as c:
        return rows(
            c,
            "select distinct province,district from locations where district is not null and (? is null or province=?) order by 1,2",
            [province] * 2,
        )


@router.get("/locations/communes")
def communes(province: str | None = None, district: str | None = None):
    with connect() as c:
        return rows(
            c,
            "select distinct province,district,commune from locations where commune is not null and (? is null or province=?) and (? is null or district=?) order by 1,2,3",
            [province] * 2 + [district] * 2,
        )


@router.get("/supplier-candidates")
def suppliers(province: str | None = None, page: int = Query(1, ge=1)):
    return dict(
        label="Potential wholesale suppliers · unverified",
        **search(
            Filters(
                category="Wholesale",
                province=province,
                registration_status="REGISTERED",
                page=page,
            )
        ),
    )


@router.get("/evaluation")
def evaluation():
    with (OUT / "model_comparison.csv").open() as stream:
        return list(csv.DictReader(stream))


def admin(x_review_token: str = Header("")):
    token = os.getenv("SMARTROBOR_REVIEW_TOKEN")
    if not token or not secrets.compare_digest(token.encode(), x_review_token.encode()):
        raise HTTPException(403, "Review access required")


@router.get("/matches", dependencies=[Depends(admin)])
def matches(page: int = Query(1, ge=1)):
    with connect() as c:
        items = rows(
            c,
            "select * from matches order by score desc,moc,osm limit 10 offset ?",
            [(page - 1) * 10],
        )
        for r in items:
            r.update(
                left=record(c, r["moc"]),
                right=record(c, r["osm"]),
                evidence=json.loads(r["evidence"]),
                history=rows(
                    c,
                    "select * from reviews where moc=? and osm=?",
                    [r["moc"], r["osm"]],
                ),
            )
        return items


class Review(BaseModel):
    moc: str
    osm: str
    decision: Literal["VERIFIED_MATCH", "REJECTED", "MANUAL_REVIEW"]


@router.post("/matches/review", dependencies=[Depends(admin)])
def review(r: Review):
    with connect() as c:
        try:
            if not c.execute(
                "update matches set status=? where moc=? and osm=?",
                [r.decision, r.moc, r.osm],
            ).rowcount:
                raise HTTPException(404, "Unknown pair")
            c.execute(
                "insert into reviews(moc,osm,decision) values(?,?,?)",
                [r.moc, r.osm, r.decision],
            )
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Branch already linked")
    return r


@router.post("/competition-analysis")
@router.post("/market-intelligence")
@router.post("/location-intelligence")
def market(q: Category):
    evidence = opportunity(q, q.category)
    return dict(mapped=evidence, registry=context(q, q.category, evidence["province"]))


@router.post("/recommend")
def rank(q: Profile):
    return recommend(q)


@router.post("/compare-businesses")
def compare(q: Compare):
    return recommend(q, q.categories_to_compare)
