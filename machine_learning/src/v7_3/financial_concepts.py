"""Phase 9: General Bilingual Financial & Business Concept Knowledge Resolver (V7.3).

Handles topic switching when a user with an active conversation profile asks a general
financial or business definition question (e.g. 'តើចំណុចរួចដើមមានន័យដូចម្តេច?',
'What is working capital?', 'What is the difference between gross and operating profit?')
so the assistant explains the concept clearly instead of repeating a prior budget message.
"""

from __future__ import annotations

import re
from typing import Any

CONCEPT_ENTRIES: dict[str, dict[str, Any]] = {
    "break_even": {
        "patterns": r"ចំណុចរួចដើម|ចំណុចរួចថ្លៃដើម|រួចដើម|break[\s-]?even",
        "title_en": "Break-Even Point",
        "title_km": "ចំណុចរួចថ្លៃដើម (ចំណុចរួចដើម)",
        "en": (
            "Break-Even Point is the sales level where total revenue equals total costs (fixed + variable costs), "
            "meaning profit is $0 and loss is $0. Above this point, the business starts generating operating profit.\n"
            "Formula: Break-Even Units = Monthly Fixed Costs ÷ (Selling Price − Variable Cost per Unit); "
            "Break-Even Revenue = Monthly Fixed Costs ÷ Contribution Margin Ratio."
        ),
        "km": (
            "ចំណុចរួចថ្លៃដើម (ឬចំណុចរួចដើម / Break-Even Point) គឺជាកម្រិតលក់ដែលចំណូលសរុបស្មើនឹងចំណាយសរុប (ចំណាយថេរ + ចំណាយប្រែប្រួល) "
            "មានន័យថាអាជីវកម្មមិនខាត ហើយក៏មិនទាន់ចំណេញដែរ ($0)។ នៅពេលលក់លើសពីចំណុចនេះ អាជីវកម្មចាប់ផ្តើមមានប្រាក់ចំណេញប្រតិបត្តិការ។\n"
            "រូបមន្ត៖ ចំនួនឯកតារួចថ្លៃដើម = ចំណាយថេរប្រចាំខែ ÷ (ថ្លៃលក់ − ថ្លៃដើមប្រែប្រួលក្នុងមួយឯកតា)។"
        ),
        "numbers": {0.0},
    },
    "working_capital": {
        "patterns": r"ដើមទុនបង្វិល|ទុនបង្វិល|working\s+capital",
        "title_en": "Working Capital",
        "title_km": "ដើមទុនបង្វិល (Working Capital)",
        "en": (
            "Working Capital is the operating cash set aside to pay recurring day-to-day business expenses "
            "(rent, utilities, salaries, restocking inventory) during the first months before sales stabilize. "
            "SmartRobor defaults to 3 months of fixed operating expenses as a working capital buffer."
        ),
        "km": (
            "ដើមទុនបង្វិល (Working Capital) គឺជាសាច់ប្រាក់ដែលត្រៀមទុកសម្រាប់ទូទាត់ចំណាយប្រតិបត្តិការប្រចាំថ្ងៃ និងប្រចាំខែ "
            "(ដូចជា ថ្លៃជួល ទឹកភ្លើង ប្រាក់ខែបុគ្គលិក និងការទិញស្តុកបន្ថែម) ក្នុងរយៈពេលប៉ុន្មានខែដំបូង មុនពេលការលក់មានស្ថិរភាព។ "
            "ជាទូទៅ SmartRobor ណែនាំឱ្យត្រៀមទុនបង្វិលយ៉ាងតិច 3 ខែនៃចំណាយថេរប្រចាំខែ។"
        ),
        "numbers": {3.0},
    },
    "emergency_reserve": {
        "patterns": r"ប្រាក់បម្រុងបន្ទាន់|ប្រាក់បម្រុង|emergency\s+reserve",
        "title_en": "Emergency Reserve",
        "title_km": "ប្រាក់បម្រុងសម្រាប់គ្រាអាសន្ន (Emergency Reserve)",
        "en": (
            "Emergency Reserve is personal safety savings kept strictly separate from business investment capital. "
            "SmartRobor subtracts it first (Available Capital = Total Budget − Emergency Reserve) so unexpected personal or health emergencies never force sudden business collapse."
        ),
        "km": (
            "ប្រាក់បម្រុងសម្រាប់គ្រាអាសន្ន (Emergency Reserve) គឺជាប្រាក់សុវត្ថិភាពផ្ទាល់ខ្លួនដែលត្រូវទុកដាច់ដោយឡែកពីដើមទុនវិនិយោគអាជីវកម្ម។ "
            "SmartRobor ដកប្រាក់នេះចេញជាមុន (ទុនប្រើប្រាស់បាន = ដើមទុនសរុប − ប្រាក់បម្រុង) ដើម្បីការពារអ្នក និងគ្រួសារនៅពេលមានបញ្ហាបន្ទាន់។"
        ),
        "numbers": set(),
    },
    "startup_capital": {
        "patterns": r"ដើមទុនចាប់ផ្តើម|ទុនចាប់ផ្តើម|startup\s+capital|startup\s+cost",
        "title_en": "Startup Capital",
        "title_km": "ដើមទុនចាប់ផ្តើម (Startup Capital)",
        "en": (
            "Startup Capital is the one-time money needed to open a business before Day 1 sales: "
            "equipment, initial inventory, shop setup/renovation, rental deposit, and launch marketing. "
            "Total Required Capital combines Startup Capital plus Working Capital."
        ),
        "km": (
            "ដើមទុនចាប់ផ្តើម (Startup Capital) គឺជាចំណាយដំបូងដែលត្រូវការដើម្បីបើកអាជីវកម្មមុនពេលចាប់ផ្តើមលក់ "
            "រួមមាន ឧបករណ៍ ស្តុកទំនិញដំបូង ការរៀបចំហាង ប្រាក់កក់ជួល និងការផ្សព្វផ្សាយដំបូង។ "
            "ដើមទុនសរុបដែលត្រូវការ = ដើមទុនចាប់ផ្តើម + ដើមទុនបង្វិល។"
        ),
        "numbers": set(),
    },
    "gross_vs_operating_profit": {
        "patterns": r"(?:gross\s+profit.*operating\s+profit|operating\s+profit.*gross\s+profit|ចំណេញដុល.*ចំណេញប្រតិបត្តិការ)|gross\s+profit|operating\s+profit|ប្រាក់ចំណេញដុល|ប្រាក់ចំណេញប្រតិបត្តិការ",
        "title_en": "Gross Profit vs. Operating Profit",
        "title_km": "ប្រាក់ចំណេញដុល ទល់នឹង ប្រាក់ចំណេញប្រតិបត្តិការ",
        "en": (
            "Gross Profit = Revenue − Cost of Goods Sold (direct product/ingredient costs). "
            "Operating Profit = Gross Profit − Monthly Fixed Operating Expenses (rent, salaries, utilities, marketing). "
            "A business can have positive gross profit yet still lose money overall if fixed rent and staff costs are too high."
        ),
        "km": (
            "ប្រាក់ចំណេញដុល (Gross Profit) = ចំណូលលក់ − ថ្លៃដើមទំនិញលក់ (COGS)។ "
            "ប្រាក់ចំណេញប្រតិបត្តិការ (Operating Profit) = ប្រាក់ចំណេញដុល − ចំណាយថេរប្រចាំខែ (ថ្លៃជួល ប្រាក់ខែ ទឹកភ្លើង ទីផ្សារ)។ "
            "អាជីវកម្មអាចមានចំណេញដុលវិជ្ជមាន ប៉ុន្តែនៅតែខាតសរុប ប្រសិនបើថ្លៃជួល និងចំណាយថេរប្រចាំខែខ្ពស់ពេក។"
        ),
        "numbers": set(),
    },
    "contribution_margin": {
        "patterns": r"contribution\s+margin|អត្រាប្រាក់ចំណេញរួម|ប្រាក់ចំណេញរួម",
        "title_en": "Contribution Margin",
        "title_km": "ប្រាក់ចំណេញរួម (Contribution Margin)",
        "en": (
            "Contribution Margin is Selling Price minus Variable Cost per unit (or as a percentage of selling price). "
            "It shows how much each sale contributes toward paying monthly fixed costs and generating profit."
        ),
        "km": (
            "ប្រាក់ចំណេញរួម (Contribution Margin) គឺជា ថ្លៃលក់ − ថ្លៃដើមប្រែប្រួលក្នុងមួយឯកតា។ "
            "វាបង្ហាញថា ការលក់មួយឯកតាជួយរួមចំណែកប៉ុន្មានដើម្បីទូទាត់ចំណាយថេរប្រចាំខែ និងបង្កើតប្រាក់ចំណេញ។"
        ),
        "numbers": set(),
    },
    "cash_flow": {
        "patterns": r"cash\s*flow|លំហូរសាច់ប្រាក់",
        "title_en": "Cash Flow",
        "title_km": "លំហូរសាច់ប្រាក់ (Cash Flow)",
        "en": (
            "Cash Flow tracks actual cash moving into and out of the business each month: "
            "Closing Cash = Opening Cash + Net Cash Movement. It differs from accounting profit because one-time equipment purchases, loan principal repayments, and non-cash depreciation affect cash and profit differently."
        ),
        "km": (
            "លំហូរសាច់ប្រាក់ (Cash Flow) តាមដានប្រាក់ពិតប្រាកដដែលចូល និងចេញពីអាជីវកម្មជារៀងរាល់ខែ៖ "
            "សាច់ប្រាក់ចុងខែ = សាច់ប្រាក់ដើមខែ + លំហូរសាច់ប្រាក់សុទ្ធ។ វាខុសពីប្រាក់ចំណេញគណនេយ្យ ព្រោះការទិញឧបករណ៍ ការសងប្រាក់ដើមកម្ចី និងរំលស់ ប៉ះពាល់សាច់ប្រាក់ខុសពីប្រាក់ចំណេញ។"
        ),
        "numbers": set(),
    },
    "roi": {
        "patterns": r"\broi\b|return\s+on\s+investment|ផលចំណេញលើការវិនិយោគ",
        "title_en": "Return on Investment (ROI)",
        "title_km": "អត្រាផលចំណេញលើការវិនិយោគ (ROI)",
        "en": (
            "Return on Investment (ROI) measures annual operating return relative to total invested capital: "
            "Annual ROI (%) = (Annual Net Operating Profit ÷ Total Required Capital) × 100. "
            "In SmartRobor, ROI is calculated strictly from simulated or user-provided assumptions — never as a guaranteed prediction."
        ),
        "km": (
            "ROI (Return on Investment) វាស់វែងអត្រាផលចំណេញប្រចាំឆ្នាំធៀបនឹងដើមទុនវិនិយោគសរុប៖ "
            "ROI ប្រចាំឆ្នាំ (%) = (ប្រាក់ចំណេញប្រតិបត្តិការប្រចាំឆ្នាំ ÷ ដើមទុនត្រូវការសរុប) × 100។ "
            "នៅក្នុង SmartRobor តម្លៃ ROI គណនាតាមការសន្មតប៉ុណ្ណោះ មិនមែនជាការធានាចំណេញទេ។"
        ),
        "numbers": {100.0},
    },
    "payback_period": {
        "patterns": r"payback\s+period|រយៈពេលរួចដើម|រយៈពេលសងដើម",
        "title_en": "Payback Period",
        "title_km": "រយៈពេលរួចដើមវិនិយោគ (Payback Period)",
        "en": (
            "Payback Period estimates how many months of positive net cash flow are needed to recover the initial required capital: "
            "Payback Months = Total Required Capital ÷ Average Monthly Net Cash Flow (defined only when monthly cash flow is positive)."
        ),
        "km": (
            "រយៈពេលរួចដើមវិនិយោគ (Payback Period) ប៉ាន់ស្មានចំនួនខែនៃលំហូរសាច់ប្រាក់វិជ្ជមានដែលត្រូវការដើម្បីទទួលបានដើមទុនដំបូងត្រឡប់មកវិញ៖ "
            "ចំនួនខែ = ដើមទុនត្រូវការសរុប ÷ លំហូរសាច់ប្រាក់សុទ្ធមធ្យមប្រចាំខែ (គណនាបានតែពេលលំហូរសាច់ប្រាក់វិជ្ជមាន)។"
        ),
        "numbers": set(),
    },
    "fixed_vs_variable_costs": {
        "patterns": r"fixed\s+cost|variable\s+cost|ចំណាយថេរ|ចំណាយប្រែប្រួល",
        "title_en": "Fixed Costs vs. Variable Costs",
        "title_km": "ចំណាយថេរ ទល់នឹង ចំណាយប្រែប្រួល",
        "en": (
            "Fixed Costs stay roughly the same each month regardless of sales volume (rent, base staff salaries, internet). "
            "Variable Costs rise or fall directly with each unit sold (coffee beans, cups, merchandise wholesale cost, delivery fees)."
        ),
        "km": (
            "ចំណាយថេរ (Fixed Costs) នៅដដែលប្រចាំខែមិនថាអ្នកលក់បានតិច ឬច្រើនទេ (ដូចជា ថ្លៃជួល ប្រាក់ខែគោល អ៊ីនធឺណិត)។ "
            "ចំណាយប្រែប្រួល (Variable Costs) កើន ឬថយតាមចំនួនទំនិញដែលលក់បាន (ដូចជា គ្រឿងផ្សំ កែវ ថ្លៃទិញទំនិញលក់បន្ត)។"
        ),
        "numbers": set(),
    },
    "cash_runway": {
        "patterns": r"cash\s+runway|runway|រយៈពេលសាច់ប្រាក់",
        "title_en": "Cash Runway",
        "title_km": "រយៈពេលសាច់ប្រាក់ (Cash Runway)",
        "en": (
            "Cash Runway is how many months a business can keep paying its monthly fixed expenses from its remaining operating cash if revenue drops to zero or stays below costs."
        ),
        "km": (
            "រយៈពេលសាច់ប្រាក់ (Cash Runway) គឺជាចំនួនខែដែលអាជីវកម្មអាចបន្តទូទាត់ចំណាយថេរប្រចាំខែពីសាច់ប្រាក់ប្រតិបត្តិការដែលនៅសល់ ប្រសិនបើមិនមានចំណូលលក់។"
        ),
        "numbers": set(),
    },
    "business_model_canvas": {
        "patterns": r"business\s+model\s+canvas|\bbmc\b|ផ្ទាំងគំរូអាជីវកម្ម|គំរូអាជីវកម្ម",
        "title_en": "Business Model Canvas (BMC)",
        "title_km": "ផ្ទាំងគំរូអាជីវកម្ម (Business Model Canvas)",
        "en": (
            "The Business Model Canvas is a 9-block visual framework describing how a business creates, delivers, and captures value: "
            "Customer Segments, Value Propositions, Channels, Customer Relationships, Revenue Streams, Key Resources, Key Activities, Key Partnerships, and Cost Structure."
        ),
        "km": (
            "ផ្ទាំងគំរូអាជីវកម្ម (Business Model Canvas) គឺជាក្របខ័ណ្ឌ 9 ផ្នែកដែលបង្ហាញពីរបៀបបង្កើត និងផ្តល់តម្លៃរបស់អាជីវកម្ម៖ "
            "ក្រុមអតិថិជន តម្លៃបន្ថែម បណ្តាញចែកចាយ ទំនាក់ទំនងអតិថិជន ប្រភពចំណូល ធនធានសំខាន់ៗ សកម្មភាពសំខាន់ៗ ដៃគូសំខាន់ៗ និងរចនាសម្ព័ន្ធចំណាយ។"
        ),
        "numbers": {9.0},
    },
    "swot": {
        "patterns": r"\bswot\b|ការវិភាគ\s*swot",
        "title_en": "SWOT Analysis",
        "title_km": "ការវិភាគ SWOT",
        "en": (
            "SWOT Analysis evaluates internal Strengths and Weaknesses alongside external Opportunities and Threats "
            "so entrepreneurs can build on advantages and prepare risk mitigations."
        ),
        "km": (
            "ការវិភាគ SWOT វាយតម្លៃចំណុចខ្លាំង (Strengths) និងចំណុចខ្សោយ (Weaknesses) ផ្ទៃក្នុង រួមជាមួយឱកាស (Opportunities) និងការគំរាមកំហែង (Threats) ពីខាងក្រៅ "
            "ដើម្បីជួយរៀបចំយុទ្ធសាស្ត្រ និងកាត់បន្ថយហានិភ័យ។"
        ),
        "numbers": set(),
    },
    "moc_vs_osm": {
        "patterns": r"\bmoc\b.*\bosm\b|\bosm\b.*\bmoc\b|ក្រសួងពាណិជ្ជកម្ម.*openstreetmap",
        "title_en": "MoC Registered Companies vs. OSM Mapped Businesses",
        "title_km": "ក្រុមហ៊ុនចុះបញ្ជី MoC ទល់នឹង ទីតាំងលើផែនទី OSM",
        "en": (
            "MoC records (30,874 companies) are official Ministry of Commerce administrative registrations without verified GPS coordinates or active operating status. "
            "OSM records (18,134 POIs) are volunteer-mapped physical locations with GPS coordinates (urban-skewed). SmartRobor keeps them strictly separate."
        ),
        "km": (
            "ទិន្នន័យ MoC (30,874 ក្រុមហ៊ុន) គឺជាការចុះបញ្ជីរដ្ឋបាលនៅក្រសួងពាណិជ្ជកម្ម ដែលគ្មានកូអរដោនេ GPS និងមិនបញ្ជាក់ស្ថានភាពដំណើរការបច្ចុប្បន្នទេ។ "
            "ទិន្នន័យ OSM (18,134 ទីតាំង) គឺជាទីតាំងហាងលើផែនទីដែលមាន GPS។ SmartRobor បង្ហាញទិន្នន័យទាំងពីរនេះដាច់ដោយឡែកជានិច្ច។"
        ),
        "numbers": {30874.0, 18134.0},
    },
}

# General definition / conceptual question markers (Khmer & English)
CONCEPT_QUESTION_RE = re.compile(
    r"(?:"
    r"មានន័យដូចម្តេច|មានន័យដូចម្ដេច|មានន័យយ៉ាងណា|មានន័យអ្វី|មានន័យថា(?:អ្វី|ម៉េច)|"
    r"(?:គឺ)?ជាអ្វី(?:\?|$|\s)|ខុសគ្នាយ៉ាងណា|គណនាដូចម្តេច|គណនាដូចម្ដេច|"
    r"\bwhat\s+(?:does|is|are)\s+(?:a\s+|an\s+|the\s+)?[a-z0-9\-\s]{2,55}(?:\bmean\b|\?|$)|"
    r"\bdefine\b|\bdefinition\s+of\b|\bmeaning\s+of\b|"
    r"\bdifference\s+between\b|\bexplain\s+(?:what|the\s+concept|how\s+to\s+calculate)\b"
    r")",
    re.I,
)

# Exclusions so recommendation / what-if / profile-query questions are NOT misclassified as general definitions
NON_CONCEPT_GUARD_RE = re.compile(
    r"(?:"
    r"រកស៊ីអ្វី|រកស៊ីអី|បើកអាជីវកម្មអ្វី|ណែនាំ|ជម្រើស|ប្រៀបធៀប|ហេតុអ្វី(?:បានជា)?(?:អ្នក)?ណែនាំ|"
    r"what\s+business|what\s+should\s+i\s+(?:start|open|do)|what\s+is\s+my\s+(?:budget|province|profile)|"
    r"what\s+happens\s+if|what\s+if\b|how\s+many\s+products|how\s+much\s+revenue|"
    r"why\s+did\s+you\s+recommend|recommend|suggest|compare"
    r")",
    re.I,
)


def identify_concept_topic(text: str) -> str | None:
    """Identify which financial/business concept is being asked about, or 'general_business_knowledge'."""
    for topic_key, entry in CONCEPT_ENTRIES.items():
        if re.search(entry["patterns"], text, re.I):
            return topic_key
    return None


def is_concept_question(text: str, *, has_money_or_profile_update: bool = False) -> tuple[bool, str | None]:
    """Detect whether a message is a general financial/business definition or concept question."""
    if has_money_or_profile_update:
        return False, None
    if NON_CONCEPT_GUARD_RE.search(text):
        return False, None
    if CONCEPT_QUESTION_RE.search(text):
        topic = identify_concept_topic(text) or "general_business_knowledge"
        return True, topic
    return False, None


def build_concept_answer(
    *,
    topic: str,
    question: str,
    language: str,
    rag_items: list[dict[str, Any]] | None = None,
) -> tuple[str, set[float]]:
    """Build a clear, grounded deterministic bilingual answer for a financial/business concept question."""
    km = language == "km"
    if topic in CONCEPT_ENTRIES:
        entry = CONCEPT_ENTRIES[topic]
        return (entry["km"] if km else entry["en"]), set(entry.get("numbers", set()))

    # General business knowledge fallback grounded in retrieved RAG items (never repeating stale user budget!)
    if rag_items:
        snippets = [str(it.get("text", "")).strip() for it in rag_items[:2] if it.get("text")]
        if snippets:
            joined = " ".join(snippets)
            if km:
                return f"ផ្អែកលើមូលដ្ឋានចំណេះដឹង SmartRobor៖ {joined}", set()
            return f"Based on the SmartRobor knowledge base: {joined}", set()

    if km:
        return (
            "នេះជាសំណួរអំពីគោលគំនិតអាជីវកម្ម ឬហិរញ្ញវត្ថុ។ "
            "អ្នកអាចសួរអំពី ចំណុចរួចថ្លៃដើម ដើមទុនបង្វិល ប្រាក់បម្រុងបន្ទាន់ ប្រាក់ចំណេញដុល លំហូរសាច់ប្រាក់ ROI ឬផ្ទាំងគំរូអាជីវកម្ម ហើយព័ត៌មានប្រវត្តិរូបរបស់អ្នកនៅតែត្រូវបានរក្សាទុកដដែល។",
            set(),
        )
    return (
        "This is a general business or financial concept question. "
        "You can ask about break-even point, working capital, emergency reserve, gross vs. operating profit, cash flow, ROI, payback period, SWOT, or Business Model Canvas — your saved session profile remains preserved.",
        set(),
    )
