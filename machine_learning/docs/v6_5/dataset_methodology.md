# Lineage and units of analysis

Run scripts.v6_5_financial_analysis.audit_dataset_usage, scripts.v6_5_financial_analysis.extract_financial_observations and scripts.v6_5_financial_analysis.validate_financial_data as Python modules from the repository root. The inventory distinguishes file hashes from logical records. A directory entry, registered activity, enterprise interview and province aggregate have different denominators. Never join firms by province alone.

The audit found 73 persistent files, excluding a transient lock. Seven inputs support the release. Their roles include scenario costs, census context, places, survey fields, retrospective labels, directory search and document retrieval.

- datasets/processed/business_market_analysis_simulated.csv
- datasets/processed/economic_census_clean.csv
- datasets/processed/poi_clean.csv
- datasets/raw/Cambodia-2024-ISBS-full-data.dta
- datasets/v2/analytic.csv
- datasets/v4/directory.sqlite
- datasets/v5/index-v1/records.json

Inspect dataset_audit.csv for file coverage and table_audit.csv for individual tables. Container totals may include index rows. Missing raw values exclude numeric nonresponse codes until field-specific cleaning. Static references provide evidence of use but cannot prove a dynamic path is unreachable.

[Release report and replication evidence](../../reports/v6_5/implementation_report.md)
