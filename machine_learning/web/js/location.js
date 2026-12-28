// Shared, tab-only location state. Only the fields accepted by Location are submitted.
import {request} from './api.js'
import {t, esc as e, fmt, label, icon} from './locale.js'

let chosen, lastProvince
let release = () => {}
export function unmountLocation() {
  release()
  release = () => {}
}
const nameOf = r => t(r.name_en, r.name_km)
const btn = (action, text, glyph) =>
  `<button type="button" data-site="${action}">${icon(glyph)}${text}</button>`

export function locationSection(refs, draft, field, extra) {
  chosen ??= {province:draft.province, latitude:draft.latitude, longitude:draft.longitude,
              radius_m:draft.radius_m ?? 1000, source:'reference'}
  const d = {...draft,...chosen}
  const options = refs.map(r =>
    `<option value="${e(r.name_en)}" ${r.name_en===d.province?'selected':''}>${e(nameOf(r))}</option>`)
  const unavailable = k => `<label>${label(k)}<select name="${k}" disabled>
    <option value="">${t('Unavailable','មិនមានទិន្នន័យ')}</option></select></label>`
  return `<section id="site">
    <div class="row"><h2>${t('Business location','ទីតាំងអាជីវកម្ម')}</h2>
      ${btn('reset',t('Reset Location','កំណត់ទីតាំងឡើងវិញ'),'refresh')}</div>
    <div class="site-modes actions">
      ${btn('province',t('Select Province','ជ្រើសរើសខេត្ត'),'pin')}
      ${btn('map',t('Select on Map','ជ្រើសលើផែនទី'),'target')}
      ${btn('gps',t('Use My Location','ប្រើទីតាំងខ្ញុំ'),'globe')}
    </div>
    <div class="site-layout">
      <div class="site-controls">
        <label>${label('province')}<select name="province" required>
          <option value="" disabled ${!d.province?'selected':''}>${t('Choose a province','ជ្រើសខេត្ត')}</option>${options.join('')}
        </select></label>
        <div class="site-two">${unavailable('district')}${unavailable('commune')}</div>
        <p>${t('Only province boundaries are available in the 2022 census.','ជំរឿនឆ្នាំ ២០២២ មានតែព្រំដែនខេត្ត។')}</p>
        <div class="site-two">${field('radius_m',d)}${extra?field(extra,d):''}</div>
        <details><summary>${t('Advanced settings','ការកំណត់កម្រិតខ្ពស់')}</summary>
          <div class="site-two">${field('latitude',d)}${field('longitude',d)}</div>
          <p>${t('Edit coordinates to resolve the province automatically.','កែប្រែកូអរដោនេដើម្បីស្វែងរកខេត្តដោយស្វ័យប្រវត្តិ។')}</p>
        </details>
        <div class="site-origin"><strong id="origin"></strong><span id="position"></span></div>
      </div>
      <div class="site-visual">
        <div class="row site-view">${btn('whole',t('Province view','ទិដ្ឋភាពខេត្ត'),'grid')}
          ${btn('near',t('Search area','តំបន់ស្វែងរក'),'target')}</div>
        <div id="picker" aria-label="${t('Click the map or drag the pin','ចុចផែនទី ឬអូសសញ្ញា')}"></div>
        <p>${t('Click to select or drag the pin. Dots show recorded places.','ចុចដើម្បីជ្រើស ឬអូសសញ្ញា។ ចំណុចបង្ហាញទីតាំងបានកត់ត្រា។')}</p>
        <small>© OpenStreetMap contributors · ${t('2022 census boundaries','ព្រំដែនជំរឿនឆ្នាំ ២០២២')}</small>
      </div>
    </div>
    <div id="site-status" role="status"></div><p id="gps-error" role="alert"></p>
  </section>`
}

export function mountLocation(refs, shapes, invalidate) {
  const root=document.querySelector('#site')
  if (!root) return
  const $ = s => root.querySelector(s)
  const {province,latitude,longitude,radius_m:radius,district,commune}=root.closest('form').elements
  const output=$('#site-status')
  const container=$('#picker')
  const submit=document.querySelector('#analysis .run')
  const inspect=document.querySelector('[data-do="inspect"]')
  const byName=new Map(refs.map(r=>[r.name_en,r]))
  const polygons=new Map()
  let map, marker, circle, dots, resize, revision=0, timer, controller
  let selectedMode=chosen.source==='reference'?'province':chosen.source==='gps'?'gps':'map'

  function mode(value) {
    selectedMode=value
    root.querySelectorAll('.site-modes button').forEach(b=>
      b.setAttribute('aria-pressed',String(b.dataset.site===value)))
  }
  function enabled(ok) {
    root.dataset.ready=String(ok)
    submit.disabled=!ok || submit.classList.contains('busy')
    inspect.disabled=!ok
  }
  function begin() {
    $('#gps-error').textContent=''
    revision++
    clearTimeout(timer)
    controller?.abort()
    if(revision>1)invalidate()
    district.value=commune.value=''
    dots?.clearLayers()
    enabled(false)
    output.className=''
    output.textContent=t('Checking location…','កំពុងពិនិត្យទីតាំង…')
    return revision
  }
  function sourceLabel() {
    const ref=byName.get(chosen.province)
    if (chosen.source==='gps') return t('Device GPS','ទីតាំង GPS')
    if (chosen.source==='manual') return t('Manual coordinates','កូអរដោនេបញ្ចូលដោយដៃ')
    if (chosen.source==='map') return t('Map selection','ទីតាំងលើផែនទី')
    if(ref?.coordinate_source==='CENSUS_INTERIOR')return t('Census interior point','ចំណុចខាងក្នុងព្រំដែនជំរឿន')
    return t('Province reference','ទីតាំងគំរូខេត្ត')+(ref?.reference_name?' · '+ref.reference_name:'')
  }
  function focusArea(whole=false) {
    if (!map || !circle) return
    const bounds=whole?polygons.get(chosen.province)?.getBounds():null
    map.fitBounds(bounds?.isValid()?bounds:circle.getBounds(),{padding:[22,22],animate:false})
  }
  function draw(move) {
    $('#origin').textContent=sourceLabel()
    $('#position').textContent=[latitude.value,longitude.value].join(', ')+' · '+radius.selectedOptions[0].text
    if (byName.has(chosen.province))lastProvince=chosen.province
    if(!map)return
    const inset=$('.site-overview')
    const region=shapes.find(row=>row.name===chosen.province)
    inset.hidden=!region
    if(region){
      const bounds=polygons.get(chosen.province)?.getBounds()
      if(bounds?.isValid()){
        const scale=86/Math.max(bounds.getEast()-bounds.getWest(), bounds.getNorth()-bounds.getSouth())
        const center=bounds.getCenter()
        const x=lon=>(50+(lon-center.lng)*scale).toFixed(2)
        const y=lat=>(50-(lat-center.lat)*scale).toFixed(2)
        const path=region.rings.map(ring=>'M'+ring.map(([lon,lat])=>x(lon)+','+y(lat)).join('L')+'Z').join('')
        inset.innerHTML=`<svg viewBox="0 0 100 100" aria-hidden="true"><path d="${path}" fill="#a2e0d3" stroke="#0f766e"/>
            <circle cx="${x(chosen.longitude)}" cy="${y(chosen.latitude)}" r="5" fill="#0d554f" stroke="white" stroke-width="2"/></svg>`
      }
    }
    for (const [name,layer] of polygons) {
      const selected=name===chosen.province
      layer.setStyle({color:selected?'#0f766e':'#9db7b8',fillColor:selected?'#dbf1ed':'#f8fafc',weight:selected?2:1})
    }
    if(!latitude.value||!longitude.value||!latitude.validity.valid||!longitude.validity.valid){
      marker.remove()
      circle.remove()
      return
    }
    const pos=[Number(latitude.value),Number(longitude.value)]
    marker.setLatLng(pos).addTo(map)
    circle.setLatLng(pos).setRadius(Number(radius.value)).addTo(map)
    if(move)focusArea()
  }
  function setCoordinates(lat,lon,source,name='') {
    latitude.value=lat
    longitude.value=lon
    province.value=name
    chosen={latitude:lat,longitude:lon,province:name,radius_m:Number(radius.value),source}
  }
  function fail(text) {
    output.className='site-warning'
    output.textContent=text
    enabled(false)
  }
  function showCoverage(data) {
    const c=data.selected_coverage
    for(const item of data.businesses){
      if(!dots)break
      const description=[item.name,item.category].filter(Boolean).join(' · ')
      L.circleMarker([item.latitude,item.longitude],{
        radius:4,weight:1,color:'#fff',fillColor:'#14778b',fillOpacity:.89,bubblingMouseEvents:true
      }).bindTooltip(e(description)).addTo(dots)
    }
    const low=c.coverage!=='UNVERIFIED'
    output.className=low?'site-warning':''
    output.textContent=t('Picker POI extract · ','ទិន្នន័យ POI ផែនទី · ')+fmt(c.nearby_pois)+' '+t('recorded places within','ទីតាំងបានកត់ត្រាក្នុងរង្វង់')+' '+fmt(c.radius_m)+' m. '+
      (data.markers_truncated&&map?t('Showing the nearest 150. ','បង្ហាញទីតាំងជិតបំផុត ១៥០។ '):'')+
      (low?t('Insufficient records to assess competition. Check locally.','ទិន្នន័យមិនគ្រប់គ្រាន់សម្រាប់វាយតម្លៃការប្រកួតប្រជែង។ សូមពិនិត្យផ្ទាល់។'):
        t('Coverage is unverified.','ការគ្របដណ្តប់មិនទាន់ផ្ទៀងផ្ទាត់។'))
    if(low&&radius.selectedIndex<radius.options.length-1) {
      output.insertAdjacentHTML('beforeend',btn('expand',t('Increase radius','បង្កើនកាំស្វែងរក'),'plus'))
    }
  }
  function check(move=true,delay=0) {
    const id=begin()
    draw(move)
    if(!latitude.validity.valid||!longitude.validity.valid) {
      return fail(t('Enter valid latitude and longitude.','បញ្ចូលរយៈទទឹង និងរយៈបណ្តោយត្រឹមត្រូវ។'))
    }
    // Catalog references are prevalidated. Analysis need not wait for map markers.
    const trusted=chosen.source==='reference'&&byName.has(chosen.province)
    enabled(trusted)
    const payload={latitude:Number(latitude.value),longitude:Number(longitude.value),radius_m:Number(radius.value)}
    timer=setTimeout(async()=>{
      controller=new AbortController()
      const r=await request('locations/resolve',payload,controller.signal)
      if(id!==revision||!root.isConnected)return
      if(!r.ok) {
        if(r.status===422){
          province.value=chosen.province=''
          fail(t('Select a point inside one Cambodian province.','សូមជ្រើសទីតាំងនៅក្នុងខេត្តមួយនៃប្រទេសកម្ពុជា។'))
        } else {
          fail(t('Location lookup failed. Refresh or retry.','ការស្វែងរកទីតាំងបរាជ័យ។ សូមព្យាយាមម្តងទៀត។'))
          output.insertAdjacentHTML('beforeend',btn('retry',t('Retry','ព្យាយាមម្តងទៀត'),'refresh'))
          enabled(trusted)
        }
        return
      }
      if(province.value!==r.data.name_en)invalidate()
      province.value=chosen.province=r.data.name_en
      draw(false)
      showCoverage(r.data)
      enabled(true)
    },delay)
  }
  function reference(){
    const ref=byName.get(province.value)||byName.get(lastProvince)
    if (!ref) return province.focus()
    mode('province')
    setCoordinates(ref.reference_latitude,ref.reference_longitude,'reference',ref.name_en)
    check()
  }
  function precise(pos) {
    mode('map')
    setCoordinates(+pos.lat.toFixed(7),+pos.lng.toFixed(7),'map')
    check(false)
  }
  function gps(){
    const previousMode=selectedMode
    mode('gps')
    const id=begin()
    const failed=()=>{
      if(id!==revision)return
      mode(previousMode)
      check()
      $('#gps-error').textContent=t('GPS unavailable. Previous selection retained.','រកមិនឃើញ GPS។ រក្សាទីតាំងមុន។')
    }
    if(!navigator.geolocation)return failed()
    output.textContent=t('Waiting for device location…','កំពុងរកទីតាំងឧបករណ៍…')
    navigator.geolocation.getCurrentPosition(({coords})=>{
      if(id!==revision)return
      mode('gps')
      setCoordinates(coords.latitude,coords.longitude,'gps')
      check()
    },failed,{timeout:10000})
  }
  if(window.L){
    map=L.map(container,{attributionControl:false,scrollWheelZoom:false,zoomAnimation:false,
      minZoom:5,maxZoom:19,zoomSnap:.25,maxBounds:[[7,99],[18,111]],doubleClickZoom:false}).setView([12.4,104.9],6)
    L.control.scale({imperial:false,maxWidth:90}).addTo(map)
    const overview=L.control({position:'topright'})
    overview.onAdd=()=>{
      const el=L.DomUtil.create('button','site-overview')
      el.type='button'
      el.title=t('Zoom to province','ពង្រីកទៅខេត្ត')
      el.setAttribute('aria-label',el.title)
      L.DomEvent.disableClickPropagation(el)
      el.addEventListener('click',()=>focusArea(true))
      return el
    }
    overview.addTo(map)
    for(const row of shapes){
      const geometry=row.rings.map(ring=>[ring.map(([x,y])=>[y,x])])
      if(geometry.length)polygons.set(row.name,L.polygon(geometry,{interactive:false,fillOpacity:1}).addTo(map))
    }
    dots=L.layerGroup().addTo(map)
    marker=L.marker([0,0],{draggable:true,autoPan:true,icon:L.divIcon({
      className:'site-pin',iconSize:[32,38],iconAnchor:[16,36],html:icon('pin')
    })})
    circle=L.circle([0,0],{interactive:false,color:'#0f766e',fillColor:'#14b8a6',fillOpacity:.12,weight:2})
    map.on('click',ev=>precise(ev.latlng))
    marker.on('dragend',()=>precise(marker.getLatLng()))
    resize=new ResizeObserver(()=>map.invalidateSize({pan:false}))
    resize.observe(container)
  }else{
    container.textContent=t('Map unavailable. Use the province list or advanced settings.','មិនមានផែនទី។ ប្រើបញ្ជីខេត្ត ឬការកំណត់កម្រិតខ្ពស់។')
    $('.site-view').hidden=true
    $('[data-site=map]').disabled=true
  }
  root.addEventListener('click',ev=>{
    const action=ev.target.closest('[data-site]')?.dataset.site
    if(action==='province'){province.focus();if(province.value)reference()}
    if(action==='reset')reference()
    if(action==='gps')gps()
    if(action==='map'){mode('map');container.focus();focusArea(true)}
    if(action==='near'||action==='whole')focusArea(action==='whole')
    if(action==='retry')check()
    if(action==='expand'){radius.selectedIndex++;radius.dispatchEvent(new Event('change',{bubbles:true}))}
  })
  province.addEventListener('change',reference)
  radius.addEventListener('change',()=>{
    chosen.radius_m=Number(radius.value)
    check()
  })
  for(const el of [latitude,longitude])el.addEventListener('input',()=>{
    mode('map')
    province.value=''
    chosen={source:'manual',province:'',latitude:latitude.value,longitude:longitude.value,radius_m:Number(radius.value)}
    check(true,220)
  })
  mode(selectedMode)
  check()
  release=()=>{
    revision++
    clearTimeout(timer)
    controller?.abort()
    resize?.disconnect()
    map?.remove()
  }
}
