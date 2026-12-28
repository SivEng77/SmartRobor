"""Build executable analysis notebooks referencing versioned artifacts."""

from pathlib import Path

import nbformat as nb
from nbclient import NotebookClient

cases = [
    (
        "dataset_quality_audit",
        "What is the observational unit? Inspect native nulls separately from special answers. The IQR screen includes valid extremes.",
        "scripts.v2_market_analysis.audit_datasets",
        """display(pd.read_csv(root/'reports/data_quality_summary.csv'))
codes=pd.read_csv(root/'reports/survey_codes.csv')
display(codes.query("column in ['n7','b10','ir4']"))
display(read('strata'))""",
        "distribution",
    ),
    (
        "advanced_feature_engineering",
        "Use the codebook to separate planned activity from current business operations. Fit imputation and encoding inside each fold.",
        "scripts.v2_market_analysis.train_models",
        """x=pd.read_csv(root/'datasets/v2/analytic.csv')
assert set(x.target)=={0,1}
display(x.describe().T)
display(x.groupby('city').agg(['count','mean'])['target'])
assert list(pd.read_csv(root/'datasets/v2/launch_proxy.csv'))==['a41a1']""",
        "missing",
    ),
    (
        "advanced_model_training",
        "Compare within the same feature set and split. D includes contemporaneous operations.",
        "scripts.v2_market_analysis.train_models",
        """d=read('comparison')
display(d.pivot(index=['experiment','model'],columns='scheme',values='auc'))""",
        "comparison",
    ),
    (
        "hyperparameter_optimization",
        "Compare nested grid and random searches. Each outer city stays outside parameter selection.",
        "scripts.v2_market_analysis.train_models",
        """display(read('tuning'))
display(read('folds').query("model in ['nested','search']")[['model','scheme','fold','auc','brier']])""",
        None,
    ),
    (
        "advanced_model_validation",
        "How much does the city indicator explain? Compare random and geographic estimates. Intervals condition on fitted predictions.",
        "scripts.v2_market_analysis.train_models",
        """display(read('comparison').query("model=='LogisticRegression'")[['experiment','scheme','auc','balanced','brier']])
display(read('conditional_intervals'))
display(read('weights'))""",
        "geography",
    ),
    (
        "explainable_ai",
        "Inspect signed log-odds contributions for the first held-out Battambang example. The intercept is included. These are associations.",
        "scripts.v2_market_analysis.generate_figures",
        """import math
local=read('local')
display(local)
p=1/(1+math.exp(-local.contribution.sum()))
observed=read('predictions').query("scheme=='city' and model=='LogisticRegression'").iloc[0].probability
assert abs(p-observed)<1e-6
display(read('importance').groupby(['scheme','feature']).change.mean())""",
        "importance",
    ),
    (
        "geospatial_intelligence",
        "Inspect multiple radii and compare UTM cell composition clusters. Noise points reduce retention.",
        "scripts.v2_market_analysis.cluster_market_areas",
        """from src.geographic_engine import Location,province,market
q=Location(**location)
display(province(q),market(q,'cafe'))
display(read('clusters'))""",
        "clusters",
    ),
    (
        "financial_feasibility_engine",
        "Change the hypothetical revenue and check the implied funding and income thresholds. All example amounts use USD.",
        "scripts.v2_market_analysis.generate_figures",
        """from src.financial_engine import Finance,scenarios
results=scenarios(Finance(**financial))
assert results['base']['total_required']==3780
display(pd.DataFrame(results).drop(index='closing_cash_12m'))
display(pd.DataFrame({k:v['closing_cash_12m'] for k,v in results.items()},index=range(1,13)))""",
        "budget",
    ),
    (
        "hybrid_recommendation_engine",
        "Only budget and declared preference contribute in this simulation. Compare evidence coverage with and without preferences.",
        "scripts.v2_market_analysis.benchmark_api",
        """from src.recommendation_engine_v2 import Profile,recommend
for preferences in [[],['cafe']]:
 rows=recommend(Profile(**(profile|dict(preferred_categories=preferences))))['recommendations']
 display(pd.DataFrame(rows)[['rank','category','suitability_score','evidence_coverage_pct','score_breakdown']])""",
        "ranking",
    ),
    (
        "recommendation_evaluation",
        "Evaluate ranking stability under alternate weights. No relevance judgments exist for Precision@K or NDCG.",
        "scripts.v2_market_analysis.benchmark_api",
        """from src.evaluation import ranking_metrics
s=read('sensitivity')
display(s[s['rank']==1].pivot(index='preference',columns='budget',values='category'))
assert s.suitability.between(0,100).all()""",
        "sensitivity",
    ),
    (
        "system_performance",
        "Local sequential warm ASGI calls exclude network latency. Prediction is disabled.",
        "scripts.v2_market_analysis.benchmark_api",
        """import json
display(json.loads((r/'performance.json').read_text()))
display(read('latency').describe(percentiles=[.5,.95,.99]))""",
        "latency",
    ),
]
setup = """import sys,pandas as pd
from pathlib import Path
from IPython.display import Image,display
root=Path.cwd()
if root.name=='notebooks':root=root.parent
sys.path.insert(0,str(root))
from scripts.shared.api_examples import profile,financial,location
r=root/'reports/v2'
def read(name):return pd.read_csv(r/(name+'.csv'))"""
for i, (name, desc, script, body, chart) in enumerate(cases, 14):
    path = Path(f"notebooks/{i}_{name}.ipynb")
    cells = [
        nb.v4.new_markdown_cell(
            "# "
            + name.replace("_", " ").title()
            + "\n\n"
            + desc
            + "\n\nFrom the repository root, run `python -m "
            + script
            + "` to refresh the underlying analysis. See the README for dependencies and archival steps."
        ),
        nb.v4.new_code_cell(setup),
        nb.v4.new_code_cell(body),
    ]
    if chart:
        cells.append(
            nb.v4.new_code_cell(
                f"display(Image(filename=str(r/'{chart}.png'),width=780))"
            )
        )
    book = nb.v4.new_notebook(cells=cells)
    NotebookClient(book, kernel_name="python3", timeout=100).execute()
    nb.validate(book)
    nb.write(book, path)
    print(path, flush=True)
