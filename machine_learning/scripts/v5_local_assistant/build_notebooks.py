"""Regenerate and execute only the V5 research series."""

import sys, json
from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient

root = Path.cwd()
kernel = "smartrobor-ai-research"
common = """from pathlib import Path
import json,sys
root=next(p for p in [Path.cwd(),*Path.cwd().parents] if (p/'src/v5').is_dir())
sys.path.insert(0,str(root))
assert Path(sys.executable).resolve()==(root/'.venv/Scripts/python.exe').resolve()
import pandas as pd
R=root/'reports/v5'
read=lambda p:json.loads(p.read_bytes())
questions=read(root/'datasets/v5/questions.json')
rows=pd.read_json(R/'responses.jsonl',lines=True)
d=rows[rows['mode']=='D']
probes=pd.DataFrame(read(R/'retrieval.json'))
metrics=read(R/'evaluation.json')
"""
jobs = [
    (
        "v5_environment_audit",
        "Check interpreter and observed hardware",
        "Print the saved audit and compare the kernel path.",
        "print(sys.version,sys.executable);print((R/'hardware_analysis.md').read_text('utf8'))",
        "Available memory varies with background load. Repeat the audit before increasing context.",
    ),
    (
        "knowledge_base_preparation",
        "Inspect coverage by origin",
        "Group records by source and language.",
        """records=pd.DataFrame(read(root/'datasets/v5/index-v1/records.json'))
assert records.id.is_unique
print(records.document_id.nunique(),len(records))
display(pd.crosstab(records.source,records.language))""",
        "Multiple translations share document IDs. Coverage reflects a curated whitelist.",
    ),
    (
        "multilingual_embeddings",
        "Measure cross-language similarity",
        "Encode paired guide queries with the E5 query prefix and compute cosine similarity.",
        """from src.v5.knowledge import embed,MODEL
import numpy as np
if MODEL.exists():
 v=np.array(embed([q['message'] for q in questions if 'reference' in q],'query: '))
 display(pd.DataFrame(v@v.T).round(3))
else: print('Unavailable · E5 weights missing')""",
        "High similarity can occur even across topics. This small matrix cannot establish a retrieval threshold.",
    ),
    (
        "vector_database_indexing",
        "Check index integrity",
        "Recompute the record checksum and compare it with the build manifest.",
        """from src.v5.knowledge import status
print(status())
assert status()['ready']""",
        "This verifies metadata consistency. Query probes separately exercise Qdrant.",
    ),
    (
        "hybrid_information_retrieval",
        "Identify rank changes",
        "Pivot observed target ranks by retrieval mode.",
        "display(probes.pivot(index='question',columns='mode',values='position'))",
        "The guide probes measure lookup under controlled wording. They cannot represent open searches.",
    ),
    (
        "khmer_language_processing",
        "Check digit and currency normalization",
        "Parse Khmer and decimal numerals with identical units.",
        """from src.v5.intent import extract
a,b=[extract('ដើមទុន '+n+' ដុល្លារ') for n in ['៥០០០','5000']]
assert a==b
print(a)""",
        "Digit parity does not test segmentation or conversational fluency.",
    ),
    (
        "intent_classification",
        "Inspect routing by language",
        "Cross-tabulate observed intents against generated targets.",
        "display(pd.crosstab(d.expected,d.intent)); print(d.groupby('language').size())",
        "Rules and prompts were developed together. This is regression coverage.",
    ),
    (
        "llm_integration",
        "Identify actual provider use",
        "Compare local availability now with recorded calls.",
        """from src.v5.llm.providers import status
print(status())
print(d.provider.value_counts())""",
        "Clarification turns can avoid inference. Offline fallback requires no model.",
    ),
    (
        "rag_pipeline",
        "Inspect bilingual evidence paths",
        "Join guide questions with stored answers and citation IDs.",
        "display(d[d.id.isin(probes.question)][['id','answer','citation']])",
        "An existing identifier alone cannot prove support for a claim.",
    ),
    (
        "ai_tool_calling",
        "Check tool routing",
        "Compare accepted tool requests with the generated target.",
        "print(d.tool_correct.dropna().value_counts());display(d[['expected','tools']].drop_duplicates('expected'))",
        "One allowlisted tool can run per turn. The model receives a constrained choice.",
    ),
    (
        "hybrid_ai_recommendation",
        "Test ranking preservation",
        "Join structured V4 and hybrid rankings by question.",
        """pairs=rows[rows['mode']=='A'].dropna(subset=['ranking']).merge(d,on='id')
display(pairs[['id','ranking_x','ranking_y']])
print(sum(a==b for a,b in zip(pairs.ranking_x,pairs.ranking_y)),len(pairs))""",
        "Differences may reflect profile extraction. Simulated feasibility has no observed return labels.",
    ),
    (
        "grounded_response_generation",
        "Verify calculator agreement",
        "Count exact scenario comparisons and reference checks.",
        "print(metrics['D']['financial_equal'],metrics['D']['citation_exists'])",
        "The checks reuse the same calculator. Independent validation requires external evidence.",
    ),
    (
        "hallucination_evaluation",
        "Inspect refusals",
        "Review unsupported and injection cases separately from ordinary answers.",
        """display(d[d.expected.isin(['unsupported','blocked'])][['id','answer','tools']])
print('Independent unsupported claim rate',metrics['unsupported_claim_rate'])""",
        "Refusal examples cannot estimate overall hallucination rates. Human review remains necessary.",
    ),
    (
        "retrieval_evaluation",
        "Measure target lookup",
        "Count first positions on the paired probes.",
        """display(pd.crosstab(probes['mode'],probes.position))
print(metrics['relevance_metrics'])""",
        "Unjudged passages may also be relevant. Precision, recall and graded relevance require annotation.",
    ),
    (
        "llm_performance_comparison",
        "Compare model-only and retrieval prompts",
        "Inspect successes, errors and response time by architecture.",
        """display(pd.DataFrame({k:metrics[k] for k in 'BC'}).T)
display(rows[rows.status=='error'][['id','mode','error']])""",
        "Malformed JSON counts as an error. Accuracy on parsed outputs excludes failed calls.",
    ),
    (
        "hybrid_ai_evaluation",
        "Quantify hybrid cost",
        "Compare latency by provider and language on generated prompts.",
        """display(d.groupby(['provider','language']).ms.describe())
from IPython.display import Image
display(Image(filename=str(R/'latency.png'),width=680))""",
        "Local timings include routing and tool work. Concurrent GPU load and caching affect them.",
    ),
    (
        "v5_final_research_results",
        "Decide whether a launch model is justified",
        "Compare retrospective AUC across split strategies alongside execution coverage.",
        """display(pd.read_csv(R/'ml.csv').pivot(index='model',columns='split',values='auc'))
from IPython.display import Image
display(Image(filename=str(R/'validation.png'),width=750))
print({k:metrics[k]['executed'] for k in 'ABCD'})""",
        "City transfer is weak and the survey covers existing firms. Keep pre-launch profitability disabled.",
    ),
]
for i, (name, goal, method, code, note) in enumerate(jobs, 49):
    if len(sys.argv) > 1 and i < int(sys.argv[1]):
        continue
    path = root / "notebooks" / f"{i}_{name}.ipynb"
    book = nb.v4.new_notebook(
        metadata={
            "kernelspec": dict(
                name=kernel,
                language="python",
                display_name="AI-Research (.venv Python 3.12.10)",
            )
        }
    )
    book.cells = [
        nb.v4.new_markdown_cell(
            f"# {i} · {name.replace('_', ' ').title()}\n\n## Research objective\n{goal}.\n\n## Methodology\n{method}\n\n## Data sources\nGenerated prompts in datasets/v5/questions.json, index-v1 records and the reports/v5 artifacts referenced below."
        ),
        nb.v4.new_code_cell(common),
        nb.v4.new_markdown_cell("## Results"),
        nb.v4.new_code_cell(code),
        nb.v4.new_markdown_cell(
            "## Interpretation, limitations and research conclusion\n" + note
        ),
    ]
    NotebookClient(
        book,
        timeout=180,
        kernel_name=kernel,
        resources={"metadata": {"path": str(root)}},
    ).execute()
    nb.validate(book)
    nb.write(book, path)
    print(path, flush=True)
