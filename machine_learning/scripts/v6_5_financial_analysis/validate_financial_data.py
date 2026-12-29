"""Post-audit data checks and version deltas. Never modify the input survey."""
import json,hashlib,platform,shutil,subprocess,psutil,os
from pathlib import Path
import pandas as pd
from src.v6_5.data import OUT,DATA,ROOT,province
from src.v6_5.bench import available
from src.directory import connect
def quality():
 audit=pd.read_csv(OUT/'dataset_audit.csv')
 before=pd.read_csv(ROOT/'reports/v6/dataset_utilization.csv')
 before['path']=before.path.str.replace(chr(92),'/',regex=False)
 delta=audit[['path','bytes','sha256','dates']].merge(before[['path','bytes']],on='path',suffixes=('_v65','_v6'),how='left')
 delta['difference']=delta.bytes_v65-delta.bytes_v6
 delta.to_csv(OUT/'version_history.csv',index=False)
 raw=pd.read_stata(next((ROOT/'datasets/raw').glob('*.dta')),convert_categoricals=False)
 labels=pd.read_stata(next((ROOT/'datasets/raw').glob('*.dta')),columns=['city','a41a1'])
 d=pd.read_csv(DATA/'business_financial_observations.csv')
 pd.crosstab(labels.city,labels.a41a1).to_csv(OUT/'city_activity_mix.csv')
 pd.crosstab(labels.city,raw.n7).to_csv(OUT/'city_label_counts.csv')
 d.groupby('city')[['monthly_revenue','monthly_salary','monthly_electricity','reported_net_amount']].median().to_csv(OUT/'city_scale_check.csv')
 cols=['d4','n2a','n2c','CMBn2a','CMBn2b','n7a']
 pd.DataFrame([dict(field=k,negative_codes=int((raw[k]<0).sum()),missing=int(raw[k].isna().sum()),accepted=int((raw[k]>=0).sum()),zeros=int((raw[k]==0).sum())) for k in cols]).to_csv(OUT/'negative_response_codes.csv',index=False)
 with connect() as c:
  locations=pd.read_sql_query('select province,latitude,longitude from locations',c)
  acts=pd.read_sql_query('select code,description from activities',c)
  loc=locations.province.value_counts(dropna=False).rename_axis('original').reset_index()
  loc['canonical']=loc.original.map(lambda v:province(v) if pd.notna(v) else None)
  loc.to_csv(OUT/'province_crosswalk.csv',index=False)
  q=dict(negative_sentinels=int((raw[cols]<0).sum().sum()),multiple_activity_answers=int(d.multiple_activity_answers.sum()),unique_interviews=int(raw.idstd.nunique()),duplicate_firm_ids=int(raw.idstd.duplicated().sum()),missing_province=int(locations.province.isna().sum()),unmapped_province=int(loc[loc.original.notna()&loc.canonical.isna()]['count'].sum()),invalid_latitude=int((locations.latitude.abs()>90).sum()),invalid_longitude=int((locations.longitude.abs()>180).sum()),missing_coordinates=int(locations.latitude.isna().sum()),codes_with_multiple_descriptions=int((acts.groupby('code').description.nunique()>1).sum()),descriptions_with_multiple_codes=int((acts.groupby('description').code.nunique()>1).sum()),byte_changes=int((delta.difference.fillna(0)!=0).sum()))
  (OUT/'validation.json').write_text(json.dumps(q,indent=2))
 print(q)
 hw=dict(cpu=platform.processor(),memory=psutil.virtual_memory().total,available=psutil.virtual_memory().available,disk_free=shutil.disk_usage(ROOT).free,models=available(),python=platform.python_version())
 try:
  import winreg
  with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:hw['cpu']=winreg.QueryValueEx(key,'ProcessorNameString')[0]
  hw['gpu']=subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader'],text=True).strip()
 except OSError:pass
 (OUT/'hardware.json').write_text(json.dumps(hw,indent=2))
if __name__=='__main__':quality()