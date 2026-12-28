# Before and after · V5.1

| Exact Battambang prompt | V5 | V5.1 |
|---|---|---|
| Amount and currency | USD 5,000 | USD 5,000 |
| Geographic scope | Province plus inferred district | Province only |
| User-requested count | Form default 5 | 3 |
| Intent | Recommendation only | Recommendation with risk assessment |
| Fresh chat | Asked for five inputs, no engine call | Three preliminary options plus site questions |
| After a failed company lookup | Old query retained and one empty table | Directory query cleared and zero empty tables |
| Competition | No output | Provincial mapped features separate from broader registrations |
| Company search with no results | Table headers | No-match message |
| Model output | Generic advice could accompany a clarification | Financial values and business names are computed or retrieved in Python |

## Simulated budget screen

| Business | Required USD | Left USD | Monthly fixed USD | Monthly break-even sales USD |
|---|---:|---:|---:|---:|
| Fast food | 3,230 | 1,770 | 510 | 1,020 |
| Clothing shop | 3,260 | 1,740 | 420 | 1,050 |
| Coffee shop | 3,780 | 1,220 | 560 | 1,018.18 |

The screen ranks budget headroom under the stated default assumptions. Its suitability scores do not establish demand, business success or expected profit. A different reserve or site may change eligibility and order. See [desktop](after_1440.json) and [mobile](after_390.json) traces for the precise values, per-option risks and source records. The [diagnosis](bug_analysis.md) explains why the earlier table persisted.