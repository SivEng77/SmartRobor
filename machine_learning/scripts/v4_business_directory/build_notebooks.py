"""Execute only the V4 notebooks after producing research tables."""

import matplotlib
import nbformat as nb
from nbclient import NotebookClient

from src.directory import OUT, ROOT

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

for file, name, key in [
    ("by_province", "Province coverage", "province"),
    ("by_category", "Provisional activity groups", "category"),
]:
    d = pd.read_csv(OUT / (file + ".csv")).dropna().sort_values("companies")
    fig, ax = plt.subplots(figsize=(9, 8), layout="constrained")
    ax.barh(d[key], d.companies, color="#187d74")
    ax.set(title=name, xlabel="Companies in partial MoC snapshot")
    fig.savefig(OUT / (file + ".png"), dpi=300)
    plt.close(fig)
topics = [
    (
        "moc_dataset_audit",
        "Count entities once. Inspect the activity denominator separately.",
        "display(read('moc_data_quality'), read('dataset_utilization').head())",
    ),
    (
        "business_name_normalization",
        "Compare substring recall with SQLite tokenization on observed names.",
        """from src.directory import norm
display(read('fts_evaluation'))
assert norm('ABC ១ Co., Ltd.') == 'abc 1'""",
    ),
    (
        "business_category_classification",
        "Multiple broad activities can apply to one company. No ground-truth labels.",
        "display(read('activity_codes').groupby('method').activity_rows.sum(),Image(filename=str(OUT/'by_category.png'),width=720))",
    ),
    (
        "business_entity_resolution",
        "Review workload only. No candidate represents verified identity.",
        "display(read('entity_matching_summary'),read('blind_sample').head())",
    ),
    (
        "unified_business_directory",
        "A search does not require coordinates.",
        """from api.v4 import search,Filters
r=search(Filters(source='MoC',has_coordinates=False,page_size=2))
assert all(x['distance_m'] is None for x in r['items'])
print(r['total'])
display(pd.DataFrame(r['items'])[['id','province','location_precision','distance_m']])""",
    ),
    (
        "geographic_business_coverage",
        "Administrative area counts are descriptive. No centroid markers.",
        "display(read('business_coverage').groupby(['source','location_precision']).records.sum(),Image(filename=str(OUT/'by_province.png'),width=720))",
    ),
    (
        "advanced_tabular_ml",
        "Survey outcomes, temporal headcount and grid profiles use separate units.",
        "display(read('model_comparison')[['task','model','validation','n_train_min','n_test','auc','silhouette']],read('retrieval_sample').head())",
    ),
    (
        "ml_model_evaluation",
        "Compare pooled out-of-fold discrimination to city-specific effects.",
        "display(read('city_shift'),read('permutation').groupby('feature').auc_drop.mean().sort_values())",
    ),
    (
        "hybrid_competitor_analysis",
        "Broad registered activity and mapped competitors use different denominators.",
        """from api.v4 import market,Category
r=market(Category(province='Phnom Penh',latitude=11.5564,longitude=104.9282,category='cafe'))
display(r['registry'],r['mapped']['selected'])""",
    ),
    (
        "recommendation_engine_v4",
        "Compare effective evidence under identical simulated eligibility rules.",
        """from src.recommendation_engine_v4 import recommend,Profile
r=recommend(Profile(province='Phnom Penh',latitude=11.5564,longitude=104.9282,investment_budget=5000,emergency_reserve=1000,max_monthly_rent=500,available_space=80))
display(pd.DataFrame(r['recommendations'])[['category','suitability_score','effective_weights','missing_factors']])""",
    ),
    (
        "recommendation_comparison",
        "A change in ranking does not measure utility.",
        """d=read('recommendation_comparison')
display(pd.crosstab(d.v3_top,d.v4_top))
print('Sensitivity changes',sum(d.v4_top!=d.financial_tilt_top))""",
    ),
    (
        "v4_research_results",
        "Local warm-process measurements. Profitability and growth remain research only.",
        "display(read('performance_results'),read('business_coverage').groupby('source').records.sum())",
    ),
]
for i, (name, note, code) in enumerate(topics, 37):
    init = """from pathlib import Path
import sys,pandas as pd
from IPython.display import display,Image
root=next(p for p in [Path.cwd(),*Path.cwd().parents] if (p/'reports/v4').exists())
sys.path.insert(0,str(root))
from src.directory import OUT
def read(name):return pd.read_csv(OUT/(name+'.csv'))"""
    book = nb.v4.new_notebook(
        cells=[
            nb.v4.new_markdown_cell(
                "# " + name.replace("_", " ").title() + "\n\n" + note
            ),
            nb.v4.new_code_cell(init),
            nb.v4.new_code_cell(code),
        ]
    )
    NotebookClient(book, timeout=120, kernel_name="python3").execute()
    nb.write(book, ROOT / "notebooks" / f"{i}_{name}.ipynb")
    print(i, flush=True)
