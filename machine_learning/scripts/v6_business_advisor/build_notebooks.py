"""Rebuild only V6 outputs in the registered project kernel."""

import os

import nbformat as nb
import pandas as pd
from nbclient import NotebookClient

from src.directory import ROOT
from src.v6.engine import discovery

out = ROOT / "reports/v6"
os.environ["IPYTHONDIR"] = str(ROOT / ".workbook/v6-ipython")
os.environ["JUPYTER_RUNTIME_DIR"] = str(ROOT / ".workbook/v6-runtime")
os.environ["MPLCONFIGDIR"] = str(ROOT / ".workbook/v6-mpl")
for k in ["IPYTHONDIR", "JUPYTER_RUNTIME_DIR", "MPLCONFIGDIR"]:
    os.makedirs(os.environ[k], exist_ok=True)


def inventory():
    files = []
    code = {
        str(p.relative_to(ROOT)): p.read_text(encoding="utf-8-sig")
        for d in ["api", "src", "scripts"]
        for p in (ROOT / d).rglob("*.py")
        if "v6_research" not in p.name
    }
    for p in sorted((ROOT / "datasets").rglob("*")):
        if not p.is_file():
            continue
        refs = [f for f, s in code.items() if p.name in s]
        files.append(
            dict(
                path=p.relative_to(ROOT),
                bytes=p.stat().st_size,
                usage="direct or upstream" if refs else "no literal reference",
                references="|".join(refs),
            )
        )
    pd.DataFrame(files).to_csv(out / "dataset_utilization.csv", index=False)
    pd.DataFrame(discovery()).to_csv(out / "catalog.csv", index=False)
    df = pd.read_csv(out / "performance_results.csv")
    agg = df.groupby("engine").agg(
        cases=("case", "size"),
        median_ms=("ms", "median"),
        p95_ms=("ms", lambda x: x.quantile(0.95)),
        peak_process_mb=("rss_mb", "max"),
        returned=("returned", "sum"),
        budget_errors=("violations", "sum"),
        reserve_errors=("reserve_violations", "sum"),
        preferred_present=("preference_hits", "sum"),
        province_matches=("location_match", "sum"),
        distinct_types=("ids", lambda s: len(set(" ".join(s.dropna()).split()))),
    )
    agg.round(3).to_csv(out / "engine_comparison.csv")
    print(agg.to_string(), flush=True)


inventory()
prefix = """from pathlib import Path
import sys,json
root=Path.cwd()
if root.name=='notebooks':root=root.parent
sys.path.insert(0,str(root))
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import Image,display
from src.v6.engine import Profile,rank,summary,simulate,Scenario,discovery
from src.v6.advisor import respond,suppliers,risks
out=root/'reports/v6'
cases=[json.loads(x)['profile'] for x in (out/'synthetic.jsonl').read_text().splitlines()]
df=pd.read_csv(out/'performance_results.csv')
p=Profile(**cases[100])
s=Scenario(profile=p,setup=100,equipment=200,inventory=100,rent=150,salary=100,electricity=50,marketing=0,transportation=0,other=0,price=5,product_cost=2,customers=10,days=20,tax_interest=0)
sim=simulate(s)
"""
tasks = [
    (
        "v6_system_audit",
        "How often do filenames occur in Python source?",
        "Count literal references across application and research modules.",
        "x=pd.read_csv(out/'dataset_utilization.csv').usage.value_counts()",
        "Files",
        "Dynamic paths and derived inputs may be missed. Trace lineage before retiring any file.",
    ),
    (
        "entrepreneur_profile_analysis",
        "How does completeness change as fields arrive?",
        "Add a currency, province and operating details in sequence.",
        """a={}
values={}
for k in ['investment_budget','currency','province','premises','experience_years','emergency_reserve','hours_per_week']:
 a[k]=cases[100][k]
 values[k]=summary(Profile(**a))['completeness']
x=pd.Series(values)""",
        "Completeness (%)",
        "The indicator measures answered questions only. Equal contributions do not measure information value.",
    ),
    (
        "adaptive_conversation",
        "Can a correction preserve the budget?",
        "Replay mixed language turns, then erase financial information.",
        """state={}
values={}
for msg,label in zip(['៥០០០ ដុល្លារ','ខេត្តបាត់ដំបង','Change my province to Kampot','Forget my financial information'],['Budget','Location','Correction','Forget']):
 print(respond(state,msg)['answer'])
 values[label]=summary(Profile(**state['profile']))['completeness']
assert state['profile']['province']=='Kampot' and 'investment_budget' not in state['profile']
x=pd.Series(values)""",
        "Completeness (%)",
        "Deletion reduces retained fields by design. More dialects and corrections require independent testing.",
    ),
    (
        "personalized_recommendation",
        "How much of the proposed weighting is supported?",
        "Rank one synthetic case and inspect active terms.",
        """rows=rank(p)['recommendations']
display(pd.DataFrame(rows)[['business_id','score_breakdown','evidence_coverage_pct']])
x=pd.Series({r['business_id']:r['suitability_score'] for r in rows})""",
        "Experimental fit",
        "Ranking reflects available cost and preference proxies. No independent relevance labels exist.",
    ),
    (
        "financial_intelligence",
        "Does working capital get deducted twice?",
        "Reconcile opening cash and ending cash to the explicit synthetic inputs.",
        """b=sim['scenarios']['base']
assert b['cash_flow'][-1]==b['available']-b['startup']+12*b['operating_profit']
x=pd.Series({k:float(b[k]) for k in ['available','startup','working_capital','cash','required']})""",
        "USD",
        "Opening cash includes working capital. The identity assumes constant monthly sales and no tax or interest here.",
    ),
    (
        "business_category_expansion",
        "Where are cost templates available?",
        "Group directory entries by screening capability.",
        """d=pd.DataFrame(discovery())
display(pd.crosstab(d.source,d.geographic))
x=d.financial.value_counts()""",
        "Directory entries",
        "Activity codes overlap mapped tags. Counts describe discovery coverage only. Collect verified cost surveys before extending gates.",
    ),
    (
        "business_simulation",
        "How does volume affect operating profit?",
        "Compare baseline with 80% and 120% customer volume.",
        "x=pd.Series({k:float(v['operating_profit']) for k,v in sim['scenarios'].items()})",
        "Monthly USD",
        "Higher volume improves surplus only with positive unit contribution. The inputs are illustrative.",
    ),
    (
        "financial_stress_testing",
        "Which shock changes operating cash most?",
        "Apply each defined shock independently, then combine them.",
        """print('Three months without sales',sim['stress']['no sales 3 months'])
x=pd.Series({k:float(v['monthly_cash_flow']) for k,v in sim['stress'].items() if isinstance(v,dict)})""",
        "Monthly USD",
        "Price compression differs from lost volume because product costs persist. Shock sizes have no estimated probabilities.",
    ),
    (
        "explainable_risk_assessment",
        "How often does screening abstain?",
        "Apply documented thresholds to a synthetic scenario.",
        """d=pd.DataFrame(risks(p,sim['scenarios']['base'],'cafe'))
display(d[['category','severity','mitigation']])
x=d.severity.value_counts()""",
        "Rules",
        "Unknown demand and concentration need fieldwork. These checks cannot establish lending eligibility.",
    ),
    (
        "supplier_matching",
        "Which records match coffee-related terms?",
        "Search the directory in Kampot and separate source types.",
        """matches=suppliers(Profile(province='Kampot'),'cafe')
for k,v in matches.items():print(k,[(r['id'],r['matched']) for r in v[:3]])
x=pd.Series({k:len(v) for k,v in matches.items()})""",
        "First page records",
        "The page cap is ten per source. Products, trade relationships and availability remain unverified.",
    ),
    (
        "khmer_llm_comparison",
        "Does local Qwen preserve both language and numbers?",
        "Inspect two real bilingual calls with the same task. Normalize Khmer digits.",
        """from src.v5.intent import normalized
import re
d=pd.read_json(out/'local_models.json')
d['value_ok']=d.response.map(lambda r:re.findall(r'\\d+',normalized(r['answer']).replace(',',''))==['5000'])
display(d[['lang','response','language','value_ok','seconds']])
x=d.set_index('lang').seconds""",
        "Elapsed seconds",
        "The English reply changed language and value. Cold start confounds latency. Gemma and blinded language assessment are pending.",
    ),
    (
        "recommendation_weight_sensitivity",
        "Does emphasizing preferences change ordered lists?",
        "Compare paired cases after moving 15 points from budget to preference.",
        """a=df.pivot(index='case',columns='engine',values='ids').fillna('')
x=(a.V6==a.V6_pref).map({True:'Same',False:'Changed'}).value_counts()""",
        "Synthetic cases",
        "Agreement includes empty lists. Differences show sensitivity to assumptions without proving which weights are better.",
    ),
    (
        "feedback_analysis",
        "Can the schema reject invalid ratings?",
        "Exercise validation with boundary inputs. No human ratings are generated.",
        """from api.v6 import Feedback
values=[]
for i in range(7):
 try:Feedback(business_id='cafe',action='rate',rating=i);values.append('Accepted')
 except ValueError:values.append('Rejected')
x=pd.Series(values).value_counts()""",
        "Schema probes",
        "Only input validation is evaluated. Human relevance judgments and learning to rank remain pending.",
    ),
    (
        "personalization_evaluation",
        "How frequently is a preferred category returned?",
        "Compare identical cases on overlapping supported fields.",
        "x=df.groupby('engine').preference_hits.sum()",
        "Cases with preferred type",
        "Preference is also an input. Owned premises affect V6 costs. These are descriptive counts, with no independent quality assessment.",
    ),
    (
        "v6_final_research_results",
        "Did any engine exceed the capital limits?",
        "Aggregate all runs and inspect latency alongside violation totals.",
        """d=pd.read_csv(out/'engine_comparison.csv').set_index('engine')
display(d)
assert d.budget_errors.sum()+d.reserve_errors.sum()==0
x=d.median_ms""",
        "Median milliseconds",
        "No observed overrun in this synthetic grid. Different geographic computations and warm caches limit timing comparisons. Field validation remains pending.",
    ),
]
kernel = nb.read(next((ROOT / "notebooks").rglob("65*")), 4).metadata.kernelspec
for i, (name, q, method, code, unit, note) in enumerate(tasks, 66):
    target = ROOT / "notebooks" / f"{i}_{name}.ipynb"
    chart = f"""display(x)
fig,ax=plt.subplots(figsize=(7,3.3),layout='constrained')
x.astype(float).plot.barh(ax=ax,color='#08796d',width=.65)
ax.set_xlabel('{unit}')
ax.spines[['right','top']].set_visible(False)
ax.axvline(0,color='#334155',lw=.6)
fig.savefig(out/'figure_{i}.png',dpi=300)
plt.close(fig)
display(Image(filename=str(out/'figure_{i}.png'),width=680))"""
    book = nb.v4.new_notebook(
        metadata={"kernelspec": kernel},
        cells=[
            nb.v4.new_markdown_cell(
                f"# {i} · {name.replace('_', ' ').title()}\n## Objective and research question\n{q}\n## Methodology\n{method}\n## Data sources\nSee the explicit file reads and V6 functions below. Profile and transaction examples are synthetic. Directory records derive from the V4 snapshot. Model responses come from the local Ollama run."
            ),
            nb.v4.new_code_cell(prefix + code),
            nb.v4.new_code_cell(chart),
            nb.v4.new_markdown_cell(
                "## Interpretation and limitations\n"
                + note
                + "\n\n## Conclusion\nThe chart reports "
                + unit.lower()
                + " for the specified sample. Use the printed values to reproduce the comparison within these limits."
            ),
        ],
    )
    NotebookClient(
        book,
        timeout=120,
        kernel_name=kernel.name,
        resources={"metadata": {"path": str(ROOT)}},
    ).execute()
    nb.validate(book)
    nb.write(book, target)
    print(target, flush=True)
