"""Phases 1–6 (V7.6.2): Structured 25+ Entity Extractor with Context-Aware Negation,
Multi-Amount Contextual Roles (Range + Reserve + Percentage Reserve + Net-After-Reserve + Future Capital),
Bilingual Technical & Business Skills, Equipment Ownership Taxonomy, and Full Unit-Economics Financial Extraction.

Strict V7.6.2 guarantees:
- Context-aware clause-scoped negation for English, Khmer, and mixed-language inputs:
  * `"I never want to run a bar or nightlife venue."` -> `excluded_categories=["bar"]`, `preferred_categories=[]`.
  * `"I don't want a coffee shop, but I like IT services."` -> `excluded_categories=["cafe"]`, `preferred_categories=["it_support_service"]`.
  * `"ខ្ញុំមិនចង់លក់អាហារទេ តែចង់លក់សម្លៀកបំពាក់។"` -> `excluded_categories=["restaurant"]`, `preferred_categories=["clothes"]`.
  * `"Exclude pharmacy and clinic from my options."` -> `excluded_categories=["pharmacy", "clinic"]`.
- Structured Range + Reserve Decimal arithmetic:
  * `"I have between $650 and $950, keep $100 in reserve."` -> `budget_min=650, budget_max=950, emergency_reserve=100, available_capital_min=550, available_capital_max=850`.
  * Percentage reserves (`"reserve 20%"`, `"ទុកប្រាក់បម្រុង ២០ ភាគរយ"`), gross vs net-after-reserve (`"$2,000 available after saving $500"` -> never double-subtracted!), future capital, monthly rent, daily revenue, mixed USD+KHR ambiguity detection.
- Khmer+ASCII boundary-safe skill & equipment extraction (`មានlaptopស្រាប់`, `ចេះdigital marketing`, `motorcycle maintenance`, `ជាងម៉ាស៊ីន`, `កុំព្យូទ័រយួរដៃ`, `ឧបករណ៍ជួសជុល`, borrowed/planned vs owned equipment).
- Full selling-price vs unit-cost vs fixed-cost financial extraction (`$2.5 per cup`, `"Each product costs $1"` ambiguity flag).
"""

from __future__ import annotations

import re
from decimal import Decimal as D, ROUND_HALF_UP
from typing import Any

from src.v6_6.khmer_nlu import PROVINCE_ALIASES
from src.v7_6.khmer_nlp import normalize_khmer_text

# Business category bilingual keywords (ASCII-safe boundaries so Khmer-glued loanwords match cleanly!)
CATEGORY_PATTERNS: dict[str, re.Pattern[str]] = {
    "cafe": re.compile(r"ហាងកាហ្វេ|លក់កាហ្វេ|កាហ្វេ|coffee\s*shops?|(?<![A-Za-z])cafes?(?![A-Za-z])|(?<![A-Za-z])coffee(?![A-Za-z])|café", re.I),
    "restaurant": re.compile(r"ភោជនីយដ្ឋាន|ហាងអាហារ|លក់អាហារ(?!សម្រន់)|restaurants?|eater(?:y|ies)", re.I),
    "fast_food": re.compile(r"អាហាររហ័ស|តូបអាហារ|fast\s*food|food\s*stalls?|អាហារខ្មែរ", re.I),
    "clothes": re.compile(r"សម្លៀកបំពាក់|ខោអាវ|clothing(?:\s*shops?)?|clothes|apparel|fashion", re.I),
    "convenience": re.compile(r"លក់ចាប់ហួយ|មីនីម៉ាត|grocery(?:\s*shops?)?|minimarts?|convenience(?:\s*stores?)?", re.I),
    "pharmacy": re.compile(r"ឱសថស្ថាន|pharmac(?:y|ies)", re.I),
    "clinic": re.compile(r"គ្លីនិក|clinics?", re.I),
    "bar": re.compile(r"(?<![A-Za-z])bars?(?![A-Za-z])|nightlife(?:\s*venues?)?|បារ|ស្រា", re.I),
    "hotel": re.compile(r"សណ្ឋាគារ|(?<![A-Za-z])hotels?(?![A-Za-z])", re.I),
    "guest_house": re.compile(r"ផ្ទះសំណាក់|guest\s*houses?|guesthouses?", re.I),
    "beauty_salon": re.compile(r"សាឡន|សម្រស់|beauty\s*salons?|hair\s*salons?", re.I),
    "laundry_service": re.compile(r"បោកអ៊ុត|laundry(?:\s*business(?:es)?|\s*services?)?", re.I),
    "phone_repair_service": re.compile(r"ជួសជុលទូរស័ព្ទ|phone\s*repair", re.I),
    "computer_repair_service": re.compile(r"ជួសជុលកុំព្យូទ័រ|computer\s*repair|pc\s*repair", re.I),
    "video_editing_service": re.compile(r"កាត់តវីដេអូ|video\s*edit(?:ing)?", re.I),
    "graphic_design_service": re.compile(r"រចនាក្រាហ្វិក|graphic\s*design", re.I),
    "it_support_service": re.compile(r"it\s*(?:support|services?)|សេវាកម្ម\s*it|គាំទ្រ\s*it", re.I),
    "digital_marketing": re.compile(r"ទីផ្សារឌីជីថល|digital\s*marketing|social\s*media", re.I),
    "online_tutoring_service": re.compile(r"បង្រៀន(?:គួរ)?(?:អនឡាញ)|online\s*tutoring|tutoring", re.I),
    "agriculture": re.compile(r"កសិកម្ម|ដាំបន្លែ|ផ្សិត|agriculture|farming|vegetable|mushroom", re.I),
    "motorcycle_maintenance": re.compile(r"ជួសជុលម៉ូតូ|motorcycle\s*(?:repair|maintenance)", re.I),
    "car_repair": re.compile(r"ជួសជុលរថយន្ត|car\s*repair(?:\s*garage)?|auto(?:mobile)?\s*repair|garage", re.I),
    "delivery": re.compile(r"ដឹកជញ្ជូន|delivery(?:\s*service)?", re.I),
    "printing": re.compile(r"បោះពុម្ព|ថតចម្លង|printing|photocopy", re.I),
}

# Phase 5: Comprehensive Bilingual Equipment Vocabulary (Khmer+ASCII boundary-safe!)
EQUIPMENT_PATTERNS: dict[str, re.Pattern[str]] = {
    "laptop": re.compile(r"កុំព្យូទ័រយួរដៃ|កុំព្យូទ័រ(?!លើតុ)|(?<![A-Za-z])laptops?(?![A-Za-z])|(?<![A-Za-z])macbooks?(?![A-Za-z])|(?<!desktop\s)(?<![A-Za-z])computer(?![A-Za-z])", re.I),
    "desktop computer": re.compile(r"កុំព្យូទ័រលើតុ|desktop(?:\s*computer)?|(?<![A-Za-z])pc(?![A-Za-z])", re.I),
    "smartphone": re.compile(r"ទូរស័ព្ទ(?:ដៃ|ឆ្លាតវៃ)?|(?<![A-Za-z])smartphones?(?![A-Za-z])|(?<![A-Za-z])phone(?![A-Za-z])", re.I),
    "internet": re.compile(r"អ៊ីនធឺណិត|(?<![A-Za-z])wi-?fi(?![A-Za-z])|(?<![A-Za-z])internet(?:\s*connection)?(?![A-Za-z])", re.I),
    "camera": re.compile(r"កាមេរ៉ា|(?<![A-Za-z])cameras?(?![A-Za-z])", re.I),
    "printer": re.compile(r"ម៉ាស៊ីនព្រីន(?:ធ័រ)?|ព្រីនធ័រ|(?<![A-Za-z])printers?(?![A-Za-z])", re.I),
    "motorbike": re.compile(r"ម៉ូតូ|(?<![A-Za-z])motorbikes?(?![A-Za-z])|(?<![A-Za-z])motorcycles?(?![A-Za-z])|(?<![A-Za-z])scooters?(?![A-Za-z])", re.I),
    "bicycle": re.compile(r"(?<![្])កង់(?:\s|$|ទេ|ហើយ|ស្រាប់|។)|(?<![A-Za-z])bicycles?(?![A-Za-z])|(?<![A-Za-z])bike(?![A-Za-z])", re.I),
    "car": re.compile(r"រថយន្ត(?!ជួសជុល)|ឡាន|(?<![A-Za-z])cars?(?!\s*repair)(?![A-Za-z])", re.I),
    "kitchen": re.compile(r"ផ្ទះបាយ|ចង្ក្រាន|(?<![A-Za-z])kitchen(?:\s*equipment)?(?![A-Za-z])|(?<![A-Za-z])stove(?![A-Za-z])", re.I),
    "refrigerator": re.compile(r"ទូទឹកកក|ទូរទឹកកក|(?<![A-Za-z])refrigerators?(?![A-Za-z])|(?<![A-Za-z])fridge(?![A-Za-z])", re.I),
    "sewing machine": re.compile(r"ម៉ាស៊ីនដេរ|sewing\s*machines?", re.I),
    "land": re.compile(r"ដីស្រាប់|ដីទំនេរ|ដីកសិកម្ម|ដីសម្រាប់|(?<![្])ដី(?:\s|$|ផ្ទះ|។)|agricultural\s*land|farm\s*land|garden|(?<![A-Za-z])land(?![A-Za-z])", re.I),
    "repair tools": re.compile(r"ឧបករណ៍ជួសជុល|គ្រឿងជួសជុល|repair\s*tools?|tool\s*kit|mechanic\s*tools?", re.I),
    "existing shop": re.compile(r"ហាងស្រាប់|តូបស្រាប់|existing\s*shop|own\s+shop", re.I),
    "existing workspace": re.compile(r"កន្លែងធ្វើការស្រាប់|ការិយាល័យស្រាប់|existing\s*workspace", re.I),
}

# Phase 5: Comprehensive Bilingual Technical & Business Skills (Khmer+ASCII boundary-safe!)
SKILL_PATTERNS_V76: dict[str, re.Pattern[str]] = {
    "it": re.compile(r"(?<![A-Za-z])it(?:\s*support)?(?![A-Za-z])|អាយធី|បច្ចេកវិទ្យា|សរសេរកម្មវិធី|(?<![A-Za-z])software(?:\s*development)?(?![A-Za-z])|(?<![A-Za-z])coding(?![A-Za-z])|(?<![A-Za-z])programming(?![A-Za-z])", re.I),
    "computer repair": re.compile(r"ជួសជុលកុំព្យូទ័រ|computer\s*(?:repair|maintenance)|pc\s*repair", re.I),
    "phone repair": re.compile(r"ជួសជុលទូរស័ព្ទ|phone\s*repair", re.I),
    "network configuration": re.compile(r"រៀបចំបណ្តាញ|ដំឡើង\s*wi-?fi|network\s*(?:configuration|setup|admin)", re.I),
    "graphic design": re.compile(r"រចនាក្រាហ្វិក|graphic\s*design|photoshop|canva", re.I),
    "video editing": re.compile(r"កាត់តវីដេអូ|video\s*edit(?:ing)?|capcut|premiere", re.I),
    "photography": re.compile(r"ថតរូប|(?<![A-Za-z])photography(?![A-Za-z])", re.I),
    "marketing": re.compile(r"ទីផ្សារ(?:ឌីជីថល)?|ផ្សព្វផ្សាយ|(?<![A-Za-z])(?:digital\s*)?marketing(?![A-Za-z])|facebook\s*ads", re.I),
    "mechanic": re.compile(
        r"ជួសជុលម៉ូតូ|ជួសជុលរថយន្ត|ជាងម៉ាស៊ីន|ជាងម៉ូតូ|ជាងឡាន|មេកានិច|"
        r"motorcycle\s*(?:repair|maintenance)|auto(?:mobile)?\s*repair|car\s*repair|"
        r"mechanical\s*maintenance|(?<![A-Za-z])mechanic(?![A-Za-z])",
        re.I,
    ),
    "electrical installation": re.compile(r"ដំឡើងភ្លើង|ជាងភ្លើង|electrical\s*(?:installation|repair|work)|electrician", re.I),
    "cooking": re.compile(r"ធ្វើម្ហូប|ចុងភៅ|(?<![A-Za-z])cooking(?![A-Za-z])|(?<![A-Za-z])cook(?![A-Za-z])|(?<![A-Za-z])chef(?![A-Za-z])", re.I),
    "baking": re.compile(r"ដុតនំ|ធ្វើនំ|(?<![A-Za-z])baking(?![A-Za-z])|(?<![A-Za-z])bakery(?![A-Za-z])", re.I),
    "barista": re.compile(r"ឆុងកាហ្វេ|(?<![A-Za-z])barista(?![A-Za-z])", re.I),
    "agricultural": re.compile(r"កសិកម្ម|ដាំបន្លែ|ដាំដុះ|ផ្សិត|(?<![A-Za-z])agriculture(?![A-Za-z])|(?<![A-Za-z])farming(?![A-Za-z])", re.I),
    "customer service": re.compile(r"សេវាកម្មអតិថិជន|បម្រើអតិថិជន|customer\s*service", re.I),
    "online selling": re.compile(r"លក់អនឡាញ|លក់តាមអនឡាញ|online\s*selling|e-?commerce", re.I),
    "accounting": re.compile(r"គណនេយ្យ|(?<![A-Za-z])accounting(?![A-Za-z])|bookkeeping", re.I),
    "sales": re.compile(r"លក់ដូរ|ការលក់|(?<![A-Za-z])sales(?![A-Za-z])|(?<![A-Za-z])selling(?![A-Za-z])", re.I),
    "management": re.compile(r"ការគ្រប់គ្រង|គ្រប់គ្រងអាជីវកម្ម|(?<![A-Za-z])management(?![A-Za-z])", re.I),
    "logistics": re.compile(r"ភស្តុភារ|ដឹកជញ្ជូន|(?<![A-Za-z])logistics(?![A-Za-z])", re.I),
    "tutoring": re.compile(r"បង្រៀន|(?<![A-Za-z])tutoring(?![A-Za-z])|(?<![A-Za-z])teaching(?![A-Za-z])", re.I),
    "translation": re.compile(r"បកប្រែ|(?<![A-Za-z])translation(?![A-Za-z])|(?<![A-Za-z])translate(?![A-Za-z])", re.I),
    "sewing": re.compile(r"ចេះដេរ|ដេរសម្លៀកបំពាក់|កាត់ដេរ|(?<![A-Za-z])sewing(?![A-Za-z])|(?<![A-Za-z])tailor(?![A-Za-z])", re.I),
    "beauty": re.compile(r"កាត់សក់|ធ្វើក្រចក|សាឡន|beauty\s*salon", re.I),
    "cleaning": re.compile(r"សម្អាត|(?<![A-Za-z])cleaning(?![A-Za-z])", re.I),
}

# Clause splitter on contrast & sentence boundaries (preserves contrast isolation!)
_CLAUSE_SPLIT_RE = re.compile(
    r"(?:ប៉ុន្តែ|(?<![្])តែ(?:ខ្ញុំ|ចង់|មាន|មិន|អាច|ឥឡូវ|ត្រូវ|\s)|ហើយ\s*មិន|"
    r"\bbut\b|\bhowever\b|\bthough\b|\balthough\b|\bwhereas\b|\bwhile\b|[,;.។!?])",
    re.I,
)

# Clause-level negation trigger (supports full English + Khmer + mixed expressions!)
_CLAUSE_NEG_RE = re.compile(
    r"(?:"
    r"never\s+(?:want|plan|wish|intend|like|run|open|operate|start)|"
    r"(?:don'?t|do\s+not|does\s+not|doesn'?t)\s+(?:want|like|have|own|know|plan|need|prefer)|"
    r"refuse\s+to|not\s+interested\s+in|no\s+longer\s+interested\s+in|"
    r"(?:would\s+)?rather\s+avoid|avoid(?:ing)?|anything\s+except|\bexcept(?:\s+for)?\b|"
    r"\bexclude(?:\s+the)?\b|\bskip(?:\s+the)?\b|\bcannot\s+(?:operate|run|open|start|do)\b|\bcan'?t\s+(?:operate|run|open|start|do)\b|"
    r"\bno\s+(?!more\s+than\b|less\s+than\b)|"
    r"\bwithout\s+|\black(?:s|ing)?\s+|\bnot\s+(?:a\s+|an\s+|the\s+)?|"
    r"មិនចង់|អត់ចង់|មិនចូលចិត្ត|អត់ចូលចិត្ត|មិនមាន|មិនទាន់មាន|អត់មាន|គ្មាន|"
    r"មិនចេះ|អត់ចេះ|មិនមែន|កុំបង្ហាញ|កុំណែនាំ|កុំ(?=[អបលរធ្វជសកភ])|"
    r"លើកលែងតែ|លែងចង់|ជៀសវាង"
    r")",
    re.I,
)

# Explicit reconsideration triggers (removing a previous exclusion)
_RECONSIDER_RE = re.compile(
    r"changed\s+my\s+mind|open\s+to\s+.*again|reconsider|remove\s+.*from\s+(?:my\s+)?excluded|"
    r"អាចបើក.*បានវិញ|កុំដកចេញ|ចង់ពិចារណា.*វិញ",
    re.I,
)

_BORROWED_EQ_RE = re.compile(r"borrow(?:ed)?|temporar(?:y|ily)|ខ្ចី(?:គេ|បណ្តោះអាសន្ន)|ប្រើបណ្តោះអាសន្ន", re.I)
_PLANNED_EQ_RE = re.compile(r"plan(?:ning)?\s+to\s+buy|going\s+to\s+buy|will\s+buy|គ្រោងទិញ|នឹងទិញ", re.I)
_POS_EQUIP_RE = re.compile(r"(?:តែមាន|ហើយមាន|និងមាន|មាន|ប្រើ|រួចហើយ|ស្រាប់|own|have|already\s+have|with\s+my)\s*(?:a|an|my|the|one|មួយ)?\s*$", re.I)

_AMOUNT_CUR_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(USD|KHR)(?![A-Za-z])", re.I)
_BARE_AMOUNT_RE = re.compile(
    r"(?<!ទី\s)(?<!ទី)(?<!#)\b(\d{2,9}(?:\.\d+)?)\b"
    r"(?!\s*(?:%|ភាគរយ|percent|ថ្ងៃ|ខែ|ឆ្នាំ|ម៉ោង|នាក់|កែវ|ចាន|អាវ|ឯកតា|មុខ|m\b|km\b|sqm|units?|days?|months?|years?|hours?|hrs?|staff|employees?|cups?|bowls?|items?|products?|drinks?|lattes?))",
    re.I,
)

# Phase 6: Unit price, unit cost, daily volume, operating days, fixed operating expenses
_UNIT_COST_RE = re.compile(
    r"(?:production\s+cost|unit\s+(?:ingredient\s+)?cost|cost\s+per\s+(?:cup|unit|item|drink|bowl|product)|ថ្លៃដើម(?:ក្នុង)?(?:មួយ|1)?(?:កែវ|ចាន|អាវ|ឯកតា|មុខ)?)\s*(?:is|of|:)?\s*(\d+(?:\.\d+)?)\s*(USD|KHR)?|"
    r"(\d+(?:\.\d+)?)\s*(USD|KHR)\s*(?:cost\s+per|per\s+(?:cup|unit|item|drink|bowl)\s+cost)",
    re.I,
)

_UNIT_PRICE_RE = re.compile(
    r"(?:(?:មួយ|1)\s*(?:កែវ|ចាន|ប្រអប់|ឈុត|ឯកតា|គីឡូ|អាវ|ផលិតផល)|selling\s+price(?:\s+is|\s+of)?|sell(?:s|ing)?\s+(?:at|for)|priced\s+at|តម្លៃ(?:លក់)?)\s*(\d+(?:\.\d+)?)\s*(USD|KHR)?|"
    r"(?:at|for)\s+(\d+(?:\.\d+)?)\s*(USD|KHR)\s*(?:per\s+(?:cup|unit|item|piece|box|drink|bowl|hour|product)|each|a\s+(?:cup|unit|drink|bowl))|"
    r"(\d+(?:\.\d+)?)\s*(USD|KHR)\s*(?:per\s+(?:cup|unit|item|piece|box|drink|bowl|hour|product)|ក្នុងមួយ(?:កែវ|ចាន|មុខ|ឯកតា|អាវ)|each)",
    re.I,
)

_AMBIG_COST_UNIT_RE = re.compile(
    r"each\s+(?:product|item|unit|cup|piece)\s+costs?\s*(\d+(?:\.\d+)?)\s*(USD|KHR)?",
    re.I,
)

_DAILY_VOL_RE = re.compile(
    r"(?:(?:មួយ|1)\s*ថ្ងៃ(?:លក់បាន|បាន|លក់)?|per\s+day|daily\s*(?:sales|units|cups)?)\s*(\d+(?:\.\d+)?)\s*(?:កែវ|ចាន|ប្រអប់|អាវ|ឯកតា|cups?|units?|items?|products?|drinks?|bowls?|lattes?|hours?|orders?)?|"
    r"(?:sell(?:s|ing)?|serve(?:s|ing)?|moves?|with)\s+(\d+(?:\.\d+)?)\s*(?:daily\s+)?(?:កែវ|ចាន|ប្រអប់|អាវ|ឯកតា|cups?|units?|items?|products?|drinks?|bowls?|lattes?|tutoring\s+hours?|hours?|orders?)\s*(?:daily|per\s+day|a\s+day|/day)?|"
    r"(\d+(?:\.\d+)?)\s*(?:កែវ|ចាន|ប្រអប់|អាវ|cups?|units?|items?|products?|drinks?|bowls?|lattes?)\s*(?:ក្នុងមួយថ្ងៃ|មួយថ្ងៃ|1ថ្ងៃ|per\s+day|a\s+day|daily|/day)",
    re.I,
)
_OP_DAYS_RE = re.compile(
    r"(\d{1,2})\s*(?:operating\s+)?(?:ថ្ងៃ(?:ក្នុងមួយខែ|/ខែ|មួយខែ)?|days?(?:\s*(?:per\s+month|a\s+month|/month))?)|(?:មួយខែលក់|លក់)\s*(\d{1,2})\s*ថ្ងៃ",
    re.I,
)
_RESERVE_PCT_RE = re.compile(
    r"(?:បម្រុង|រក្សាទុក|ទុក|reserve|holding\s+back|set\s+aside|save).{0,25}?(\d+(?:\.\d+)?)\s*(?:%|ភាគរយ|percent)|"
    r"(\d+(?:\.\d+)?)\s*(?:%|ភាគរយ|percent)\s*(?:សម្រាប់គ្រាអាសន្ន|ជា(?:ប្រាក់)?បម្រុង|ជា\s*emergency\s+reserve|as\s+(?:a\s+)?(?:safety\s+)?(?:buffer|reserve)|for\s+emergenc)",
    re.I,
)
_RENT_PCT_RE = re.compile(r"(?:ថ្លៃជួល|ជួល|rent).{0,25}?(?:កើន(?:ឡើង)?|ឡើង|increase[ds]?|climbs?|up|rise[s]?)\s*(?:ដោយ|by)?\s*(\d+(?:\.\d+)?)\s*(?:%|ភាគរយ|percent)", re.I)
_SALES_DROP_PCT_RE = re.compile(r"(?:ការលក់|ចំណូល|sales|revenue).{0,25}?(?:ថយ(?:ចុះ)?|ធ្លាក់|drop[s]?|decrease[ds]?|down)\s*(?:ដោយ|by)?\s*(\d+(?:\.\d+)?)\s*(?:%|ភាគរយ|percent)", re.I)
_EXP_YRS_RE = re.compile(r"(?:បទពិសោធន៍|experience)\s*(?:ចំនួន|of)?\s*(\d+(?:\.\d+)?)\s*(?:ឆ្នាំ|years?|yrs?)|(\d+(?:\.\d+)?)\s*(?:ឆ្នាំ|years?|yrs?)\s*(?:នៃបទពិសោធន៍|experience)", re.I)
_HOURS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:ម៉ោង|hours?|hrs?)\s*(?:ក្នុងមួយសប្តាហ៍|មួយសប្តាហ៍|per\s+week|/week|a\s+week)", re.I)
_EMPLOYEES_RE = re.compile(r"(\d{1,3})\s*(?:បុគ្គលិក|នាក់|staff|employees?|workers?)", re.I)
_COUNT_REQ_RE = re.compile(r"(?:ចំនួន|top|recommend|show\s+me|ណែនាំអាជីវកម្ម(?:ចំនួន)?)\s*(10|[1235])\b", re.I)


def _ent(
    etype: str,
    orig: str,
    val: Any,
    unit: str | None,
    src_msg: str,
    method: str = "deterministic_rule",
    confidence: float = 0.95,
    status: str = "VALIDATED",
    clarify: bool = False,
) -> dict[str, Any]:
    return {
        "entity_type": etype,
        "original_text": orig,
        "normalized_value": val,
        "unit": unit,
        "source_message": src_msg,
        "extraction_method": method,
        "confidence": confidence,
        "validation_status": status,
        "clarification_required": clarify,
    }


def _d2(val: float | int | D) -> float:
    return float(D(str(val)).quantize(D("0.01"), rounding=ROUND_HALF_UP))


def _clause_for_pos(text: str, pos: int) -> tuple[str, int]:
    """Return the exact clause text containing `pos` and the relative offset of `pos` inside it."""
    start = 0
    for sep in _CLAUSE_SPLIT_RE.finditer(text):
        if sep.end() <= pos:
            start = sep.end()
        elif sep.start() >= pos:
            return text[start : sep.start()], pos - start
    return text[start:], pos - start


def _is_negated_in_clause(text: str, match_start: int) -> bool:
    """Context-aware clause-scoped negation check supporting full English, Khmer, and mixed-language inputs."""
    clause, rel_pos = _clause_for_pos(text, match_start)
    prefix = clause[:rel_pos]
    # Explicit reconsideration ("open to coffee shop again", "កុំដកចេញ") is POSITIVE, not negative!
    if _RECONSIDER_RE.search(clause):
        return False
    # Check if a contrast/exclusion cue appears before this entity inside the SAME clause
    # Special case: "anything except coffee" / "លើកលែងតែលក់កាហ្វេ"
    if _CLAUSE_NEG_RE.search(prefix):
        # Guard against "I have $500 and don't want cafe" -> prefix before cafe has "don't want" -> True!
        # Guard against "I want IT but not phone repair" -> clause split at "but" puts "not phone repair" in its own clause -> True!
        # Guard against positive verb AFTER negation inside the same clause without a contrast word:
        # e.g., "មិនមែនភ្នំពេញទេ ខ្ញុំនៅសៀមរាប" -> split on "ទេ " so "ខ្ញុំនៅសៀមរាប" is NOT negated!
        after_te = re.split(r"ទេ\s+|ហើយ\s+(?=មាន|ចង់|ចេះ|ខ្ញុំ)|គឺ\s*", prefix)[-1]
        if _CLAUSE_NEG_RE.search(after_te):
            return True
    return False


def extract_entities_v76(message: str, *, normalized_info: dict[str, Any] | None = None) -> dict[str, Any]:
    """Extract all structured V7.6.2 entities with context-aware negation, multi-amount roles, skills, equipment & finance."""
    norm = normalized_info or normalize_khmer_text(message)
    orig = norm["original_text"]
    s = norm["normalized_text"]
    low = s.casefold()

    entities: list[dict[str, Any]] = []
    is_return_confirmed = bool(
        re.search(r"ត្រឡប់ទៅ(?:គម្រោង|ផែនការ|ព័ត៌មាន|ស្ថានភាព)?.*វិញ|return\s+to\s+(?:my\s+)?(?:previous|original|earlier|confirmed|phnom\s*penh|battambang|siem\s*reap|kampot)", low)
    )
    is_correction = bool(
        re.search(
            r"សរសេរខុស|វាយច្រឡំ|តាមពិត|កែប្រែ|កែសម្រួល|កែដើមទុន|កែប្រាក់បម្រុង|ប្តូរដើមទុន|មិនមែន.{1,30}ទេ|"
            r"actually|sorry.*(?:meant|changed|change)|correction|i\s+meant|my\s+mistake|changed\s+my\s+mind|"
            r"update\s+my\s+|change\s+my\s+(?:budget|location|province|reserve)|remove\s+.*from\s+(?:my\s+)?excluded|"
            r"\bnot\s+(?:phnom\s*penh|battambang|siem\s*reap|kampot|\$?\d)",
            low,
        )
    )
    is_hypothetical = (
        bool(re.search(r"^(?:ចុះ)?បើ|what\s+(?:if|about)|how\s+about|suppose|hypothetically|temporarily|វិញ\??$", low))
        and not is_correction
        and not is_return_confirmed
    )

    slots: dict[str, Any] = {
        "investment_budget": None,
        "budget_min": None,
        "budget_max": None,
        "budget_range": norm.get("detected_range"),
        "budget_qualifier": None,
        "emergency_reserve": None,
        "emergency_reserve_pct": None,
        "available_capital_min": None,
        "available_capital_max": None,
        "gross_vs_net_mode": "gross",
        "equipment_spending": None,
        "additional_capital": None,
        "future_capital": None,
        "currency": None,
        "mixed_currency_detected": False,
        "province": None,
        "rejected_province": None,
        "district": None,
        "commune": None,
        "preferred_categories": [],
        "excluded_categories": [],
        "reconsider_categories": [],
        "business_modes": [],
        "existing_equipment": [],
        "unavailable_equipment": [],
        "borrowed_equipment": [],
        "planned_equipment_purchases": [],
        "premises": None,
        "excluded_premises": [],
        "has_premises": None,
        "no_debt_preference": False,
        "historical_experience": [],
        "skills": [],
        "lacked_skills": [],
        "business_experience_years": None,
        "available_hours_per_week": None,
        "risk_tolerance": None,
        "employees": None,
        "monthly_rent": None,
        "selling_price": None,
        "unit_cost": None,
        "ambiguous_unit_cost_or_price": False,
        "daily_sales_volume": None,
        "daily_revenue": None,
        "operating_days_per_month": None,
        "operating_expenses": None,
        "extra_monthly_expense": None,
        "monthly_revenue": None,
        "expected_monthly_income": None,
        "rent_increase_pct": None,
        "sales_decrease_pct": None,
        "requested_count": None,
        "goals": [],
        "is_correction": is_correction,
        "is_hypothetical": is_hypothetical,
        "is_return_to_confirmed": is_return_confirmed,
        "clarification_required_fields": [],
    }

    # 0. Requested recommendation count (Top 1/2/3/5/10)
    cm = _COUNT_REQ_RE.search(s)
    if cm:
        slots["requested_count"] = int(cm.group(1))

    # 1. Province extraction (25 jurisdictions) — handle "from X to Y" / "instead of X" / "មិនមែន X ទេ" / "not <Province>"
    prov_matches: list[tuple[int, int, str, str, bool]] = []
    for canon_prov, pat in PROVINCE_ALIASES:
        for m in re.finditer(pat, s, re.I):
            before_p = s[max(0, m.start() - 28) : m.start()].casefold()
            is_from_old = bool(
                re.search(r"(?:moved\s+from|instead\s+of|ពី)\s*$", before_p)
                and re.search(r"(?:ទៅ|to|instead\s+of|change)", low)
            )
            is_direct_prov_neg = bool(
                re.search(r"(?:មិនមែន|អត់មែន|not|exclude)\s*(?:នៅ|ខេត្ត|in|province)?\s*$", before_p)
            )
            neg = is_direct_prov_neg or is_from_old
            prov_matches.append((m.start(), m.end(), canon_prov, m.group(0), neg))
    prov_matches.sort(key=lambda x: x[0])
    for _, _, canon_prov, raw_m, neg in prov_matches:
        if neg:
            slots["rejected_province"] = canon_prov
            entities.append(_ent("rejected_province", raw_m, canon_prov, "jurisdiction", orig))
        elif slots["province"] is None:
            slots["province"] = canon_prov
            entities.append(_ent("province", raw_m, canon_prov, "jurisdiction", orig))

    # 2. Unit cost, selling price, ambiguous "Each product costs $X", daily sales volume, operating days, percentages
    used_spans: list[tuple[int, int]] = []

    uc_m = _UNIT_COST_RE.search(s)
    if uc_m:
        uc_val = float(uc_m.group(1) or uc_m.group(3))
        uc_cur = (uc_m.group(2) or uc_m.group(4) or "").upper() or None
        slots["unit_cost"] = uc_val
        if uc_cur:
            slots["currency"] = slots["currency"] or uc_cur
        used_spans.append(uc_m.span())
        entities.append(_ent("unit_cost", uc_m.group(0), uc_val, uc_cur or "UNSPECIFIED", orig))

    up_m = None
    for m_up in _UNIT_PRICE_RE.finditer(s):
        if any(a <= m_up.start() < b for a, b in used_spans):
            continue
        up_m = m_up
        break
    if up_m:
        up_val = float(up_m.group(1) or up_m.group(3) or up_m.group(5))
        up_cur = (up_m.group(2) or up_m.group(4) or up_m.group(6) or "").upper() or None
        slots["selling_price"] = up_val
        if up_cur:
            slots["currency"] = slots["currency"] or up_cur
        used_spans.append(up_m.span())
        entities.append(_ent("selling_price", up_m.group(0), up_val, up_cur or "UNSPECIFIED", orig))

    if slots["selling_price"] is None:
        amb_m = _AMBIG_COST_UNIT_RE.search(s)
        if amb_m and not any(a <= amb_m.start() < b for a, b in used_spans):
            amb_val = float(amb_m.group(1))
            amb_cur = (amb_m.group(2) or "").upper() or None
            slots["selling_price"] = amb_val
            slots["ambiguous_unit_cost_or_price"] = True
            slots["clarification_required_fields"].append("unit_price_vs_cost")
            if amb_cur:
                slots["currency"] = slots["currency"] or amb_cur
            used_spans.append(amb_m.span())
            entities.append(_ent("selling_price", amb_m.group(0), amb_val, amb_cur or "UNSPECIFIED", orig, status="NEEDS_CLARIFICATION", clarify=True))

    dv_m = _DAILY_VOL_RE.search(s)
    if dv_m:
        dv_val = float(dv_m.group(1) or dv_m.group(2) or dv_m.group(3))
        slots["daily_sales_volume"] = dv_val
        entities.append(_ent("daily_sales_volume", dv_m.group(0), dv_val, "units/day", orig))

    od_m = _OP_DAYS_RE.search(s)
    if od_m:
        od_val = int(od_m.group(1) or od_m.group(2))
        if 1 <= od_val <= 31:
            slots["operating_days_per_month"] = od_val
            entities.append(_ent("operating_days", od_m.group(0), od_val, "days/month", orig))

    rp_m = _RENT_PCT_RE.search(s)
    if rp_m:
        slots["rent_increase_pct"] = float(rp_m.group(1))
        entities.append(_ent("rent_increase_pct", rp_m.group(0), float(rp_m.group(1)), "%", orig))

    sp_m = _SALES_DROP_PCT_RE.search(s)
    if sp_m:
        slots["sales_decrease_pct"] = float(sp_m.group(1))
        entities.append(_ent("sales_decrease_pct", sp_m.group(0), float(sp_m.group(1)), "%", orig))

    resp_m = _RESERVE_PCT_RE.search(s)
    if resp_m:
        rpct = float(resp_m.group(1) or resp_m.group(2))
        if 0 < rpct < 100:
            slots["emergency_reserve_pct"] = rpct
            entities.append(_ent("emergency_reserve_pct", resp_m.group(0), rpct, "%", orig))

    # 3. Monetary amounts: ranges, multi-slot roles, gross vs net-after-reserve, future capital, corrections
    # Zero-capital explicit statements
    if re.search(r"មិនទាន់មានដើមទុន|អត់មានដើមទុន|គ្មានដើមទុន|អត់មានលុយ|no\s+capital|zero\s+capital|don'?t\s+have\s+capital", low):
        slots["investment_budget"] = 0.0
        slots["budget_qualifier"] = "exact"
        slots["currency"] = slots["currency"] or "USD"
        entities.append(_ent("investment_budget", "no capital", 0.0, "USD", orig))

    # Explicit numeric range ("ចន្លោះ 500 និង 800 USD", "ពី 1000 ទៅ 2000 USD", "Between $650 and $950", "$1.8k–$2.4k")
    if norm.get("detected_range") and not up_m and not uc_m:
        dr = norm["detected_range"]
        slots["budget_range"] = dr
        slots["budget_min"] = float(dr["min"])
        slots["budget_max"] = float(dr["max"])
        slots["investment_budget"] = float(dr["min"])
        slots["budget_qualifier"] = "range"
        if dr.get("currency"):
            slots["currency"] = dr["currency"]
        else:
            slots["clarification_required_fields"].append("currency")
        if dr.get("span"):
            used_spans.append(dr["span"])
        entities.append(_ent("budget_min", str(dr["min"]), float(dr["min"]), dr.get("currency"), orig))
        entities.append(_ent("budget_max", str(dr["max"]), float(dr["max"]), dr.get("currency"), orig))
        entities.append(_ent("budget_range", dr.get("span_text", f"{dr['min']}-{dr['max']}"), {"min": dr["min"], "max": dr["max"]}, dr.get("currency"), orig))

    # Explicit numeric correction ("មិនមែន 3000 USD ទេ គឺ 1800 USD", "កែប្រាក់បម្រុងពី 500 USD ទៅ 250 USD", "Not 800 USD, I actually have 1250 USD")
    corr_num_m = re.search(
        r"មិនមែន(?:មាន)?\s*(\d+(?:\.\d+)?)\s*(USD|KHR)?\s*ទេ\s*(?:គឺ|តែ|ប៉ុន្តែ|មានតែ|ប្រាក់បម្រុងរបស់ខ្ញុំគឺ)?\s*(\d+(?:\.\d+)?)\s*(USD|KHR)?",
        s,
        re.I,
    )
    if corr_num_m:
        new_val = float(corr_num_m.group(3))
        new_cur = (corr_num_m.group(4) or corr_num_m.group(2) or "").upper() or None
        if re.search(r"បម្រុង|reserve", corr_num_m.group(0), re.I):
            slots["emergency_reserve"] = new_val
            entities.append(_ent("emergency_reserve", corr_num_m.group(0), new_val, new_cur, orig))
        else:
            slots["investment_budget"] = new_val
            slots["budget_qualifier"] = "exact"
            entities.append(_ent("investment_budget", corr_num_m.group(0), new_val, new_cur, orig))
        if new_cur:
            slots["currency"] = new_cur
        used_spans.append(corr_num_m.span())

    # "change/update X from OLD to NEW" ("កែប្រាក់បម្រុងពី 500 USD ទៅ 250 USD", "កែដើមទុនពី 2000000 KHR ទៅ 5000000 KHR")
    corr_from_to_m = re.search(
        r"(កែ(?:ប្រាក់បម្រុង|ដើមទុន|បម្រុង)?|ប្តូរ(?:ប្រាក់បម្រុង|ដើមទុន)?|change\s+(?:my\s+)?(?:budget|reserve))\s*(?:ពី|from)\s*(\d+(?:\.\d+)?)\s*(USD|KHR)?\s*(?:ទៅ|to)\s*(\d+(?:\.\d+)?)\s*(USD|KHR)?",
        s,
        re.I,
    )
    if corr_from_to_m:
        new_val = float(corr_from_to_m.group(4))
        new_cur = (corr_from_to_m.group(5) or corr_from_to_m.group(3) or "").upper() or None
        if re.search(r"បម្រុង|reserve", corr_from_to_m.group(1), re.I):
            slots["emergency_reserve"] = new_val
            entities.append(_ent("emergency_reserve", corr_from_to_m.group(0), new_val, new_cur, orig))
        else:
            slots["investment_budget"] = new_val
            slots["budget_qualifier"] = "exact"
            entities.append(_ent("investment_budget", corr_from_to_m.group(0), new_val, new_cur, orig))
        if new_cur:
            slots["currency"] = new_cur
        used_spans.append(corr_from_to_m.span())

    # Track distinct currencies observed across budget & reserve to guard against silent USD+KHR mixing
    observed_currencies: set[str] = set()
    if slots["currency"]:
        observed_currencies.add(slots["currency"])

    # Detect net-after-reserve phrasing ("$2,000 available after saving $500", "After putting $400 into my emergency fund, I still have $1,600 free", "សល់លុយប្រើផ្ទាល់ 1200 USD ក្រោយដកប្រាក់បម្រុង 300 USD")
    is_net_after_reserve = bool(
        re.search(
            r"available\s+after\s+(?:saving|putting|reserving|setting\s+aside)|"
            r"after\s+(?:saving|putting|setting\s+aside).{0,40}(?:still\s+have|free\s+to\s+invest|available)|"
            r"ក្រោយ(?:ដក|ទុក)(?:ប្រាក់)?បម្រុង|សល់លុយប្រើផ្ទាល់.*ក្រោយ",
            low,
        )
    )
    if is_net_after_reserve:
        slots["gross_vs_net_mode"] = "net_after_reserve"

    # Collect all remaining currency-tagged amounts + bare contextual amounts (for e.g. "មាន 3000 USD ទុកបម្រុង 500 ហើយទិញកុំព្យូទ័រអស់ 800")
    amount_candidates: list[tuple[int, int, float, str | None, str]] = []
    for m in _AMOUNT_CUR_RE.finditer(s):
        if any(a <= m.start() < b for a, b in used_spans):
            continue
        amount_candidates.append((m.start(), m.end(), float(m.group(1)), m.group(2).upper(), m.group(0)))
        used_spans.append(m.span())

    # If a currency already appeared (e.g. "3000 USD"), also capture subsequent bare amounts preceded by reserve/equipment/rent cues
    inherited_cur = slots["currency"] or (amount_candidates[0][3] if amount_candidates else None)
    if inherited_cur:
        for bm in _BARE_AMOUNT_RE.finditer(s):
            if any(a <= bm.start() < b for a, b in used_spans):
                continue
            b_before = s[max(0, bm.start() - 32) : bm.start()].casefold()
            if re.search(r"បម្រុង|ទុក|សម្ភារៈ|ឧបករណ៍|ទិញកុំព្យូទ័រ|ទិញម៉ាស៊ីន|ថ្លៃជួល|ចំណាយថេរ|reserve|emergenc|equipment|rent", b_before):
                amount_candidates.append((bm.start(), bm.end(), float(bm.group(1)), inherited_cur, bm.group(0)))
                used_spans.append(bm.span())

    amount_candidates.sort(key=lambda x: x[0])

    prev_end_cursor = 0
    for st_i, en_i, val, cur, raw_tok in amount_candidates:
        # Skip negated wrong amounts ("not $4,000", "instead of $100", "មិនមែន 3000 USD")
        before_short = s[max(0, st_i - 22) : st_i].casefold()
        if re.search(r"(?:មិនមែន|not|instead\s+of)\s*$", before_short):
            prev_end_cursor = en_i
            continue

        before_raw = s[max(prev_end_cursor, st_i - 52) : st_i].casefold()
        # Isolate `before_local` to the CURRENT clause so an earlier clause ("per day, but ...") never bleeds forward!
        before_local = re.split(r"ប៉ុន្តែ|(?<![្])តែ|\bbut\b|\bwhile\b|[,;.។]", before_raw)[-1]
        after_raw = s[en_i : min(len(s), en_i + 38)].casefold()
        after = re.split(r"ប៉ុន្តែ|(?<![្])តែ|ហើយ|\band\b|\bbut\b|\bwhile\b|[,;.។]|\d", after_raw)[0]
        ctx_local = before_local + " " + after
        prev_end_cursor = en_i

        if cur:
            observed_currencies.add(cur)

        # Classify contextual role of this monetary amount
        if re.search(r"earns?|per\s+day|a\s+day|/day|ក្នុងមួយថ្ងៃ", ctx_local) and not re.search(r"invest|budget|start|ដើមទុន", before_local + " " + after):
            slots["daily_revenue"] = val
            slots["currency"] = slots["currency"] or cur
            entities.append(_ent("daily_revenue", raw_tok, val, cur, orig))
        elif re.search(r"might\s+receive|may\s+contribute|next\s+month|later\s+this\s+year|another\s*$|ប្រហែលទទួលបាន.*ខែក្រោយ", before_local + " " + after):
            slots["future_capital"] = val
            slots["currency"] = slots["currency"] or cur
            entities.append(_ent("future_capital", raw_tok, val, cur, orig))
        elif (
            re.search(r"បម្រុង|ទុកបម្រុង|ចង់ទុក|ទុកលុយ|ទុកប្រាក់|រក្សាទុក|បន្ទាន់|គ្រាអាសន្ន|reserve|emergenc|saving|save|holding\s+back|set\s+aside|putting|keep", before_local)
            or re.search(r"in\s+reserve|for\s+emergenc|as\s+(?:an?\s+)?(?:emergency\s+|safety\s+)?(?:reserve|buffer|fund)|into\s+(?:my\s+)?emergency\s+fund|kept\s+untouched|emergency\s+(?:reserve|buffer|fund)|សម្រាប់(?:ប្រាក់)?បន្ទាន់|សម្រាប់គ្រាអាសន្ន|ជាប្រាក់បម្រុង", after)
        ):
            slots["emergency_reserve"] = val
            slots["currency"] = slots["currency"] or cur
            entities.append(_ent("emergency_reserve", raw_tok, val, cur, orig))
        elif re.search(r"សម្ភារៈ|ឧបករណ៍|ទិញកុំព្យូទ័រ|ទិញម៉ាស៊ីន|equipment\s*(?:cost|spend|purchase)", before_local):
            slots["equipment_spending"] = val
            slots["currency"] = slots["currency"] or cur
            entities.append(_ent("equipment_spending", raw_tok, val, cur, orig))
        elif re.search(r"ផ្សព្វផ្សាយ|ទីផ្សារ|marketing|advertis", before_local) and re.search(r"ខែ|month", ctx_local):
            slots["extra_monthly_expense"] = val
            slots["currency"] = slots["currency"] or cur
            entities.append(_ent("extra_monthly_expense", raw_tok, val, cur, orig))
        elif re.search(r"បន្ថែមដើមទុន|ដើមទុនបន្ថែម|additional\s+capital|extra\s+budget", before_local):
            slots["additional_capital"] = val
            slots["currency"] = slots["currency"] or cur
            entities.append(_ent("additional_capital", raw_tok, val, cur, orig))
        elif re.search(r"ចំណាយថេរ|ចំណាយប្រចាំខែ|ចំណាយប្រតិបត្តិការ|operating\s+expense|monthly\s+expense|fixed\s+costs?|rent\s+plus\s+bills", before_local):
            slots["operating_expenses"] = val
            slots["currency"] = slots["currency"] or cur
            entities.append(_ent("operating_expenses", raw_tok, val, cur, orig))
        elif re.search(r"ថ្លៃជួល|ជួលហាង|ជួលទីតាំង|\brent\b", before_local):
            slots["monthly_rent"] = val
            slots["currency"] = slots["currency"] or cur
            entities.append(_ent("monthly_rent", raw_tok, val, cur, orig))
        elif re.search(r"ចំណូល(?:លក់)?ប្រចាំខែ|ចំណូលលក់|monthly\s+revenue|monthly\s+sales", before_local):
            slots["monthly_revenue"] = val
            slots["currency"] = slots["currency"] or cur
            entities.append(_ent("monthly_revenue", raw_tok, val, cur, orig))
        elif re.search(r"ចង់បានចំណូល|ចង់បានចំណេញ|expected.*income|target.*income", before_local):
            slots["expected_monthly_income"] = val
            slots["currency"] = slots["currency"] or cur
            entities.append(_ent("expected_monthly_income", raw_tok, val, cur, orig))
        elif slots["investment_budget"] is None:
            qual = (
                "max_cap" if "max_cap" in norm["qualifiers"]
                else ("min_floor" if "min_floor" in norm["qualifiers"]
                      else ("approximate" if "approximate" in norm["qualifiers"] else "exact"))
            )
            slots["investment_budget"] = val
            slots["currency"] = slots["currency"] or cur
            slots["budget_qualifier"] = qual
            if qual == "max_cap":
                slots["budget_max"] = val
            elif qual == "min_floor":
                slots["budget_min"] = val
            entities.append(_ent("investment_budget", raw_tok, val, cur, orig))

    # Flag mixed USD + KHR in the same financial statement (NEVER mix silently!)
    if len(observed_currencies) > 1 and (slots["investment_budget"] is not None or slots["emergency_reserve"] is not None):
        slots["mixed_currency_detected"] = True
        if "mixed_currency" not in slots["clarification_required_fields"]:
            slots["clarification_required_fields"].append("mixed_currency")

    # Bare monetary budget without currency -> flag clarification_required
    if (
        slots["investment_budget"] is None
        and not up_m
        and not uc_m
        and not slots["monthly_rent"]
        and not slots["emergency_reserve"]
        and not slots["equipment_spending"]
    ):
        if re.search(r"ដើមទុន|ទុន|លុយ|ប្រាក់|budget|capital|invest|មាន\s*\d|i\s+have\s+\d|with\s+just\s+\d|maybe\s+\d", low):
            bm = _BARE_AMOUNT_RE.search(s)
            if bm and not any(a <= bm.start() < b for a, b in used_spans):
                val = float(bm.group(1))
                if val >= 20:
                    slots["investment_budget"] = val
                    slots["currency"] = None
                    slots["budget_qualifier"] = "exact"
                    if "currency" not in slots["clarification_required_fields"]:
                        slots["clarification_required_fields"].append("currency")
                    entities.append(_ent("investment_budget", bm.group(0), val, None, orig, status="NEEDS_CLARIFICATION", clarify=True))

    # Post-processing: percentage reserve + net-after-reserve conversion + exact Decimal available_capital_min/max!
    if slots["emergency_reserve_pct"] is not None and slots["emergency_reserve"] is None and slots["investment_budget"] is not None:
        pct_d = D(str(slots["emergency_reserve_pct"])) / D("100")
        base_b = D(str(slots["budget_min"] if slots["budget_qualifier"] == "range" and slots["budget_min"] is not None else slots["investment_budget"]))
        slots["emergency_reserve"] = _d2(base_b * pct_d)
        entities.append(_ent("emergency_reserve", f"{slots['emergency_reserve_pct']}%", slots["emergency_reserve"], slots["currency"], orig))

    if is_net_after_reserve and slots["investment_budget"] is not None and slots["emergency_reserve"] is not None:
        # User gave net available capital AFTER already saving reserve (e.g., "$2,000 available after saving $500")!
        # Store gross investment_budget = net + reserve so downstream (budget - reserve) equals exact net available (NEVER double-subtracted!)
        net_avail = D(str(slots["investment_budget"]))
        res_d = D(str(slots["emergency_reserve"]))
        slots["investment_budget"] = _d2(net_avail + res_d)
        slots["available_capital_min"] = _d2(net_avail)
        slots["available_capital_max"] = _d2(net_avail)
    elif slots["investment_budget"] is not None and not slots["mixed_currency_detected"]:
        res_d = D(str(slots["emergency_reserve"] or 0.0))
        if slots["budget_qualifier"] == "range" and slots["budget_min"] is not None and slots["budget_max"] is not None:
            bmin_d = D(str(slots["budget_min"]))
            bmax_d = D(str(slots["budget_max"]))
            if slots["emergency_reserve_pct"] is not None:
                pct_d = D(str(slots["emergency_reserve_pct"])) / D("100")
                slots["available_capital_min"] = _d2(bmin_d * (D("1") - pct_d))
                slots["available_capital_max"] = _d2(bmax_d * (D("1") - pct_d))
            else:
                slots["available_capital_min"] = _d2(bmin_d - res_d)
                slots["available_capital_max"] = _d2(bmax_d - res_d)
                if res_d > bmin_d and "reserve_exceeds_lower_bound" not in slots["clarification_required_fields"]:
                    slots["clarification_required_fields"].append("reserve_exceeds_lower_bound")
        else:
            b_d = D(str(slots["investment_budget"]))
            slots["available_capital_min"] = _d2(b_d - res_d)
            slots["available_capital_max"] = _d2(b_d - res_d)

    # 4. Historical vs active statements ("ខ្ញុំធ្លាប់លក់អនឡាញ តែឥឡូវឈប់ហើយ")
    if re.search(r"ធ្លាប់.*(?:ឈប់ហើយ|ឈប់ធ្វើ|used\s+to.*stopped)", low):
        if re.search(r"អនឡាញ|online", low):
            slots["historical_experience"].append("online_selling")
            entities.append(_ent("historical_experience", "used to sell online (stopped)", "online_selling", None, orig))
        else:
            slots["historical_experience"].append("prior_business_stopped")
            entities.append(_ent("historical_experience", "prior business (stopped)", "prior_business_stopped", None, orig))

    # 5. Categories (context-aware positive vs negated exclusion + reconsideration)
    for cat_id, pat in CATEGORY_PATTERNS.items():
        for m in pat.finditer(s):
            before_cat = s[max(0, m.start() - 28) : m.start()].casefold()
            if re.search(r"(?:មិនចេះ|អត់ចេះ|don'?t\s+know\s+how\s+to)\s*$", before_cat):
                continue
            clause_txt, _ = _clause_for_pos(s, m.start())
            if _RECONSIDER_RE.search(clause_txt):
                if cat_id not in slots["reconsider_categories"]:
                    slots["reconsider_categories"].append(cat_id)
                if cat_id not in slots["preferred_categories"]:
                    slots["preferred_categories"].append(cat_id)
                    entities.append(_ent("business_category", m.group(0), cat_id, None, orig))
            elif _is_negated_in_clause(s, m.start()):
                if cat_id not in slots["excluded_categories"]:
                    slots["excluded_categories"].append(cat_id)
                    entities.append(_ent("excluded_category", m.group(0), cat_id, None, orig))
            else:
                if cat_id not in slots["preferred_categories"] and cat_id not in slots["excluded_categories"]:
                    slots["preferred_categories"].append(cat_id)
                    entities.append(_ent("business_category", m.group(0), cat_id, None, orig))

    # Exclusions override positive mentions of the same category in the same message
    if slots["excluded_categories"]:
        slots["preferred_categories"] = [c for c in slots["preferred_categories"] if c not in slots["excluded_categories"]]

    # 6. Equipment (strict owned vs unavailable vs borrowed vs planned purchase; iterate ALL matches!)
    for eq_id, pat in EQUIPMENT_PATTERNS.items():
        for m in pat.finditer(s):
            clause_txt, _ = _clause_for_pos(s, m.start())
            before = s[max(0, m.start() - 30) : m.start()].casefold()
            after = s[m.end() : min(len(s), m.end() + 24)].casefold()
            # Skip repair-skill mentions ("computer repair", "phone repair", "ជួសជុលទូរស័ព្ទ") and just-paid purchases ("ទិញកុំព្យូទ័រអស់ 800")
            if re.search(r"ជួសជុល|repair|ទិញ.{0,12}អស់", before) and not (_POS_EQUIP_RE.search(before) or re.search(r"រួចហើយ|ស្រាប់", after)):
                continue
            if re.match(r"\s*(?:repair|maintenance)\b", after) and not _POS_EQUIP_RE.search(before):
                continue
            if _BORROWED_EQ_RE.search(clause_txt):
                if eq_id not in slots["borrowed_equipment"]:
                    slots["borrowed_equipment"].append(eq_id)
                    entities.append(_ent("borrowed_equipment", m.group(0), eq_id, None, orig))
                if re.search(r"do\s+not\s+own|don'?t\s+own|មិនមែនជារបស់ខ្ញុំ", low) and eq_id not in slots["unavailable_equipment"]:
                    slots["unavailable_equipment"].append(eq_id)
                    entities.append(_ent("unavailable_equipment", m.group(0), eq_id, None, orig))
                continue
            if _PLANNED_EQ_RE.search(clause_txt):
                if eq_id not in slots["planned_equipment_purchases"]:
                    slots["planned_equipment_purchases"].append(eq_id)
                    entities.append(_ent("planned_equipment_purchase", m.group(0), eq_id, None, orig))
                continue
            if _is_negated_in_clause(s, m.start()):
                if eq_id not in slots["unavailable_equipment"]:
                    slots["unavailable_equipment"].append(eq_id)
                    entities.append(_ent("unavailable_equipment", m.group(0), eq_id, None, orig))
            else:
                if _POS_EQUIP_RE.search(before) or re.search(r"រួចហើយ|ស្រាប់|មួយ|at\s+home", after) or eq_id in ("laptop", "desktop computer", "smartphone", "motorbike", "bicycle", "kitchen", "refrigerator", "land", "sewing machine", "repair tools", "printer", "camera", "existing shop", "existing workspace"):
                    if eq_id not in slots["existing_equipment"]:
                        slots["existing_equipment"].append(eq_id)
                        entities.append(_ent("existing_equipment", m.group(0), eq_id, None, orig))

    # 7. Skills (strict positive vs negated lacked_skills; owning equipment NEVER implies having the skill!)
    for sk_id, pat in SKILL_PATTERNS_V76.items():
        m = pat.search(s)
        if not m:
            continue
        if sk_id == "sewing" and re.search(r"ម៉ាស៊ីនដេរ|sewing\s*machine", s, re.I) and not re.search(r"ចេះដេរ|កាត់ដេរ|ដេរសម្លៀកបំពាក់", s, re.I):
            continue
        # Do not extract "phone repair" as a positive skill when user excluded it ("មិនចង់ជួសជុលទូរស័ព្ទទេ")
        if sk_id == "phone repair" and "phone_repair_service" in slots["excluded_categories"]:
            continue
        if sk_id == "mechanic" and "car_repair" in slots["excluded_categories"] and not re.search(r"ចេះ|ធ្លាប់ធ្វើជា|know|skilled|experienced", s, re.I):
            continue
        if sk_id == "logistics" and "delivery" in slots["preferred_categories"] and not re.search(r"logistics|ភស្តុភារ", s, re.I):
            continue
        if _is_negated_in_clause(s, m.start()):
            if sk_id not in slots["lacked_skills"]:
                slots["lacked_skills"].append(sk_id)
                entities.append(_ent("lacked_skill", m.group(0), sk_id, None, orig))
        else:
            if sk_id not in slots["skills"]:
                slots["skills"].append(sk_id)
                entities.append(_ent("skill", m.group(0), sk_id, None, orig))

    # 8. Premises, excluded premises, debt aversion & business modes
    if re.search(r"មិនចង់ខ្ចី|អត់ចង់ខ្ចី|no\s+loan|no\s+debt|don'?t\s+want\s+to\s+borrow", low):
        slots["no_debt_preference"] = True
        entities.append(_ent("financial_constraint", "no_debt", True, None, orig))

    if re.search(r"មិនចង់ជួល(?:ផ្ទះ|ហាង|ទីតាំង)|មិនចាំបាច់ជួល|អត់ចង់ជួល|don'?t\s+want\s+to\s+rent|no\s+rent", low):
        slots["excluded_premises"].append("rent")
        entities.append(_ent("excluded_premises", "no_rent", "rent", None, orig))

    if re.search(r"មិនទាន់មានទីតាំង|អត់មានទីតាំង|គ្មានទីតាំង|no\s+(?:shop|premises|location\s+yet)", low):
        slots["has_premises"] = False
        entities.append(_ent("has_premises", "no_premises_yet", False, None, orig))
    elif re.search(r"នៅផ្ទះ|ពីផ្ទះ|from\s+home|at\s+home|home-?based", low):
        slots["premises"] = "home"
        slots["has_premises"] = True
        if "home_based" not in slots["business_modes"]:
            slots["business_modes"].append("home_based")
        entities.append(_ent("premises", "home", "home", None, orig))
    elif re.search(r"ផ្ទះផ្ទាល់ខ្លួន|ទីតាំងផ្ទាល់ខ្លួន|ផ្ទះស្រាប់|ហាងស្រាប់|own\s+(?:house|shop|premises|space)", low):
        slots["premises"] = "own"
        slots["has_premises"] = True
        entities.append(_ent("premises", "own", "own", None, orig))
    elif re.search(r"ជួលហាង|ជួលទីតាំង|rent\s+a?\s*shop|need\s+to\s+rent", low) and "rent" not in slots["excluded_premises"]:
        slots["premises"] = "rent"
        entities.append(_ent("premises", "rent", "rent", None, orig))

    if re.search(r"អនឡាញ|online|facebook|tiktok", low) and not slots["historical_experience"]:
        if "online" not in slots["business_modes"]:
            slots["business_modes"].append("online")
            entities.append(_ent("business_mode", "online", "online", None, orig))
    if re.search(r"ចល័ត|រទេះ|mobile\s+(?:cart|service)", low) and "mobile" not in slots["business_modes"]:
        slots["business_modes"].append("mobile")
        entities.append(_ent("business_mode", "mobile", "mobile", None, orig))

    # 9. Experience, Hours, Risk tolerance, Employees
    ex_m = _EXP_YRS_RE.search(s)
    if ex_m:
        ey = float(ex_m.group(1) or ex_m.group(2))
        slots["business_experience_years"] = ey
        entities.append(_ent("experience", ex_m.group(0), ey, "years", orig))

    hr_m = _HOURS_RE.search(s)
    if hr_m:
        hv = float(hr_m.group(1))
        if 0 <= hv <= 112:
            slots["available_hours_per_week"] = hv
            entities.append(_ent("working_hours", hr_m.group(0), hv, "hours/week", orig))
    elif re.search(r"ក្រៅម៉ោង|ពេលល្ងាច|part-?time|student", low) and not re.search(r"not\s+part-?time", low):
        slots["available_hours_per_week"] = 20.0
        entities.append(_ent("working_hours", "part-time", 20.0, "hours/week", orig, confidence=0.80))

    if re.search(r"ហានិភ័យទាប|មិនចង់ប្រថុយ|low\s+risk|conservative", low):
        slots["risk_tolerance"] = "low"
        entities.append(_ent("risk_tolerance", "low", "low", None, orig))
    elif re.search(r"ហានិភ័យខ្ពស់|ហ៊ានប្រថុយ|high\s+risk", low) and not re.search(r"instead\s+of\s+high\s+risk", low):
        slots["risk_tolerance"] = "high"
        entities.append(_ent("risk_tolerance", "high", "high", None, orig))

    em_m = _EMPLOYEES_RE.search(s)
    if em_m:
        slots["employees"] = int(em_m.group(1))
        entities.append(_ent("employees", em_m.group(0), int(em_m.group(1)), "count", orig))

    return {
        "normalized": norm,
        "entities": entities,
        "slots": slots,
    }
