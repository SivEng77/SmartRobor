"""Exercise every V6.5 method over loopback. All writes target temporary stores."""
import socket,tempfile,threading,secrets,os,json,time,csv,base64
from pathlib import Path
import uvicorn,httpx
from src.directory import ROOT
out=ROOT/'reports/v6_5'
with tempfile.TemporaryDirectory(dir=ROOT/'.workbook') as tmp,socket.socket() as sock:
 key=secrets.token_hex(32)
 os.environ.update(SMARTROBOR_RESEARCH_TOKEN=key,V65_SURVEY_DB=str(Path(tmp)/'survey.db'),V6_DB=str(Path(tmp)/'memory.db'))
 from api.main import app
 sock.bind(('127.0.0.1',0))
 server=uvicorn.Server(uvicorn.Config(app,log_level='error'))
 thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True);thread.start()
 path='/api/v6_5/'
 headers={'X-Research-Token':key}
 if os.getenv('SMARTROBOR_TOKEN'):headers['Authorization']='Bearer '+os.environ['SMARTROBOR_TOKEN']
 results=[]
 examples={}
 try:
  for _ in range(100):
   if server.started:break
   time.sleep(.05)
  with httpx.Client(base_url='http://127.0.0.1:'+str(sock.getsockname()[1])+path,headers=headers,timeout=90,trust_env=False) as c:
   def call(k,q=None,record=True):
    start=time.perf_counter()
    r=c.get(k) if q is None else c.post(k,json=q)
    elapsed=(time.perf_counter()-start)*1000
    if r.status_code!=200:raise RuntimeError(k,r.status_code,r.text[:130])
    assert r.headers.get('x-request-id') and r.headers.get('x-engine')=='6.5'
    results.append(dict(path=k,method=r.request.method,status=r.status_code,ms=round(elapsed,3),provider=r.headers.get('x-provider')))
    if record:examples[k]=q
    return r
   for name in 'health datasets datasets/sources datasets/quality system/status datasets/coverage categories categories/financial-coverage survey/schema admin/survey/responses admin/survey/export admin/history admin/categories models/availability models models/evaluation'.split():call(name)
   p=dict(investment_budget=6000,emergency_reserve=800,currency='USD',province='Kampot',preferred_categories=['coffee shop'])
   scenario=dict(business_type='custom',profile=p,setup=250,equipment=100,inventory=100,rent=150,salary=100,electricity=50,transportation=0,marketing=0,other=0,price=5,product_cost=2,customers=10,days=20,tax_interest=0)
   for k in ['recommend','recommend/explain','personalized']:call(k,dict(profile=p))
   for k in ['chat','chat/stream']:call(k,dict(message='I have $5000 in Kampot'))
   for k in ['financial/simulate','financial/estimate']:call(k,scenario)
   row=dict(category='cafe',province='Kampot',consent=True)
   rec=call('survey',row,False).json()
   call('admin/survey/review',dict(id=rec['id'],status='approved'),False)
   call('survey/change',dict(id=rec['id'],receipt=rec['receipt'],action='withdraw'),False)
   batch=dict(format='csv',content=base64.b64encode(b'category,province,consent\ncafe,Kep,true').decode())
   ticket=call('datasets/import/preview',batch,False).json()['preview_id']
   call('datasets/import/confirm',batch|dict(preview_id=ticket),False)
   call('admin/categories/review',dict(code='563',decision='reject'),False)
   doc=call('knowledge/search',dict(query='working capital',mode='bm25')).json()['items'][0]
   call('knowledge/feedback',dict(query='working capital',document_id=doc['id'],relevant=True),False)
   call('admin/models/benchmark',dict(question_id='0-en',model='qwen3:4b'))
   assert set(x['path'] for x in results)=={x[len(path):] for x in app.openapi()['paths'] if x.startswith(path)}
   for _ in range(10):
    for k in ['health','datasets/coverage','recommend','financial/simulate','knowledge/search']:call(k,examples[k],False)
   (out/'api_examples.json').write_text(json.dumps(examples,indent=2))
   with (out/'api_performance.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
   print(len(results),len(set(x['path'] for x in results)))
 finally:server.should_exit=True;thread.join(6)