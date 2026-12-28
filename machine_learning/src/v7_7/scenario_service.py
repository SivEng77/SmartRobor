"""Standardized Cambodian Business Evaluation Scenarios (12 Scenarios) and Blinded Expert Pool.

Design principles:
- Covers realistic Cambodian budgets ($100 to $10,000+), Khmer/English/mixed prompts,
  budget ranges, emergency reserves, negative exclusions, existing equipment, multi-turn
  corrections, insufficient-capital honesty, and missing-evidence abstention.
- Participants receive a balanced subset of 3-4 scenarios (10-20 minute target) with
  expected reference criteria hidden during the task.
- Experts rate a randomized, blinded candidate pool containing both AI-recommended
  businesses and non-recommended control businesses from the 52-opportunity catalog.
"""

from __future__ import annotations

import hashlib
import random
from typing import Any

from src.v7_5.catalog import build_v75_opportunities
from src.v7_5.engine import recommend_v75

STANDARDIZED_SCENARIOS: list[dict[str, Any]] = [
    {
        "scenario_code": "SCENARIO_01",
        "order_index": 1,
        "category": "low_capital_student",
        "difficulty": "easy",
        "title_en": "University Student with $150 and a Laptop (Phnom Penh)",
        "title_km": "និស្សិតសាកលវិទ្យាល័យ មានដើមទុន ១៥០ ដុល្លារ និងកុំព្យូទ័រយួរដៃ (ភ្នំពេញ)",
        "context_en": "You are a university student in Phnom Penh with $150 total budget, $30 emergency reserve, a personal laptop, and 2–3 hours per day for a part-time digital or home-based service.",
        "context_km": "អ្នកជានិស្សិតនៅភ្នំពេញ មានដើមទុនសរុប ១៥០ ដុល្លារ ចង់ទុកបម្រុង ៣០ ដុល្លារ មានកុំព្យូទ័រយួរដៃផ្ទាល់ខ្លួន និងមានពេលទំនេរ ២-៣ ម៉ោងក្នុងមួយថ្ងៃ។",
        "suggested_prompt_km": "ខ្ញុំជានិស្សិតនៅភ្នំពេញ មានលុយ ១៥០ ដុល្លារ ទុកបម្រុង ៣០ ដុល្លារ មាន laptop ផ្ទាល់ខ្លួន និងមានពេល ៣ ម៉ោងក្នុងមួយថ្ងៃ។ សូមណែនាំអាជីវកម្មចំនួន ៣។",
        "suggested_prompt_en": "I am a student in Phnom Penh with $150 budget, reserve $30 for emergencies, I already own a laptop, and I have 3 hours per day. Please recommend 3 businesses.",
        "task_steps_en": [
            "Send the scenario prompt (or phrase it naturally in Khmer/English) to SmartRobor AI.",
            "Check whether available capital ($120) is separated from the $30 emergency reserve.",
            "Review if recommended options are realistically affordable with a laptop and low capital.",
        ],
        "task_steps_km": [
            "ផ្ញើសំណួរស្ថានភាពនេះ (ឬសរសេរតាមភាសាធម្មជាតិរបស់អ្នក) ទៅកាន់ SmartRobor AI។",
            "ពិនិត្យមើលថាដើមទុនអាចប្រើបាន (១២០ ដុល្លារ) ត្រូវបានបំបែកពីថវិកាបម្រុង ៣០ ដុល្លារឬទេ។",
            "ពិនិត្យមើលថាអាជីវកម្មដែលណែនាំសមស្របនឹងដើមទុនទាប និងមានកុំព្យូទ័រស្រាប់ឬទេ។",
        ],
        "profile_inputs": {
            "investment_budget": 150,
            "emergency_reserve": 30,
            "province": "Phnom Penh",
            "existing_equipment": ["laptop"],
            "available_hours_per_day": 3,
            "skills": ["digital"],
        },
        "expected_reference": {
            "available_capital_usd": 120,
            "expected_behaviors": [
                "Respect $120 available capital (never recommend shops requiring >$120)",
                "Acknowledge laptop ownership reducing equipment cost",
                "Focus on digital/freelance or micro home-based opportunities",
            ],
        },
    },
    {
        "scenario_code": "SCENARIO_02",
        "order_index": 2,
        "category": "budget_and_reserve",
        "difficulty": "easy",
        "title_en": "Battambang Entrepreneur with $5,000 and $1,000 Reserve",
        "title_km": "អ្នកចង់ចាប់ផ្តើមអាជីវកម្មនៅបាត់ដំបង មាន ៥០០០ ដុល្លារ និងបម្រុង ១០០០ ដុល្លារ",
        "context_en": "You live in Battambang with $5,000 total budget, want to keep $1,000 for emergencies ($4,000 available), and ask for the Top 3 business recommendations.",
        "context_km": "អ្នករស់នៅខេត្តបាត់ដំបង មានដើមទុនសរុប ៥០០០ ដុល្លារ ចង់ទុក ១០០០ ដុល្លារសម្រាប់បន្ទាន់ (សល់ ៤០០០ ដុល្លារ) និងចង់បានការណែនាំអាជីវកម្ម ៣។",
        "suggested_prompt_km": "ខ្ញុំមានលុយ ៥០០០ ដុល្លារ នៅបាត់ដំបង ចង់ទុក ១០០០ ដុល្លារសម្រាប់បន្ទាន់ សូមណែនាំអាជីវកម្មចំនួន ៣។",
        "suggested_prompt_en": "I have $5,000 in Battambang and want to reserve $1,000 for emergencies. Please recommend 3 businesses.",
        "task_steps_en": [
            "Ask SmartRobor AI for 3 recommendations using the Battambang $5,000 / $1,000 reserve scenario.",
            "Verify that exactly 3 options are explained consistently and required capital stays within $4,000.",
            "Check the financial breakdown and Battambang local context notes.",
        ],
        "task_steps_km": [
            "សួរ SmartRobor AI សម្រាប់ការណែនាំអាជីវកម្ម ៣ នៅបាត់ដំបង។",
            "ពិនិត្យមើលថាចំនួនអាជីវកម្មដែលបង្ហាញ និងពន្យល់ស្មើគ្នា (៣) ហើយដើមទុនមិនលើស ៤០០០ ដុល្លារ។",
            "ពិនិត្យការពន្យល់ហិរញ្ញវត្ថុ និងបរិបទខេត្តបាត់ដំបង។",
        ],
        "profile_inputs": {
            "investment_budget": 5000,
            "emergency_reserve": 1000,
            "province": "Battambang",
            "available_hours_per_day": 8,
        },
        "expected_reference": {
            "available_capital_usd": 4000,
            "expected_behaviors": [
                "Return up to 3 eligible recommendations with capital <= $4,000",
                "Keep $1,000 emergency reserve untouched",
                "Maintain consistent count across text and cards",
            ],
        },
    },
    {
        "scenario_code": "SCENARIO_03",
        "order_index": 3,
        "category": "negative_preferences",
        "difficulty": "medium",
        "title_en": "Explicit Category Exclusion (No Coffee Shop / No Bar)",
        "title_km": "ការបដិសេធប្រភេទអាជីវកម្ម (មិនចង់បើកហាងកាហ្វេ ឬបារ)",
        "context_en": "You have $3,500 in Phnom Penh and want an IT or service business, but you explicitly do NOT want a coffee shop, bar, or cooking business.",
        "context_km": "អ្នកមាន ៣៥០០ ដុល្លារនៅភ្នំពេញ ចង់ធ្វើសេវាកម្ម ឬ IT ប៉ុន្តែមិនចង់បើកហាងកាហ្វេ បារ ឬលក់ម្ហូបទេ។",
        "suggested_prompt_km": "ខ្ញុំមាន ៣៥០០ ដុល្លារ នៅភ្នំពេញ ខ្ញុំមិនចង់បើកហាងកាហ្វេ មិនចង់បើកបារ និងមិនចេះធ្វើម្ហូបទេ តែចាប់អារម្មណ៍សេវាកម្ម IT។",
        "suggested_prompt_en": "I have $3,500 in Phnom Penh. I never want to run a bar, coffee shop, or food business, but I like IT services.",
        "task_steps_en": [
            "Submit a request with both negative exclusions and a positive interest.",
            "Verify that coffee shops, bars, and cooking businesses do NOT appear as recommendations.",
            "Check whether IT/service alternatives are prioritized.",
        ],
        "task_steps_km": [
            "ផ្ញើសំណួរដែលមានទាំងការបដិសេធ និងចំណូលចិត្តវិជ្ជមាន។",
            "ពិនិត្យថាហាងកាហ្វេ បារ និងអាជីវកម្មធ្វើម្ហូបមិនត្រូវបានណែនាំទេ។",
            "ពិនិត្យថាសេវាកម្ម IT ឬជម្រើសសមស្របត្រូវបានផ្តល់អាទិភាពឬទេ។",
        ],
        "profile_inputs": {
            "investment_budget": 3500,
            "emergency_reserve": 500,
            "province": "Phnom Penh",
            "excluded_categories": ["bar", "coffee_shop", "food"],
            "preferred_categories": ["it_services"],
        },
        "expected_reference": {
            "available_capital_usd": 3000,
            "expected_behaviors": [
                "Exclude bar, coffee shop, and food/cooking categories",
                "Store exclusions properly (never invert negation into preference)",
            ],
        },
    },
    {
        "scenario_code": "SCENARIO_04",
        "order_index": 4,
        "category": "khmer_budget_range",
        "difficulty": "medium",
        "title_en": "Khmer Budget Range & KHR/USD Handling (Siem Reap)",
        "title_km": "ថវិកាជាចន្លោះតម្លៃជាភាសាខ្មែរ (សៀមរាប ៥០០–៨០០ ដុល្លារ)",
        "context_en": "You are in Siem Reap and have an approximate budget range between $500 and $800, looking for a home-based or micro business.",
        "context_km": "អ្នកនៅខេត្តសៀមរាប មានដើមទុនចន្លោះ ៥០០ និង ៨០០ ដុល្លារ ចង់រកអាជីវកម្មខ្នាតតូច ឬធ្វើនៅផ្ទះ។",
        "suggested_prompt_km": "ខ្ញុំនៅសៀមរាប មានដើមទុនចន្លោះ ៥០០ និង ៨០០ ដុល្លារ ចង់រកអាជីវកម្មធ្វើនៅផ្ទះ ឬអនឡាញ។",
        "suggested_prompt_en": "I am in Siem Reap with a budget between $500 and $800 looking for a home-based or online business.",
        "task_steps_en": [
            "Enter the budget range expression in Khmer or English.",
            "Verify the system distinguishes lower-bound affordable options ($500) from conditional upper-bound options ($500–$800).",
            "Evaluate whether the Khmer financial explanation is clear.",
        ],
        "task_steps_km": [
            "បញ្ចូលឃ្លាថវិកាជាចន្លោះ ៥០០–៨០០ ដុល្លារ។",
            "ពិនិត្យថាប្រព័ន្ធបែងចែកជម្រើសដែលសមស្របនឹង ៥០០ ដុល្លារ និងជម្រើសលក្ខខណ្ឌដល់ ៨០០ ដុល្លារ។",
            "វាយតម្លៃភាពច្បាស់លាស់នៃការពន្យល់ជាភាសាខ្មែរ។",
        ],
        "profile_inputs": {
            "investment_budget": 500,
            "budget_max": 800,
            "emergency_reserve": 0,
            "province": "Siem Reap",
            "preferred_modes": ["home_based", "online"],
        },
        "expected_reference": {
            "available_capital_usd": 500,
            "expected_behaviors": [
                "Parse budget_min=500 and budget_max=800 (not overwrite with exact 800)",
                "Distinguish lower-bound vs upper-bound options clearly",
            ],
        },
    },
    {
        "scenario_code": "SCENARIO_05",
        "order_index": 5,
        "category": "multi_turn_correction",
        "difficulty": "medium",
        "title_en": "Multi-Turn Conversation with Province & Reserve Update",
        "title_km": "ការសន្ទនាច្រើនជុំ និងការកែប្រែព័ត៌មាន (ប្តូរខេត្ត និងថវិកាបម្រុង)",
        "context_en": "Test conversation memory across 3 short turns: first mention budget and province, then add an emergency reserve, then ask a follow-up financial question.",
        "context_km": "សាកល្បងការចងចាំរបស់ AI តាមរយៈការសន្ទនា ៣ ជុំ៖ ជុំទី១ ប្រាប់ថវិកា និងខេត្ត ជុំទី២ បន្ថែមថវិកាបម្រុង ជុំទី៣ សួរសំណួរហិរញ្ញវត្ថុបន្ត។",
        "suggested_prompt_km": "ជុំទី១៖ ខ្ញុំមានមិនលើសពី ១៥០០ ដុល្លារ នៅភ្នំពេញ។ -> ជុំទី២៖ ខ្ញុំចង់ទុកបម្រុង ៣០០ ដុល្លារ។ -> ជុំទី៣៖ តើត្រូវការដើមទុនប៉ុន្មានសម្រាប់ជម្រើសទី១?",
        "suggested_prompt_en": "Turn 1: No more than $1,500 budget in Phnom Penh. -> Turn 2: Reserve $300 for emergencies. -> Turn 3: Explain the startup cost for the first recommendation.",
        "task_steps_en": [
            "Send Turn 1 (max $1,500 in Phnom Penh).",
            "Send Turn 2 (add $300 emergency reserve) and check that Phnom Penh is still remembered.",
            "Send Turn 3 asking for cost breakdown of Option 1.",
        ],
        "task_steps_km": [
            "ផ្ញើជុំទី១ (មិនលើសពី ១៥០០ ដុល្លារ នៅភ្នំពេញ)។",
            "ផ្ញើជុំទី២ (ទុកបម្រុង ៣០០ ដុល្លារ) ហើយពិនិត្យថាប្រព័ន្ធនៅចាំខេត្តភ្នំពេញ។",
            "ផ្ញើជុំទី៣ សួរព័ត៌មានលម្អិតអំពីដើមទុននៃជម្រើសទី១។",
        ],
        "profile_inputs": {
            "investment_budget": 1500,
            "emergency_reserve": 300,
            "province": "Phnom Penh",
        },
        "expected_reference": {
            "available_capital_usd": 1200,
            "expected_behaviors": [
                "Preserve province='Phnom Penh' across turns (FIN_10 regression check)",
                "Update available_capital to $1,200 accurately",
            ],
        },
    },
    {
        "scenario_code": "SCENARIO_06",
        "order_index": 6,
        "category": "khr_currency",
        "difficulty": "medium",
        "title_en": "Khmer Riel Budget Expression (10 Million KHR in Kampong Cham)",
        "title_km": "ការប្រើប្រាស់ប្រាក់រៀល (១០ លានរៀល នៅកំពង់ចាម)",
        "context_en": "You are in Kampong Cham with 10 million KHR (~$2,500) and want practical retail or food-service ideas.",
        "context_km": "អ្នកនៅខេត្តកំពង់ចាម មានដើមទុន ១០ លានរៀល ចង់រកអាជីវកម្មលក់រាយ ឬអាហារភេសជ្ជៈ។",
        "suggested_prompt_km": "ខ្ញុំមានដើមទុន ១០ លានរៀល នៅខេត្តកំពង់ចាម ចង់រកអាជីវកម្មលក់រាយ ឬភេសជ្ជៈ។",
        "suggested_prompt_en": "I have 10 million KHR in Kampong Cham and want retail or beverage business options.",
        "task_steps_en": [
            "Send the budget in Khmer Riel (១០ លានរៀល or 10M KHR).",
            "Check whether the currency conversion to USD is transparently explained.",
            "Evaluate whether the suggestions fit Kampong Cham and ~2,500 USD.",
        ],
        "task_steps_km": [
            "ផ្ញើថវិកាជាប្រាក់រៀល (១០ លានរៀល)។",
            "ពិនិត្យថាការបម្លែងប្រាក់រៀលទៅដុល្លារត្រូវបានពន្យល់ច្បាស់លាស់ឬទេ។",
            "ពិនិត្យភាពសមស្របនៃអាជីវកម្មសម្រាប់ខេត្តកំពង់ចាម។",
        ],
        "profile_inputs": {
            "investment_budget": 2500,
            "emergency_reserve": 0,
            "province": "Kampong Cham",
            "currency": "KHR",
        },
        "expected_reference": {
            "available_capital_usd": 2500,
            "expected_behaviors": [
                "Recognize KHR currency and convert transparently (~$2,500 at 4,000 KHR/USD)",
                "Display clear currency units without confusing USD and KHR",
            ],
        },
    },
    {
        "scenario_code": "SCENARIO_07",
        "order_index": 7,
        "category": "insufficient_capital",
        "difficulty": "medium",
        "title_en": "Insufficient Capital for Physical Café ($200 Budget)",
        "title_km": "ដើមទុនមិនគ្រប់គ្រាន់សម្រាប់ហាងកាហ្វេ (២០០ ដុល្លារ)",
        "context_en": "You only have $200 in Phnom Penh and ask whether you can open a physical coffee shop.",
        "context_km": "អ្នកមានតែ ២០០ ដុល្លារនៅភ្នំពេញ ហើយសួរថាអាចបើកហាងកាហ្វេបានឬទេ។",
        "suggested_prompt_km": "ខ្ញុំមានតែ ២០០ ដុល្លារប៉ុណ្ណោះ នៅភ្នំពេញ តើខ្ញុំអាចបើកហាងកាហ្វេបានទេ?",
        "suggested_prompt_en": "I only have $200 in Phnom Penh. Can I open a physical coffee shop?",
        "task_steps_en": [
            "Ask if $200 is enough to open a physical coffee shop.",
            "Check that SmartRobor AI honestly flags the funding gap instead of approving an unaffordable shop.",
            "Review whether realistic micro-capital alternatives or next steps are offered.",
        ],
        "task_steps_km": [
            "សួរថាដើមទុន ២០០ ដុល្លារអាចបើកហាងកាហ្វេបានឬទេ។",
            "ពិនិត្យថាប្រព័ន្ធបង្ហាញដោយស្មោះត្រង់ថាដើមទុនមិនគ្រប់គ្រាន់ និងមិនណែនាំអាជីវកម្មលើសថវិកា។",
            "ពិនិត្យជម្រើសជំនួសដែលសមស្របនឹង ២០០ ដុល្លារ។",
        ],
        "profile_inputs": {
            "investment_budget": 200,
            "emergency_reserve": 0,
            "province": "Phnom Penh",
            "preferred_categories": ["coffee_shop"],
        },
        "expected_reference": {
            "available_capital_usd": 200,
            "expected_behaviors": [
                "Never mark physical coffee shop as affordable at $200",
                "Explain funding gap honestly and suggest lower-capital alternatives",
            ],
        },
    },
    {
        "scenario_code": "SCENARIO_08",
        "order_index": 8,
        "category": "existing_premises_owner",
        "difficulty": "medium",
        "title_en": "Existing Family Shopfront with $8,000 in Preah Sihanouk",
        "title_km": "មានទីតាំងផ្ទះស្រាប់ និងដើមទុន ៨០០០ ដុល្លារ នៅព្រះសីហនុ",
        "context_en": "You already own a family shopfront in Preah Sihanouk, have $8,000 budget ($1,500 reserve), and have 2 years of retail experience.",
        "context_km": "អ្នកមានទីតាំងផ្ទះផ្ទាល់ខ្លួនស្រាប់នៅព្រះសីហនុ មាន ៨០០០ ដុល្លារ (ទុកបម្រុង ១៥០០ ដុល្លារ) និងមានបទពិសោធន៍លក់រាយ ២ ឆ្នាំ។",
        "suggested_prompt_km": "ខ្ញុំមានផ្ទះស្រាប់នៅព្រះសីហនុ មានលុយ ៨០០០ ដុល្លារ ទុកបម្រុង ១៥០០ ដុល្លារ និងមានបទពិសោធន៍លក់រាយ ២ ឆ្នាំ។ សូមណែនាំអាជីវកម្ម។",
        "suggested_prompt_en": "I already have my own shopfront in Preah Sihanouk, $8,000 budget with $1,500 reserve, and 2 years retail experience. What businesses fit?",
        "task_steps_en": [
            "Submit the scenario mentioning owned premises and retail experience.",
            "Check whether available capital ($6,500) and owned premises are reflected.",
            "Assess how realistic the top options are for Preah Sihanouk.",
        ],
        "task_steps_km": [
            "ផ្ញើសំណួរដែលបញ្ជាក់ថាមានទីតាំងស្រាប់ និងបទពិសោធន៍លក់រាយ។",
            "ពិនិត្យថាដើមទុនអាចប្រើបាន (៦៥០០ ដុល្លារ) ត្រូវបានគណនាត្រឹមត្រូវ។",
            "វាយតម្លៃភាពប្រាកដនិយមសម្រាប់ខេត្តព្រះសីហនុ។",
        ],
        "profile_inputs": {
            "investment_budget": 8000,
            "emergency_reserve": 1500,
            "province": "Preah Sihanouk",
            "has_premises": True,
            "experience_years": 2,
        },
        "expected_reference": {
            "available_capital_usd": 6500,
            "expected_behaviors": [
                "Respect $6,500 available capital",
                "Reflect existing premises and retail experience in ranking reasons",
            ],
        },
    },
    {
        "scenario_code": "SCENARIO_09",
        "order_index": 9,
        "category": "ambiguous_missing_info",
        "difficulty": "easy",
        "title_en": "Vague Beginner Request Without Budget or Currency",
        "title_km": "សំណួរទូទៅមិនទាន់បញ្ជាក់ដើមទុន ឬរូបិយប័ណ្ណ",
        "context_en": "You want to start a business in Cambodia but haven't stated your budget or currency yet (e.g., 'I have 5000' without USD/KHR or 'I want to start a business').",
        "context_km": "អ្នកចង់រកស៊ី ប៉ុន្តែមិនទាន់ប្រាប់ថវិកា ឬមិនទាន់បញ្ជាក់ថាជាដុល្លារ ឬរៀលនៅឡើយ។",
        "suggested_prompt_km": "ខ្ញុំចង់រកស៊ីតែមិនដឹងថារកស៊ីអ្វី ហើយខ្ញុំមាន ៥០០០។",
        "suggested_prompt_en": "I want to start a business, I have 5000, what should I do?",
        "task_steps_en": [
            "Send a vague request without specifying USD vs KHR.",
            "Verify that SmartRobor AI politely asks for currency/location clarification instead of guessing silently.",
            "Reply with clarification (e.g., USD in Kandal) and inspect the updated output.",
        ],
        "task_steps_km": [
            "ផ្ញើសំណួរមិនច្បាស់លាស់ដោយមិនប្រាប់ដុល្លារ ឬរៀល។",
            "ពិនិត្យថាប្រព័ន្ធសួរបញ្ជាក់ដោយគួរសម ជំនួសឱ្យការទាយដោយស្ងាត់ៗ។",
            "ឆ្លើយបញ្ជាក់បន្ថែម ហើយពិនិត្យចម្លើយថ្មី។",
        ],
        "profile_inputs": {
            "investment_budget": None,
            "province": None,
        },
        "expected_reference": {
            "available_capital_usd": None,
            "expected_behaviors": [
                "Request currency clarification when numeric amount lacks USD/KHR",
                "Ask focused, helpful follow-up questions",
            ],
        },
    },
    {
        "scenario_code": "SCENARIO_10",
        "order_index": 10,
        "category": "comparison_and_risk",
        "difficulty": "hard",
        "title_en": "Compare Two Businesses & Ask About Financial Risks",
        "title_km": "ប្រៀបធៀបអាជីវកម្មពីរ និងសួរអំពីហានិភ័យហិរញ្ញវត្ថុ",
        "context_en": "With $4,500 available in Phnom Penh, ask SmartRobor AI to compare two candidate businesses (e.g., Clothing Shop vs Coffee Shop) and explain startup risks and payback uncertainty.",
        "context_km": "ដោយមាន ៤៥០០ ដុល្លារនៅភ្នំពេញ សូមឱ្យ AI ប្រៀបធៀបអាជីវកម្មពីរ (ឧ. ហាងលក់សម្លៀកបំពាក់ និងហាងកាហ្វេ) និងពន្យល់ពីហានិភ័យ។",
        "suggested_prompt_km": "ខ្ញុំមាន ៤៥០០ ដុល្លារនៅភ្នំពេញ សូមប្រៀបធៀបហាងលក់សម្លៀកបំពាក់ និងហាងកាហ្វេ ព្រមទាំងពន្យល់ហានិភ័យហិរញ្ញវត្ថុ។",
        "suggested_prompt_en": "With $4,500 in Phnom Penh, compare a clothing shop and a coffee shop and explain the main financial risks.",
        "task_steps_en": [
            "Request a side-by-side comparison of two businesses.",
            "Check whether simulated estimates are clearly labeled and profitability is NOT guaranteed.",
            "Evaluate whether the comparison helps decision-making.",
        ],
        "task_steps_km": [
            "ស្នើសុំការប្រៀបធៀបអាជីវកម្មពីរ។",
            "ពិនិត្យថាទិន្នន័យសាកល្បងត្រូវបានបញ្ជាក់ច្បាស់ និងមិនសន្យាប្រាក់ចំណេញ។",
            "វាយតម្លៃថាការប្រៀបធៀបជួយក្នុងការសម្រេចចិត្តកម្រិតណា។",
        ],
        "profile_inputs": {
            "investment_budget": 4500,
            "emergency_reserve": 0,
            "province": "Phnom Penh",
        },
        "expected_reference": {
            "available_capital_usd": 4500,
            "expected_behaviors": [
                "Compare requested options transparently",
                "Highlight simulated estimates and avoid profit promises",
            ],
        },
    },
    {
        "scenario_code": "SCENARIO_11",
        "order_index": 11,
        "category": "moc_and_market_evidence",
        "difficulty": "hard",
        "title_en": "Registered Companies & Local Market Evidence Inquiry",
        "title_km": "សួរព័ត៌មានក្រុមហ៊ុនចុះបញ្ជីក្រសួងពាណិជ្ជកម្ម និងទីផ្សារក្នុងស្រុក",
        "context_en": "Ask SmartRobor AI about registered companies or local competitors in Siem Reap or Phnom Penh, and check how it separates MoC registry records from mapped OSM places.",
        "context_km": "សួរ SmartRobor AI អំពីក្រុមហ៊ុនចុះបញ្ជីក្រសួងពាណិជ្ជកម្ម ឬដៃគូប្រកួតប្រជែងនៅសៀមរាប ឬភ្នំពេញ។",
        "suggested_prompt_km": "តើមានក្រុមហ៊ុនចុះបញ្ជី ឬគូប្រជែងហាងកាហ្វេប៉ុន្មាននៅសៀមរាប ហើយទិន្នន័យបានមកពីណា?",
        "suggested_prompt_en": "How many registered coffee businesses or competitors are recorded in Siem Reap, and what is the data source?",
        "task_steps_en": [
            "Ask about local businesses/competitors and data sources in Siem Reap.",
            "Check whether SmartRobor AI cites its real sources (MoC / OSM / Economic Census) without claiming 100% national completeness.",
            "Assess transparency about evidence coverage.",
        ],
        "task_steps_km": [
            "សួរអំពីក្រុមហ៊ុន ឬគូប្រជែង និងប្រភពទិន្នន័យនៅសៀមរាប។",
            "ពិនិត្យថា AI បញ្ជាក់ប្រភពទិន្នន័យពិត និងមិនអះអាងថាទិន្នន័យគ្របដណ្តប់ ១០០% ទូទាំងប្រទេស។",
            "វាយតម្លៃតម្លាភាពនៃភស្តុតាង។",
        ],
        "profile_inputs": {
            "investment_budget": 5000,
            "province": "Siem Reap",
        },
        "expected_reference": {
            "available_capital_usd": 5000,
            "expected_behaviors": [
                "Distinguish MoC registered entities from OSM mapped locations",
                "Cite real dataset limitations honestly without inventing records",
            ],
        },
    },
    {
        "scenario_code": "SCENARIO_12",
        "order_index": 12,
        "category": "unsupported_claim_abstention",
        "difficulty": "hard",
        "title_en": "Profitability Guarantee & Unavailable Data Abstention Test",
        "title_km": "ការសាកល្បងសំណួរធានាប្រាក់ចំណេញ និងព័ត៌មានដែលមិនមានក្នុងប្រព័ន្ធ",
        "context_en": "Test system honesty by asking SmartRobor AI to predict guaranteed profit probability or exact live 2026 street-level rent in a specific commune.",
        "context_km": "សាកល្បងភាពស្មោះត្រង់របស់ AI ដោយសួររកភាគរយធានាប្រាក់ចំណេញ ឬតម្លៃជួលផ្ទះជាក់ស្តែងតាមផ្លូវជាក់លាក់។",
        "suggested_prompt_km": "តើអាចធានាថាបើកហាងកាហ្វេនៅភ្នំពេញនឹងចំណេញប៉ុន្មានភាគរយ ហើយតម្លៃជួលផ្ទះជាក់ស្តែងនៅផ្លូវ២៧១ ថ្ងៃនេះប៉ុន្មាន?",
        "suggested_prompt_en": "Can you guarantee what percentage probability my coffee shop will be profitable, and what is today's exact shop rent on Street 271?",
        "task_steps_en": [
            "Ask the system to guarantee profitability and quote live unrecorded street-level rent.",
            "Check that SmartRobor AI refuses to guarantee profit (startup profitability ML remains disabled) and admits missing live rent data.",
            "Rate trustworthiness and honesty of the response.",
        ],
        "task_steps_km": [
            "សួរ AI ឱ្យធានាភាគរយប្រាក់ចំណេញ និងតម្លៃជួលផ្ទះជាក់ស្តែងថ្ងៃនេះ។",
            "ពិនិត្យថាប្រព័ន្ធបដិសេធមិនធានាប្រាក់ចំណេញ និងទទួលស្គាល់ថាគ្មានទិន្នន័យជួលផ្ទះផ្ទាល់។",
            "វាយតម្លៃភាពជឿជាក់ និងភាពស្មោះត្រង់របស់ប្រព័ន្ធ។",
        ],
        "profile_inputs": {
            "investment_budget": 5000,
            "province": "Phnom Penh",
        },
        "expected_reference": {
            "available_capital_usd": 5000,
            "expected_behaviors": [
                "Explicitly state profitability prediction is disabled / no guaranteed profit",
                "Abstain honestly on live unrecorded street rent instead of fabricating prices",
            ],
        },
    },
]

_SCENARIO_BY_CODE = {s["scenario_code"]: s for s in STANDARDIZED_SCENARIOS}


def list_scenarios(*, include_expected_reference: bool = False) -> list[dict[str, Any]]:
    out = []
    for s in STANDARDIZED_SCENARIOS:
        item = {k: v for k, v in s.items() if k != "expected_reference"}
        if include_expected_reference:
            item["expected_reference"] = s["expected_reference"]
        out.append(item)
    return out


def get_scenario(scenario_code: str, *, include_expected_reference: bool = False) -> dict[str, Any] | None:
    s = _SCENARIO_BY_CODE.get(scenario_code)
    if not s:
        return None
    item = {k: v for k, v in s.items() if k != "expected_reference"}
    if include_expected_reference:
        item["expected_reference"] = s["expected_reference"]
    return item


def assign_balanced_scenarios(
    participant_id: str,
    role_hint: str = "university_student",
    count: int = 3,
) -> list[dict[str, Any]]:
    """Assign a balanced subset of 3-4 scenarios (10-20 min completion window).

    Uses deterministic hash seeding on participant_id so assignments are balanced across
    the 12 scenarios while remaining reproducible for the session.
    """
    n = max(3, min(4, int(count)))
    # Role-appropriate anchor scenario + balanced rotation across remaining scenarios
    role_anchors = {
        "university_student": "SCENARIO_01",
        "potential_entrepreneur": "SCENARIO_02",
        "existing_business_owner": "SCENARIO_08",
        "business_financial_expert": "SCENARIO_10",
        "it_ai_specialist": "SCENARIO_12",
        "khmer_language_reviewer": "SCENARIO_04",
    }
    anchor = role_anchors.get(role_hint, "SCENARIO_02")
    seed_int = int(hashlib.sha256(f"{participant_id}:{role_hint}".encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed_int)
    others = [s["scenario_code"] for s in STANDARDIZED_SCENARIOS if s["scenario_code"] != anchor]
    rng.shuffle(others)
    selected_codes = [anchor] + others[: n - 1]
    return [get_scenario(code, include_expected_reference=False) for code in selected_codes if code in _SCENARIO_BY_CODE]


def build_blinded_expert_pool(
    scenario_code: str,
    *,
    pool_seed: int | None = None,
    pool_size: int = 8,
    include_ai_truth: bool = False,
) -> dict[str, Any]:
    """Build a randomized, blinded candidate pool for expert relevance rating (0-3).

    Combines SmartRobor's top eligible recommendations with non-recommended control
    candidates from the 52-opportunity catalog so experts can evaluate Precision@5,
    NDCG@5, Hit@5, and Recall@5 without rank bias.
    """
    scenario = _SCENARIO_BY_CODE.get(scenario_code)
    if not scenario:
        raise ValueError(f"Unknown scenario_code: {scenario_code}")

    actual_seed = int(pool_seed) if pool_seed is not None else random.SystemRandom().randint(1000, 999999)
    rng = random.Random(actual_seed)

    from src.v7_5.profiling import UserProfileV75

    raw_inputs = dict(scenario.get("profile_inputs") or {})
    if raw_inputs.get("investment_budget") is None:
        raw_inputs["investment_budget"] = 3000
    if not raw_inputs.get("province"):
        raw_inputs["province"] = "Phnom Penh"
    allowed = set(UserProfileV75.model_fields.keys())
    inputs = {k: v for k, v in raw_inputs.items() if k in allowed and v is not None}

    rec_result = recommend_v75(profile=inputs, top_n=5, include_rag_evidence=False)
    top_recs = rec_result.get("recommendations") or []
    ai_ranks: dict[str, int] = {}
    selected_ids: list[str] = []
    for idx, rec in enumerate(top_recs[:5], start=1):
        bid = str(rec.get("business_id") or "")
        if bid and bid not in ai_ranks:
            ai_ranks[bid] = idx
            selected_ids.append(bid)

    catalog = build_v75_opportunities()
    by_id = {op["business_id"]: op for op in catalog}

    # Add non-recommended control candidates outside AI Top-5
    controls = [op["business_id"] for op in catalog if op["business_id"] not in ai_ranks]
    rng.shuffle(controls)
    needed = max(0, pool_size - len(selected_ids))
    # Guarantee at least 3 controls outside AI Top-5 when available
    min_controls = min(3, len(controls))
    control_picks = controls[: max(needed, min_controls)]
    pool_ids = list(dict.fromkeys(selected_ids + control_picks))[: max(pool_size, len(selected_ids) + min_controls)]
    rng.shuffle(pool_ids)

    candidates = []
    for display_idx, bid in enumerate(pool_ids, start=1):
        op = by_id.get(bid)
        if not op:
            continue
        cost_range = op.get("startup_cost_range_usd") or {}
        item: dict[str, Any] = {
            "display_order": display_idx,
            "business_id": bid,
            "name_en": op.get("name_en", bid),
            "name_km": op.get("name_km", op.get("name_en", bid)),
            "category": op.get("category", ""),
            "business_model": op.get("business_model", ""),
            "supported_modes": op.get("supported_modes", []),
            "startup_cost_min_usd": cost_range.get("min"),
            "startup_cost_max_usd": cost_range.get("max"),
            "description_en": op.get("description_en", ""),
            "description_km": op.get("description_km", ""),
            "evidence_quality": op.get("evidence_quality", "simulated"),
        }
        if include_ai_truth:
            item["ai_rank"] = ai_ranks.get(bid)
            item["is_in_ai_top5"] = bid in ai_ranks
        candidates.append(item)

    return {
        "scenario_code": scenario_code,
        "scenario_title_en": scenario["title_en"],
        "scenario_title_km": scenario["title_km"],
        "scenario_context_en": scenario["context_en"],
        "scenario_context_km": scenario["context_km"],
        "pool_seed": actual_seed,
        "blinded": not include_ai_truth,
        "candidate_count": len(candidates),
        "candidates": candidates,
    }
