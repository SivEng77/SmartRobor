"""Reproducible analysis of measured V6.5 artifacts only."""
import json,os,sys
from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient
from PIL import Image
root=Path(__file__).resolve().parents[2]
out=root/'reports/v6_5'
for k in ['IPYTHONDIR','JUPYTER_RUNTIME_DIR','MPLCONFIGDIR']:
 folder=root/'.workbook/v65'/k
 folder.mkdir(exist_ok=True)
 os.environ[k]=str(folder)
prefix="""from pathlib import Path
import pandas as pd, json, sys
import matplotlib.pyplot as plt
from IPython.display import display,Image
root=Path.cwd()
if root.name=='notebooks': root=root.parent
sys.path.insert(0,str(root))
out=root/'reports/v6_5'
data=root/'datasets/processed/v6_5'
def read(name): return pd.read_csv(out/(name+'.csv'))
"""
tasks=[
('complete_dataset_utilization','Which files contribute directly or indirectly?','The pre-upgrade dataset inventory combines file fingerprints, literal references and manual source classifications. Count files by role.',"""df=read('dataset_audit')
display(df[df.duplicate_of.notna()][['path','duplicate_of']])
x=df.usage.value_counts()""",'Files','A matching digest identifies a repeated file. Unresolved names can still be used by dynamic paths.','Keep distinct source versions and avoid pooling identical copies.'),
('data_quality_optimization','Where are the largest gaps in the intake data?','Inspect field-level availability in the ISBS extract after removal of negative response codes. Compare with raw file null rates.',"""d=pd.read_csv(data/'business_financial_observations.csv')
display(read('table_audit').query("table=='economic'")[['rows','columns','missing_pct']])
x=d[['monthly_revenue','monthly_salary','monthly_electricity','reported_net_amount','raw_material','inventory_purchases','startup_capital']].isna().mean()*100""",'Missing (%)','Skip patterns and nonresponse differ. Startup capital has no usable source field.','Do not use missing amounts as zero or impute launch costs from purchases.'),
('business_taxonomy_mapping','How many activity rows have candidate mappings?','Read all grouped MoC codes as text, preserve leading zeros and sum linked record counts by mapping status.',"""a=pd.read_csv(data/'activity_mapping.csv',dtype={'code':str})
assert a.code.nunique()==1007 and a.records.sum()==120009
display(a.nlargest(8,'records')[['code','records','status']])
x=a.groupby('status').records.sum()""",'Activity rows','Prefix matches can represent different businesses. Counts are registration evidence.','Manual review is required before treating candidates as labels.'),
('financial_dataset_expansion','Which reported amounts support descriptive research?','Count available monthly monetary fields in 2024 ISBS. Stratify revenue by city. These are unweighted responses in documented KHR.',"""d=pd.read_csv(data/'business_financial_observations.csv')
cols=['monthly_revenue','monthly_salary','monthly_electricity','inventory_purchases','reported_net_amount','raw_material']
display(d.groupby('city').monthly_revenue.agg(['count','median','min','max']))
print('Rows with any monetary value',d[cols].notna().any(axis=1).sum())
x=d[cols].count()""",'Nonmissing responses','Extreme city differences in reported magnitudes could reflect recording units or sampling. The scale needs verification.','Use the extract for coverage analysis. Retain the existing simulation boundary.'),
('business_survey_analysis','Which sections collect evidence and how many records have been reviewed?','Count the bilingual schema fields and query only grouped review states from the local survey database.',"""from src.v6_5.survey import database,schema
with database() as db:
 print('Counts by status',dict(db.execute('select status,count(*) from responses group by status')))
fields=pd.DataFrame(schema()['fields'])
display(fields.groupby('step').size())
x=fields.groupby('step').size().set_axis(['Information','Startup','Expenses','Revenue','Outcomes','Consent'])""",'Survey fields','The schema measures collection capacity. No participant outcomes can be inferred from an empty store.','Human collection and verification are pending.'),
('advanced_feature_engineering','How sensitive is the retrospective classifier to city?','Use mean AUC loss from eight test-set permutations of each feature. Compare with the location-free run and inspect fitted tree SHAP attribution.',"""d=read('feature_importance')
display(d)
display(read('shap_tree').nlargest(5,'mean_absolute_shap'))
x=d[d.context].set_index('feature').roc_drop""",'Permutation ROC-AUC loss','City dominates these associations. Tree attribution and permutation importance describe different fitted models.','The launch proxy features alone do not reproduce the location signal.'),
('ml_algorithm_comparison','Do competing models beat a prior on random folds?','Use development-only stratified folds. Compare historical binary profit versus loss or zero. Display both city feature regimes.',"""d=read('model_comparison')
a=d[d.method=='stratified']
display(a.pivot(index='model',columns='context',values='roc_auc'))
x=a[a.context].set_index('model').roc_auc.sort_values()""",'Random CV ROC-AUC','Within-city validation can exploit geographic differences in label frequency. The dummy model anchors interpretation.','Model selection requires a geographic evaluation independent of random scores.'),
('geographic_generalization','How do class balance and discrimination change across four held-out cities?','Compare leave-one-city-out tuned results and the separate stratified holdout. Inspect positive and negative counts before interpreting area metrics.',"""d=read('city_metrics')
a=d[(d.model=='tuned')&d.context].set_index('city')
a.index=a.index.map({1:'Battambang',2:'Phnom Penh',3:'Siem Reap',4:'Sihanoukville'})
display(a[['n','positive','negative','roc_auc','pr_auc','brier','calibration_bias']])
display(read('model_comparison').query("model=='tuned'")[['context','method','roc_auc','auc_low','auc_high']])
x=100*a.positive/a.n""",'Reported profit (%)','City-specific base rates vary sharply. Pooled out-of-fold AUC also compares predictions produced by different models.','Four cities cannot establish 25-province validity. Pre-launch prediction remains disabled.'),
('recommendation_optimization','Where did previous preferences fail and how do new rankings compare?','Trace the old 200 profiles. Compare the held-out 150 of 500 new synthetic cases with both common and end-to-end pools.',"""display(read('v6_preference_audit').reason.value_counts())
d=read('engine_comparison').query("split=='held_out'")
display(d[['scope','engine','top1','top3','top5','eligible_match','reserve_violations']])
assert d.budget_violations.sum()+d.reserve_violations.sum()==0
x=100*d[d.scope=='full'].set_index('engine').top5""",'Preferred type in top five (%)','All controlled top-five rates coincide. The end-to-end change is one additional preferred result over V6.','Independent relevance judgments are needed to assess usefulness.'),
('khmer_llm_benchmark','What did the installed model extract reliably?','Use 100 paired bilingual routing prompts. Count exact tool and English province matches. Include latency and separate questions with amounts.',"""d=read('llm_comparison')
q=pd.DataFrame(json.loads((out/'questions.json').read_bytes()))
a=d.merge(q[['id','amount']],on='id')
display(a.groupby('language')[['correct','province_ok','seconds','first_token','tps','resident_bytes','echo','unsupported_citation']].mean())
display(a[a.amount.notna()].groupby('language').amount_ok.agg(['size','mean']))
x=100*d.groupby('language').correct.mean()""",'Exact tool match (%)','English province spelling is a strict target for Khmer queries. Format and routing tests cannot determine fluency or factual accuracy of open-ended prose.','Keep deterministic routing safeguards. Gemma and human evaluation are pending.'),
('advanced_rag_evaluation','Do local semantic and lexical methods return evidence?','Use eight questions and five routes. Verify the actual route, count returns and inspect median latency. The first embedding call includes initialization.',"""import numpy as np
d=read('retrieval_evaluation')
v=np.load(data/'vectors.npy',allow_pickle=False)
assert v.shape==(211,384) and np.isfinite(v).all()
display(d.groupby('actual').agg({'returned':'sum','ms':['median','max']}))
assert (d.actual==d['mode']).all()
x=d.groupby('mode').ms.median()""",'Median milliseconds','Returning documents shows that retrieval ran. It does not show that evidence was relevant.','Collect independent relevance labels before computing retrieval quality metrics.'),
('financial_sensitivity_analysis','How does a seasonal volume interruption change cash?','Apply three zero-volume months to the explicit synthetic API example. Reconcile cash after setup and examine stress shocks.',"""from src.v6_5.planning import Seasonal,seasonal
q=json.loads((out/'api_examples.json').read_bytes())['financial/simulate']
s=seasonal(Seasonal(**q,volume_factors=[0]*3+[1]*9))
b=s['scenarios']['base']
assert b['seasonal_closing_cash'][2]==b['cash']-3*b['fixed']
print(s['formulas'])
display(pd.Series({k:v['operating_profit'] for k,v in s['stress'].items() if isinstance(v,dict)}))
x=pd.Series(list(map(float,b['seasonal_closing_cash'])),index=['Month '+str(i) for i in range(1,13)])""",'Simulated closing cash (USD)','Lost sales still incur fixed costs. A constant-volume result can hide early cash drawdowns.','This hypothetical scenario is for arithmetic validation only.'),
('human_evaluation_preparation','Does the review instrument cover both languages and leave responses blank?','Read the Ratings sheet and verify question IDs against the bilingual benchmark without inserting any ratings.',"""d=pd.read_excel(out/'expert_review_v6_5.xlsx',sheet_name='Ratings',engine='calamine')
q=pd.DataFrame(json.loads((out/'questions.json').read_bytes()))
assert set(d.ID)==set(q.id) and d.iloc[:,2:].isna().all().all()
display(pd.crosstab(q.expected,q.language))
x=q.language.value_counts()""",'Unrated prompts','Pairs share intent patterns. They are not independent participants.','Independent ratings are pending. Preserve blank responses until data collection.'),
('v6_5_system_performance','Which operations have repeated local timing measurements?','Use actual loopback calls and summarize only paths with repeated timings. Include desktop and mobile pass conditions.',"""d=read('api_performance')
print(d.path.nunique(),'routes',d.status.value_counts().to_dict())
b=pd.DataFrame(json.loads((out/'browser.json').read_bytes()))
assert (b.overflow==0).all() and not b.errors.map(bool).any()
display(b.groupby('width').size())
a=d.groupby('path').ms.agg(['size','median','max'])
x=a[a['size']>1]['median']""",'Median HTTP milliseconds','Loopback excludes mobile network overhead. Single calls are excluded from the latency comparison.','Concurrent and production load testing remain pending.'),
('v6_5_final_research_results','How much of the directory can support startup screening?','Reconcile directory records with the startup evidence table, survey source and executed suite. Keep these denominators separate.',"""import xml.etree.ElementTree as ET
d=read('financial_coverage')
print(json.loads((out/'counts.json').read_bytes())['monetary_rows'],'interviews with amounts')
print(ET.parse(out/'suite.xml').find('testsuite').attrib['tests'],'automated tests')
assert d.verified_observations.sum()==0
x=d.startup_evidence.value_counts()""",'Catalog entries','Historical monthly amounts do not verify the cost of launching an opportunity. Broad codes overlap mapped tags.','The research system supports discovery and scenario analysis. A prospective business cohort is still needed.')]
kernel=nb.read(next((root/'notebooks').rglob('80*')),4).metadata.kernelspec
results=[]
for n,(name,q,method,code,units,interpretation,conclusion) in enumerate(tasks,81):
 path=root/'notebooks'/f'{n}_{name}.ipynb'
 if not sys.argv[1:] or n>=int(sys.argv[1]):
  plot=f"""display(x)
fig,ax=plt.subplots(figsize=(7.4,4.1),layout='constrained')
x.astype(float).plot.barh(ax=ax,color='#08796d',width=.66)
ax.set_xlabel('{units}')
ax.spines[['right','top']].set_visible(False)
ax.set_ylabel('')
ax.axvline(0,color='#425768',lw=.7)
fig.savefig(out/'figure_{n}.png',dpi=300)
plt.close(fig)
display(Image(filename=str(out/'figure_{n}.png'),width=690))"""
  book=nb.v4.new_notebook(metadata={'kernelspec':kernel},cells=[nb.v4.new_markdown_cell(f'# {n} · {name.replace("_"," ").title()}\n## Research objective and question\n{q}\n## Dataset and methodology\n{method}'),nb.v4.new_code_cell(prefix+code),nb.v4.new_code_cell(plot),nb.v4.new_markdown_cell('## Interpretation and limitations\n'+interpretation+'\n\n## Conclusion\n'+conclusion)])
  NotebookClient(book,timeout=120,kernel_name=kernel.name,resources={'metadata':{'path':str(root)}}).execute()
  nb.write(book,path)
 b=nb.read(path,4);nb.validate(b)
 assert all(c.execution_count and all(o.output_type!='error' for o in c.outputs) for c in b.cells if c.cell_type=='code')
 assert any('image/png' in o.get('data',{}) for c in b.cells if c.cell_type=='code' for o in c.outputs)
 with Image.open(out/f'figure_{n}.png') as pic:assert round(pic.info['dpi'][0])==300
 results.append(dict(name=path.name,kernel=kernel.name,dpi=300))
 (out/'notebook_results.json').write_text(json.dumps(results,indent=2))
 print(path.name,flush=True)