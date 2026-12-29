import json
import re
import sqlite3
import unicodedata
from contextlib import contextmanager
from pathlib import Path

from rapidfuzz import fuzz

from src.core.runtime_assets import is_valid_runtime_file, require_runtime_assets, resolve_dataset_path

ROOT = Path(__file__).resolve().parents[1]
DB = resolve_dataset_path("datasets/v4/directory.sqlite")
OUT = ROOT / "reports/v4"
CONFIG = json.loads((ROOT / "config/v4.json").read_text())
GROUPS = {
    "Food and beverage": "restaurant cafe fast_food bar",
    "Retail": "supermarket mall convenience clothes market",
    "Healthcare": "hospital clinic doctors pharmacy",
    "Tourism": "hotel guest_house",
    "Transportation": "car_repair",
    "Financial services": "bank",
    "Professional services": "office",
    "Manufacturing": "factory",
}
OSM = {k: g for g, s in GROUPS.items() for k in s.split()}
OSM.update(
    {
        k: g
        for g, keys in {
            "Retail": "retail_other fuel bakery electronics mobile_phone furniture cosmetics hardware grocery books shoes computer bicycle florist jewellery hairdresser laundry beauty optician",
            "Food and beverage": "ice_cream pub biergarten",
            "Healthcare": "dentist veterinary",
            "Transportation": "car_wash car_rental office_logistics",
            "Tourism": "hostel resort motel apartment office_travel_agent",
            "Financial services": "money_transfer bureau_de_change office_insurance office_financial",
            "Services": "craft cinema",
            "Real estate": "office_estate_agent",
            "Technology": "office_it office_telecommunication",
            "Construction": "office_construction_company",
            "Professional services": "office_accountant office_lawyer office_consulting office_architect office_advertising_agency",
            "Unclassified": "office_company",
        }.items()
        for k in keys.split()
    }
)
RULES = {
    "561": "Food and beverage",
    "562": "Food and beverage",
    "563": "Food and beverage",
    "551": "Tourism",
    "452": "Transportation",
    "86": "Healthcare",
    "41": "Construction",
    "42": "Construction",
    "43": "Construction",
    "68": "Real estate",
    "46": "Wholesale",
    "47": "Retail",
    "62": "Technology",
    "01": "Agriculture",
    "49": "Transportation",
    "85": "Education",
    "70": "Professional services",
    "64": "Financial services",
}


def norm(x):
    s = unicodedata.normalize("NFKC", x or "").casefold()
    s = "".join(
        str(unicodedata.decimal(c))
        if c.isdecimal()
        else " "
        if unicodedata.category(c)[0] in "PS"
        else c
        for c in s
        if unicodedata.category(c) != "Cf"
    )
    s = " ".join(s.split())
    s = re.sub(r"^ក្រុមហ៊ុន\s*", "", s)
    s = re.sub(r"(?:^| )(?:(?:co|company) )?(?:ltd|limited|plc|p l c|ឯ ក|លីមីធីត)$", "", s)
    return re.sub(r"\bintl\b", "international", s).strip()


@contextmanager
def connect():
    db_path = resolve_dataset_path("datasets/v4/directory.sqlite")
    if not is_valid_runtime_file("datasets/v4/directory.sqlite"):
        require_runtime_assets("Business directory database", ("datasets/v4/directory.sqlite",))
    # Support both writable host environments and read-only Docker ':ro' dataset mounts.
    try:
        c = sqlite3.connect(db_path.resolve().as_uri() + "?mode=rw", uri=True)
    except sqlite3.OperationalError:
        c = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    c.row_factory = sqlite3.Row
    c.execute("pragma foreign_keys=on")
    c.create_function("similarity", 2, lambda a, b: fuzz.ratio(a, b))
    try:
        with c:
            yield c
    finally:
        c.close()


def rows(c, sql, args=()):
    return [dict(r) for r in c.execute(sql, args)]
