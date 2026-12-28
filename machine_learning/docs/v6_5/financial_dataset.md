# Financial evidence and missingness

The July–October 2024 ISBS sample contains 1,759 enterprises across four cities. Of these, 1,448 have at least one usable nonnegative monetary field. The extract preserves interview linkage via hashed identifiers. Counts overlap.

|Variable|Measure|Available|
|---|---|---:|
|d4|Sales|1277|
|n2a|Labor|1145|
|n2c|Electricity|1057|
|CMBn2a|Materials|10|
|CMBn2b|Resale purchases|694|
|n7a|Reported result magnitude|591|

Keep the loss indicator separate. Missing amounts stay missing. The local ISBS Implementation Report specifies KHR, yet raw median revenue ranges from 4,000 in Battambang to 1,500,000 in Phnom Penh, 800,000 in Siem Reap and 2,000,000 in Sihanoukville. Verify units with source documentation and field staff before comparing levels. No automatic rescaling was applied.

Use datasets/processed/v6_5/financial_statistics.csv for unweighted city, activity and month summaries. The 25 observed groups cannot establish opening capital. Before and after extraction there are 12 simulated templates and zero verified startup estimates. The wider taxonomy leaves 103 entries without cost templates.

[Release report and replication evidence](../../reports/v6_5/implementation_report.md)
