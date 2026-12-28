"""Offline snapshot rebuild. Stop writers before replacing the directory."""

import csv
import gzip
import json
import os
import sqlite3
from collections import defaultdict

import pandas as pd
from rapidfuzz import fuzz

from src.directory import CONFIG, DB, OSM, OUT, ROOT, RULES, norm


def candidates(c):
    blocks = defaultdict(set)
    names = defaultdict(list)
    cats = defaultdict(set)
    areas = {
        i: (p, d, h, y, x)
        for i, p, d, h, y, x in c.execute(
            "select id,province,district,commune,latitude,longitude from locations"
        )
    }
    provinces = {i: v[0] for i, v in areas.items()}
    identifiers = dict(
        c.execute(
            "select registration_id,id from businesses where registration_id is not null"
        )
    )
    refs = dict(
        c.execute(
            "select id,company_ref from source_evidence where company_ref is not null"
        )
    )
    websites = dict(
        c.execute(
            "select id,website_host from source_evidence where website_host is not null"
        )
    )
    for i, g in c.execute("select id,category from categories"):
        cats[i].add(g)

    def keys(s):
        return {s, s[:5], s[-5:], *filter(lambda t: len(t) >= 5, s.split())}

    for i, s in c.execute(
        "select id,normalized from names where length(normalized)>=4"
    ):
        names[i].append(s)
        if i.startswith("M"):
            for k in keys(s):
                blocks[k].add(i)
    for o in sorted(set(names) | set(refs)):
        ss = names[o]
        if not o.startswith("O"):
            continue
        rid = identifiers.get(refs.get(o))
        pool = {rid} if rid else set()
        for s in ss:
            for k in keys(s):
                if len(blocks[k]) <= CONFIG["max_block"]:
                    pool.update(blocks[k])
        for m in sorted(pool):
            same = (
                provinces[m] == provinces[o] if provinces[m] and provinces[o] else None
            )
            common = sorted(cats[m] & cats[o] - {"Unclassified"})
            score, a, b = max(
                (
                    (max(fuzz.ratio(a, b), fuzz.token_sort_ratio(a, b)), a, b)
                    for a in ss
                    for b in names[m]
                ),
                default=(0, "", ""),
            )
            if m != rid and (
                score < CONFIG["minimum_similarity"] or (same is False and score < 100)
            ):
                continue
            high = (
                m == rid
                or score >= CONFIG["high_similarity"]
                and same
                and common
                and len(a) >= 7
            )

            def compare_area(j,m=m,o=o):
                left, right = areas[m][j], areas[o][j]
                return fuzz.ratio(norm(left), norm(right)) if left and right else None

            address = [v for v in (compare_area(1), compare_area(2)) if v is not None]
            distance = None
            if areas[m][3] is not None and areas[o][3] is not None:
                from pyproj import Geod

                distance = Geod(ellps="WGS84").inv(
                    *areas[m][3:][::-1], *areas[o][3:][::-1]
                )[2]
            e = dict(
                district_similarity=compare_area(1),
                commune_similarity=compare_area(2),
                exact=a == b,
                token=fuzz.token_sort_ratio(a, b),
                province_same=same,
                common_categories=common,
                address_similarity=sum(address) / len(address) if address else None,
                distance=distance,
                website=websites[m] == websites[o]
                if m in websites and o in websites
                else None,
                registration_id=(m == rid) if rid else None,
            )
            c.execute(
                "insert into matches values(?,?,?,?,?)",
                (
                    m,
                    o,
                    round(score, 2),
                    json.dumps(e),
                    "HIGH_CONFIDENCE_CANDIDATE" if high else "MANUAL_REVIEW",
                ),
            )


def audit(c):
    def export(file, q):
        d = pd.read_sql_query(q, c)
        d.to_csv(OUT / (file + ".csv"), index=False)
        return d

    quality = {}
    for table in [
        "companies",
        "activities",
        "detail_errors",
        "planned_searches",
        "search_runs",
    ]:
        quality[table] = c.execute("select count(*) from raw." + table).fetchone()[0]
    for key, condition in dict(
        registered="registration_status='REGISTERED'",
        archived="registration_status='ARCHIVED'",
        dissolved="registration_status='DISSOLVED'",
        both_names="name_en is not null and name_km is not null",
        missing_names="name_en is null and name_km is null",
        with_activity="exists(select 1 from activities a where a.id=d.id)",
        without_gps="latitude is null",
        with_gps="latitude is not null",
        classified="categories!='Unclassified'",
        **{
            k: k + " is not null"
            for k in ["name_en", "name_km", "province", "district", "commune"]
        },
    ).items():
        quality[key] = c.execute(
            "select count(*) from directory d where source='MoC' and " + condition
        ).fetchone()[0]
    quality.update(
        detailed_address_fields=0,
        missing_activities=quality["companies"] - quality["with_activity"],
        duplicate_ids=c.execute(
            "select count(*)-count(distinct registration_id) from raw.companies"
        ).fetchone()[0],
        activity_codes=c.execute(
            "select count(distinct code) from activities where trim(code)<>''"
        ).fetchone()[0],
    )
    pd.Series(quality, name="count").rename_axis("metric").to_csv(
        OUT / "moc_data_quality.csv"
    )
    export(
        "missing_business_information",
        """select registration_id,name_en is null missing_en,name_km is null missing_km,province is null missing_province,district is null missing_district,commune is null missing_commune,latitude is null missing_gps,not exists(select 1 from activities a where a.id=d.id) missing_activity from directory d where source='MoC'""",
    )
    export(
        "duplicate_analysis",
        """select language,normalized,count(*) companies from names where id like 'M%' and normalized<>'' group by 1,2 having count(*)>1""",
    )
    export(
        "activity_codes",
        "select m.*,count(*) activity_rows,count(distinct a.id) companies from activities a join mappings m using(code,description) group by code,description,category,subcategory",
    )
    export(
        "moc_coverage",
        """select province,district,commune,substr(registered_date,1,4) year,count(*) companies from directory where source='MoC' group by 1,2,3,4""",
    )
    for k in [
        "province",
        "province,district",
        "province,district,commune",
        "substr(registered_date,1,4) as year",
        "category",
    ]:
        export(
            "by_" + (k.split(",")[-1] if "year" not in k else "year"),
            f"select {k},count(distinct id) companies from directory join categories using(id) where source='MoC' group by "
            + k.split(" as")[0],
        )
    export(
        "business_coverage",
        "select source,province,location_precision,count(*) records from directory group by 1,2,3",
    )
    export(
        "entity_matching_summary",
        "select status,count(*) pairs from matches group by 1",
    )
    d = export(
        "matching_candidates", "select * from matches order by score desc,moc,osm"
    )
    d[d.status == "MANUAL_REVIEW"].to_csv(OUT / "manual_review.csv", index=False)
    d[["moc", "osm"]].sample(min(150, len(d)), random_state=42).assign(
        independent_label=""
    ).to_csv(OUT / "blind_sample.csv", index=False)
    (OUT / "moc_dataset_audit.md").write_text(
        "# Partial MoC extract\n\nNo street address or GPS fields. Missing names means neither name. Category counts overlap. Duplicate groups use normalized names within language. See by_*.csv and activity_codes.csv.\n\n"
        + "\n".join(f"- {k} = {v}" for k, v in quality.items()),
        encoding="utf8",
    )
    print(
        quality,
        d.status.value_counts(),
        c.execute("select count(*) from businesses where source='OSM'").fetchone(),
    )


def build():
    DB.parent.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    temp = DB.with_suffix(".building")
    if temp.exists():
        raise RuntimeError("Inspect incomplete build first")
    c = sqlite3.connect(temp, uri=True)
    c.executescript((ROOT / "scripts/v4_business_directory/business_directory_schema.sql").read_text(encoding="utf8"))
    c.execute(
        "attach database ? as raw",
        ((ROOT / "datasets/raw/companies.sqlite").as_uri() + "?mode=ro",),
    )
    provinces = {"កណ្ដាល": "Kandal", "ឧត្ដរមានជ័យ": "Oddar Meanchey"}
    with open(
        ROOT / "datasets/processed/economic_census_clean.csv", encoding="utf-8-sig"
    ) as f:
        for r in csv.DictReader(f):
            provinces[norm(r["province_kh"])] = r["province"]
            c.execute(
                "insert into provinces values(?,?,?)",
                (r["province_code"], r["province"], r["province_kh"]),
            )

    def name(i, k, s):
        if s and s.strip():
            c.execute("insert into names values(?,?,?,?)", (i, k, s, norm(s)))

    for rid, km, en, legal, status, date, p, d, h, url, start, end in c.execute(
        "select registration_id,name_km,name_en,entity_type,status,registered_date,province,district,commune,source_url,list_collected_at,detail_collected_at from raw.companies"
    ):
        i = "M" + rid
        status = {"បានចុះបញ្ជី": "REGISTERED", "បានរំលាយ": "DISSOLVED"}.get(
            norm(status), status
        )
        c.execute(
            "insert into businesses values(?,'MoC',?,?,?,?,?,?,?,?,'UNVERIFIED')",
            (i, rid, rid, legal, status, date, start, end, url),
        )
        name(i, "km", km)
        name(i, "en", en)
        c.execute(
            "insert into locations values(?,?,?,?,null,null,?)",
            (
                i,
                provinces.get(norm(p), p or None),
                d or None,
                h or None,
                "COMMUNE_ONLY"
                if h
                else "DISTRICT_ONLY"
                if d
                else "PROVINCE_ONLY"
                if p
                else "UNKNOWN",
            ),
        )
    c.execute(
        "insert into activities select 'M'||registration_id,activity_role,activity_code,activity_label,source_url from raw.activities"
    )
    for code, label in c.execute("select distinct code,description from activities"):
        g = next((v for k, v in RULES.items() if code.startswith(k)), None)
        c.execute(
            "insert into mappings values(?,?,?,?,?,?,?)",
            (
                code,
                label,
                g or "Unclassified",
                code[:3],
                "RULE_MAPPING" if g else "UNCLASSIFIED",
                "provisional" if g else "unknown",
                "MANUAL_REVIEW",
            ),
        )
    c.execute(
        "insert or ignore into categories select id,category,subcategory from activities join mappings using(code,description) where method!='UNCLASSIFIED'"
    )
    c.execute(
        "insert into categories select id,'Unclassified','' from businesses where id not in (select id from categories)"
    )
    shop_groups = {
        v: g
        for g, values in {
            "Services": "laundry hairdresser massage beauty dry_cleaning copyshop",
            "Tourism": "travel_agency",
            "Food and beverage": "bakery beverages",
            "Transportation": "motorcycle_repair car_rental",
            "Unclassified": "yes",
        }.items()
        for v in values.split()
    }
    csv.field_size_limit(100000000)
    with gzip.open(ROOT / "datasets/v4/osm.csv.gz", "rt", encoding="utf8") as f:
        for r in csv.DictReader(f):
            k = r["kind"]
            if not r["province"]:
                continue
            tags = json.loads(r["tags"])
            oid = r["osm_id"]
            i = "O" + oid
            url = (
                "https://www.openstreetmap.org/"
                + dict(n="node", w="way", r="relation")[oid[0]]
                + "/"
                + oid[1:]
            )
            c.execute(
                "insert into businesses values(?,'OSM',?,null,null,null,null,'2026-12-18',null,?,'UNVERIFIED')",
                (i, oid, url),
            )
            from urllib.parse import urlsplit

            try:
                host = urlsplit(tags.get("website", "")).hostname
            except ValueError:
                host = None
            c.execute(
                "insert into source_evidence values(?,?,?)",
                (i, tags.get("ref:company"), host),
            )
            name(i, "en", tags.get("name:en"))
            name(i, "km", tags.get("name:km"))
            name(i, "local", r["name"])
            for lang in ("alt_name", "short_name", "brand"):
                name(i, lang, tags.get(lang))
            if r["duplicate_of"]:
                c.execute(
                    "insert into possible_duplicates values(?,?)",
                    (i, "O" + r["duplicate_of"]),
                )
            c.execute(
                "insert into locations values(?,?,?,null,?,?,'MAPPED_LOCATION')",
                (
                    i,
                    r["province"],
                    tags.get("addr:district"),
                    float(r["lat"]),
                    float(r["lon"]),
                ),
            )
            c.execute(
                "insert into categories values(?,?,?)",
                (
                    i,
                    shop_groups.get(tags.get("shop"), OSM.get(k, "Unclassified"))
                    if k == "retail_other"
                    else OSM.get(k, "Unclassified"),
                    tags.get("shop", k) if k == "retail_other" else k,
                ),
            )
    c.executescript("""
 create table registry_context as select distinct id,province,district,commune,substr(registered_date,1,4) year,category,latitude from businesses join locations using(id) join categories using(id) where registration_status='REGISTERED';
 create index context_area on registry_context(province,category,district,commune,id);
 create index context_total on registry_context(province,district,commune,id);
 create index context_id on registry_context(id,category);
 """)
    candidates(c)
    if DB.exists():
        c.execute("attach database ? as previous", (str(DB),))
        c.execute(
            "insert or ignore into matches select * from previous.matches where (moc,osm) in (select moc,osm from previous.reviews)"
        )
        c.execute("insert into reviews select * from previous.reviews")
        c.execute(
            "update matches set status=(select decision from reviews r where r.moc=matches.moc and r.osm=matches.osm order by seq desc limit 1) where (moc,osm) in (select moc,osm from reviews)"
        )
    try:
        c.execute(
            "create virtual table name_index using fts5(id unindexed,normalized,tokenize='trigram')"
        )
    except sqlite3.OperationalError as exc:
        if "no such" not in str(exc):
            raise
    else:
        c.execute("insert into name_index select id,normalized from names")
    c.execute("analyze main")
    c.execute("pragma user_version=4")
    c.commit()
    audit(c)
    c.close()
    os.replace(temp, DB)


if __name__ == "__main__":
    build()
