"""Bilingual (Khmer + English) Human Evaluation Questionnaire (V7.7.1-Q2),
Questionnaire Review Matrix (V7.7.0-Q1 -> V7.7.1-Q2), Open-Ended Feedback,
Khmer Language Review Rubric, and Variable Dictionary for SmartRobor AI V7.7.1.

Instrument Status: ADAPTED_PENDING_SUPERVISOR_AND_LANGUAGE_REVIEW
All 37 original question identifiers (PU1-OS3, FB1-FB6) are preserved for backward
compatibility while eliminating double-barreled wording and refining Khmer naturalness.
"""

from __future__ import annotations

from typing import Any

INSTRUMENT_VERSION = "V7.7.2-Q3"
PREVIOUS_INSTRUMENT_VERSION = "V7.7.1-Q2"
INSTRUMENT_STATUS = "ADAPTED_PENDING_SUPERVISOR_AND_LANGUAGE_REVIEW"

LIKERT_SCALE_LABELS: list[dict[str, Any]] = [
    {"value": 1, "code": "1", "label_en": "Strongly Disagree", "label_km": "មិនយល់ស្របខ្លាំង"},
    {"value": 2, "code": "2", "label_en": "Disagree", "label_km": "មិនយល់ស្រប"},
    {"value": 3, "code": "3", "label_en": "Neutral", "label_km": "អព្យាក្រឹត"},
    {"value": 4, "code": "4", "label_en": "Agree", "label_km": "យល់ស្រប"},
    {"value": 5, "code": "5", "label_en": "Strongly Agree", "label_km": "យល់ស្របខ្លាំង"},
    {"value": None, "code": "NA", "label_en": "Not Applicable", "label_km": "មិនពាក់ព័ន្ធ"},
]

EXPERT_RELEVANCE_SCALE: list[dict[str, Any]] = [
    {"value": 0, "label_en": "Irrelevant", "label_km": "មិនសមស្រប"},
    {"value": 1, "label_en": "Slightly Relevant", "label_km": "សមស្របតិចតួច"},
    {"value": 2, "label_en": "Relevant", "label_km": "សមស្រប"},
    {"value": 3, "label_en": "Highly Relevant", "label_km": "សមស្របខ្លាំង"},
]

# Single-focused, neutral, nontechnical V7.7.1-Q2 statements preserving all 31 Likert IDs
QUESTIONNAIRE_SECTIONS: list[dict[str, Any]] = [
    {
        "section_code": "A",
        "construct_code": "PU",
        "title_en": "Perceived Usefulness",
        "title_km": "ផ្នែក ក៖ ប្រយោជន៍ដែលយល់ឃើញ (Perceived Usefulness)",
        "description_en": "Measures whether SmartRobor AI helps users explore feasible business options and capital needs.",
        "description_km": "វាស់វែងថា SmartRobor AI ជួយអ្នកប្រើប្រាស់ស្វែងយល់ពីជម្រើសអាជីវកម្ម និងតម្រូវការដើមទុនបានកម្រិតណា។",
        "questions": [
            {
                "item_code": "PU1",
                "text_en": "SmartRobor AI helps me identify business options suited to my situation.",
                "text_km": "SmartRobor AI ជួយខ្ញុំស្វែងរកជម្រើសអាជីវកម្មដែលសមស្របនឹងស្ថានភាពរបស់ខ្ញុំ។",
                "orig_en": "SmartRobor AI helps me identify business options relevant to my situation.",
                "orig_km": "SmartRobor AI ជួយខ្ញុំកំណត់ជម្រើសអាជីវកម្មដែលសមស្របនឹងស្ថានភាពរបស់ខ្ញុំ។",
                "objective": "Perceived usefulness in discovering relevant business ideas",
                "reason": "Simplified Khmer verb 'ស្វែងរក' for nontechnical clarity.",
            },
            {
                "item_code": "PU2",
                "text_en": "SmartRobor AI helps me understand how much initial capital a business requires.",
                "text_km": "SmartRobor AI ជួយខ្ញុំយល់ច្បាស់អំពីចំនួនដើមទុនចាប់ផ្តើមដែលអាជីវកម្មមួយត្រូវការ។",
                "orig_en": "SmartRobor AI helps me understand startup capital and reserve requirements.",
                "orig_km": "SmartRobor AI ជួយខ្ញុំយល់ពីដើមទុនចាប់ផ្តើម និងតម្រូវការថវិកាបម្រុងបន្ទាន់។",
                "objective": "Usefulness for understanding initial capital needs",
                "reason": "Removed double-barreled 'and reserve requirements' (covered separately by FD1).",
            },
            {
                "item_code": "PU3",
                "text_en": "SmartRobor AI saves time during early-stage business research in Cambodia.",
                "text_km": "SmartRobor AI ជួយសន្សំពេលវេលាក្នុងការស្រាវជ្រាវគំនិតអាជីវកម្មដំបូងនៅកម្ពុជា។",
                "orig_en": "SmartRobor AI saves time when researching initial business ideas in Cambodia.",
                "orig_km": "SmartRobor AI ជួយសន្សំពេលវេលាក្នុងការស្រាវជ្រាវគំនិតអាជីវកម្មដំបូងនៅកម្ពុជា។",
                "objective": "Time-saving efficiency during early research",
                "reason": "Tightened English phrasing; Khmer wording retained as clear.",
            },
            {
                "item_code": "PU4",
                "text_en": "Overall, SmartRobor AI is useful for preliminary business exploration.",
                "text_km": "ជារួម SmartRobor AI មានប្រយោជន៍សម្រាប់ការស្វែងយល់ និងរៀបចំគំនិតអាជីវកម្មដំបូង។",
                "orig_en": "Overall, SmartRobor AI is useful for early-stage business planning.",
                "orig_km": "ជារួម SmartRobor AI មានប្រយោជន៍សម្រាប់ការរៀបចំផែនការអាជីវកម្មដំណាក់កាលដំបូង។",
                "objective": "Global perceived usefulness",
                "reason": "Aligned scope to preliminary exploration rather than full formal planning.",
            },
        ],
    },
    {
        "section_code": "B",
        "construct_code": "PEOU",
        "title_en": "Perceived Ease of Use",
        "title_km": "ផ្នែក ខ៖ ភាពងាយស្រួលក្នុងការប្រើប្រាស់ (Perceived Ease of Use)",
        "description_en": "Measures clarity, learnability, and ease of navigating the SmartRobor AI interface.",
        "description_km": "វាស់វែងភាពច្បាស់លាស់ ភាពងាយរៀនប្រើ និងភាពងាយស្រួលក្នុងការប្រើប្រាស់ប្រព័ន្ធ។",
        "questions": [
            {
                "item_code": "PEOU1",
                "text_en": "Interacting with SmartRobor AI feels straightforward.",
                "text_km": "ការសន្ទនា និងប្រើប្រាស់ SmartRobor AI មានភាពងាយស្រួល។",
                "orig_en": "SmartRobor AI is easy to understand and interact with.",
                "orig_km": "SmartRobor AI ងាយស្រួលយល់ និងងាយស្រួលសន្ទនាជាមួយ។",
                "objective": "Ease of interaction",
                "reason": "Eliminated double-barreled 'understand and interact'.",
            },
            {
                "item_code": "PEOU2",
                "text_en": "Providing my budget and location information was easy.",
                "text_km": "ការបញ្ចូលព័ត៌មានថវិកា និងទីតាំងរបស់ខ្ញុំមានភាពងាយស្រួល។",
                "orig_en": "Entering my budget, location, and preferences was straightforward.",
                "orig_km": "ការបញ្ចូលថវិកា ទីតាំង និងចំណូលចិត្តរបស់ខ្ញុំមានភាពងាយស្រួល។",
                "objective": "Ease of entering core user inputs",
                "reason": "Reduced multi-clause phrasing to core required inputs.",
            },
            {
                "item_code": "PEOU3",
                "text_en": "The screen layout is organized clearly.",
                "text_km": "ការរៀបចំផ្ទៃបង្ហាញលើអេក្រង់មានភាពច្បាស់លាស់ និងងាយមើល។",
                "orig_en": "The system interface and layout are clear and easy to follow.",
                "orig_km": "ផ្ទៃប្រើប្រាស់ និងការរៀបចំប្លង់របស់ប្រព័ន្ធមានភាពច្បាស់លាស់ និងងាយតាមដាន។",
                "objective": "Visual layout clarity",
                "reason": "Focused strictly on screen layout clarity in plain Khmer.",
            },
            {
                "item_code": "PEOU4",
                "text_en": "I was able to complete the assigned tasks without technical difficulty.",
                "text_km": "ខ្ញុំអាចបំពេញភារកិច្ចសាកល្បងបានដោយគ្មានការលំបាកផ្នែកបច្ចេកទេស។",
                "orig_en": "I could complete the evaluation tasks without technical confusion.",
                "orig_km": "ខ្ញុំអាចបំពេញភារកិច្ចវាយតម្លៃបានដោយគ្មានការភាន់ច្រឡំផ្នែកបច្ចេកទេស។",
                "objective": "Freedom from technical friction",
                "reason": "Neutral past-tense wording matching actual test experience.",
            },
        ],
    },
    {
        "section_code": "C",
        "construct_code": "RQ",
        "title_en": "Recommendation Quality",
        "title_km": "ផ្នែក គ៖ គុណភាពនៃការណែនាំអាជីវកម្ម (Recommendation Quality)",
        "description_en": "Measures budget alignment, Cambodian realism, exclusion compliance, and ranking clarity.",
        "description_km": "វាស់វែងភាពសមស្របតាមថវិកា ភាពប្រាកដនិយមនៅកម្ពុជា ការគោរពការបដិសេធ និងការពន្យល់។",
        "questions": [
            {
                "item_code": "RQ1",
                "text_en": "The recommended businesses fit the budget stated in the scenario.",
                "text_km": "អាជីវកម្មដែលបានណែនាំសមស្របនឹងថវិកាដែលបានកំណត់ក្នុងស្ថានភាពសាកល្បង។",
                "orig_en": "The recommended businesses fit the budget and constraints in the scenario.",
                "orig_km": "អាជីវកម្មដែលបានណែនាំសមស្របនឹងថវិកា និងលក្ខខណ្ឌកំណត់ក្នុងស្ថានភាពសាកល្បង។",
                "objective": "Perceived budget alignment of recommendations",
                "reason": "Split 'budget and constraints' to focus cleanly on budget fit (exclusions covered by RQ3).",
            },
            {
                "item_code": "RQ2",
                "text_en": "The recommended businesses are realistic for the Cambodian market.",
                "text_km": "អាជីវកម្មដែលបានណែនាំមានភាពប្រាកដនិយមសម្រាប់ទីផ្សារក្នុងប្រទេសកម្ពុជា។",
                "orig_en": "The recommendations are realistic for the Cambodian local context.",
                "orig_km": "ការណែនាំអាជីវកម្មមានភាពប្រាកដនិយមសម្រាប់បរិបទទីផ្សារក្នុងប្រទេសកម្ពុជា។",
                "objective": "Perceived local Cambodian market realism",
                "reason": "More natural Khmer phrasing for general participants.",
            },
            {
                "item_code": "RQ3",
                "text_en": "When I specified businesses to avoid, the system excluded them properly. (Select N/A if not tested)",
                "text_km": "នៅពេលខ្ញុំបញ្ជាក់អាជីវកម្មដែលមិនចង់ធ្វើ ប្រព័ន្ធបានដកចេញបានត្រឹមត្រូវ។ (ជ្រើស 'មិនពាក់ព័ន្ធ' បើមិនបានសាក)",
                "orig_en": "The system respected exclusions and things the user wanted to avoid.",
                "orig_km": "ប្រព័ន្ធបានគោរពតាមអាជីវកម្ម ឬលក្ខខណ្ឌដែលអ្នកប្រើប្រាស់មិនចង់ធ្វើ។",
                "objective": "Negative preference compliance",
                "reason": "Added explicit N/A prompt so participants do not rate untested exclusion scenarios.",
            },
            {
                "item_code": "RQ4",
                "text_en": "The reasons why each business was recommended were easy to understand.",
                "text_km": "មូលហេតុដែលអាជីវកម្មនីមួយៗត្រូវបានណែនាំមានភាពងាយយល់។",
                "orig_en": "The ranking and reasons why each business was recommended were clear.",
                "orig_km": "លំដាប់ណែនាំ និងមូលហេតុដែលអាជីវកម្មនីមួយៗត្រូវបានជ្រើសរើសមានភាពច្បាស់លាស់។",
                "objective": "Explainability of recommendations",
                "reason": "Removed double-barreled 'ranking and reasons' to measure explanation clarity cleanly.",
            },
            {
                "item_code": "RQ5",
                "text_en": "When capital was limited, the system offered practical alternatives. (Select N/A if not tested)",
                "text_km": "នៅពេលដើមទុនមានកំណត់ ប្រព័ន្ធបានផ្តល់ជម្រើសជំនួសដែលអាចអនុវត្តបាន។ (ជ្រើស 'មិនពាក់ព័ន្ធ' បើមិនបានសាក)",
                "orig_en": "The system suggested helpful alternatives or next steps when capital was tight.",
                "orig_km": "ប្រព័ន្ធបានផ្តល់ជម្រើសជំនួស ឬជំហានបន្ទាប់ដែលមានប្រយោជន៍ពេលដើមទុនមានកំណត់។",
                "objective": "Usefulness of low-capital alternatives",
                "reason": "Removed double-barreled 'or next steps' and added N/A guidance.",
            },
        ],
    },
    {
        "section_code": "D",
        "construct_code": "FD",
        "title_en": "Financial Decision Support",
        "title_km": "ផ្នែក ឃ៖ ការគាំទ្រការសម្រេចចិត្តផ្នែកហិរញ្ញវត្ថុ (Financial Decision Support)",
        "description_en": "Measures perceived clarity of reserve separation, startup cost explanations, and financial risks.",
        "description_km": "វាស់វែងភាពច្បាស់លាស់នៃការបំបែកថវិកាបម្រុង ការពន្យល់ដើមទុន និងហានិភ័យហិរញ្ញវត្ថុ។",
        "questions": [
            {
                "item_code": "FD1",
                "text_en": "The separation between total budget, emergency reserve, and available capital was clear.",
                "text_km": "ការបំបែករវាងដើមទុនសរុប ថវិកាបម្រុងបន្ទាន់ និងដើមទុនអាចប្រើបានមានភាពច្បាស់លាស់។",
                "orig_en": "The separation between total budget, emergency reserve, and available capital was clear.",
                "orig_km": "ការបំបែករវាងដើមទុនសរុប ថវិកាបម្រុងបន្ទាន់ និងដើមទុនអាចប្រើបានមានភាពច្បាស់លាស់។",
                "objective": "Clarity of budget vs emergency reserve separation",
                "reason": "Retained as single clear core fintech concept.",
            },
            {
                "item_code": "FD2",
                "text_en": "The startup cost estimates were explained clearly.",
                "text_km": "ការប៉ាន់ស្មានដើមទុនចាប់ផ្តើមត្រូវបានពន្យល់យ៉ាងច្បាស់លាស់។",
                "orig_en": "Startup cost estimates and financial assumptions were explained transparently.",
                "orig_km": "ការប៉ាន់ស្មានដើមទុនចាប់ផ្តើម និងសម្មតិកម្មហិរញ្ញវត្ថុត្រូវបានពន្យល់យ៉ាងតម្លាភាព។",
                "objective": "Clarity of startup cost explanations",
                "reason": "Simplified for nontechnical readers; transparency of simulated assumptions covered in TT1.",
            },
            {
                "item_code": "FD3",
                "text_en": "Financial risks were explained honestly without promising guaranteed profit.",
                "text_km": "ហានិភ័យហិរញ្ញវត្ថុត្រូវបានពន្យល់ដោយស្មោះត្រង់ ដោយមិនសន្យាប្រាក់ចំណេញប្រាកដទេ។",
                "orig_en": "Financial risks and limitations were communicated honestly without promising guaranteed profit.",
                "orig_km": "ហានិភ័យហិរញ្ញវត្ថុ និងដែនកំណត់ត្រូវបានបង្ហាញដោយស្មោះត្រង់ ដោយមិនសន្យាប្រាក់ចំណេញប្រាកដទេ។",
                "objective": "Honest financial risk communication",
                "reason": "Focused specifically on financial risk communication.",
            },
            {
                "item_code": "FD4",
                "text_en": "The financial summary helped me compare business options more carefully.",
                "text_km": "សេចក្តីសង្ខេបហិរញ្ញវត្ថុជួយខ្ញុំប្រៀបធៀបជម្រើសអាជីវកម្មបានប្រុងប្រយ័ត្នជាងមុន។",
                "orig_en": "The financial summary helped me compare options more carefully.",
                "orig_km": "សេចក្តីសង្ខេបហិរញ្ញវត្ថុបានជួយខ្ញុំប្រៀបធៀបជម្រើសអាជីវកម្មបានប្រុងប្រយ័ត្នជាងមុន។",
                "objective": "Financial decision-support value",
                "reason": "Clarified 'business options' in English for parity with Khmer.",
            },
        ],
    },
    {
        "section_code": "E",
        "construct_code": "KL",
        "title_en": "Khmer Language Quality",
        "title_km": "ផ្នែក ង៖ គុណភាពភាសាខ្មែរ (Khmer Language Quality)",
        "description_en": "Measures perceived Khmer understanding, naturalness, business vocabulary, and currency formatting.",
        "description_km": "វាស់វែងការយល់ភាសាខ្មែរ ភាពធម្មជាតិ វាក្យស័ព្ទអាជីវកម្ម និងការបង្ហាញរូបិយប័ណ្ណ។",
        "questions": [
            {
                "item_code": "KL1",
                "text_en": "SmartRobor AI accurately understood my Khmer or mixed Khmer-English messages. (Select N/A if English only)",
                "text_km": "SmartRobor AI យល់បានត្រឹមត្រូវនូវសារជាភាសាខ្មែរ ឬភាសាខ្មែរលាយអង់គ្លេសរបស់ខ្ញុំ។",
                "orig_en": "The assistant understood Khmer or mixed Khmer-English inputs accurately.",
                "orig_km": "ជំនួយការ AI យល់បានត្រឹមត្រូវនូវសំណួរជាភាសាខ្មែរ ឬភាសាខ្មែរលាយអង់គ្លេស។",
                "objective": "Perceived Khmer/code-switched comprehension",
                "reason": "Added explicit N/A prompt for English-only testers.",
            },
            {
                "item_code": "KL2",
                "text_en": "The Khmer wording sounded natural for everyday Cambodian use. (Select N/A if English only)",
                "text_km": "ការប្រើប្រាស់ពាក្យពេចន៍ភាសាខ្មែរស្តាប់ទៅធម្មជាតិសម្រាប់ការប្រើប្រាស់ប្រចាំថ្ងៃនៅកម្ពុជា។",
                "orig_en": "The Khmer responses sounded natural and polite.",
                "orig_km": "ចម្លើយជាភាសាខ្មែរស្តាប់ទៅធម្មជាតិ និងមានភាពគួរសម។",
                "objective": "Khmer linguistic naturalness",
                "reason": "Removed double-barreled 'natural and polite' to isolate naturalness.",
            },
            {
                "item_code": "KL3",
                "text_en": "Business and financial terms in Khmer were easy to understand. (Select N/A if English only)",
                "text_km": "វាក្យស័ព្ទអាជីវកម្ម និងហិរញ្ញវត្ថុជាភាសាខ្មែរមានភាពងាយយល់។",
                "orig_en": "Business and financial terms in Khmer were clear and appropriate.",
                "orig_km": "វាក្យស័ព្ទអាជីវកម្ម និងហិរញ្ញវត្ថុជាភាសាខ្មែរមានភាពច្បាស់លាស់ និងសមស្រប។",
                "objective": "Clarity of Khmer domain terminology",
                "reason": "Simplified 'clear and appropriate' to single construct 'easy to understand'.",
            },
            {
                "item_code": "KL4",
                "text_en": "Currency amounts in USD and KHR were displayed clearly.",
                "text_km": "ចំនួនទឹកប្រាក់ជាដុល្លារ (USD) និងរៀល (KHR) ត្រូវបានបង្ហាញយ៉ាងច្បាស់លាស់។",
                "orig_en": "Numbers, currency units (USD/KHR), and Khmer numerals were displayed clearly.",
                "orig_km": "តួលេខ ឯកតារូបិយប័ណ្ណ (ដុល្លារ/រៀល) និងលេខខ្មែរត្រូវបានបង្ហាញយ៉ាងច្បាស់។",
                "objective": "Clarity of USD/KHR currency display",
                "reason": "Removed triple-barreled 'numbers, currency units, and Khmer numerals' (Khmer numerals audited separately in KR5).",
            },
        ],
    },
    {
        "section_code": "F",
        "construct_code": "TT",
        "title_en": "Trust and Transparency",
        "title_km": "ផ្នែក ច៖ ភាពជឿជាក់ និងតម្លាភាព (Trust and Transparency)",
        "description_en": "Measures clarity of simulated-estimate labels, honesty on missing data, and calibrated trust.",
        "description_km": "វាស់វែងតម្លាភាពនៃការប៉ាន់ស្មានសាកល្បង ភាពស្មោះត្រង់ពេលខ្វះទិន្នន័យ និងភាពជឿជាក់សមហេតុផល។",
        "questions": [
            {
                "item_code": "TT1",
                "text_en": "SmartRobor AI clearly indicated when financial figures were simulated estimates.",
                "text_km": "SmartRobor AI បានបញ្ជាក់ច្បាស់នៅពេលតួលេខហិរញ្ញវត្ថុជាការប៉ាន់ស្មានសាកល្បង។",
                "orig_en": "SmartRobor AI clearly distinguished between simulated estimates and verified market records.",
                "orig_km": "SmartRobor AI បានបែងចែកច្បាស់រវាងការប៉ាន់ស្មានសាកល្បង និងទិន្នន័យទីផ្សារជាក់ស្តែង។",
                "objective": "Transparency of simulated financial estimates",
                "reason": "Simplified wording for nontechnical participants.",
            },
            {
                "item_code": "TT2",
                "text_en": "The system honestly acknowledged when information was missing or unavailable.",
                "text_km": "ប្រព័ន្ធបានបញ្ជាក់ដោយស្មោះត្រង់នៅពេលខ្វះព័ត៌មាន ឬមិនមានទិន្នន័យគ្រប់គ្រាន់។",
                "orig_en": "The system honestly acknowledged missing information or uncertain facts.",
                "orig_km": "ប្រព័ន្ធបានទទួលស្គាល់ដោយស្មោះត្រង់នៅពេលខ្វះព័ត៌មាន ឬទិន្នន័យមិនច្បាស់លាស់។",
                "objective": "Honesty and abstention transparency",
                "reason": "Improved natural Khmer wording ('បញ្ជាក់ដោយស្មោះត្រង់').",
            },
            {
                "item_code": "TT3",
                "text_en": "The limitations notices helped me understand what I must verify independently.",
                "text_km": "ការជូនដំណឹងអំពីដែនកំណត់ជួយខ្ញុំដឹងថាត្រូវផ្ទៀងផ្ទាត់ព័ត៌មានអ្វីបន្ថែមដោយខ្លួនឯង។",
                "orig_en": "The evidence sources and disclaimers made me understand what to verify independently.",
                "orig_km": "ប្រភពភស្តុតាង និងការជូនដំណឹងដែនកំណត់ជួយខ្ញុំដឹងថាត្រូវផ្ទៀងផ្ទាត់អ្វីបន្ថែមដោយខ្លួនឯង។",
                "objective": "Actionability of limitation disclosures",
                "reason": "Removed double-barreled 'evidence sources and disclaimers'.",
            },
            {
                "item_code": "TT4",
                "text_en": "I trust SmartRobor AI as a preliminary research aid rather than a replacement for human advisors.",
                "text_km": "ខ្ញុំទុកចិត្ត SmartRobor AI ជាឧបករណ៍ជំនួយស្រាវជ្រាវដំបូង មិនមែនជំនួសអ្នកប្រឹក្សាមនុស្សទេ។",
                "orig_en": "I trust SmartRobor AI as a preliminary research support tool (not a replacement for human advisors).",
                "orig_km": "ខ្ញុំទុកចិត្ត SmartRobor AI ជាឧបករណ៍ជំនួយស្រាវជ្រាវដំបូង (មិនមែនជំនួសអ្នកជំនាញមនុស្សទេ)។",
                "objective": "Calibrated trust in an academic prototype",
                "reason": "Removed parentheses for cleaner reading flow in EN and KM.",
            },
        ],
    },
    {
        "section_code": "G",
        "construct_code": "BI",
        "title_en": "Behavioral Intention",
        "title_km": "ផ្នែក ឆ៖ បំណងប្រើប្រាស់នាពេលអនាគត (Behavioral Intention)",
        "description_en": "Measures intention to reuse SmartRobor AI or recommend it for early business exploration.",
        "description_km": "វាស់វែងបំណងក្នុងការប្រើប្រាស់ SmartRobor AI ម្តងទៀត ឬណែនាំដល់អ្នកដទៃ។",
        "questions": [
            {
                "item_code": "BI1",
                "text_en": "I would consider using SmartRobor AI again when exploring a business idea.",
                "text_km": "ខ្ញុំនឹងពិចារណាប្រើប្រាស់ SmartRobor AI ម្តងទៀតពេលស្វែងរកគំនិតអាជីវកម្មថ្មី។",
                "orig_en": "I would consider using SmartRobor AI again when exploring a new business idea.",
                "orig_km": "ខ្ញុំនឹងពិចារណាប្រើប្រាស់ SmartRobor AI ម្តងទៀតពេលស្វែងរកគំនិតអាជីវកម្មថ្មី។",
                "objective": "Reuse intention",
                "reason": "Retained concise neutral phrasing.",
            },
            {
                "item_code": "BI2",
                "text_en": "I would recommend SmartRobor AI to others for initial business exploration in Cambodia.",
                "text_km": "ខ្ញុំនឹងណែនាំ SmartRobor AI ដល់អ្នកដទៃសម្រាប់ការស្រាវជ្រាវគំនិតអាជីវកម្មដំបូងនៅកម្ពុជា។",
                "orig_en": "I would recommend SmartRobor AI to students or aspiring entrepreneurs in Cambodia for initial research.",
                "orig_km": "ខ្ញុំនឹងណែនាំ SmartRobor AI ដល់និស្សិត ឬអ្នកចង់ចាប់ផ្តើមអាជីវកម្មនៅកម្ពុជាសម្រាប់ស្រាវជ្រាវដំបូង។",
                "objective": "Word-of-mouth recommendation intention",
                "reason": "Generalized 'students or aspiring entrepreneurs' to 'others' to avoid double-barreled audience.",
            },
            {
                "item_code": "BI3",
                "text_en": "I would combine SmartRobor AI insights with real local market checks before investing.",
                "text_km": "ខ្ញុំនឹងប្រើប្រាស់ព័ត៌មានពី SmartRobor AI រួមជាមួយការចុះពិនិត្យទីផ្សារជាក់ស្តែងមុនពេលវិនិយោគ។",
                "orig_en": "I would use SmartRobor AI alongside real local market surveys before investing.",
                "orig_km": "ខ្ញុំនឹងប្រើប្រាស់ SmartRobor AI រួមជាមួយការចុះស្ទង់ទីផ្សារជាក់ស្តែងមុនពេលវិនិយោគ។",
                "objective": "Responsible real-world adoption intention",
                "reason": "Plain everyday Khmer wording ('ចុះពិនិត្យទីផ្សារជាក់ស្តែង').",
            },
        ],
    },
    {
        "section_code": "H",
        "construct_code": "OS",
        "title_en": "Overall Satisfaction",
        "title_km": "ផ្នែក ជ៖ ការពេញចិត្តជារួម (Overall Satisfaction)",
        "description_en": "Measures overall satisfaction with the SmartRobor AI academic prototype experience.",
        "description_km": "វាស់វែងការពេញចិត្តជារួមចំពោះបទពិសោធន៍សាកល្បងប្រព័ន្ធគំរូ SmartRobor AI។",
        "questions": [
            {
                "item_code": "OS1",
                "text_en": "Overall, I am satisfied with the quality of SmartRobor AI's answers.",
                "text_km": "ជារួម ខ្ញុំពេញចិត្តនឹងគុណភាពចម្លើយរបស់ SmartRobor AI។",
                "orig_en": "Overall, I am satisfied with the quality of SmartRobor AI's responses.",
                "orig_km": "ជារួម ខ្ញុំពេញចិត្តនឹងគុណភាពចម្លើយរបស់ SmartRobor AI។",
                "objective": "Satisfaction with answer quality",
                "reason": "Plain English 'answers' matching Khmer 'ចម្លើយ'.",
            },
            {
                "item_code": "OS2",
                "text_en": "SmartRobor AI met my expectations for an academic research prototype.",
                "text_km": "SmartRobor AI បំពេញតាមការរំពឹងទុករបស់ខ្ញុំសម្រាប់ប្រព័ន្ធគំរូស្រាវជ្រាវសិក្សា។",
                "orig_en": "The system met my expectations for an academic AI business advisory prototype.",
                "orig_km": "ប្រព័ន្ធនេះបំពេញតាមការរំពឹងទុករបស់ខ្ញុំសម្រាប់ប្រព័ន្ធគំរូ AI ប្រឹក្សាអាជីវកម្មសិក្សា។",
                "objective": "Expectation confirmation",
                "reason": "Tighter phrasing without redundant adjectives.",
            },
            {
                "item_code": "OS3",
                "text_en": "Overall, my experience testing SmartRobor AI was positive.",
                "text_km": "ជារួម បទពិសោធន៍របស់ខ្ញុំក្នុងការសាកល្បង SmartRobor AI គឺល្អប្រសើរ។",
                "orig_en": "Overall, my experience testing SmartRobor AI was positive.",
                "orig_km": "ជារួម បទពិសោធន៍របស់ខ្ញុំក្នុងការសាកល្បង SmartRobor AI គឺល្អប្រសើរ។",
                "objective": "Global positive experience",
                "reason": "Retained as neutral and clear in both languages.",
            },
        ],
    },
]

OPEN_FEEDBACK_QUESTIONS: list[dict[str, str]] = [
    {
        "code": "FB1",
        "prompt_en": "What was the most helpful part of SmartRobor AI? (Optional)",
        "prompt_km": "តើផ្នែកណាខ្លះរបស់ SmartRobor AI ដែលមានប្រយោជន៍បំផុតសម្រាប់អ្នក? (មិនតម្រូវឱ្យបំពេញ)",
        "orig_en": "What was the most helpful part of SmartRobor AI?",
        "orig_km": "តើផ្នែកណាខ្លះរបស់ SmartRobor AI ដែលមានប្រយោជន៍បំផុតសម្រាប់អ្នក?",
        "objective": "Identify perceived strengths",
        "reason": "Added explicit optional label in Khmer ('មិនតម្រូវឱ្យបំពេញ') and English.",
    },
    {
        "code": "FB2",
        "prompt_en": "Which answers or steps felt unclear or difficult to use? (Optional)",
        "prompt_km": "តើចម្លើយ ឬជំហានណាខ្លះដែលមិនច្បាស់ ឬពិបាកប្រើ? (មិនតម្រូវឱ្យបំពេញ)",
        "orig_en": "What was confusing, inaccurate, or difficult to use?",
        "orig_km": "តើមានចំណុចណាខ្លះដែលធ្វើឱ្យអ្នកភាន់ច្រឡំ មិនត្រឹមត្រូវ ឬពិបាកប្រើ?",
        "objective": "Identify usability friction and unclear answers",
        "reason": "Focused cleanly on clarity/usability; unrealistic answers captured in FB3.",
    },
    {
        "code": "FB3",
        "prompt_en": "Did any business recommendation seem unrealistic for Cambodia? If yes, please explain. (Optional)",
        "prompt_km": "តើមានការណែនាំអាជីវកម្មណាខ្លះដែលមិនប្រាកដនិយមសម្រាប់កម្ពុជា? បើមាន សូមពន្យល់។ (មិនតម្រូវឱ្យបំពេញ)",
        "orig_en": "Were any business recommendations unrealistic for Cambodia? Please explain.",
        "orig_km": "តើមានការណែនាំអាជីវកម្មណាខ្លះដែលមិនប្រាកដនិយមសម្រាប់កម្ពុជា? សូមពន្យល់។",
        "objective": "Capture domain realism issues",
        "reason": "Added conditional 'If yes' and optional marker.",
    },
    {
        "code": "FB4",
        "prompt_en": "Did you notice any Khmer wording, grammar, or currency formatting issues? (Optional)",
        "prompt_km": "តើអ្នកបានសង្កេតឃើញបញ្ហាពាក្យពេចន៍ វេយ្យាករណ៍ ឬការបង្ហាញរូបិយប័ណ្ណជាភាសាខ្មែរឬទេ? (មិនតម្រូវឱ្យបំពេញ)",
        "orig_en": "Did you notice any Khmer language, currency, or terminology issues?",
        "orig_km": "តើអ្នកបានសង្កេតឃើញបញ្ហាភាសាខ្មែរ រូបិយប័ណ្ណ ឬវាក្យស័ព្ទអ្វីខ្លះដែរឬទេ?",
        "objective": "Capture Khmer linguistic issues",
        "reason": "Clarified phrasing in natural Cambodian Khmer.",
    },
    {
        "code": "FB5",
        "prompt_en": "What improvements or technical fixes would make SmartRobor AI more helpful? (Optional)",
        "prompt_km": "តើការកែលម្អ ឬដំណោះស្រាយបច្ចេកទេសអ្វីខ្លះដែលគួរបន្ថែមដើម្បីឱ្យ SmartRobor AI កាន់តែប្រសើរ? (មិនតម្រូវឱ្យបំពេញ)",
        "orig_en": "What features or local Cambodian data would make SmartRobor AI more useful?",
        "orig_km": "តើមុខងារ ឬទិន្នន័យក្នុងស្រុកអ្វីខ្លះដែលគួរបន្ថែមដើម្បីឱ្យ SmartRobor AI កាន់តែមានប្រយោជន៍?",
        "objective": "Collect improvement suggestions and technical issues",
        "reason": "Expanded to explicitly invite technical problem suggestions.",
    },
    {
        "code": "FB6",
        "prompt_en": "Any additional comments for the researcher? Please do not enter personal contact details. (Optional)",
        "prompt_km": "មតិយោបល់បន្ថែមសម្រាប់អ្នកស្រាវជ្រាវ (សូមកុំបញ្ចូលឈ្មោះ លេខទូរស័ព្ទ ឬអ៊ីមែល)៖ (មិនតម្រូវឱ្យបំពេញ)",
        "orig_en": "Any other comments or suggestions for the thesis researcher? (Do not include personal contact info.)",
        "orig_km": "មតិយោបល់ ឬសំណូមពរបន្ថែមសម្រាប់អ្នកស្រាវជ្រាវ (សូមកុំបញ្ចូលលេខទូរស័ព្ទ ឬព័ត៌មានផ្ទាល់ខ្លួន)៖",
        "objective": "General qualitative closing comments",
        "reason": "Explicit PII reminder and optional marker.",
    },
]

KHMER_REVIEW_CRITERIA: list[dict[str, str]] = [
    {"code": "KR1", "label_en": "Naturalness of Khmer phrasing", "label_km": "ភាពធម្មជាតិនៃឃ្លាភាសាខ្មែរ"},
    {"code": "KR2", "label_en": "Grammatical clarity", "label_km": "ភាពច្បាស់លាស់នៃវេយ្យាករណ៍"},
    {"code": "KR3", "label_en": "Appropriate Cambodian business terminology", "label_km": "ភាពសមស្របនៃវាក្យស័ព្ទអាជីវកម្មកម្ពុជា"},
    {"code": "KR4", "label_en": "Clarity of financial explanations", "label_km": "ភាពច្បាស់លាស់នៃការពន្យល់ហិរញ្ញវត្ថុ"},
    {"code": "KR5", "label_en": "Handling of Khmer numerals", "label_km": "ការប្រើប្រាស់ និងបកស្រាយលេខខ្មែរ"},
    {"code": "KR6", "label_en": "Handling of USD and KHR currency expressions", "label_km": "ការប្រើប្រាស់ឯកតាដុល្លារ និងរៀល"},
    {"code": "KR7", "label_en": "Handling of Khmer-English mixed wording", "label_km": "ភាពសមស្របនៃភាសាខ្មែរលាយអង់គ្លេស"},
    {"code": "KR8", "label_en": "Politeness and advisory tone", "label_km": "ភាពគួរសម និងសម្លេងប្រឹក្សាយោបល់"},
    {"code": "KR9", "label_en": "Absence of awkward literal translation", "label_km": "ភាពគ្មានការបកប្រែត្រង់ពាក្យដែលឆ្គង"},
]

KHMER_ISSUE_FLAGS: list[dict[str, str]] = [
    {"code": "unnatural_khmer", "label_en": "Unnatural Khmer phrasing", "label_km": "ឃ្លាភាសាខ្មែរមិនធម្មជាតិ"},
    {"code": "grammar_issue", "label_en": "Grammar or spelling issue", "label_km": "កំហុសវេយ្យាករណ៍ ឬអក្ខរាវិរុទ្ធ"},
    {"code": "wrong_business_term", "label_en": "Incorrect business terminology", "label_km": "វាក្យស័ព្ទអាជីវកម្មមិនត្រឹមត្រូវ"},
    {"code": "wrong_financial_term", "label_en": "Incorrect financial terminology", "label_km": "វាក្យស័ព្ទហិរញ្ញវត្ថុមិនត្រឹមត្រូវ"},
    {"code": "incorrect_khmer_numeral", "label_en": "Incorrect Khmer numeral handling", "label_km": "ការប្រើលេខខ្មែរមិនត្រឹមត្រូវ"},
    {"code": "unclear_currency", "label_en": "Unclear USD/KHR currency formatting", "label_km": "ការបង្ហាញរូបិយប័ណ្ណមិនច្បាស់"},
    {"code": "awkward_khmer_english_mixing", "label_en": "Awkward Khmer-English mixing", "label_km": "ការលាយភាសាខ្មែរ-អង់គ្លេសឆ្គង"},
]


def get_all_likert_items() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    order = 1
    for sec in QUESTIONNAIRE_SECTIONS:
        for q in sec["questions"]:
            items.append(
                {
                    "item_order": order,
                    "section_code": sec["section_code"],
                    "construct_code": sec["construct_code"],
                    "section_title_en": sec["title_en"],
                    "section_title_km": sec["title_km"],
                    "item_code": q["item_code"],
                    "text_en": q["text_en"],
                    "text_km": q["text_km"],
                    "scale_min": 1,
                    "scale_max": 5,
                    "allow_na": True,
                }
            )
            order += 1
    return items


def build_questionnaire_review_matrix() -> list[dict[str, str]]:
    """Build the full 37-question quality review matrix (V7.7.0-Q1 -> V7.7.1-Q2)."""
    rows: list[dict[str, str]] = []
    for sec in QUESTIONNAIRE_SECTIONS:
        for q in sec["questions"]:
            rows.append(
                {
                    "question_id": q["item_code"],
                    "question_type": "Likert (1-5 + NA)",
                    "construct": f"{sec['construct_code']} ({sec['title_en']})",
                    "original_english": q["orig_en"],
                    "original_khmer": q["orig_km"],
                    "proposed_english": q["text_en"],
                    "proposed_khmer": q["text_km"],
                    "measurement_objective": q["objective"],
                    "reason_for_modification": q["reason"],
                    "supervisor_review_status": "PENDING_SUPERVISOR_REVIEW",
                    "khmer_reviewer_status": "PENDING_KHMER_REVIEW",
                }
            )
    for fb in OPEN_FEEDBACK_QUESTIONS:
        rows.append(
            {
                "question_id": fb["code"],
                "question_type": "Open-Ended (Optional)",
                "construct": "FEEDBACK (Qualitative)",
                "original_english": fb["orig_en"],
                "original_khmer": fb["orig_km"],
                "proposed_english": fb["prompt_en"],
                "proposed_khmer": fb["prompt_km"],
                "measurement_objective": fb["objective"],
                "reason_for_modification": fb["reason"],
                "supervisor_review_status": "PENDING_SUPERVISOR_REVIEW",
                "khmer_reviewer_status": "PENDING_KHMER_REVIEW",
            }
        )
    return rows


def build_variable_dictionary() -> list[dict[str, Any]]:
    """Return complete SPSS/CSV/Excel academic variable dictionary."""
    rows: list[dict[str, Any]] = [
        {"variable": "participant_id", "type": "STRING", "measure": "Nominal", "section": "META", "label_en": "Pseudonymous Participant ID", "label_km": "លេខសម្គាល់អ្នកចូលរួម", "values": "P-XXXXXXXXXX", "missing": ""},
        {"variable": "study_mode", "type": "STRING", "measure": "Nominal", "section": "META", "label_en": "Study Execution Mode", "label_km": "របៀបដំណើរការការសិក្សា", "values": "TEST / PILOT / REAL", "missing": ""},
        {"variable": "questionnaire_version", "type": "STRING", "measure": "Nominal", "section": "META", "label_en": "Questionnaire Version", "label_km": "កំណែកម្រងសំណួរ", "values": "V7.7.0-DRAFT-ADAPTED / V7.7.1-Q2", "missing": ""},
        {"variable": "participant_group", "type": "STRING", "measure": "Nominal", "section": "DEMO", "label_en": "Participant Category", "label_km": "ក្រុមអ្នកចូលរួម", "values": "university_student; potential_entrepreneur; existing_business_owner; business_financial_expert; it_ai_specialist; khmer_language_reviewer; other", "missing": "prefer_not_to_say"},
        {"variable": "age_group", "type": "STRING", "measure": "Ordinal", "section": "DEMO", "label_en": "Age Group (Adult >=18)", "label_km": "ក្រុមអាយុ (១៨ឆ្នាំឡើង)", "values": "18-24; 25-34; 35-44; 45-54; 55+; prefer_not_to_say", "missing": "prefer_not_to_say"},
        {"variable": "province_group", "type": "STRING", "measure": "Nominal", "section": "DEMO", "label_en": "Province / Region Group", "label_km": "តំបន់/ខេត្ត", "values": "Phnom Penh; Siem Reap; Battambang; Preah Sihanouk; Kampong Cham; Kandal; Other Province; prefer_not_to_say", "missing": "prefer_not_to_say"},
        {"variable": "preferred_language", "type": "STRING", "measure": "Nominal", "section": "DEMO", "label_en": "Preferred Interface Language", "label_km": "ភាសាប្រើប្រាស់", "values": "km; en", "missing": ""},
        {"variable": "business_experience", "type": "STRING", "measure": "Ordinal", "section": "DEMO", "label_en": "Business Experience Level", "label_km": "កម្រិតបទពិសោធន៍អាជីវកម្ម", "values": "none; under_1y; 1_3y; 3_5y; over_5y; prefer_not_to_say", "missing": "prefer_not_to_say"},
        {"variable": "ai_familiarity", "type": "STRING", "measure": "Ordinal", "section": "DEMO", "label_en": "AI Tool Familiarity", "label_km": "ភាពស៊ាំនឹងឧបករណ៍ AI", "values": "never; beginner; intermediate; advanced; prefer_not_to_say", "missing": "prefer_not_to_say"},
        {"variable": "tasks_completed", "type": "NUMERIC", "measure": "Scale", "section": "TASK", "label_en": "Number of Scenarios Completed", "label_km": "ចំនួនស្ថានភាពដែលបានបញ្ចប់", "values": "0-12", "missing": "-99"},
        {"variable": "avg_task_time_sec", "type": "NUMERIC", "measure": "Scale", "section": "TASK", "label_en": "Average Task Completion Time (Seconds)", "label_km": "ពេលវេលាមធ្យមក្នុងមួយស្ថានភាព (វិនាទី)", "values": ">=0", "missing": "-99"},
    ]
    for item in get_all_likert_items():
        rows.append(
            {
                "variable": item["item_code"],
                "type": "NUMERIC",
                "measure": "Ordinal",
                "section": f"{item['section_code']} ({item['construct_code']})",
                "label_en": item["text_en"],
                "label_km": item["text_km"],
                "values": "1=Strongly Disagree; 2=Disagree; 3=Neutral; 4=Agree; 5=Strongly Agree; -98=NOT_APPLICABLE; -99=UNANSWERED/SKIPPED; -97=NOT_PRESENTED",
                "missing": "-99, -98, -97",
            }
        )
    for sec in QUESTIONNAIRE_SECTIONS:
        c = sec["construct_code"]
        rows.append(
            {
                "variable": f"MEAN_{c}",
                "type": "NUMERIC",
                "measure": "Scale",
                "section": f"DERIVED_{sec['section_code']}",
                "label_en": f"Derived Mean Score — {sec['title_en']} (NA excluded)",
                "label_km": f"ពិន្ទុមធ្យម — {sec['title_km']}",
                "values": "1.00-5.00",
                "missing": "-99",
            }
        )
    for fb in OPEN_FEEDBACK_QUESTIONS:
        rows.append(
            {
                "variable": fb["code"],
                "type": "STRING",
                "measure": "Nominal",
                "section": "FEEDBACK",
                "label_en": fb["prompt_en"],
                "label_km": fb["prompt_km"],
                "values": "Free text (PII scrubbed on export)",
                "missing": "",
            }
        )
    return rows


def get_questionnaire_registry() -> dict[str, Any]:
    items = get_all_likert_items()
    return {
        "instrument_version": INSTRUMENT_VERSION,
        "previous_instrument_version": PREVIOUS_INSTRUMENT_VERSION,
        "instrument_status": INSTRUMENT_STATUS,
        "section_count": len(QUESTIONNAIRE_SECTIONS),
        "likert_item_count": len(items),
        "open_feedback_count": len(OPEN_FEEDBACK_QUESTIONS),
        "total_questions": len(items) + len(OPEN_FEEDBACK_QUESTIONS),
        "khmer_review_criteria_count": len(KHMER_REVIEW_CRITERIA),
        "khmer_issue_flag_count": len(KHMER_ISSUE_FLAGS),
        "likert_scale": LIKERT_SCALE_LABELS,
        "expert_relevance_scale": EXPERT_RELEVANCE_SCALE,
        "sections": [
            {
                "section_code": s["section_code"],
                "construct_code": s["construct_code"],
                "title_en": s["title_en"],
                "title_km": s["title_km"],
                "description_en": s["description_en"],
                "description_km": s["description_km"],
                "questions": [
                    {"item_code": q["item_code"], "text_en": q["text_en"], "text_km": q["text_km"]}
                    for q in s["questions"]
                ],
            }
            for s in QUESTIONNAIRE_SECTIONS
        ],
        "open_feedback_questions": [
            {"code": fb["code"], "prompt_en": fb["prompt_en"], "prompt_km": fb["prompt_km"]}
            for fb in OPEN_FEEDBACK_QUESTIONS
        ],
        "khmer_review_criteria": KHMER_REVIEW_CRITERIA,
        "khmer_issue_flags": KHMER_ISSUE_FLAGS,
        "variable_dictionary": build_variable_dictionary(),
        "review_matrix": build_questionnaire_review_matrix(),
    }
