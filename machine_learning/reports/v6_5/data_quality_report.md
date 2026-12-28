# Quality checks

The survey has 1,759 distinct interviews and no duplicate firm IDs. Across selected financial fields 2,762 negative codes required exclusion. For 21 multiple activity answers the primary sector selects the activity field. Preserve the original survey for review.

The directory contains 30,874 MoC and 18,134 OSM entries. Four province entries and 30,874 coordinate pairs are missing. No supplied coordinate failed range checks. Review 41 possible duplicates manually. There are 126 codes with multiple descriptions and 149 descriptions linked to multiple codes. Neither names nor code labels guarantee entity identity.

Four virtual spatial tables in two database copies could not be read with standard SQLite. The 25 × 342 economic table was accessible. Compare validation.json, version_history.csv and table_audit.csv for exceptions. No byte-size changes were detected in matched baseline files. Equal lengths alone do not prove identity.
