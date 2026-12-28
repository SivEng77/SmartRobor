import {t,esc as e,fmt} from './locale.js'
import {directoryAuth} from './api.js'

export const directoryPages=[
 ['directory','book','Business Directory','បញ្ជីអាជីវកម្ម'],
 ['registered','users','Registered Companies','ក្រុមហ៊ុនចុះបញ្ជី'],
 ['nearby','market','Nearby Businesses','អាជីវកម្មនៅក្បែរ'],
 ['taxonomy','cluster','Business Categories','ប្រភេទអាជីវកម្ម'],
 ['statistics','dashboard','Business Statistics','ស្ថិតិអាជីវកម្ម'],
 ['insights','market','Market Intelligence','ព័ត៌មានទីផ្សារ'],
 ['matching','compare','Business Matching','ផ្គូផ្គងអាជីវកម្ម'],
 ['coverage','book','Dataset Coverage','វិសាលភាពទិន្នន័យ'],
 ['evaluation','cpu','ML Evaluation','វាយតម្លៃម៉ូដែល']
]
export function linkContext(r){
 const v=r.registry
 if(!v)return ''
 const params=new URLSearchParams({category:v.category,province:v.province,district:v.district||'',commune:v.commune||''})
 return `<p>OSM · V4 · ${v.mapped_in_radius} / ${v.radius_m} m</p><p>MoC · ${e(v.category)} · ${e(v.commune||v.district||v.province)} · ${v.registered} ${t('registered','ចុះបញ្ជី')} · ${v.without_gps} ${t('without GPS','គ្មាន GPS')}</p>
 <p>${t('Potential complements','ទីតាំងគាំទ្រ')} · ${e(Object.entries(r.location_evidence.selected.complements).map(([k,n])=>k+' '+n).join(' · '))}</p>
 <details><summary>${t('Missing evidence','ភស្តុតាងខ្វះ')}</summary>${Object.entries(r.missing_reasons).map(([k,v])=>'<p>'+e(k)+' · '+e(v)+'</p>').join('')}</details>
 <a href="#directory" data-related="${e(params)}">${t('Explore Related Businesses','ស្វែងរកអាជីវកម្មពាក់ព័ន្ធ')}</a>`
}
let related
document.addEventListener('click',ev=>{const a=ev.target.closest('[data-related]');if(a)related=new URLSearchParams(a.dataset.related)})
async function api(path,body,token){
 const headers=directoryAuth()
 if(token)headers['X-Review-Token']=token
 if(body)headers['Content-Type']='application/json'
 const res=await fetch('/api/v4/'+path,{headers,method:body?'POST':'GET',body:body?JSON.stringify(body):undefined,cache:'no-store',redirect:'error'})
 if(!res.ok)throw Error(res.status===403?t('Review access required','ត្រូវការសិទ្ធិ'):t('Check filters and coordinates','ពិនិត្យទីតាំង')+' · '+res.status)
 return res.json()
}
const btn=(k,v)=>`<button type="button" data-act="${e(k)}">${e(v)}</button>`
const options=values=>values.map(v=>'<option>'+e(v)+'</option>').join('')
const select=(key,label,values=[])=>`<select aria-label="${label}" name="${key}"><option value="">${label}</option>${options(values)}</select>`
const address=r=>[r.commune,r.district,r.province].filter(Boolean).join(' · ')||t('Unknown area','មិនស្គាល់ទីតាំង')
const name=r=>r.name_en||r.local_name||r.name_km||r.id
const label=k=>({
 registered:t('Registered companies','ក្រុមហ៊ុនបានចុះបញ្ជី'),total:t('Directory records','កំណត់ត្រាទាំងអស់'),mapped:t('Mapped locations','ទីតាំងលើផែនទី'),companies:t('MoC companies','ក្រុមហ៊ុនក្នុងបញ្ជី'),
 companies_without_gps:t('Companies without GPS','ក្រុមហ៊ុនគ្មាន GPS'),known_province:t('Known province','ស្គាល់ខេត្ត'),unmatched:t('No candidate','គ្មានគូផ្គូផ្គង'),possible_osm_duplicates:t('Possible OSM duplicates','ទីតាំងអាចស្ទួន'),
 verified_matches:t('Verified matches','គូបានផ្ទៀងផ្ទាត់'),potential_matches:t('Pairs for review','គូត្រូវពិនិត្យ'),
 years:t('Registrations by year','ការចុះបញ្ជីតាមឆ្នាំ'),provinces:t('Records by province','កំណត់ត្រាតាមខេត្ត'),categories:t('Categories','ប្រភេទ'),precision:t('Location precision','កម្រិតទីតាំង'),
 registered_in_province:t('Registered in province','ចុះបញ្ជីក្នុងខេត្ត'),mapped_in_radius:t('Mapped in radius','ទីតាំងក្នុងរង្វង់'),without_gps:t('Without GPS','គ្មាន GPS'),
 with_gps:t('With GPS','មាន GPS'),source_url:t('Source record','ប្រភព'),registered_date:t('Registration date','ថ្ងៃចុះបញ្ជី')
})[k]||k.replaceAll('_',' ')
const gps=r=>r.latitude!=null&&r.longitude!=null&&['MAPPED_LOCATION','VERIFIED_GPS'].includes(r.location_precision)
function identity(r){
 return `<small>${r.source==='OSM'?'OpenStreetMap':'MoC · '+e(r.registration_status)} · ${e(r.registration_id||r.source_id)}</small>
 <h3>${r.highlight?.length?'<mark>'+e(name(r))+'</mark>':e(name(r))}</h3>
 ${r.name_km!==name(r)?e(r.name_km):''}<p>${e(r.categories)}<br>${e(address(r))}</p>
 <div class="tags"><span>${gps(r)?e(r.location_precision):t('GPS unavailable','គ្មាន GPS')}</span>
 <span>${t('Operation unverified','មិនទាន់ផ្ទៀងផ្ទាត់')}</span>
 ${r.match_status==='UNMATCHED'?'':'<span>'+e(r.match_status.replaceAll('_',' '))+'</span>'}</div>
 ${r.distance_m==null?'':'<b>'+fmt(r.distance_m,0)+' m</b>'}`
}
const coords='<input aria-label="Latitude" name="latitude" type="number" step="any" value="11.5564"><input aria-label="Longitude" name="longitude" type="number" step="any" value="104.9282"><input aria-label="Radius in metres" name="radius_m" type="number" min="1" max="50000" value="1000">'
export async function mountDirectory(root,page,title,geo,table,cats){
 root.innerHTML='<h1>'+e(title)+'</h1><p>'+t('Partial MoC registry · © OpenStreetMap contributors · Registration does not confirm operation.','បញ្ជីពាណិជ្ជកម្មមិនពេញលេញ · ការចុះបញ្ជីមិនបញ្ជាក់ថាកំពុងដំណើរការទេ។')+'</p><div role="alert"></div><div class="panel"></div><div class="output"></div>'
 const panel=root.querySelector('.panel'),out=root.querySelector('.output'),error=root.querySelector('[role=alert]')
 const showError=err=>{error.textContent=err.message;out.innerHTML=''}
 const pairs=o=>table([t('Measure','រង្វាស់'),t('Value','តម្លៃ')],Object.entries(o).filter(([,v])=>v!==null&&typeof v!=='object').map(([k,v])=>[label(k),v]))
 let num=1
 if(page==='taxonomy'||page==='evaluation'){
  const data=await api(page==='taxonomy'?'business-subcategories':'evaluation')
  panel.innerHTML='<section>'+table(Object.keys(data[0]),data.map(Object.values))+'</section>'
  return
 }
 if(['statistics','coverage'].includes(page)){
  const data=await api('businesses/statistics')
  panel.innerHTML='<section>'+pairs(data)+'</section>'
  for(const k of (page==='coverage'?['precision','provinces']:['years','categories','provinces'])){
   const box=document.createElement('section')
   box.innerHTML='<h2>'+label(k)+'</h2><div style="height:310px"><canvas></canvas></div>'
   out.append(box)
   new Chart(box.querySelector('canvas'),{type:'bar',data:{labels:Object.keys(data[k]).map(x=>['None','null'].includes(x)?t('Unknown','មិនស្គាល់'):x),datasets:[{label:label(k),data:Object.values(data[k]),backgroundColor:'#14796f'}]},options:{maintainAspectRatio:false,responsive:true}})
  }
  return
 }
 if(page==='matching'){
  panel.innerHTML='<section class="actions"><input type="password" autocomplete="off" placeholder="Review token">'+btn('load',t('Load pairs','បង្ហាញគូ'))+btn('prev','←')+btn('next','→')+'</section>'
  root.onclick=async ev=>{
   const action=ev.target.dataset.act
   if(!action)return
   const token=panel.querySelector('input').value
   try{
    error.textContent=''
    if(action==='prev')num=Math.max(1,num-1)
    if(action==='next')num++
    if(action.includes('|')){
     const [decision,moc,osm]=action.split('|')
     await api('matches/review',{decision,moc,osm},token)
    }
    const list=await api('matches?page='+num,null,token)
    out.innerHTML=list.map(r=>`<section><div class="pair"><div>${identity(r.left)}</div><div>${identity(r.right)}</div></div>
    <h3>${e(r.status)} · ${r.score} / 100</h3><p>${e(Object.entries(r.evidence).map(([k,v])=>label(k)+' · '+(v==null||v.length===0?'—':v)).join(' / '))}</p><div class="actions">${['VERIFIED_MATCH','REJECTED','MANUAL_REVIEW'].map((k,i)=>btn([k,r.moc,r.osm].join('|'),[t('Approve','យល់ព្រម'),t('Reject','បដិសេធ'),t('Uncertain','មិនច្បាស់')][i])).join('')}</div><small>${e(r.history.map(h=>h.reviewed_at+' '+h.decision).join(' · '))}</small></section>`).join('')||'—'
   }catch(err){out.innerHTML='';showError(err)}
  }
  return
 }
 const provinces=geo.map(g=>g.name).sort()
 if(page==='insights'){
  panel.innerHTML='<section><form class="filters">'+select('province','Province',provinces)+select('category','Category',cats.map(c=>c.category))+coords+'<input name="district" placeholder="District · ខណ្ឌ"><input name="commune" placeholder="Commune · ឃុំ"><button class="primary">'+t('Analyze','វិភាគ')+'</button></form></section>'
  const f=panel.querySelector('form')
  f.elements.province.value='Phnom Penh';f.elements.category.value='cafe'
  f.onsubmit=async ev=>{
   ev.preventDefault()
   try{
    error.textContent=''
    const data=await api('market-intelligence',Object.fromEntries(new FormData(f)))
    out.innerHTML='<div class="pair"><section><h2>OSM · V3</h2>'+pairs(data.mapped.selected)+'</section><section><h2>MoC + OSM · V4</h2>'+pairs(data.registry)+'</section></div>'
   }catch(err){out.innerHTML='';showError(err)}
  }
  f.requestSubmit()
  return
 }
 const groups=await api('business-categories')
 const tabs=[t('All businesses','ទាំងអស់'),'MoC '+t('Registered','ចុះបញ្ជី'),'OpenStreetMap',t('Without GPS','គ្មាន GPS'),t('Verified matches','បានផ្ទៀងផ្ទាត់'),t('Nearby','នៅក្បែរ')]
 panel.innerHTML=`<section><div class="actions">${tabs.map((v,i)=>btn('tab'+i,v)).join('')}</div>
 <form><div class="filters"><input name="q" type="search" placeholder="${t('Name or registration ID','ឈ្មោះ ឬលេខចុះបញ្ជី')}" maxlength="140" list="suggest"><datalist id="suggest"></datalist>
 ${select('province',t('Province','ខេត្ត'),provinces)}${select('district',t('District','ស្រុក'))}${select('commune',t('Commune','ឃុំ'))}
 ${select('category',t('Category','ប្រភេទ'),groups.map(g=>g.category))}${select('source',t('Source','ប្រភព'),['MoC','OSM'])}
 ${select('registration_status',t('Status','ស្ថានភាព'),['REGISTERED','ARCHIVED','DISSOLVED'])}
 <select name="has_coordinates" aria-label="GPS"><option value="">GPS</option><option value="true">GPS ✓</option><option value="false">GPS —</option></select>
 ${select('sort_by',t('Sort','តម្រៀប'),['name','registered_date','province'])}${select('sort_order','↕',['asc','desc'])}
 <label><input type="checkbox" name="fuzzy" value="true"> ${t('Similar spelling','ឈ្មោះស្រដៀង')}</label></div>
 <fieldset hidden><legend>Latitude · Longitude · Radius (m)</legend><div class="filters">${coords}</div></fieldset>
 <div class="actions"><button class="primary">${t('Search','ស្វែងរក')}</button>${btn('clear',t('Clear','សម្អាត'))}${btn('cards',t('Cards','កាត'))}${btn('table',t('Table','តារាង'))}${btn('map',t('Map','ផែនទី'))}</div></form></section>`
 const f=panel.querySelector('form'),fields=f.elements,field=f.querySelector('fieldset')
 let tab=page==='registered'?1:page==='nearby'?5:0,mode='cards',data,map,serial=0,compare=[]
 function setTab(n){
  tab=n
  field.hidden=field.disabled=n!==5
  fields.source.value=n===1?'MoC':n===2?'OSM':''
  fields.registration_status.value=n===1?'REGISTERED':''
  fields.has_coordinates.value=n===3?'false':''
  panel.querySelectorAll('[data-act^=tab]').forEach((b,i)=>b.classList.toggle('primary',i===n))
 }
 async function cascade(key){
  const params=new URLSearchParams({province:fields.province.value})
  for(const k of key==='province'?['district','commune']:['commune']){
   fields[k].length=1
   if(!fields.province.value)continue
   if(k==='commune'){
    if(!fields.district.value)continue
    params.set('district',fields.district.value)
   }
   const list=await api('locations/'+k+'s?'+params)
   fields[k].insertAdjacentHTML('beforeend',options(list.map(r=>r[k])))
  }
 }
  const buttons=r=>'<div class="actions">'+btn('detail:'+r.id,t('View details','ព័ត៌មាន'))+btn('similar:'+r.id,t('Find similar','ស្រដៀង'))+btn('compare:'+r.id,t('Compare','ប្រៀបធៀប'))+(gps(r)?btn('pin:'+r.id,t('Map','ផែនទី')):'')+'</div>'
 function draw(items=data.items){
  map?.remove();map=null
  out.innerHTML=`<div class="actions"><strong>${fmt(data.total)} · ${num} / ${Math.max(1,Math.ceil(data.total/12))}</strong>${btn('prev','←')}${btn('next','→')}</div><div class="focus"></div>`
  if(mode==='table'){
   out.insertAdjacentHTML('beforeend','<section>'+table(['ID',t('Name','ឈ្មោះ'),'MoC / OSM',t('Area','ទីតាំង'),'GPS','m'],items.map(r=>[r.id,name(r),r.source,address(r),gps(r)?'✓':'—',r.distance_m]))+'</section>')
   out.querySelectorAll('tbody tr').forEach((tr,i)=>tr.firstChild.innerHTML=btn('detail:'+items[i].id,items[i].id))
  }else if(mode==='map'){
   const points=items.filter(gps)
   out.insertAdjacentHTML('beforeend','<section><p>'+points.length+' / '+items.length+' · '+t('Mapped on this page','មានទីតាំងលើទំព័រនេះ')+'</p><div id="pins" style="height:400px"></div></section>')
   map=L.map(out.querySelector('#pins'),{attributionControl:false}).setView([12.6,104.9],7)
   geo.forEach(g=>L.polygon(g.rings,{weight:1,color:'#22887d'}).addTo(map).bindTooltip(g.name))
   const markers=points.map(r=>{
    const label=document.createElement('span');label.textContent=name(r)
    return L.circleMarker([r.latitude,r.longitude],{radius:7,color:'#173765',fillOpacity:.85}).addTo(map).bindPopup(label)
   })
   if(points.length)map.fitBounds(L.featureGroup(markers).getBounds(),{maxZoom:14,padding:[25,25]})
  }else out.insertAdjacentHTML('beforeend','<div class="cards">'+items.map(r=>'<section>'+identity(r)+buttons(r)+'</section>').join('')+'</div>')
 }
 async function load(){
  const id=++serial
  error.textContent=''
  const params=new URLSearchParams([...new FormData(f)].filter(([,v])=>v))
  if(tab===5 && params.get('has_coordinates')==='false'){throw Error(t('Use the Without GPS tab for administrative search','សូមប្រើផ្ទាំងគ្មាន GPS'))}
  if(tab===4)params.set('match_status','VERIFIED_MATCH')
  params.set('page',num);params.set('page_size',12)
  const result=await api('businesses/'+(tab===5?'nearby':'search')+'?'+params)
  if(serial!==id)return
  data=result;draw()
  panel.querySelector('datalist').innerHTML=options(data.suggestions.filter(Boolean))
 }
 f.onsubmit=ev=>{ev.preventDefault();num=1;load().catch(showError)}
 f.onchange=ev=>{if(['province','district'].includes(ev.target.name))cascade(ev.target.name).catch(showError)}
 root.onclick=async ev=>{
  const [act,id]=(ev.target.dataset.act||'').split(':')
  if(!act)return
  try{
   if(!data && !act.startsWith('tab') && act!=='clear')return
   if(act.startsWith('tab')||act==='clear'){
    if(act==='clear'){f.reset();compare=[];mode='cards';await cascade('province')}
    setTab(Number(act[3])||0);num=1;await load()
   }else if(['cards','map','table'].includes(act)){mode=act;draw()}
   else if(act==='prev'||act==='next'){num=Math.max(1,Math.min(Math.ceil(data.total/12),num+(act==='prev'?-1:1)));await load()}
   else if(id){
    const r=await api('businesses/'+id)
    const focus=out.querySelector('.focus')
    if(act==='pin'){mode='map';draw([r]);out.scrollIntoView({block:'center'});return}
    if(act==='detail')focus.innerHTML='<section>'+identity(r)+pairs(r)+'<p>'+t('Missing fields','ព័ត៌មានខ្វះ')+' · '+e(r.quality.map(label).join(' · '))+'</p><p>'+e(r.activities.map(a=>a.code+' · '+a.description).join(' / '))+'</p><p>'+e(r.locations.map(a=>a.source+' · '+a.location_precision).join(' / '))+'</p>'+r.locations.filter(a=>gps(a)&&a.id!==r.id).map(a=>btn('pin:'+a.id,t('View branch','មើលសាខា')+' · '+a.id)).join('')+buttons(r)+'</section>'
    if(act==='similar'){
     const list=await api('businesses/'+id+'/similar')
     focus.innerHTML='<section>'+list.map(a=>btn('detail:'+a.id,name(a))).join(' ')+' '+list.length+'</section>'
    }
    if(act==='compare'){
     compare=[...compare.filter(a=>a.id!==id),r].slice(-2)
     focus.innerHTML='<div class="pair">'+compare.map(a=>'<section>'+identity(a)+'</section>').join('')+'</div>'
    }
    focus.scrollIntoView({block:'center'})
   }
  }catch(err){showError(err)}
 }
 setTab(tab)
 if(related){
  for(const [k,v] of related){fields[k].value=v;if(['province','district'].includes(k))await cascade(k)}
  related=null
 }
 await load()
}