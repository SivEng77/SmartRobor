"""Create and execute research notebooks 25–36 and render observed comparisons."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nbformat as nb
import pandas as pd
from nbclient import NotebookClient

o = Path("reports/v3")
d = pd.read_csv(o / "recommendation_comparison.csv")
sites = pd.read_csv(o / "geographic_validation.csv")
fig, axes = plt.subplots(1, 2, figsize=(13, 8), layout="constrained")
for ax in axes:
    ax.spines[:].set_visible(False)
    ax.grid(axis="x", alpha=0.15)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=6)
a = sites.pivot(index="province", columns="site", values="features").sort_values(
    "reference"
)
for k, color in [("reference", "#087c76"), ("offset", "#df8035")]:
    axes[0].scatter(a[k], a.index, s=35, color=color, label=k.capitalize())
axes[0].legend(frameon=False)
axes[0].set_title("Mapped features within 1 km", loc="left", weight="bold", pad=15)
axes[0].set_xlabel("Non-road records  ·  log scale beyond 1")
axes[0].set_xscale("symlog", linthresh=1)
b = (
    d.dropna(subset=["top_changed_vs_v2"])
    .groupby("variant")
    .top_changed_vs_v2.mean()
    .drop("v2")
    .sort_values()
    * 100
)
bars = axes[1].barh(
    [k.replace("_", " ").title() for k in b.index], b, color="#203c60", height=0.55
)
axes[1].bar_label(bars, fmt="%.1f%%", padding=5)
axes[1].set_xlim(0, max(b) * 1.25)
axes[1].set_title("First choice differs from v2", loc="left", weight="bold", pad=15)
axes[1].set_xlabel("Share of comparable cases (%)  ·  sensitivity only")
fig.suptitle(
    "Cambodia   /   Local evidence and ranking sensitivity", fontsize=18, weight="bold"
)
fig.text(
    0.99,
    0.001,
    "© OpenStreetMap contributors  ·  18 Dec 2026 snapshot",
    ha="right",
    fontsize=8,
)
fig.savefig(o / "sensitivity.png", dpi=180, bbox_inches="tight", pad_inches=0.25)
plt.close(fig)
p = pd.read_csv(o / "census.csv").sort_values("bos_est")
fig, ax = plt.subplots(figsize=(10, 8), layout="constrained")
ax.barh(p.province, p.ho_me, color="#008579", label="Home-based")
ax.barh(
    p.province,
    p.bos_est - p.ho_me,
    left=p.ho_me,
    color="#acc8df",
    label="Other premises",
)
ax.spines[:].set_visible(False)
ax.tick_params(length=0, pad=6)
ax.legend(frameon=False)
ax.set_title(
    "Establishments by premises and province", weight="bold", fontsize=16, loc="left"
)
ax.set_xlabel("Economic Census 2022   /   Establishment count")
fig.savefig(o / "premises.png", dpi=180)
plt.close(fig)
sections = [
    (
        "Complete Dataset Inventory",
        "Check overlapping sources before counting observations.",
        "dataset_utilization",
        "display(df.groupby('status').size(),df[['dataset','records','columns','duplicate']])",
    ),
    (
        "Historical Business Analysis",
        "Compare distributions only within each instrument. Monetary variables retain native units.",
        "historical",
        "display(df.pivot(index='survey',columns='field',values='median_native_units'))",
    ),
    (
        "World Bank Panel Analysis",
        "Temporal headcount growth test. Training excludes every holdout panelid.",
        "model_comparison",
        "assert df.firm_overlap.eq(0).all()\ndisplay(df,read('followup').query(\"eligibility2023.str.startswith('616',na=False)\"))",
    ),
    (
        "Economic Census Feature Engineering",
        "Separate establishments from persons engaged.",
        "census",
        "assert df.province.nunique()==25\ndisplay(df.nlargest(5,'engaged_per_establishment'),Image(filename=str(o/'premises.png')))",
    ),
    (
        "MoC Business Intelligence",
        "Company counts use one registration ID per sector. Classification needs review.",
        "registry_quality",
        "assert df.companies.sum()==30874\ndisplay(df,read('province_sectors').nlargest(8,'share'),read('national_trends'))",
    ),
    (
        "Advanced OpenStreetMap Extraction",
        "Count retained geometry types and inspect the extraction log.",
        "geographic_validation",
        "points=pd.read_csv(root/'datasets/v3/points.csv')\nassert points.osm_id.is_unique\ndisplay(json.loads((o/'osm.json').read_text()),pd.crosstab(points.kind,points.osm_id.str[0]))",
    ),
    (
        "Geographic Demand Proxy Analysis",
        "Inspect cafe complements. Nearby education gives no measured customer conversion.",
        "geographic_validation",
        "display(df.groupby('coverage')[['education','competitors','complement_density']].describe().T)",
    ),
    (
        "Dataset Integration",
        "Check province join cardinality and report unmatched offices separately.",
        "census",
        "reg=read('registry_quality')\ndisplay(df.merge(reg,on='province',validate='1:1'),reg[reg.province.isna()])",
    ),
    (
        "Recommendation Engine V3",
        "Recalculate one Mondul Kiri scenario and inspect effective weights.",
        "recommendation_comparison",
        "from src.recommendation_engine_v3 import recommend, Profile\nq=Profile(province='Mondul Kiri',latitude=12.4558,longitude=107.1881,investment_budget=5000,emergency_reserve=500,max_monthly_rent=1500,available_space=200)\ndisplay(pd.DataFrame(recommend(q)['recommendations'])[['category','suitability_score','effective_weights']])",
    ),
    (
        "Recommendation Comparison",
        "Compare rankings with a common choice set where both engines respond.",
        "recommendation_comparison",
        "display(df.groupby('variant').top_changed_vs_v2.agg(['count','sum']))",
    ),
    (
        "Geographic Validation",
        "Review mapped evidence at two sites per province.",
        "geographic_validation",
        "assert df.stable.all() and df.groupby('province').size().eq(2).all()\ndisplay(df.pivot(index='province',columns='site',values='features'))",
    ),
    (
        "Final Research Results",
        "Sensitivity only. No independent relevance labels were supplied.",
        "recommendation_comparison",
        "display(df.query(\"variant=='v3' and site=='reference'\").groupby(['budget','preference']).winner.value_counts(),Image(filename=str(o/'sensitivity.png')))",
    ),
]
for i, (title, note, source, code) in enumerate(sections, 25):
    init = (
        """from pathlib import Path
import sys,json,pandas as pd
from IPython.display import display,Image
root=next(p for p in [Path.cwd(),*Path.cwd().parents] if (p/'reports/v3').exists())
sys.path.insert(0,str(root))
o=root/'reports/v3'
def read(name):return pd.read_csv(o/(name+'.csv'))
df=read('"""
        + source
        + "')"
    )
    book = nb.v4.new_notebook(
        cells=[
            nb.v4.new_markdown_cell(
                "# "
                + title
                + "\n\n"
                + note
                + "\n\nRebuild inputs with the pipeline documented in reports/v3/implementation_report.md."
            ),
            nb.v4.new_code_cell(init),
            nb.v4.new_code_cell(code),
        ]
    )
    client = NotebookClient(book, timeout=90, kernel_name="python3")
    client.execute()
    nb.write(
        book,
        Path("notebooks") / (str(i) + "_" + title.lower().replace(" ", "_") + ".ipynb"),
    )
    print(i, flush=True)
