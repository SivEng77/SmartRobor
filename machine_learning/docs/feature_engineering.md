# Feature definitions

| Set | Inputs | Interpretation |
|---|---|---|
| A | city | Known-location baseline |
| B | a41a1, b10, age, b1 | Broad activity, current owner experience, age and owner count |
| C | B plus city | Geographic increment |
| D | C plus ir4, k11e, d10, l2 | Written records, digital receipts, operating hours and family workers |
| E | a41a1 | Planned activity proxy only |
| F | D without city | Operational ablation |

Age is 2024 minus b3 for years between 1900 and 2024. Experience at interview cannot stand in for experience at launch. Set E uses a category that could be planned, but its observed value was recorded after launch. No verified launch cohort exists. The three activity codes do not resolve the 12 recommendation categories.

Current financial practices may follow profit. d10 has 634 unknowns in the raw survey and k11e has 778 native blanks. Skip patterns may encode interview context. Inspect missingness alongside importance. Exclude realized monetary variables, identifiers, survey weights and location proxies outside the declared sets. POI counts and census indicators remain descriptive.