# Transfer across cities

Random holdout AUC reached 0.8395 with city (interval 0.7915–0.8827, Brier 0.1188, accuracy 85.8%). Without city AUC fell to 0.5586 (0.489–0.6232). The constant prior scored 0.5 AUC. Permuting location reduced AUC by about 0.379.

|Omitted city|Positive / total|AUC with city|
|---|---:|---:|
|Battambang|226 / 263|0.4214|
|Phnom Penh|492 / 679|0.4182|
|Siem Reap|29 / 331|0.4117|
|Sihanoukville|231 / 242|0.5100|

Pooled out-of-city AUC was 0.246 with city and 0.200 without. Each omitted location is unseen during fitting. Training prevalence changes sharply as a city leaves the sample. Scores from different fits may reverse order across cities. The individual results also show little discrimination. Keep profitability inference disabled and validate on independently collected geographic and temporal cohorts.

[Release report and replication evidence](../../reports/v6_5/implementation_report.md)
