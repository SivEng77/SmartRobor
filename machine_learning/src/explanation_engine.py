from typing import Protocol


class NarrativeProvider(Protocol):
    """Optional Gemini adapter receives text only. Its output is supplemental."""

    def describe(self, summary: str, language: str) -> str: ...


def explain(km: bool, f: dict, m: dict, preferred: bool) -> dict:
    amount = f["remaining_available_budget"]
    count = m["nearby_competitors"]
    r = m["radius_m"]
    reasons = (
        [
            f"នៅសល់ {amount:,.2f} USD បន្ទាប់ពីបម្រុងទុន។",
            f"មានកំណត់ត្រាគូប្រកួត {count} ក្នុងរង្វង់ {r} ម៉ែត្រ។",
        ]
        if km
        else [
            f"USD {amount:,.2f} remains after startup and working capital.",
            f"{count} competitors recorded within {r} m.",
        ]
    )
    if preferred:
        reasons.append("ត្រូវនឹងចំណូលចិត្តរបស់អ្នក។" if km else "Matches a preferred category.")
    return dict(
        reasons=reasons,
        limitations=[
            "ថ្លៃចំណាយជាទិន្នន័យសន្មត។ ទិន្នន័យទីតាំងអាចមិនពេញលេញ។ មិនអាចវាយតម្លៃតម្រូវការ ឬគោលដៅចំណូលបានទេ។"
        ]
        if km
        else [
            "Simulated costs assume zero deposit. Map coverage is uncertain. Demand and income compatibility are unknown."
        ],
        recommended_actions=["ផ្ទៀងផ្ទាត់ថ្លៃជួល រាប់អតិថិជន និងពិនិត្យគូប្រកួតនៅទីតាំងផ្ទាល់។"]
        if km
        else [
            "Check rent and deposits, count customers and verify competitors on site."
        ],
    )
