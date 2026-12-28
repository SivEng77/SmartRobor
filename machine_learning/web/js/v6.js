import {directoryAuth} from './api.js'
import {t,esc as e} from './locale.js'
export const six=[
['advisor','spark','AI Business Assistant','ជំនួយការអាជីវកម្ម'],
['profile6','users','My Business Profile','ព័ត៌មានអាជីវកម្ម'],
['fit','market','Personalized Recommendations','អនុសាសន៍ផ្ទាល់ខ្លួន'],
['saved','book','Saved Businesses','អាជីវកម្មបានរក្សាទុក'],
['simulation','wallet','Business Simulator','គំរូហិរញ្ញវត្ថុ'],
['screen','shield','Risk Screening','ហានិភ័យ'],
['supply','cluster','Supplier Discovery','ស្វែងរកអ្នកផ្គត់ផ្គង់'],
['explore','dashboard','Business Categories','ប្រភេទអាជីវកម្ម']]
const pretty=k=>k.replaceAll('_',' ')
const details=(k,x)=>'<details><summary>'+e(k)+'</summary><pre>'+e(JSON.stringify(x,null,2))+'</pre></details>'
const btn=(id,label)=>'<button type="button" data-six="'+e(id)+'">'+e(label)+'</button>'
const list=(items,fn)=>items.length?items.map(fn).join(''):'<p>'+t('Nothing here yet.','មិនទាន់មានទិន្នន័យ។')+'</p>'
const fields=(keys,obj,choices={})=>keys.split(' ').map(k=>'<label>'+e(pretty(k))+(choices[k]?'<select name="'+k+'"><option value="">—</option>'+choices[k].map(x=>'<option '+(x===obj[k]?'selected':'')+'>'+e(x)+'</option>').join('')+'</select>':'<input name="'+k+'" value="'+e(obj[k]??'')+'" '+('district commune goals interests training skills schedule preferred_categories excluded_categories equipment complexity keyword business_id'.split(' ').includes(k)?'':'type="number" step="any"')+'>')+'</label>').join('')
const cards=rows=>list(rows,r=>'<article><small>Simulated USD · #'+r.rank+' · '+e(r.category)+'</small><h3>'+e(t(r.business_name,r.business_name_km))+'</h3><strong>USD '+r.financial.total_required.toLocaleString()+'</strong> · '+t('required','ទុនត្រូវការ')+'<p>'+t('Remaining','ប្រាក់សល់')+' $'+r.financial.remaining_available_budget+' · '+t('Fit','ភាពសមស្រប')+' '+r.suitability_score+' / 100</p><p>Evidence coverage '+r.evidence_coverage_pct+'% · '+(r.eligible?'Screened':'Preliminary')+'</p><div class="sixbar">'+['like','dislike','save','rate','report','relevant','unsuitable'].map((a,i)=>btn(a+'|'+r.business_id,['👍','👎','Save','Rate','Report','Relevant','Unsuitable'][i])).join('')+'</div>'+'<details><summary>'+t('Cost calculation and sources','ការគណនា និងប្រភព')+'</summary><p>Setup and inventory incl. equipment $'+e(r.financial.startup_cost)+' + working capital $'+e(r.financial.working_capital)+' = $'+e(r.financial.total_required)+'</p><p>'+e(r.citations.join(' · '))+'</p></details>'+details('Developer details',r)+btn('find|'+r.business_id,'Find suppliers')+'</article>')
function grid(rows,keys){
 if(!rows.length)return '<p>No records for this filter.</p>'
 return '<div class="sixgrid"><table><thead><tr>'+keys.map(k=>'<th>'+pretty(k)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+keys.map(k=>'<td>'+e(r[k]??'—')+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
}
export async function mountSix(node,page,title){
 let ctrl,profile,history,cat,chart
 const $=s=>node.querySelector(s)
 async function api(path,body,method=body?'POST':'GET',stream=false){
  const enable65=document.documentElement.dataset.version==='6.5'
  if(enable65&&path==='recommend'){path='personalized';body={...body,profile:profile.profile}}
  const prefix=enable65&&['chat','chat/stream','personalized'].includes(path)?'/api/v6_5/':'/api/v6/'
  const r=await fetch(prefix+path,{method,headers:{...directoryAuth(),'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined,signal:stream?ctrl.signal:undefined})
  if(!r.ok){let d=(await r.json()).detail;throw Error(Array.isArray(d)?d.map(x=>x.loc.join(' ')+' '+x.msg).join(', '):d||r.statusText)}
  if(!stream)return r.json()
  const reader=r.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer=''
  for(;;){const {value,done}=await reader.read();if(done)break;buffer+=value
   let chunks=buffer.split('\n\n');buffer=chunks.pop()
   for(let part of chunks){let [event,data]=part.split('\ndata: ');if(event==='event: result')return JSON.parse(data);$('#typing').textContent+=JSON.parse(data)+'\n'}
  }
  throw Error('Incomplete response')
 }
 async function refresh(){
  node.innerHTML='<p>Loading…</p>'
  profile=await api('profile')
  history=await api('conversations/active')
  const archives=page==='advisor'?(await api('conversations')).slice(1):[]
  cat=await api('business-categories?size=200')
  const p=profile.profile
  let content=''
  const footer='<p>Simulated USD screening · Fit is an experimental score, never a success probability.</p>'
  if(page==='advisor'){
   content='<div class="sixlayout"><section><div class="sixbar">'+btn('fresh','New conversation')+btn('new','Start over')+btn('delete','Delete chat')+btn('forget','Forget finances')+btn('copy','Copy reply')+btn('again','Regenerate')+'</div><div id="turns">'+(history.history.length?history.history.slice(-3).map(x=>'<p class="mine">'+e(x.question)+'</p><p class="answer">'+e(x.answer)+'</p>').join(''):'<h2>'+t('What would you like to start?','តើអ្នកចង់ចាប់ផ្តើមអាជីវកម្មអ្វី?')+'</h2><p>'+t('Tell me about your budget or location. You can skip any question.','សូមប្រាប់ខ្ញុំអំពីដើមទុន ឬទីតាំង។ អ្នកអាចរំលងសំណួរបាន។')+'</p>')+'</div><p id="typing" aria-live="polite"></p><div class="sixbar">'+['I have $5,000 in Battambang','Compare the first two','Explain the risks','Skip'].map(q=>btn('prompt|'+q,q)).join('')+'</div><form id="chat6"><textarea aria-label="Message" required maxlength="2500" placeholder="'+t('Ask a business question…','សួរអំពីអាជីវកម្ម…')+'"></textarea><button class="primary">'+t('Send','ផ្ញើ')+'</button>'+btn('stop','Stop')+'</form></section><section><small>PROFILE · '+profile.completeness+'%</small><h2>'+e(p.province||'Choose a province')+'</h2><p>'+e(p.currency||'')+' '+e(p.investment_budget??'Budget unknown')+'</p><progress max="100" value="'+profile.completeness+'"></progress><p>Missing · '+e(profile.missing.map(pretty).join(', ')||'None')+'</p><a href="#profile6">Edit profile →</a><hr><h3>Conversation history</h3>'+list(history.history.map((x,i)=>[x,i]).reverse(),([x,i])=>'<details><summary>'+e(x.question.slice(0,45))+'</summary>'+e(x.answer)+'</details>')+archives.map((x,i)=>'<p>'+btn('open|'+x.id,'Chat '+(i+1)+' · '+x.turns+' turns')+btn('remove|'+x.id,'Delete')+'</p>').join('')+'</section></div>'
  }
  if(page==='profile6')content='<section><h2>Profile completeness · '+profile.completeness+'%</h2><p>Optional fields · Use category IDs and comma-separated lists. Changing currency clears earlier money inputs.</p><form id="edit6"><div class="sixfields">'+fields('investment_budget currency emergency_reserve province premises preferred_categories excluded_categories skills experience_years hours_per_week business_type risk_tolerance monthly_income living_expenses commitments debt expected_monthly_income working_capital max_monthly_rent training schedule equipment employees goals district commune latitude longitude radius_m available_space language interests investment_months complexity single_supplier',p,{province:cat.provinces,currency:['USD','KHR'],premises:['own','rent'],business_type:['ONLINE','PHYSICAL','HYBRID'],risk_tolerance:['LOW','MEDIUM','HIGH'],language:['km','en'],single_supplier:['true','false']})+'</div><details><summary>Optional conversion for KHR screening</summary><p>Supply a dated quote. Simulations stay in the input currency.</p><div class="sixfields"><label>KHR per USD<input name="fx" type="number" min="0" step="any" value="'+e(p.exchange_rate?.khr_per_usd)+'"></label><label>Source<input name="fxsource" value="'+e(p.exchange_rate?.source)+'"></label><label>Observation date<input name="fxdate" type="date" value="'+e(p.exchange_rate?.observed_on)+'"></label></div></details><button class="primary">Update profile</button></form></section><section><h2>Memory</h2><p>Local storage on this device. Use a private browser profile.</p><label><input type="checkbox" id="remember" '+(profile.remember?'checked':'')+'> Remember profile preferences and saved IDs</label><label><input type="checkbox" id="fin" '+(profile.financial_consent?'checked':'')+'> Also save financial data, chats, scenarios and feedback</label>'+btn('consent','Apply consent')+btn('clear','Clear all memory')+details('View active information', {profile,history})+'</section>'
  if(page==='fit')content='<section>'+footer+'<div class="sixbar">'+[3,5,10].map(n=>btn('top|'+n,'Top '+n)).join('')+btn('compare','Compare first two')+btn('alt','Alternatives')+'</div></section>'
  if(page==='saved')content='<section>'+list(profile.saved,k=>'<p>'+e(k)+' '+btn('find|'+k,'Find suppliers')+'</p>')+'</section>'
  if(page==='explore')content='<section><p>'+cat.total+' mapped tags and registration activity groups. Activity names are examples. Only simulated costs are available.</p><input id="filter6" placeholder="Search categories" aria-label="Search categories"></section>'
  if(page==='supply')content='<section><p>Potential matches only. Verify products, terms and operating status.</p><form id="supply6"><div class="sixfields">'+fields('business_id keyword province district',{...p,business_id:'cafe'},{province:cat.provinces})+'</div><button class="primary">Search suppliers</button></form></section>'
  if(page==='screen')content='<section>Use the latest scenario or the active profile. '+btn('risk','Assess risk')+'</section>'
  if(page==='simulation')content='<section><p>Enter assumptions in one currency. Use cost per transaction and daily customers. Average transaction overrides price. Owned premises remove rent. Enter zero for absent costs.</p><form id="sim6"><div class="sixfields">'+fields('investment_budget currency emergency_reserve premises',p,{currency:['USD','KHR'],premises:['own','rent']})+fields('setup equipment equipment_credit inventory rent salary electricity marketing transportation other product_cost price average_transaction customers days months downside upside tax_interest',history.scenarios.at(-1)||{months:3,downside:0.8,upside:1.2})+'</div><button class="primary">Simulate 12 months</button></form>'+details('Previous assumptions',history.scenarios)+'</section>'
  node.innerHTML='<h1>'+e(title)+'</h1>'+content+'<p role="status" id="status6"></p><div id="out6"></div>'
  if(page==='explore'){const show=()=>$('#out6').innerHTML=grid(cat.items.filter(x=>JSON.stringify(x).toLowerCase().includes($('#filter6').value.toLowerCase())),['id','name','group','records','geographic','financial']);$('#filter6').oninput=show;show()}
  if(page==='fit')result(await api('recommend',{}))
  if(page==='advisor'&&history.last.length)result({recommendations:history.last})
 }
 function result(r){
  let h=''
  if(r.recommendations){h+='<label><input type="checkbox" id="research6"> Allow my next feedback for research review</label><p>Estimated capital in USD · Simulated costs only. Missing reserves modeled at zero.</p><div class="sixcards">'+cards(r.recommendations)+'</div>'
   if(r.excluded)h+=details('Excluded businesses',r.excluded)}
  if(r.risks)h+=grid(r.risks,['category','severity','evidence','explanation','mitigation','missing'])
  if(r.suppliers||r.MoC)for(let k of ['MoC','OSM'])h+='<h2>'+k+' · Verify independently</h2>'+list((r.suppliers||r)[k]||[],x=>'<section><strong>'+e(x.name_en||x.name_km||x.id)+'</strong><p>'+e(x.province)+' · '+e(x.matched)+'</p>'+details('Registration & evidence',x)+'</section>')
  if(r.scenarios)h+='<section><h2>Monthly scenarios · '+e(r.inputs.profile.currency)+'</h2>'+grid(Object.entries(r.scenarios).map(([scenario,v])=>({scenario,...v})),['scenario','revenue','expenses','operating_profit','break_even_revenue','funding_gap','payback'])+'<canvas id="cash6"></canvas>'+details('Stress tests',r.stress)+details('All calculations',r.scenarios)+'</section>'
  $('#out6').innerHTML=h||e('Missing inputs · '+r.missing)
  if(r.scenarios){chart?.destroy();chart=new Chart($('#cash6'),{type:'line',data:{labels:Array.from({length:12},(_,i)=>i+1),datasets:Object.entries(r.scenarios).map(([label,v],i)=>({label,data:v.cash_flow,borderColor:['#ca724e','#00867b','#355ba1'][i]}))},options:{plugins:{title:{display:true,text:'Closing cash by month · simulation'}}}})}
 }
 async function act(action,form){
  let [a,b]=action.split('|'),data=form?Object.fromEntries(new FormData(form)):{}
  if(a==='stop'){ctrl?.abort();return}
  $('#status6').textContent='Working…'
  if(a==='prompt'){$('textarea').value=b;$('textarea').focus()}
  if(a==='chat6'||a==='again'){
   let message=a==='again'?history.history.at(-1)?.question:$('textarea').value.trim()
   if(!message)throw Error('Enter a message first.')
   ctrl=new AbortController()
   const r=await api('chat/stream',{message,language:document.documentElement.lang==='km'?'km':undefined},'POST',true)
   await refresh();if(r.recommendations)result(r);return
  }
  if(a==='copy')await navigator.clipboard.writeText(history.history.at(-1)?.answer||'')
  if(a==='fresh'){await api('chat',{message:'Start a new conversation'});await refresh();return}
  if(a==='open'){const x=await api('conversations/'+b);$('#turns').innerHTML=x.history.map(r=>'<p class="mine">'+e(r.question)+'</p><p class="answer">'+e(r.answer)+'</p>').join('');$('#out6').innerHTML='';$('#status6').textContent='Archive preview · messages go to the active chat';return}
  if(a==='remove'){await api('conversations/'+b,null,'DELETE');await refresh();return}
  if(a==='delete'){await api('conversations/active',null,'DELETE');await refresh();return}
  if(a==='new'||a==='forget'||a==='clear'||a==='consent'||a==='edit6'){
   if(a==='clear'&&confirm('Delete all active and persisted information?'))await api('profile',null,'DELETE')
   if(a==='consent')await api('memory',{remember:$('#remember').checked,financial_consent:$('#fin').checked},'PUT')
   if(a==='new'){if(!confirm('Clear this profile, history and saved data?')){$('#status6').textContent='Cancelled';return}await api('chat',{message:'Start over'})}
   if(a==='forget')await api('chat',{message:'Forget my financial information'})
   if(a==='edit6'){
    for(let k in data){if(Array.isArray(profile.profile[k]))data[k]=data[k].split(',').map(x=>x.trim()).filter(Boolean);else if(!data[k])data[k]=null}
    if(data.province!==profile.profile.province)for(let k of ['latitude','longitude','district','commune','radius_m'])if(String(data[k]??'')===String(profile.profile[k]??''))delete data[k]
    if(profile.profile.currency&&data.currency!==profile.profile.currency)for(let k of 'investment_budget emergency_reserve monthly_income living_expenses commitments debt expected_monthly_income working_capital max_monthly_rent'.split(' '))delete data[k]
    data.exchange_rate=data.fx&&data.currency==='KHR'?{khr_per_usd:data.fx,source:data.fxsource,observed_on:data.fxdate}:null
    delete data.fx;delete data.fxsource;delete data.fxdate
    await api('profile',data,'PUT')
   }
   await refresh();$('#status6').textContent='Updated';return
  }
  if(a==='top')result(await api('recommend',{top_n:+b}))
  if(a==='alt')result(await api('recommend/alternatives',{}))
  if(a==='compare')result(await api('compare',{}))
  if(a==='risk')result(await api('risk/analyze',{scenario:history.scenarios.at(-1)}))
  if(a==='sim6'){
   let p={...profile.profile}
   for(let k of ['investment_budget','currency','emergency_reserve','premises']){p[k]=data[k]||null;delete data[k]}
   if(p.currency!==profile.profile.currency)p={currency:p.currency,investment_budget:p.investment_budget,emergency_reserve:p.emergency_reserve,premises:p.premises}
   for(let k in data)if(!data[k])delete data[k]
   result(await api('financial/simulate',{profile:p,...data}))
  }
  if(a==='find'||a==='supply6')result(await api('suppliers',b?{business_id:b}:{business_id:data.business_id,keyword:data.keyword,profile:{province:data.province||null,district:data.district||null}}))
  if(['like','dislike','save','report','unsuitable','relevant','rate'].includes(a))await api('feedback',{business_id:b,action:a,research_consent:$('#research6')?.checked||false,rating:a==='rate'?Number(prompt('Rating 1–5')):null,reason:['report','unsuitable'].includes(a)?prompt('Reason')||'':''})
  if($('#research6'))$('#research6').checked=false;$('#status6').textContent='Done'
 }
 const fail=err=>{$('#status6').textContent=err.name==='AbortError'?'Stopped':err.message}
 node.onclick=ev=>{let a=ev.target.closest('[data-six]');if(a)act(a.dataset.six).catch(fail)}
 node.onsubmit=ev=>{ev.preventDefault();act(ev.target.id,ev.target).catch(fail)}
 await refresh()
}