import {directoryAuth} from './api.js'
import {t,esc as e} from './locale.js'
export const lab=[
 ['overview65','dashboard','Dataset Overview','ទិដ្ឋភាពទិន្នន័យ'],
 ['inventory65','book','Dataset Inventory','បញ្ជីទិន្នន័យ'],
 ['quality65','shield','Data Quality','គុណភាពទិន្នន័យ'],
 ['taxonomy65','cluster','Business Taxonomy','ចំណាត់ថ្នាក់អាជីវកម្ម'],
 ['finance65','wallet','Financial Data','ទិន្នន័យហិរញ្ញវត្ថុ'],
 ['collect65','users','Business Data Collection','ស្ទង់មតិអាជីវកម្ម'],
 ['responses65','book','Survey Responses','ចម្លើយស្ទង់មតិ'],
 ['import65','document','Import Dataset','នាំចូលទិន្នន័យ'],
 ['validate65','shield','Data Validation','ពិនិត្យទិន្នន័យ'],
 ['mapping65','cluster','Category Mapping','ផ្គូផ្គងប្រភេទ'],
 ['sources65','book','Data Sources','ប្រភពទិន្នន័យ'],
 ['versions65','history','Dataset Version History','ប្រវត្តិកំណែ'],
 ['models65','cpu','Model Evaluation','វាយតម្លៃគំរូ'],
 ['search65','spark','Evidence Search','ស្វែងរកភស្តុតាង'],
 ['season65','market','Seasonal Cash Flow','សាច់ប្រាក់តាមរដូវ']]
const btn=(id,label)=>'<button type="button" data-lab="'+e(id)+'">'+e(label)+'</button>'
const pretty=k=>k.replaceAll('_',' ')
const opts=(xs,selected)=>xs.map(x=>'<option '+(x===selected?'selected':'')+' value="'+e(x)+'">'+e(x)+'</option>').join('')
const sum=xs=>xs.reduce((a,b)=>a+Number(b),0)
function counts(xs,k){const r={};for(let x of xs)r[x[k]]=(r[x[k]]||0)+1;return r}
function mean(xs,k,field){return Object.fromEntries([...new Set(xs.map(x=>x[k]))].map(a=>{let values=xs.filter(x=>x[k]===a);return [a,sum(values.map(x=>x[field]))/values.length]}))}
let token=''
export async function mountLab(node,page,title){
 let charts=[],step=0,answers={},batch,preview,pg=1
 const $=s=>node.querySelector(s)
 const needs=['responses65','import65','validate65','mapping65','versions65','models65','search65'].includes(page)
 node.innerHTML='<div class="lheading"><div><small>SMARTROBOR AI 6.5</small><h1>'+e(title)+'</h1></div><a href="#collect65">'+t('Business survey','ស្ទង់មតិ')+' ↗</a></div>'+(needs?'<details id="role"><summary>Researcher access</summary><label>Private research token<input type="password" id="secret" autocomplete="off"></label>'+btn('login','Use token')+btn('logout','Lock')+'<p>Research functions require a configured server token. This tab keeps it in memory.</p></details>':'')+'<p id="lstatus" role="status">Loading…</p><div id="lbody"></div>'
 const body=$('#lbody'),status=$('#lstatus')
 async function api(path,data,privateRoute=false,raw=false){
  const headers={...directoryAuth(),'Content-Type':'application/json'}
  if(privateRoute)headers['X-Research-Token']=token
  const r=await fetch('/api/v6_5/'+path,{headers,method:data?'POST':'GET',body:data?JSON.stringify(data):undefined})
  if(!r.ok){if(r.status===403){token='';if($('#role'))$('#role').open=true}const d=(await r.json()).detail;throw Error(Array.isArray(d)?d.map(x=>x.loc.slice(1).join(' ')+' '+x.msg).join(', '):d||'Unable to load')}
  return raw?r:await r.json()
 }
 function plot(name,data,type='bar'){
  const box=document.createElement('section')
  box.innerHTML='<h3>'+e(name)+'</h3><div class="lplot"><canvas aria-label="'+e(name)+'"></canvas></div>'
  $('#plots').append(box)
  charts.push(new Chart(box.querySelector('canvas'),{type,data:{labels:Object.keys(data),datasets:[{label:name,data:Object.values(data),borderColor:'#00897a',backgroundColor:['#027569','#46aa9d','#6093b8','#de9d53','#5b669c','#349785']}]},options:{maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{y:{beginAtZero:true},x:{ticks:{maxTicksLimit:10}}}}}))
 }
 function table(rows,keys,action){
  if(!rows.length)return '<p>'+t('No matching records.','មិនមានទិន្នន័យសមស្រប។')+'</p>'
  return '<div class="ltable"><table><thead><tr>'+keys.map(k=>'<th>'+e(pretty(k))+'</th>').join('')+(action?'<th>Review</th>':'')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+keys.map(k=>'<td>'+e(typeof r[k]==='object'&&r[k]?JSON.stringify(r[k]):r[k]??'—')+'</td>').join('')+(action?'<td>'+action(r)+'</td>':'')+'</tr>').join('')+'</tbody></table></div>'
 }
 const config={
 inventory65:['datasets','dataset source rows columns bytes usage missing_pct duplicate_pct'],
 sources65:['datasets/sources','dataset source dates usage path limitations'],
 quality65:['datasets/quality','table rows columns missing_pct duplicate_pct geographic_coverage category_coverage error'],
 taxonomy65:['categories','id group name name_km synonyms skills records financial'],
 responses65:['admin/survey/responses','id created status origin data'],
 validate65:['admin/survey/responses','id status data'],
 mapping65:['admin/categories','code example records candidate status review chosen'],
 versions65:['admin/history','at actor action ref']}
 const meta=await api('datasets/coverage')
 let types,fields
 async function dataTable(){
  let [route,ks]=config[page],keys=ks.split(' ')
  if(!$('#lquery'))body.innerHTML='<section><form id="filters"><input id="lquery" aria-label="Filter records" placeholder="Search or filter"><select aria-label="Sort by" id="lsort">'+opts(keys)+'</select><label><input type="checkbox" id="desc"> Descending</label><button>Apply</button></form><div id="lt"></div></section>'
  const search=$('#lquery').value|| (page==='validate65'?'duplicate_review':'')
  const res=await api(route+'?'+new URLSearchParams({q:search,page:pg,size:12,sort:$('#lsort').value,desc:$('#desc').checked}),null,route.startsWith('admin'))
  let act
  if(['responses65','validate65'].includes(page))act=r=>['approved','needs_correction','rejected'].map(k=>btn('review|'+r.id+'|'+k,pretty(k))).join('')
  if(page==='mapping65')act=r=>'<select aria-label="Category" id="map'+e(r.code)+'">'+opts(['',...types.map(x=>x.id)],r.chosen||r.candidate)+'</select>'+btn('map|'+r.code+'|accept','Accept')+btn('map|'+r.code+'|reject','Reject')
  $('#lt').innerHTML='<p>'+res.total+' records · Page '+pg+'</p>'+table(res.items,keys,act)+(pg>1?btn('prev','Previous'):'')+(pg*12<res.total?btn('next','Next'):'')+(page==='responses65'?btn('export','Export approved CSV'):'')
  if(page==='versions65'){
   const files=(await api('datasets?size=200')).items
   $('#lt').insertAdjacentHTML('beforeend','<h3>Compare source snapshots</h3><select id="va" aria-label="First source">'+opts(files.map(x=>x.path))+'</select><select id="vb" aria-label="Second source">'+opts(files.map(x=>x.path))+'</select>'+btn('diff','Compare')+'<div id="diff"></div>')
  }
 }
 function survey(){
  const names=[t('Business details','ព័ត៌មានអាជីវកម្ម'),t('Startup capital','ដើមទុនដំបូង'),t('Monthly expenses','ចំណាយប្រចាំខែ'),t('Revenue','ចំណូល'),t('Outcomes','លទ្ធផល'),t('Consent','ការយល់ព្រម')]
  const lists={category:types.map(x=>x.id),province:meta.provinces,currency:['KHR','USD'],status:['operating','paused','closed'],profitability:['profit','loss','even','unknown']}
  const text='district commune size expansion closure_reason challenges seasonality'.split(' ')
  function control(f){
   let k=f.key,v=answers[k]??'',label=t(f.en,f.km)
   if(k==='consent')return '<label><input type="checkbox" required name="consent"> '+t('I agree to research use and approved export.',f.km)+'</label>'
   let required=['category','province'].includes(k)?' required':''
   return '<label>'+e(label)+(required?' *':'')+(lists[k]?'<select name="'+k+'"'+required+'><option value="">—</option>'+lists[k].map(x=>{let r=k==='category'?types.find(y=>y.id===x):null;return '<option value="'+e(x)+'" '+(x===v?'selected':'')+'>'+e(r?t(r.name_en||r.name,r.name_km||r.name):x)+'</option>'}).join('')+'</select>':'<input name="'+k+'" value="'+e(v)+'" type="'+(text.includes(k)?'text':k==='closure_date'?'date':k==='observation_month'?'month':'number')+'" step="any" '+(k==='reported_profit'?'':'min="0"')+'>')+'</label>'
  }
  body.innerHTML='<section><small>'+t('Step','ជំហាន')+' '+(step+1)+' / 6</small><progress max="6" value="'+(step+1)+'"></progress><h2>'+names[step]+'</h2><p>'+t('Voluntary business research. Skip sensitive questions. Use one currency. Do not enter personal identifiers.','ការស្រាវជ្រាវនេះស្ម័គ្រចិត្ត។ អ្នកអាចរំលងសំណួររសើប។ ប្រើរូបិយប័ណ្ណតែមួយ និងកុំបញ្ចូលព័ត៌មានផ្ទាល់ខ្លួន។')+'</p>'+(step===5?'<p>'+t('Authorized researchers may review costs and export approved records. Keep your receipt to correct or withdraw. Previously exported copies require contacting the researcher.','អ្នកស្រាវជ្រាវអាចពិនិត្យចំណាយ និងនាំចេញកំណត់ត្រាដែលបានអនុម័ត។ រក្សាបង្កាន់ដៃដើម្បីកែ ឬដកព័ត៌មាន។ សូមទាក់ទងអ្នកស្រាវជ្រាវចំពោះច្បាប់ចម្លងដែលនាំចេញរួច។')+'</p>':'')+'<form id="survey65"><div class="lfields">'+fields.filter(f=>f.step===step).map(control).join('')+'</div><div class="lrow">'+(step?btn('back',t('Back','ថយក្រោយ')):'')+'<button class="primary">'+(step===5?t('Submit','ដាក់ស្នើ'):t('Continue','បន្ត'))+'</button>'+btn('draft',t('Save draft','រក្សាទុកព្រាង'))+btn('load',t('Restore draft','បើកព្រាង'))+btn('erase',t('Delete draft','លុបព្រាង'))+'</div></form></section><details><summary>'+t('Correct or withdraw','កែ ឬដកព័ត៌មាន')+'</summary><label>ID<input id="cid"></label><label>'+t('Receipt','បង្កាន់ដៃ')+'<input type="password" id="proof"></label>'+btn('withdraw',t('Withdraw','ដកព័ត៌មាន'))+(step===5?btn('correct',t('Replace using completed form','កែដោយប្រើទម្រង់ថ្មី')):'')+'</details>'
 }
 function capture(){
  for(let el of $('#survey65').elements)if(el.name){if(!el.value)delete answers[el.name];else answers[el.name]=el.type==='checkbox'?el.checked:el.value}
 }
 async function render(){
  charts.forEach(x=>x.destroy());charts=[]
  status.textContent='';body.innerHTML=''
  if(needs&&!token&&['responses65','mapping65','validate65','versions65','import65'].includes(page)){$('#role').open=true;status.textContent='Enter a researcher token to continue.';return}
  if(['collect65','mapping65','season65'].includes(page))types=(await api('categories?size=200')).items
  if(config[page])return dataTable()
  if(page==='collect65'){fields=(await api('survey/schema')).fields;survey();return}
  if(page==='overview65'){
   body.innerHTML='<div class="lstats">'+[['Dataset files',meta.datasets],['Registered records',meta.MoC],['Mapped businesses',meta.OSM],['Activity records',meta.activities],['Interviews with amounts',meta.monetary_rows],['Unclassified activities',meta.unclassified],['Possible duplicates',meta.possible_duplicates],['Survey submissions',meta.survey_count],['Reviewed surveys',meta.reviewed],['Duplicate files',meta.duplicate_files],['Jurisdictions',meta.provinces.length],['Distinct entities','Unresolved']].map(([a,b])=>'<section><small>'+a+'</small><strong>'+b.toLocaleString()+'</strong></section>').join('')+'</div><p>Registry and map records can overlap. Source totals include linked activities. Financial figures are self-reports.</p><div id="plots"></div>'
   const ds=(await api('datasets?size=200')).items,ts=(await api('categories?size=200')).items
   plot('Dataset usage',counts(ds,'usage'))
   plot('Startup evidence',{Simulated:meta.simulated,Missing:meta.unavailable,Verified:meta.verified_startup})
   plot('Mapped records by province',meta.mapped_by_province)
   plot('Highest missing field rates (%)',Object.fromEntries(ds.filter(x=>x.missing_pct).sort((a,b)=>b.missing_pct-a.missing_pct).slice(0,8).map(x=>[x.dataset.slice(0,19),+x.missing_pct])))
   plot('Business types by group',counts(ts,'group'))
   plot('MoC activity codes',{Suggested:meta.distinct_codes-meta.unclassified_codes,Unclassified:meta.unclassified_codes})
   plot('Survey review',{Received:meta.survey_count,Reviewed:meta.reviewed,Approved:meta.approved})
  }
  if(page==='finance65')body.innerHTML='<section><h2>'+meta.monetary_rows+' interviews with reported amounts</h2><p>ISBS 2024 · Four cities · KHR as documented. Counts below show responses per field. Large scale differences need review. No verified startup templates.</p><a href="#season65">Simulate any business →</a>'+table(meta.observed,['business_type','rows','cities','revenue','salary','electricity','net_amount'])+'</section>'
  if(page==='import65')body.innerHTML='<section><h2>Import consented survey responses</h2><p>Use the Responses sheet or a matching UTF-8 CSV. Up to 500 rows and 1.3 MB. Duplicates enter review. Keep the returned receipts private.</p><input type="file" id="lfile" aria-label="Survey file" accept=".csv,.xlsx">'+btn('preview','Validate and preview')+'<div id="preview"></div></section>'
  if(page==='search65')body.innerHTML='<section><form id="searchlab"><label>Question<input required name="query" maxlength="500"></label><label>Method<select name="mode">'+opts(['reranked','hybrid','bm25','keyword','vector'])+'</select></label><label>Province<select name="province">'+opts(['',...meta.provinces])+'</select></label><label><input type="checkbox" name="company"> Exact directory search</label><button>Search</button></form><div id="matches"></div></section>'
  if(page==='models65'){
   const available=await api('models/availability'),m=await api('models/evaluation')
   body.innerHTML='<section><h2>Local model lab</h2><p>'+(!available.online?'Ollama offline':available.models.length?'Choose an installed model for a live routing probe.':'No models installed')+'</p>'+(available.models.length?'<select aria-label="Installed model" id="model65">'+opts(available.models)+'</select><select aria-label="Test prompt" id="probe65">'+opts(Array.from({length:100},(_,i)=>[i+'-km',i+'-en']).flat())+'</select>'+btn('probe','Run live probe'):'')+'<div id="probeResult"></div><p>Historical profit labels cover four cities. No pre-launch prediction is enabled. Routing tests use structured outputs. Retrieval results measure speed only.</p></section><div id="plots"></div>'
   plot('Random CV · ROC-AUC',Object.fromEntries(m.model_comparison.filter(x=>x.context==='True'&&x.method==='stratified').map(x=>[x.model,+x.roc_auc])))
   plot('Tuned model · pooled ROC-AUC',Object.fromEntries(m.model_comparison.filter(x=>x.context==='True'&&x.model==='tuned').map(x=>[x.method,+x.roc_auc])))
   plot('Held-out top-five match rate',Object.fromEntries(m.engine_comparison.filter(x=>x.split==='held_out'&&x.scope==='full').map(x=>[x.engine,+x.top5])))
   plot('Qwen routing match rate',mean(m.llm_comparison,'language','correct'))
   plot('Retrieval mean latency (ms)',mean(m.retrieval_evaluation,'mode','ms'))
  }
  if(page==='season65'){
   const keys='investment_budget emergency_reserve setup equipment inventory rent salary electricity marketing transportation other product_cost price customers days months tax_interest'.split(' ')
   body.innerHTML='<section><h2>Monthly assumptions</h2><p>Use zero only for a known zero. Price and product cost are per transaction. Monthly volume factors multiply daily customers. No survey amount is filled in automatically.</p><form id="seasonlab"><div class="lfields"><label>Business<input name="business_type" required list="types65"><datalist id="types65">'+opts(types.map(x=>x.name))+'</datalist></label><label>Currency<select name="currency">'+opts(['USD','KHR'])+'</select></label>'+keys.map(k=>'<label>'+pretty(k)+'<input name="'+k+'" type="number" min="0" step="any" '+(k==='tax_interest'?'':'required')+'></label>').join('')+'</div><label>12 monthly volume factors<input required name="volume_factors" value="1,1,1,1,1,1,1,1,1,1,1,1"></label><button>Calculate scenarios</button></form><div id="seasonresult"></div></section><div id="plots"></div>'
  }
 }
 const draftKey='sr65draft'
 async function act(action,form){
  const [a,b,c]=action.split('|')
  const data=form?Object.fromEntries(new FormData(form)):{}
  status.textContent=t('Working…','កំពុងដំណើរការ…')
  if(a==='login'||a==='logout'){token=a==='login'?$('#secret').value:'';$('#secret').value='';batch=null;preview=null;$('#role').open=false;return render()}
  if(['filters','prev','next'].includes(a)){pg=a==='filters'?1:pg+(a==='prev'?-1:1);await dataTable()}
  if(a==='diff'){let ds=(await api('datasets?size=200')).items.filter(x=>[$('#va').value,$('#vb').value].includes(x.path));$('#diff').innerHTML=table(ds,['path','sha256','rows','bytes','dates'])}
  if(a==='review'||a==='map'){
   await api(a==='review'?'admin/survey/review':'admin/categories/review',a==='review'?{id:b,status:c}:{code:b,decision:c,category:$('#map'+b).value||null},true);await dataTable()
  }
  if(a==='export'){const res=await api('admin/survey/export',null,true,true);let link=document.createElement('a');link.href=URL.createObjectURL(await res.blob());link.download='approved.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000)}
  if(['survey65','back','draft','correct'].includes(a))capture()
  if(a==='draft'&&confirm(t('Save these private answers in this browser on this device?','រក្សាទុកចម្លើយឯកជនក្នុងកម្មវិធីរុករកនេះឬ?'))){delete answers.consent;localStorage.setItem(draftKey,JSON.stringify({answers,step}))}
  if(a==='load'){let d=JSON.parse(localStorage.getItem(draftKey));if(!d)throw Error(t('No saved draft.','គ្មានព្រាង។'));answers=d.answers;step=d.step;survey()}
  if(a==='erase')localStorage.removeItem(draftKey)
  if(a==='back'){step--;survey()}
  if(a==='survey65'){
   if(step<5){step++;survey()}
   else{
    const r=await api('survey',answers)
    localStorage.removeItem(draftKey);answers={};step=0
    body.innerHTML='<section><h2>'+t('Submitted for review','បានដាក់ស្នើដើម្បីពិនិត្យ')+'</h2><p>'+t('Keep these private for withdrawal or correction.','រក្សាព័ត៌មាននេះសម្រាប់កែ ឬដកទិន្នន័យ។')+'</p><p>ID '+e(r.id)+'</p><p>Receipt '+e(r.receipt)+'</p>'+btn('reset',t('Return to survey','ត្រឡប់ទៅការស្ទង់មតិ'))+'</section>'
   }
  }
  if(a==='reset')survey()
  if(a==='withdraw'||a==='correct'){await api('survey/change',{id:$('#cid').value,receipt:$('#proof').value,action:a,replacement:a==='correct'?answers:null});answers={};step=0;localStorage.removeItem(draftKey);survey()}
  if(a==='preview'){preview=null;$('#preview').innerHTML='';
   let file=$('#lfile').files[0];if(!file||file.size>1350000)throw Error('Choose a CSV or XLSX up to 1.3 MB.')
   const content=await new Promise((resolve,reject)=>{let f=new FileReader();f.onload=()=>resolve(f.result.split(',')[1]);f.onerror=reject;f.readAsDataURL(file)})
   batch={format:file.name.toLowerCase().split('.').pop(),content}
   preview=await api('datasets/import/preview',batch,true)
   $('#preview').innerHTML='<p>'+preview.count+' rows · '+preview.duplicates+' possible duplicates</p>'+table(preview.sample,['category','province','currency','observation_month'])+btn('confirm','Confirm import')
  }
  if(a==='confirm'){if(!preview)throw Error('Validate the file first.');let r=await api('datasets/import/confirm',{...batch,preview_id:preview.preview_id},true);$('#preview').innerHTML='<p>'+r.imported+' submitted for review</p>'+table(r.receipts,['id','receipt']);batch=null}
  if(a==='probe'){$('#probeResult').textContent='';let x=await api('admin/models/benchmark',{model:$('#model65').value,question_id:$('#probe65').value},true);$('#probeResult').innerHTML=table([x],['model','id','tool','correct','first_token','seconds','tps'])}
  if(a==='searchlab'){
   if(!data.province)delete data.province
   if(data.company){data.company_name=data.query;delete data.company}
   const x=await api('knowledge/search',data)
   $('#matches').dataset.query=data.query
   $('#matches').innerHTML='<h3>'+e(x.provider)+'</h3>'+(x.items.length?x.items.map(r=>'<article><p>'+e(r.text)+'</p><small>'+e(r.source)+' · '+e(r.record_id??r.id)+'</small>'+(x.provider==='SQL'?'':btn('vote|'+r.id+'|yes','Relevant')+btn('vote|'+r.id+'|no','Irrelevant'))+'</article>').join(''):'<p>No relevant records found.</p>')
  }
  if(a==='vote')await api('knowledge/feedback',{query:$('#matches').dataset.query,document_id:b,relevant:c==='yes'},true)
  if(a==='seasonlab'){
   data.profile={};for(let k of ['currency','emergency_reserve','investment_budget']){data.profile[k]=data[k];delete data[k]}
   if(!data.tax_interest)delete data.tax_interest
   data.volume_factors=data.volume_factors.split(',').map(x=>x.trim())
   let x=await api('financial/simulate',data)
   $('#seasonresult').innerHTML='<h3>User assumptions · '+e(data.profile.currency)+'</h3>'+table(Object.entries(x.scenarios).map(([name,v])=>({name,...v})),['name','revenue','operating_profit','break_even_units','seasonal_shortage'])+'<p>'+e(x.formulas.join(' · '))+'</p>'
   charts.forEach(x=>x.destroy());charts=[];$('#plots').innerHTML=''
   for(let [k,v] of Object.entries(x.scenarios))plot(k+' closing cash',Object.fromEntries(v.seasonal_closing_cash.map((x,i)=>[i+1,+x])),'line')
  }
  status.textContent=t('Done','រួចរាល់')
 }
 function fail(err){status.textContent=err.message;if($('#role')&&err.message.includes('authorization'))$('#role').open=true}
 node.onchange=ev=>{if(ev.target.id==='lfile'){preview=null;batch=null;$('#preview').innerHTML=''}}
 node.onclick=ev=>{let b=ev.target.closest('[data-lab]');if(b)act(b.dataset.lab).catch(fail)}
 node.onsubmit=ev=>{ev.preventDefault();act(ev.target.id,ev.target).catch(fail)}
 await render().catch(fail)
}