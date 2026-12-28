# Evidence retrieval

Run python -m src.v6_5.knowledge. The independent E5 matrix represents 211 documents with 384 dimensions. Metadata filtering, expansion and deduplication support search. Directory SQL can include companies without coordinates. Rebuild the matrix when the source or ordering changes.

Eight queries across five modes yielded median milliseconds and total returned hits of keyword 4.13 / 39, BM25 4.19 / 39, vector 18.83 / 36, hybrid 18.05 / 39 and rerank 18.11 / 39. See retrieval_evaluation.csv for actual modes and IDs. Counts measure availability. Pool results per query, blind mode labels, collect independent relevance judgments and adjudicate disagreements before computing precision, recall or nDCG.

[Release report and replication evidence](../../reports/v6_5/implementation_report.md)
