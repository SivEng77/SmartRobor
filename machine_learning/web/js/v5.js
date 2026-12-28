import {directoryAuth} from './api.js'
import {t,esc as e,fmt} from './locale.js'
export const aiPages=[
 ['assistant','spark','AI Business Assistant','ជំនួយការអាជីវកម្ម'],
 ['suppliers','users','Supplier Discovery','ស្វែងរកអ្នកផ្គត់ផ្គង់'],
 ['reports','document','Business Reports','របាយការណ៍អាជីវកម្ម'],
 ['knowledge','book','Knowledge Base','មូលដ្ឋានចំណេះដឹង'],
 ['ai-evaluation','cluster','AI Evaluation','វាយតម្លៃ AI'],
 ['settings','cpu','Settings','ការកំណត់']]
const sessions=[{turns:[],context:{}}]
let index=0,language='',useLLM=true,rag=true,controller,chart
const ask=(en,km)=>t(en,km)
const session=()=>sessions[index]
const pretty=x=>'<pre>'+e(JSON.stringify(x,null,2))+'</pre>'
const btn=(act,label,cls='')=>`<button class="${cls}" type="button" data-ai="${act}">${e(label)}</button>`
const fields=['investment_budget','emergency_reserve','max_monthly_rent','available_space','latitude','longitude','radius_m']
const lang=()=>`<select aria-label="Language" data-lang><option value="">Auto</option><option value="km" ${language==='km'?'selected':''}>ខ្មែរ</option><option value="en" ${language==='en'?'selected':''}>English</option></select>`
async function call(path,body,signal){
 const response=await fetch('/api/v5/'+path,{method:body?'POST':'GET',headers:{...directoryAuth(),'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined,cache:'no-store',redirect:'error',signal})
 if(!response.ok){const err=await response.json();throw Error(response.status+' · '+JSON.stringify(err.detail))}
 return response
}
const get=async(path,body)=>(await call(path,body)).json()
const sourceName=s=>{
 if(/directory|companies\.sqlite/.test(s))return 'Ministry of Commerce Cambodia'
 if(/census/.test(s))return 'Cambodia Economic Census 2022'
 if(/points|osm/i.test(s))return 'OpenStreetMap'
 if(/world.bank|analytic\.csv/i.test(s))return 'World Bank'
 if(/financial|simulated/i.test(s))return 'SmartRobor Financial Simulation'
 if(/guide\.json/.test(s))return 'SmartRobor · '+t('Business guide','មគ្គុទ្ទេសក៍អាជីវកម្ម')
 return /[\\/]/.test(s)?'SmartRobor · '+t('Research methods','វិធីសាស្ត្រស្រាវជ្រាវ'):s
}
const sources=(items=[])=>items.length?'<details class="sr-sources"><summary>'+t('Evidence','ប្រភពព័ត៌មាន')+' · '+items.length+'</summary>'+items.map(r=>`<details><summary>${e(sourceName(r.source))}</summary><p>${e(r.text?.includes('_')&&!r.text.includes(' ')?t('Directory query','ការស្វែងរកក្នុងបញ្ជី'):r.text)}</p><small>${e(r.status)} · ${e(r.record_id||r.id)} ${e(r.limitations)}</small></details>`).join('')+'</details>':''
const avatar='<img class="sr-avatar" src="/ui-static/assets/logo.svg" alt="SmartRobor">'
function markdown(raw){
 return raw.split('\n').map(line=>{
  const tag=line.startsWith('### ')?'h4':line.startsWith('## ')?'h3':'p'
  const safe=e(line.replace(/^#{2,3} /,'')).replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>').replace(/^- /,'• ')
  return '<'+tag+'>'+safe+'</'+tag+'>'
 }).join('')
}
function reply(d,table){
 const rows=d.data?.recommendations||[],km=d.context.language==='km',l=(en,kh)=>km?kh:en
 const name=r=>km?r.business_name_km:r.business_name
 let content=markdown(d.answer)
 if(rows.length){
  const parts=d.answer.split('\n## ')
  const intro=parts[0].split('\n### ')[0]
  const cards=rows.map(r=>`<div class="sr-option"><div><b>${r.rank} · ${e(name(r))}</b><strong>${e(r.suitability_score)}/100</strong></div>
  <p>${e(r.explanation)}</p><p>${e(r.competition_evidence)}</p>
  <p class="sr-risk">${l('Risk','ហានិភ័យ')} · ${e(r.risk_factors?.join(' '))}</p>
  <details><summary>${l('Strengths, limitations and next steps','ចំណុចល្អ ដែនកំណត់ និងជំហានបន្ទាប់')}</summary>
  ${['advantages','disadvantages','recommended_actions'].map(k=>'<p>'+e(r[k]?.join(' '))+'</p>').join('')}</details></div>`).join('')
  const values=table([l('Option','ជម្រើស'),l('Required','ទុនត្រូវការ'),l('Remaining','នៅសល់'),l('Monthly fixed','ចំណាយថេរ'),l('Break-even sales','ចំណូលរួចថ្លៃ')],rows.map(r=>[name(r),...['total_required','remaining_available_budget','monthly_fixed_cost','break_even_revenue'].map(k=>r.financial[k])]))
  content=markdown(intro)+'<h4>'+l('Simulated comparison · USD','តារាងប្រៀបធៀបតាមគំរូ · ដុល្លារ')+'</h4><div class=sr-financial>'+values+'</div>'+cards+(parts[1]?markdown('## '+parts[1]):'')
 }
 if(d.data?.comparison?.length)content+=table([l('Profile','អាជីវកម្ម'),l('Required','ទុន'),l('Monthly fixed','ចំណាយថេរ'),l('Space (m²)','ទំហំ (ម²)')],d.data.comparison.map(r=>[r.name,r.required,r.monthly,r.space]))
 if(d.data?.items?.length)content+=table([l('Source','ប្រភព'),l('Business','អាជីវកម្ម'),l('Province','ខេត្ត')],d.data.items.map(r=>[r.source,r.name_en||r.local_name||r.name_km,r.province]))
 const base=d.data?.base||d.data?.personal_scenario?.base
 if(base){
  const vals=Object.entries(base).filter(([,v])=>typeof v==='number'||(typeof v==='string'&&Number.isFinite(Number(v))))
  if(vals.length)content+=table([l('Scenario','សេណារីយ៉ូ'),l('Amount','ចំនួន')],vals.map(([k,v])=>[k.replaceAll('_',' '),v]))
 }
 return content+sources(d.citations)
}
function cards(items,table){
 return items.map(r=>`<section><h3>#${r.rank} · ${e(r.business_name)} · ${e(r.business_name_km)}</h3><progress value="${r.suitability_score}" max="100"></progress><p>${e(r.explanation)}</p>${table(['SIMULATED · USD','Amount'],['startup_cost','working_capital','total_required','monthly_fixed_cost','remaining_available_budget','break_even_revenue'].map(k=>[k.replaceAll('_',' '),r.financial[k]]))}<p>OSM · ${r.registry.mapped_in_radius} / ${r.registry.radius_m} m · MoC · ${r.registry.registered} · ${e(r.registry.category)}</p></section>`).join('')
}
function profile(provinces,ctx){
 return `<div class="vfFields"><label>${t('Province','ខេត្ត')}<select name="province"><option></option>${provinces.map(r=>`<option value="${e(r.province)}" ${ctx.province===r.province?'selected':''}>${e(t(r.province,r.km))}</option>`).join('')}</select></label>
 <label>Currency<select name="currency"><option></option>${['USD','KHR'].map(k=>`<option ${ctx.currency===k?'selected':''}>${k}</option>`).join('')}</select></label>
 ${fields.map((k,i)=>`<label>${t(k.replaceAll('_',' '),['ដើមទុន','ប្រាក់បម្រុង','ថ្លៃជួល','ផ្ទៃក្រឡា','រយៈទទឹង','រយៈបណ្តោយ','ចម្ងាយ'][i])}<input type="number" step="any" name="${k}" value="${e(ctx[k])}"></label>`).join('')}
 <label>Top<select name="top_n">${[1,2,3,4,5,6,7,8,9,10].map(n=>`<option ${(ctx.top_n||5)===n?'selected':''}>${n}</option>`).join('')}</select></label></div>`
}
function financial(ctx){
 const form=document.querySelector('#vfFinance')
 if(!form)return
 const f=Object.fromEntries([...new FormData(form)].filter(([,v])=>v!=='').map(([k,v])=>[k,Number(v)]))
 session().finance=f
 if(!Object.keys(f).length)return
 return {...f,investment_budget:ctx.investment_budget,emergency_reserve:ctx.emergency_reserve,currency:ctx.currency||'USD'}
}
async function exportReport(format,ctx){
 const payload=Object.fromEntries(['province','district','commune','currency','top_n','preferred_categories','risk_tolerance','experience_level','experience_years','business_type','expected_monthly_income','working_capital_months',...fields].filter(k=>ctx[k]!=null).map(k=>[k,ctx[k]]))
 payload.language=language||ctx.language||document.documentElement.lang||'en'
 const resp=await call('business-report',{...payload,format,finance:financial(ctx),use_llm:useLLM,use_rag:rag})
 const link=document.createElement('a')
 link.href=URL.createObjectURL(await resp.blob());link.download='SmartRobor-V5.'+format;link.click()
 setTimeout(()=>URL.revokeObjectURL(link.href),2000)
}
export async function mountAI(root,page,title,table){
 chart?.destroy()
 root.innerHTML='<h1>'+e(title)+'</h1><p class="modelState"></p><p role="alert"></p><div class="vfBody"></div>'
 const $=s=>root.querySelector(s),body=$('.vfBody'),err=$('[role=alert]')
 const providers=await get('providers'),kb=await get('knowledge/status')
 $('.modelState').textContent=(providers.ollama_available?providers.ollama_model+' · local':'Ollama offline')+'  /  '+providers.configured+'  /  '+(kb.ready?kb.chunks+' indexed passages':'Index unavailable')
 root.onchange=ev=>{
  const node=ev.target
  if(node.hasAttribute('data-lang'))language=node.value
  if(node.id==='vfLLM')useLLM=node.checked
  if(node.id==='vfRag')rag=node.checked
  if(node.id==='vfSession'){controller?.abort();index=Number(node.value);draw()}
 }
 if(page==='assistant'){root.classList.add('sr-chat');$('.modelState').hidden=true}
 if(page==='settings'){
  body.innerHTML='<section><h2>'+t('Session settings','ការកំណត់')+'</h2><div class="actions">'+lang()+'<label><input type="checkbox" id="vfLLM" '+(useLLM?'checked':'')+'> LLM</label><label><input type="checkbox" id="vfRag" '+(rag?'checked':'')+'> RAG</label></div><p>'+t('Applies to assistant and reports until reload. No external sharing.','ប្រើរហូតដល់ផ្ទុកទំព័រឡើងវិញ។')+'</p>'+pretty({...providers,system:await get('system/info')})+'</section>'
  return
 }
 if(page==='ai-evaluation'){
  const data=await get('evaluation')
  body.innerHTML='<section><h2>'+t('Generated test scenarios','សំណួរសាកល្បង')+'</h2>'+pretty(data)+'</section>'
  return
 }
 const provinces=await (await fetch('/api/v4/locations/provinces',{headers:directoryAuth()})).json()
 if(page==='suppliers'||page==='knowledge'){
  const supply=page==='suppliers'
  body.innerHTML=`<section><p>${supply?t('Wholesale candidates only. Confirm product fit and availability.','បេក្ខជនលក់ដុំ។ សូមផ្ទៀងផ្ទាត់ផលិតផល។'):e(kb.embedding)}</p>
  <form class="actions"><input aria-label="Search" placeholder="${supply?'Company name':'Question'}" name="q" ${supply?'':'required'}>
  <select name="province"><option value="">${t('All provinces','គ្រប់ខេត្ត')}</option>${provinces.map(r=>'<option>'+e(r.province)+'</option>').join('')}</select>
  ${supply?'':'<select name="mode"><option>hybrid</option><option>keyword</option><option>vector</option></select>'}
  <button class="primary">${t('Search','ស្វែងរក')}</button></form></section><div id="vfResults"></div>`
  $('form').onsubmit=async ev=>{
   ev.preventDefault();err.textContent=''
   const args=Object.fromEntries([...new FormData(ev.target)].filter(([,v])=>v))
   const output=$('#vfResults')
   output.innerHTML='…'
   try{
    const result=await get(supply?'suppliers/search':'knowledge/search',args)
    if(!result.items.length){output.textContent=t('No matching records','គ្មានទិន្នន័យត្រូវគ្នា');return}
    output.innerHTML=supply?'<section><h2>'+fmt(result.total)+'</h2>'+table(['ID','Company','ខ្មែរ','Province'],result.items.map(r=>[r.registration_id,r.name_en,r.name_km,r.province]))+'</section>':'<section>'+ (sources(result.items)||t('No evidence','គ្មានភស្តុតាង'))+'</section>'
   }catch(ex){err.textContent=ex.message;output.innerHTML=''}
  }
  if(supply)$('form').requestSubmit()
  return
 }
 const values=()=>{
  const ctx={...session().context}
  for(const [key,value] of new FormData($('#vfProfile'))){
   if(key==='province'&&ctx.province!==value){delete ctx.district;delete ctx.commune}
   if(value==='')delete ctx[key]
   else ctx[key]=fields.includes(key)||key==='top_n'?Number(value):value
  }
  return ctx
 }
 const samples=['ដើមទុន ៥០០០ ដុល្លារ នៅបាត់ដំបង គួររកស៊ីអ្វី? សូមណែនាំចំនួន ៣','រកក្រុមហ៊ុនបច្ចេកវិទ្យានៅសៀមរាប','How is break-even revenue calculated?','Find potential suppliers for a coffee shop']
 function draw(){
  const current=session()
  const profileBox='<form id="vfProfile">'+profile(provinces,current.context)+'</form><details><summary>'+t('Financial scenario · optional','សេណារីយ៉ូហិរញ្ញវត្ថុ')+'</summary><form id="vfFinance" class="actions">'+['equipment_cost','initial_inventory','setup_cost','monthly_rent','monthly_salary','monthly_utilities','other_monthly_cost','contribution_margin','monthly_revenue'].map(k=>'<label>'+k.replaceAll('_',' ')+(k==='contribution_margin'?' (0–1)':'')+'<input type="number" min="0" step="any" name="'+k+'" value="'+e(current.finance?.[k]??'')+'"></label>').join('')+'</form></details>'
  const exports=['html','pdf','json'].map(k=>btn('export-'+k,k.toUpperCase())).join('')
  if(page==='reports'){
   body.innerHTML='<section><div class="actions">'+lang()+'</div>'+profileBox+'<p>'+t('Simulated physical profiles require USD and site coordinates.','ការគណនាសន្មតត្រូវការប្រាក់ដុល្លារ និងទីតាំង។')+'</p><div class="actions">'+btn('preview',t('Preview','មើលរបាយការណ៍'),'primary')+exports+'</div></section><div id="vfPreview"></div>'
   return
  }
  body.innerHTML=`<section class="chat">
   <div class="sr-controls">${btn('new',t('＋ New chat','＋ សន្ទនាថ្មី'),'sr-new')}<select aria-label="History" id="vfSession">${sessions.map((s,i)=>`<option value="${i}" ${i===index?'selected':''}>${i+1} · ${e(s.turns[0]?.message.slice(0,32)||t('New chat','សន្ទនាថ្មី'))}</option>`).join('')}</select>${lang()}${btn('clear',t('Clear','សម្អាត'))}</div>
   <div id="vfLog" aria-live="polite">
    ${!current.turns.length?`<div class="sr-welcome">${avatar}<h2>${t('What would you like to explore?','តើអ្នកចង់ស្វែងយល់អំពីអ្វី?')}</h2><p>${t('Start with your budget and province, or ask a question in Khmer.','សូមប្រាប់ពីដើមទុន និងខេត្ត ឬសួរសំណួរអំពីអាជីវកម្ម។')}</p>
    <div class="sr-samples">${samples.map((v,i)=>btn('suggest-'+i,v+' ↗')).join('')}</div></div>`:''}
    ${current.turns.map((turn,i)=>`<div class="question">${e(turn.message)}</div><article data-turn="${i}" lang="${turn.result.context.language}"><div class="sr-by">${avatar} SmartRobor</div>${reply(turn.result,table)}
    <div class="sr-tools">${btn('copy-'+i,t('Copy','ចម្លង'))}${i===current.turns.length-1?btn('retry',t('↻ Regenerate','↻ ឆ្លើយម្ដងទៀត')):''}${turn.result.data?.recommendations?.length&&!turn.result.missing.length?exports:''}</div>
    <details class="sr-dev"><summary>${t('Developer details','ព័ត៌មានបច្ចេកទេស')}</summary>${pretty({request:turn.payload,response:turn.result})}</details></article>`).join('')}
    <div id="vfLive" role="status"></div>
   </div>
   <div class="sr-dock"><details class="sr-profile"><summary>${t('Business profile & location','ព័ត៌មានអាជីវកម្ម និងទីតាំង')}</summary>${profileBox}</details>
   <form id="vfAsk"><textarea aria-label="Message" rows="2" required maxlength="600" placeholder="${t('Message SmartRobor…','សួរ SmartRobor…')}"></textarea>
   ${btn('stop',t('■ Stop','■ បញ្ឈប់'))}<button class="primary">${t('Send ↑','ផ្ញើ ↑')}</button></form>
   <small>${t('Check simulated costs against local quotes.','សូមផ្ទៀងផ្ទាត់តម្លៃប៉ាន់ស្មាននៅទីតាំងជាក់ស្តែង។')}</small></div></section>`
  const log=$('#vfLog')
  if(current.turns.length>1)log.scrollTop=log.querySelector('article:last-of-type').offsetTop-8
  $('#vfAsk textarea').onkeydown=ev=>{if(ev.key==='Enter'&&!ev.shiftKey&&!ev.isComposing){ev.preventDefault();$('#vfAsk').requestSubmit()}}
  $('#vfAsk').onsubmit=ev=>{ev.preventDefault();const message=$('#vfAsk textarea').value.trim();if(message)send({message,language:language||null,context:values(),finance:financial(values()),use_rag:rag,use_llm:useLLM})}
 }
 async function send(payload,retry=false){
  controller?.abort()
  const own=controller=new AbortController(),current=session()
  current.last=payload;err.textContent=''
  const live=$('#vfLive'),form=$('#vfAsk'),log=$('#vfLog')
  form.classList.add('sending');form.querySelector('textarea').disabled=true
  const pending=document.createElement('div')
  pending.className='question';pending.textContent=payload.message
  live.before(pending)
  live.className='thinking';live.textContent=t('Checking evidence…','កំពុងពិនិត្យប្រភព…')
  log.scrollTop=log.scrollHeight
  try{
   const response=await call('chat/stream',payload,own.signal)
   const stream=response.body.pipeThrough(new TextDecoderStream()).getReader()
   let buffer=''
   for(;;){
    const {value,done}=await stream.read()
    if(done)break
    buffer+=value
    const events=buffer.split('\n\n');buffer=events.pop()
    for(const item of events){
     const [type,line]=item.split('\n'),value=JSON.parse(line.slice(6))
     if(type==='event: error')throw Error(value.detail)
     if(own.signal.aborted)return
     if(type==='event: delta'){
      if(live.className){live.className='';live.textContent=''}
      live.textContent+=value
      log.scrollTop=log.scrollHeight
     }
     if(type==='event: result'){
      if(retry&&current.turns.at(-1)?.payload===payload)current.turns.pop()
      current.turns.push({message:payload.message,result:value,payload})
      current.context=value.context
      if(current===session()&&controller===own)draw()
      return
     }
    }
   }
   throw Error('Stream ended early')
  }catch(ex){pending.remove();live.className='';live.textContent='';if(current===session())err.textContent=ex.name==='AbortError'?t('Stopped','បានបញ្ឈប់'):ex.message}finally{form.classList.remove('sending');form.querySelector('textarea').disabled=false}
 }
 root.onclick=async ev=>{
  const node=ev.target.closest('[data-ai]')
  if(!node)return
  const [cmd,arg]=node.dataset.ai.split('-')
  err.textContent=''
  try{
   if(cmd==='new'){controller?.abort();index=sessions.push({turns:[],context:{}})-1;draw()}
   if(cmd==='clear'){controller?.abort();sessions[index]={turns:[],context:{}};draw()}
   if(cmd==='suggest'){$('#vfAsk textarea').value=samples[Number(arg)];$('#vfAsk textarea').focus()}
   if(cmd==='stop'){controller?.abort();$('#vfLive').textContent='';$('#vfLive').className=''}
   if(cmd==='copy'){await navigator.clipboard.writeText(session().turns[Number(arg)].result.answer);node.textContent='✓'}
   if(cmd==='retry'&&session().turns.length)await send(session().turns.at(-1).payload,true)
   if(cmd==='export'||cmd==='preview'){
    node.disabled=true
    if(cmd==='export'){const turn=node.closest('article')?.dataset.turn;await exportReport(arg,turn==null?values():session().turns[Number(turn)].result.context)}
    else{
     const ctx=values()
     const args=Object.fromEntries(['province','currency','top_n','preferred_categories',...fields].filter(k=>ctx[k]!=null).map(k=>[k,ctx[k]]))
     const d=await get('business-report',{...args,finance:financial(ctx),language:language||ctx.language||'en',use_llm:useLLM,use_rag:rag})
     $('#vfPreview').innerHTML='<section><canvas></canvas>'+cards(d.recommendations,table)+d.sections.map(([k,v])=>'<details><summary>'+e(k)+'</summary>'+pretty(v)+'</details>').join('')+'</section>'
     chart?.destroy();chart=new Chart($('#vfPreview canvas'),{type:'bar',data:{labels:d.recommendations.map(r=>r.business_name),datasets:[{label:'Simulated capital · USD',data:d.recommendations.map(r=>r.financial.total_required),backgroundColor:'#147769'}]}})
    }
   }
  }catch(ex){err.textContent=ex.message}finally{node.disabled=false}
 }
 draw()
}