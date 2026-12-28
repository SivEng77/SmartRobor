import {locationSection, mountLocation, unmountLocation} from './location.js'
import {
  request,
  samples,
  endpoints,
  method,
  authorize
} from './api.js'
import {
  t,
  esc as e,
  na,
  fmt,
  money,
  label,
  icon
} from './locale.js'
import {
  plot,
  renderCharts,
  dispose,
  mapView
} from './charts.js'

const $ = s => document.querySelector(s),
  $$ = s => [...document.querySelectorAll(s)]
const view = $('#view'),
  dialog = $('#dialog')
import {directoryPages,mountDirectory,linkContext} from './directory.js'
import {aiPages,mountAI} from './v5.js'
const docVer=document.documentElement.dataset.version
const hasV75=docVer==='7.5'
const hasV7=docVer==='7.0'||docVer==='7.1'||docVer==='7.3'||hasV75
let liveAppVersion=hasV75?'v7.5.0':(docVer==='7.3'?'v7.3.1':(docVer?`v${docVer}.0`:'v7.5.0'))
const hasV66=docVer==='6.6'||hasV7
const hasLab=docVer==='6.5'||hasV66
const {lab,mountLab}=hasLab?await import('./v65.js'):{lab:[]}
const {v66Pages,v66Sidebar,mountV66}=hasV66?await import('./v66.js'):{v66Pages:[],v66Sidebar:[]}
const {v7Pages,v7NavGroup,mountV7}=hasV7?await import('./v7.js'):{v7Pages:[],v7NavGroup:null}
const {v75Pages,v75NavGroup,mountV75}=hasV75?await import('./v75.js'):{v75Pages:[],v75NavGroup:null}
import {six,mountSix} from './v6.js'
const pages = [
  ...v75Pages,
  ...v7Pages,
  ...v66Pages,
  ['home', 'dashboard', 'Dashboard', 'ផ្ទាំងគ្រប់គ្រង'],
  ...six,...lab, ['recommend', 'spark', 'AI Recommendation', 'អនុសាសន៍ AI'],
  ['financial-analysis', 'wallet', 'Financial Analysis', 'វិភាគហិរញ្ញវត្ថុ'],
  ['location-analysis', 'market', 'Market Analysis', 'វិភាគទីផ្សារ'],
  ['competition-analysis', 'users', 'Competitor Analysis', 'វិភាគគូប្រកួត'],
  ['compare-businesses', 'compare', 'Business Comparison', 'ប្រៀបធៀបអាជីវកម្ម'],
  ['risk-assessment', 'shield', 'Risk Assessment', 'វាយតម្លៃហានិភ័យ'],
  ['business-cluster', 'cluster', 'Business Clustering', 'ចង្កោមអាជីវកម្ម'],
  ['datasets','book','Dataset Intelligence','ព័ត៌មានសំណុំទិន្នន័យ'],
  ['location-intelligence','market','Location Intelligence','ព័ត៌មានទីតាំង'],
  ['model-info', 'cpu', 'Model Information', 'ព័ត៌មានម៉ូដែល'],
  ['api', 'code', 'API Testing', 'សាកល្បង API'],
  ['history', 'history', 'Test History', 'ប្រវត្តិសាកល្បង'],...directoryPages,...aiPages
]
const rec = 'recommend',
  fin = 'financial-analysis',
  cmp = 'compare-businesses',
  risk = 'risk-assessment',
  model = 'model-info'
const profiles = [
  [2000, 500, 150, 20],
  [5000, 1000, 300, 40],
  [10000, 1500, 500, 80],
  [30000, 5000, 1000, 200],
  [100000, 10000, 3000, 500]
]
const names = () => [t('Small', 'តូច'), t('Medium', 'មធ្យម'), t('Large', 'ធំ'), t('High investment',
  'ទុនច្រើន'), t('Enterprise', 'សហគ្រាស'), t('Custom', 'កំណត់ផ្ទាល់')]
const lang = () => document.documentElement.lang
const homeLoc = samples['location-analysis']
const profile = i => {
  const [investment_budget, emergency_reserve, max_monthly_rent, available_space] = profiles[i] || ['',
    0, '', ''
  ]
  return {
    ...homeLoc,
    investment_budget,
    emergency_reserve,
    max_monthly_rent,
    available_space,
    preferred_categories: [],
    excluded_categories: [],
    currency: 'USD',
    working_capital_months: 3,
    radius_m: 1000,
    experience_years: 0,
    experience_level: 'BEGINNER',
    business_type: 'PHYSICAL',
    risk_tolerance: 'MEDIUM',
    business_goal: 'MAIN_INCOME',
    top_n: 5,
    language: lang()
  }
}
const drafts = {
  [rec]: profile(1),
  [cmp]: {
    ...profile(1),
    categories_to_compare: ['cafe', 'fast_food']
  }
}
let page = 'home',
  selection = 1,
  custom = [5000, 1000],
  connected = '',
  health, info, cats = [],
  refs = [],
  geo = [],
  research = [],
  speed
let active, loader, reply = null,
  current = null,
  playKey = rec,
  playText = JSON.stringify(samples[rec], null, 2),
  playResult = null
let history = [],
  persist = false,
  toastTimer, retry = refresh
const storage = 'smartrobor.history.v1'
try {
  const raw = localStorage.getItem(storage)
  if (raw) {
    history = JSON.parse(raw).filter(x => endpoints.includes(x.key)||['v4/recommend','v4/compare-businesses'].includes(x.key)).slice(0, 40);
    persist = true
  }
} catch {
  history = []
}
const pretty = v => JSON.stringify(v, null, 2)
const json = v => '<pre>' + e(pretty(v)) + '</pre>'
const button = (key, text, ic = '', cls = '') =>
  `<button type="button" class="${cls}" data-do="${key}">${ic?icon(ic):''}${e(text)}</button>`
const ib = (key, ic, text) =>
  `<button type="button" class="square" data-do="${key}" title="${e(text)}" aria-label="${e(text)}">${icon(ic)}</button>`
const badge = (txt, cls = '') => `<span class="badge ${cls}">${e(txt)}</span>`
const pill = () => info?.mode ? badge(info.mode, 'amber') : ''
const title = k => {
  const p = pages.find(a => a[0] === k);
  return p ? t(p[2], p[3]) : k
}
const catName = k => {
  const c = cats.find(a => a.category === k);
  return c ? t(c.name, c.name_km) : k
}
const riskPill = k => badge(label(k), ({
  LOW: 'green',
  MEDIUM: 'amber',
  HIGH: 'red'
})[k] || '')
const moneyKeys =
  'investment_budget emergency_reserve max_monthly_rent expected_monthly_income equipment_cost initial_inventory setup_cost rental_deposit monthly_rent monthly_salary monthly_utilities other_monthly_cost monthly_revenue unit_price monthly_cogs tax_and_interest'
  .split(' ')

function toast(text) {
  $('#toast').textContent = text;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $('#toast').textContent = '', 3200)
}

function modal(title, html) {
  dialog.innerHTML =
    `<div class="row"><h2>${e(title)}</h2>${ib('close','close',t('Close','បិទ'))}</div>${html}`
  if (!dialog.open) dialog.showModal()
  dialog.scrollTop = 0
}
dialog.addEventListener('close', () => {
  const input = dialog.querySelector('input[type=password]');
  if (input) input.value = ''
})

function auth() {
  modal(t('Connect to API', 'ភ្ជាប់ API'),
    `<form id="auth"><p>${t('Enter the service token. It stays in memory until you reload the page.','បញ្ចូលកូដសេវា។ កូដនេះនឹងបាត់ពេលផ្ទុកទំព័រឡើងវិញ។')}</p><input aria-label="Service token" type="password" autocomplete="off" required><button class="primary">${t('Connect','ភ្ជាប់')}</button></form>`
    )
}

function connection(value) {
  connected = value
  const el = $('#status')
  if (el) {
    el.className = 'status ' + value;
    el.textContent = value === 'on' ? t('API connected', 'បានភ្ជាប់ API') : value === 'locked' ? t(
      'Token required', 'ទាមទារកូដ') : value === 'off' ? t('API offline', 'API ផ្តាច់') : t(
      'Connecting', 'កំពុងភ្ជាប់')
  }
}

function message(r) {
  if (r.status === 401) return t('HTTP 401 · Enter your service token.', 'HTTP 401 · បញ្ចូលកូដសេវា។')
  if (r.error) return r.error === 'timeout' ? t('The request timed out.', 'សំណើអស់ពេល។') : t(
    'Cannot reach the API.', 'មិនអាចភ្ជាប់ API។')
  const d = r.data?.detail
  return 'HTTP ' + r.status + ' · ' + (Array.isArray(d) ? d.map(a => a.loc.slice(1).map(label).join(' ') +
    ' ' + a.msg).join(' • ') : d || t('Service error', 'កំហុសសេវា'))
}

function warn(text, canRetry = false) {
  $('#alert').innerHTML = text ? icon('shield') + '<span>' + e(text) + '</span>' + (canRetry ? button(
    'retry', t('Retry', 'ព្យាយាមម្តងទៀត')) : '') : ''
  if (text) $('#alert').scrollIntoView({
    block: 'nearest'
  })
}

function saveHistory() {
  try {
    if (persist) localStorage.setItem(storage, JSON.stringify(history));
    else localStorage.removeItem(storage)
  } catch {
    toast(t('Browser storage unavailable', 'មិនអាចរក្សាទុកបាន'))
  }
}

function record(r) {
  if (!endpoints.includes(r.key) || r.error === 'cancel' || r.status === 401) return
  // Never retain free-form playground bodies containing credential keys.
  if (/"(?:[^"]*(?:token|authorization|password|secret|api[_-]?key)[^"]*)"\s*:/i.test(JSON.stringify(r
      .body))) return
  history.unshift(r);
  history.length = Math.min(history.length, 40);
  saveHistory()
}
async function refresh() {
  loader?.abort()
  const ctl = loader = new AbortController()
  warn('');
  connection('');
  $('#top [data-do=refresh]')?.classList.add('spin')
  const all = await Promise.all(['health', model, 'categories', 'locations/provinces', 'map', 'research','v3/datasets'].map(k =>
    request(k, undefined, ctl.signal)))
  if (ctl.signal.aborted) return
  const bad = all.slice(0, 4).find(r => !r.ok)
  if (bad) {
    connection(bad.status === 401 ? 'locked' : 'off')
    $('#top [data-do=refresh]')?.classList.remove('spin')
    retry = refresh;
    warn(message(bad), true)
    if (bad.status === 401) auth()
    return
  };
  [health, info] = all.map(r => r.data)
  intelligence=all[6].ok?all[6].data:null
  speed = all[0].ms;
  cats = all[2].data.categories;
  refs = all[3].data.provinces
  geo = all[4].ok ? all[4].data : [];
  research = all[5].ok ? all[5].data : []
  connection('on')
  render()
}

function shell() {
  const sidebarGroups = hasV75
    ? [v75NavGroup, v66Sidebar[0], v7NavGroup, ...v66Sidebar.slice(1)]
    : (hasV7 ? [v66Sidebar[0], v7NavGroup, ...v66Sidebar.slice(1)] : v66Sidebar)
  const navHtml = hasV66
    ? sidebarGroups.map(g => `<small>${t(g.en, g.km)}</small>` + g.items.map(([k, ic, en, km]) => `<a href="#${k}" class="${k===page?'active':''}" ${k===page?'aria-current="page"':''}>${icon(ic)}${t(en, km)}</a>`).join('')).join('')
    : [pages[0],...pages.slice(1)].map(([k,ic],i)=>(k==='overview65'?'<small>'+t('Data management','ការគ្រប់គ្រងទិន្នន័យ')+'</small>':k==='simulation'?'<small>Analysis & discovery</small>':k==='recommend'?'<small>Earlier engines</small>':k==='suppliers'?'<small>SmartRobor AI V5.1</small>':k==='directory'?'<small>'+t('Business Intelligence','ព័ត៌មានអាជីវកម្ម')+'</small>':i===0?'<small>'+t('Workspace','កន្លែងធ្វើការ')+'</small>':k==='financial-analysis'?'<small>'+t('Analysis','វិភាគ')+'</small>':k==='datasets'?'<small>'+t('Developer','អ្នកអភិវឌ្ឍ')+'</small>':'')+`<a href="#${k}" class="${k===page?'active':''}" ${k===page?'aria-current="page"':''}>${icon(ic)}${title(k)}</a>`).join('')
  $('#side').innerHTML =
    `<a class="brand" href="#${hasV7?'projects7':hasV66?'dashboard66':'home'}"><img src="/ui-static/assets/logo.svg" alt="">SmartRobor <strong>AI</strong></a>
 <nav>${navHtml}</nav>
 <div class="sidebar-foot"><a href="/docs" target="_blank" rel="noopener">${icon('document')}${t('API documentation','ឯកសារ API')}<span>↗</span></a>${button('auth',t('API access','ចូលប្រើ API'),'key','quiet')}</div>`
  $('#top').innerHTML =
    `<div class="top-left">${ib('menu','menu','Menu')}<img src="/ui-static/assets/logo.svg" alt="SmartRobor AI"><b>${title(page)}</b></div>
 <div class="top-actions"><span id="status"></span><span class="version" id="app-ver-badge">${intelligence?(hasV7?liveAppVersion:hasV66?'v6.6.0':hasLab?'v6.5.0':'v6.0.0'):''}</span>
 <label class="lang">${icon('globe')}<select aria-label="Language" id="language"><option value="en">English</option><option value="km">ខ្មែរ</option></select></label>${ib('refresh','refresh',t('Refresh','ផ្ទុកឡើងវិញ'))}</div>`
  $('#language').value = lang();
  connection(connected)
}

function head(text, sub, extra = '') {
  return `<div class="row heading"><div><h1>${e(text)}</h1><p>${e(sub)}</p></div>${extra}</div>`
}

function metric(ic, color, text, v) {
  return `<article class="metric"><div class="tile ${color}">${icon(ic)}</div><div><span>${e(text)}</span><strong>${e(v)}</strong></div></article>`
}

function quick() {
  const [amount, reserve] = selection === 5 ? custom : profiles[selection]
  const usable = amount - reserve
  const valid = amount >= 0 && reserve >= 0 && usable >= 0
  return `<div class="row"><h2>${t('Quick test','សាកល្បងរហ័ស')}</h2><select id="preset" aria-label="Investment profile">${names().map((n,i)=>`<option value="${i}" ${selection===i?'selected':''}>${e(n)}</option>`).join('')}</select></div>
 <p>${t('Select an investment profile to get started.','ជ្រើសរើសទំហំទុនដើម្បីចាប់ផ្តើម។')}</p>
 <div class="quick-picks">${[0,1,2,5].map(i=>`<button type="button" data-do="pick-${i}" class="${i===selection?'chosen':''}">${i===5?icon('edit'):money(profiles[i][0])}<small>${e(names()[i])}</small></button>`).join('')}</div>
 ${selection===5?`<div class="fields two">${['investment_budget','emergency_reserve'].map((k,i)=>`<label>${label(k)}<input type="number" step=".01" min="0" max="9999999999999" value="${custom[i]}" data-custom="${i}"></label>`).join('')}</div>`:''}
 <div class="allocation"><div class="donut" style="--share:${valid&&amount?usable/amount*100:0}%"><div><small>${t('Total budget','ថវិកាសរុប')}</small><b>${money(amount)}</b></div></div>
 <div class="split"><div><i></i>${label('available_budget')}<b>${valid?money(usable):'—'}</b></div><div><i></i>${label('emergency_reserve')}<b>${money(reserve)}</b></div></div></div>
 <button class="primary wide" data-do="find" ${valid?'':'disabled'}>${icon('spark')}${t('Find My Business','ស្វែងរកអាជីវកម្មរបស់ខ្ញុំ')}${icon('arrow')}</button>`
}

function statusList() {
  return facts([
    [t('API status', 'ស្ថានភាព API'), health.status],
    [t('V3 dataset engine', 'កំណែទិន្នន័យ V3'), intelligence?.engine_version],
    [t('OSM snapshot', 'កាលបរិច្ឆេទ OSM'), intelligence?.snapshot],
    [t('Prediction', 'ការព្យាករណ៍'), info.prediction.available ? t('Available', 'មាន') : t(
      'Unavailable', 'មិនមាន')],
    [t('Operating mode', 'របៀបដំណើរការ'), info.mode]
  ])
}

function home() {
  return head(t('Business overview', 'ទិដ្ឋភាពទូទៅអាជីវកម្ម'), t(
        'Business Intelligence & Financial Feasibility', 'ព័ត៌មានអាជីវកម្ម និងលទ្ធភាពហិរញ្ញវត្ថុ'),
    pill()) +
    `<div class="metrics">${metric('shop','mint',t('Business categories','ប្រភេទអាជីវកម្ម'),health.profiles)}${metric('pin','sky',t('Provinces','ខេត្ត / រាជធានី'),health.provinces)}${metric('grid','violet',t('Geographic grids','ក្រឡាភូមិសាស្ត្រ'),health.cells)}${metric('pulse','sand',t('API response time','រយៈពេលឆ្លើយតប'),speed+' ms')}</div>
 <div class="pair"><section id="quick">${quick()}</section><section class="map-card"><div class="row"><h2>${t('Market coverage','ទីផ្សារតាមតំបន់')}</h2>${button('market',t('Explore','ស្វែងយល់'),'arrow','link')}</div><p>${t('Cambodia · Establishments by province','កម្ពុជា · ចំនួនអង្គភាពសេដ្ឋកិច្ចតាមខេត្ត')}</p>${mapView(geo,homeLoc,true)}</section></div>
 <div class="pair lower"><section><div class="row"><h2>${t('Recent tests','ការសាកល្បងថ្មីៗ')}</h2>${button('history',t('View all','មើលទាំងអស់'),'arrow','link')}</div>${historyList(true)}</section><section><div class="row"><h2>${t('Engine details','ព័ត៌មានប្រព័ន្ធ')}</h2>${button('models',t('Model info','ព័ត៌មានម៉ូដែល'),'arrow','link')}</div>${statusList()}</section></div>`
}

const enumFields = {
  currency: ['USD', 'KHR'],
  radius_m: [500, 1000, 3000, 5000],
  experience_level: ['', 'BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'EXPERT'],
  business_type: ['PHYSICAL', 'ONLINE', 'HYBRID'],
  risk_tolerance: ['LOW', 'MEDIUM', 'HIGH'],
  language: ['en', 'km']
}
const constraints = {
  latitude: [-90, 90, 'any'],
  longitude: [-180, 180, 'any'],
  working_capital_months: [0, 60, 1],
  available_space: [0.000001, 1e8, 'any'],
  experience_years: [0, 100, 'any'],
  top_n: [1, 12, 1],
  contribution_margin: [0, 1, .000001],
  unit_price: [.01, 9999999999999, .01],
  conservative_factor: [0, 1, .0001],
  optimistic_factor: [1, 5, .0001]
}
const optional =
  'expected_monthly_income district commune experience_years experience_level business_goal monthly_revenue unit_price monthly_cogs tax_and_interest'
  .split(' ')
const multi = ['preferred_categories', 'excluded_categories', 'categories_to_compare']
const defaults = {
  currency: 'USD',
  emergency_reserve: 0,
  working_capital_months: 3,
  rental_deposit: 0,
  conservative_factor: .8,
  optimistic_factor: 1.2,
  radius_m: 1000
}

function field(k, d) {
  const v = d[k] ?? defaults[k] ?? ''
  const options = k === 'category' ? cats.map(c => c.category) :
    enumFields[k]
  const opt = optional.includes(k)
  if (multi.includes(k)) {
    const choices = cats.map(({category:c}) => {
      const checked = v.includes(c) ? 'checked' : ''
      return `<label><input type="checkbox" name="${k}" value="${e(c)}" ${checked}>${e(catName(c))}</label>`
    })
    return `<fieldset><legend>${label(k)}</legend><div class="choices">${choices.join('')}</div></fieldset>`
  }
  const [min, max, step] = constraints[k] || [0, 9999999999999, .01]
  const choice = x => k === 'category' ? catName(x) : k === 'radius_m' ? (x < 1000 ? x + ' m' : x / 1000 +
    ' km') : k === 'language' ? (x === 'en' ? 'English' : 'ខ្មែរ') : x ? label(x) : '—'
  return `<label>${label(k)}${opt?'<small> '+t('optional','ជាជម្រើស')+'</small>':''}
 ${options?`<select name="${k}" ${opt?'':'required'}>${options.map(x=>`<option value="${e(x)}" ${String(x)===String(v)?'selected':''}>${e(choice(x))}</option>`).join('')}</select>`:
 `<input name="${k}" value="${e(v)}" ${opt?'':'required'} ${['district','commune','business_goal'].includes(k)?'type="text"':'type="number" min="'+min+'" max="'+max+'" step="'+step+'"'}>`}</label>`
}

function group(title, keys, d, note = '', extra = '') {
  return `<section><div class="row"><h2>${title}</h2>${extra}</div>${note?'<p>'+e(note)+'</p>':''}<div class="fields">${keys.split(' ').map(k=>field(k,d)).join('')}</div></section>`
}
const isProfile = () => [rec, cmp].includes(page)
const isFinance = () => [fin, risk].includes(page)

function preview(d) {
  const a = Number(d.investment_budget),
    r = Number(d.emergency_reserve),
    c = d.currency || 'USD'
  if (d.investment_budget === '' || d.emergency_reserve === '') return '<div>' + label(
    'available_budget') + '<b>?</b></div>'
  return [
    [label('investment_budget'), money(a, c)],
    [label('emergency_reserve'), money(r, c)],
    [label('available_budget'), money((Math.round(a * 100) - Math.round(r * 100)) / 100, c)]
  ].map(([k, v]) => `<div>${k}<b>${v}</b></div>`).join('')
}

function formPage() {
  const d = drafts[page] ??= {
    ...defaults,
    ...samples[page]
  }
  const profilePage = isProfile(),
    finance = isFinance()
  let sections = ''
  if (page === cmp) sections += group(t('Businesses', 'អាជីវកម្ម'), 'categories_to_compare', d)
  if (profilePage || finance) {
    sections += group(t('Financial information', 'ព័ត៌មានហិរញ្ញវត្ថុ'),
      'investment_budget emergency_reserve currency ' + (profilePage ? 'max_monthly_rent ' : '') +
      'expected_monthly_income working_capital_months', d, profilePage ? t(
        'Only physical USD profiles can be ranked. KHR is available in Financial Analysis.',
        'គាំទ្រតែអាជីវកម្មមានទីតាំងគិតជា USD។ អាចប្រើ KHR ក្នុងការវិភាគហិរញ្ញវត្ថុ។') : t(
        'Use a single currency. Changing the unit does not convert amounts.',
        'ប្រើរូបិយប័ណ្ណតែមួយ។ ការប្តូរឯកតាមិនបម្លែងចំនួនទឹកប្រាក់ទេ។'))
    sections += '<div class="preview">' + preview(d) + '</div>'
  }
  if (!finance) {
    sections += locationSection(refs,d,field,profilePage?'available_space':['location-intelligence','competition-analysis'].includes(page)?'category':'')
  }
  if (profilePage) {
    sections += group(t('Personal information', 'ព័ត៌មានផ្ទាល់ខ្លួន'),
      'experience_years experience_level business_type business_goal risk_tolerance', d, t(
        'Experience years and tolerance inform risk flags. Goal and experience level are descriptive.',
        'ឆ្នាំបទពិសោធន៍ និងកម្រិតទទួលហានិភ័យសម្រាប់វាយតម្លៃហានិភ័យ។ គោលដៅនិងកម្រិតបទពិសោធន៍ជាព័ត៌មានបន្ថែម។'
        ))
    sections += group(t('Business preferences', 'ចំណូលចិត្តអាជីវកម្ម'), (page === rec ? 'top_n ' : '') +
      'language preferred_categories excluded_categories', d)
  }
  if (finance) {
    sections += group(t('Startup and monthly costs', 'ទុនដំបូងនិងចំណាយប្រចាំខែ'),
      'equipment_cost initial_inventory setup_cost rental_deposit monthly_rent monthly_salary monthly_utilities other_monthly_cost',
      d)
    sections += group(t('Sales assumptions', 'ការសន្មតចំណូល'),
      'monthly_revenue contribution_margin monthly_cogs unit_price tax_and_interest' + (page === fin ?
        ' conservative_factor optimistic_factor' : ''), d, t(
        'Variable expenses are calculated from sales and margin. Cost of goods is part of those expenses. Enter tax and interest for net profit.',
        'ចំណាយប្រែប្រួលគណនាពីការលក់ និងអត្រាចំណេញ។ ថ្លៃដើមទំនិញជាផ្នែកនៃចំណាយនេះ។ បញ្ចូលពន្ធនិងការប្រាក់ដើម្បីគណនាចំណេញសុទ្ធ។'
        ))
  }
  const action = page === rec ? t('Analyze My Business', 'វិភាគអាជីវកម្មរបស់ខ្ញុំ') : page === cmp ? t(
    'Compare businesses', 'ប្រៀបធៀបអាជីវកម្ម') : t('Run analysis', 'ចាប់ផ្តើមវិភាគ')
  return head(title(page), finance ? t('Check your assumptions with the financial engine.',
      'ពិនិត្យការសន្មតតាមប្រព័ន្ធហិរញ្ញវត្ថុ។') : t('Explore a location using recorded business data.',
      'ស្វែងយល់ពីទីតាំងតាមកំណត់ត្រាអាជីវកម្ម។'), profilePage ? pill() : '') +
    `<form id="analysis" autocomplete="off"><div class="row toolbar">${profilePage?`<select id="engine" aria-label="Engine"><option value="v4">V4</option><option value="v3">V3</option></select><select id="formPreset" aria-label="Sample profile"><option value="">${t('Choose sample profile','ជ្រើសគំរូ')}</option>${profiles.map((p,i)=>`<option value="${i}">${e(names()[i])} · ${money(p[0])}</option>`).join('')}</select>`:''}
 ${button('sample',t('Load Sample Data','ប្រើទិន្នន័យគំរូ'),'document')}${button('reset',t('Reset Form','កំណត់ឡើងវិញ'),'refresh')}${button('inspect',t('View Request JSON','មើលសំណើ JSON'),'code')}</div>
 ${sections}<div id="formError" role="alert"></div><button class="primary run">${icon('spark')}${action}</button></form><div id="results" aria-live="polite"></div>`
}

function readForm() {
  const form = $('#analysis'),
    d = {},
    fd = new FormData(form)
  for (const [k, v] of fd) {
    if (multi.includes(k)) continue
    if (!v && optional.includes(k)) continue
    d[k] = (form.elements[k].type === 'number' || k === 'radius_m') && v !== '' ? Number(v) : v.trim()
  }
  for (const k of multi)
    if (form.elements[k]) d[k] = fd.getAll(k)
  return d
}

function validation(d) {
  if (d.emergency_reserve > d.investment_budget) return t('Reserve exceeds investment budget.',
    'ប្រាក់បម្រុងលើសថវិកា។')
  if (d.preferred_categories?.some(k => d.excluded_categories.includes(k))) return t(
    'Remove overlapping preferences and exclusions.', 'កុំជ្រើសប្រភេទដូចគ្នាក្នុងបញ្ជីទាំងពីរ។')
  if (page === cmp && (d.categories_to_compare.length < 2 || d.categories_to_compare.length > 5 || d
      .categories_to_compare.some(c => d.excluded_categories.includes(c)))) return t(
    'Choose 2–5 businesses outside your exclusions.', 'ជ្រើសរើសអាជីវកម្ម ២–៥ ដែលមិនបានដកចេញ។')
  if (d.monthly_cogs != null && (d.monthly_revenue == null || d.monthly_cogs > d.monthly_revenue * (1 - d
      .contribution_margin) + 1e-8)) return t(
    'Supply sales and keep cost of goods within variable expenses.',
    'បញ្ចូលការលក់ ហើយថ្លៃដើមមិនត្រូវលើសចំណាយប្រែប្រួល។')
}

function facts(rows) {
  return '<dl>' + rows.map(([k, v]) => `<div><dt>${e(k)}</dt><dd>${e(v??na())}</dd></div>`).join('') +
    '</dl>'
}

function block(title, items) {
  return items?.length ? `<h3>${e(title)}</h3><ul>${items.map(x=>'<li>'+e(x)+'</li>').join('')}</ul>` : ''
}

function bars(entries, max) {
  const ceiling = max || Math.max(...entries.map(x => Number(x[1]) || 0), 1)
  return entries.map(([k, v, suffix = '']) =>
    `<div class="barline"><div class="row"><span>${e(k)}</span><b>${v==null?na():fmt(v)+e(suffix)}</b></div>${v==null?'':`<progress value="${Number(v)}" max="${ceiling}"></progress>`}</div>`
    ).join('')
}
const costKeys = ['startup_cost', 'working_capital', 'total_required', 'remaining_available_budget',
  'monthly_fixed_cost', 'break_even_revenue'
]

function financialFacts(f, keys = costKeys) {
  return facts(keys.map(k => [label(k), f[k] == null ? na() : k === 'income_compatible' ? (f[k] ? t('Yes',
      'បាទ/ចាស') : t('No', 'ទេ')) : k === 'roi_annual_pct' ? fmt(f[k]) + '%' : k.endsWith(
    '_months') || k === 'break_even_units' ? fmt(f[k]) : money(f[k], f.currency)
  ]))
}

function risks(r) {
  return `<div class="row"><h3>${t('Risk assessment','វាយតម្លៃហានិភ័យ')}</h3>${riskPill(r.level)}</div>` +
    (r.factors.length ? block(t('Risk factors', 'កត្តាហានិភ័យ'), r.factors.map(f => f.reason)) : '<p>' +
      t('No risk flags returned.', 'មិនមានសញ្ញាហានិភ័យ។') + '</p>') +
    block(t('Data uncertainty', 'ភាពមិនប្រាកដនៃទិន្នន័យ'), r.uncertainty.map(label))
}

function competition(m) {
  return facts(['nearby_pois', 'nearby_competitors', 'density_per_km2', 'nearest_recorded_m',
      'local_share', 'coverage', 'market_demand_score', 'co_located_extra_records'
    ].map(k => [label(k), k === 'coverage' ? label(m[k]) : k === 'local_share' && m[k] != null ? fmt(
      100 * m[k]) + '%' : fmt(m[k])])) +
    bars(Object.entries(m.counts_by_radius).map(([r, n]) => [r + ' m', n]))
}

function details(item) {
  return `<div class="row"><h3>${t('Suitability','ភាពសមស្រប')}</h3>${badge(fmt(item.suitability_score)+' / 100','mint')}</div>` +
    bars(Object.entries(item.score_breakdown).map(([k, v]) => [label(k), v]), 100) +
    '<h3>' + t('Effective weights', 'ទម្ងន់ដែលបានប្រើ') + '</h3>' + bars(Object.entries(item
      .effective_weights).map(([k, v]) => [label(k), v * 100, '%']), 100) +
    '<h3>' + title(fin) + '</h3>' + financialFacts(item.financial) + risks(item.risk) +
    '<h3>' + title('competition-analysis') + '</h3>' + competition(item.market) +
    block(t('Next actions', 'សកម្មភាពបន្ទាប់'), item.recommended_actions)
}

function card(r, i) {
  const m = r.market
  return `<section class="result-card"><div class="row"><div class="identity"><span class="tile mint">${icon(r.category)}</span><div><h2>#${r.rank} · ${e(r.business_name)}</h2><p>${e(r.business_name_km)}</p></div></div>${badge(r.data_quality.financial_source,'amber')}</div>
 ${bars([[t('Suitability','ភាពសមស្រប'),r.suitability_score,' / 100'],[t('Evidence coverage','ភាគរយភស្តុតាង'),r.evidence_coverage_pct,'%']],100)}
 ${financialFacts(r.financial)}${facts([[label('nearby_competitors')+(r.registry?' · V3':''),m.nearby_competitors+' · '+m.radius_m+' m'],[label('coverage'),label(m.coverage)]])}
 ${linkContext(r)}${evidenceView(r)}${risks(r.risk)}${block(t('Why this business','មូលហេតុណែនាំ'),r.reasons)}${block(t('Limitations','ដែនកំណត់'),r.limitations)}${block(t('Next actions','សកម្មភាពបន្ទាប់'),r.recommended_actions)}
 <div class="actions">${button('detail-'+i,t('View Details','មើលព័ត៌មាន'),'document','primary')}${button('compare-'+i,t('Compare Business','ប្រៀបធៀប'),'compare')}${button('save-'+i,t('Save Result','រក្សាទុក'),'book')}${button('finance-'+i,t('View Financial Analysis','មើលវិភាគហិរញ្ញវត្ថុ'),'wallet')}</div></section>`
}

function table(headers, rows) {
  return `<div class="scroll"><table><thead><tr>${headers.map(x=>'<th>'+e(x)+'</th>').join('')}</tr></thead><tbody>${rows.map(row=>'<tr>'+row.map(v=>'<td>'+e(v??na())+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`
}

function comparison(d) {
  const keys = current.categories_to_compare
  const rows = keys.map(c => d.recommendations.find(r => r.category === c) || {
    category: c,
    financial: d.ineligible?.[c]
  })
  const available = rows.filter(r => r.financial)
  const minimum = Math.min(...available.map(r => r.financial.total_required))
  const cheapest = available.filter(r => r.financial.total_required === minimum)
  const highlight = available.length > 1 ? '<p class="difference">' + t('Lowest capital requirement',
      'ទុនត្រូវការតិចបំផុត') + ' · ' + e(cheapest.map(r => catName(r.category)).join(', ')) + ' · ' +
    money(minimum, d.currency) + '</p>' : ''
  const entries = costKeys.map(k => [label(k), ...rows.map(r => money(r.financial?.[k], d.currency))])
  entries.push(...[
    [label('nearby_competitors'), r => r.market?.nearby_competitors],
    [title(risk), r => r.risk ? label(r.risk.level) : null],
    [t('Evidence coverage', 'ភស្តុតាង'), r => r.evidence_coverage_pct != null ? fmt(r
      .evidence_coverage_pct) + '%' : null],
    [t('Suitability / 100', 'ភាពសមស្រប / ១០០'), r => r.suitability_score]
  ].map(([k, fn]) => [k, ...rows.map(fn)]))
  return `<section>${highlight}${table([t('Metric','រង្វាស់'),...keys.map(catName)],entries)}</section>` +
    plot(t('Capital comparison', 'ប្រៀបធៀបទុន') + ' · ' + d.currency, keys.map(catName), null, 'bar', [
      'startup_cost', 'working_capital', 'total_required'
    ].map(k => ({
      label: label(k),
      data: rows.map(r => r.financial?.[k] ?? null)
    })))
}

function rankings(d) {
  const exclusions = Object.entries(d.excluded)
  return `<section><div class="row"><h2>${d.total_recommendations} ${t('eligible businesses','អាជីវកម្មសមស្រប')}</h2>${badge('v3 · '+d.mode,'amber')}</div>
 <p>${t('Suitability measures fit with your inputs. It cannot predict success.','ពិន្ទុបង្ហាញភាពសមស្របតាមទិន្នន័យ។ វាមិនព្យាករណ៍ភាពជោគជ័យទេ។')}</p>
 <p>${e(d.prediction.reason)} · © OpenStreetMap contributors</p>
 ${!d.total_recommendations?'<p class="notice">'+e(d.reason||t('Try adjusting rent, space, budget or exclusions.','សូមកែថ្លៃជួល ទំហំ ទុន ឬប្រភេទដកចេញ។'))+'</p>':''}</section>` +
    (page === cmp && d.status === 'success' ? comparison(d) : '<div class="cards">' + d.recommendations
      .map(card).join('') + '</div>') +
    (exclusions.length ? '<section><h2>' + t('Excluded businesses', 'អាជីវកម្មដែលដកចេញ') + '</h2>' +
      facts(exclusions.map(([k, v]) => [catName(k), v.map(label).join(', ')])) + '</section>' : '')
}

function financeView(d) {
  const f = d.scenarios.base,
    ss = Object.values(d.scenarios),
    names = Object.keys(d.scenarios).map(label)
  const series = keys => keys.map(k => ({
    label: label(k),
    data: ss.map(v => v[k])
  }))
  const monthly = ['monthly_revenue', 'monthly_fixed_cost', 'variable_expenses', 'operating_profit',
    'net_profit', 'monthly_cash_flow'
  ]
  return `<section><div class="row"><h2>${label('base')} · ${e(f.currency)}</h2>${badge(d.financial_source)}</div><div class="pair">${financialFacts(f,[...costKeys.filter(k=>k!=='monthly_fixed_cost'),'available_budget','funding_gap','break_even_units','income_compatible'])}${financialFacts(f,[...monthly,'gross_profit','roi_annual_pct','payback_months','runway_months'])}</div></section>
 <section><h2>${t('Scenario comparison','ប្រៀបធៀបសេណារីយ៉ូ')}</h2>${table([f.currency,...names],monthly.map(k=>[label(k),...ss.map(v=>money(v[k],f.currency))]))}</section>` +
    '<div class="pair">' + plot(t('Revenue vs expenses', 'ចំណូលនិងចំណាយ'), names, null, 'bar', series(
      monthly.slice(0, 3))) +
    plot(t('Investment breakdown', 'សមាសភាគវិនិយោគ'), [label('startup_cost'), label('working_capital')], [
      f.startup_cost, f.working_capital
    ], 'doughnut') +
    plot(label('monthly_cash_flow'), names, ss.map(v => v.monthly_cash_flow)) +
    plot(t('12-month closing cash', 'សាច់ប្រាក់ចុងខែ ១២ ខែ'), Array.from({
      length: 12
    }, (_, i) => i + 1), null, 'line', ss.map((v, i) => ({
      label: names[i],
      data: v.closing_cash_12m || []
    }))) + '</div>'
}

let intelligence
const factorName=k=>({competition:t('Competition','ការប្រកួត'),proximity:t('Nearby complements','ទីតាំងគាំទ្រ'),access:t('Transport','ការដឹកជញ្ជូន'),budget:t('Budget','ថវិកា'),preference:t('Preference','ចំណូលចិត្ត')})[k]||label(k)
function evidenceView(r){
 if(!r.location_evidence)return ''
 return '<p>OSM PBF · '+fmt(r.location_evidence.selected.features)+' '+t('non-road features','ទីតាំងក្រៅផ្លូវ')+'</p><h3>'+t('Active factors','កត្តាដែលបានប្រើ')+'</h3>'+facts(Object.entries(r.effective_weights).map(([k,w])=>[factorName(k),fmt(r.score_breakdown[k])+' / 100 · '+fmt(w*100)+'%']))+
 '<p>'+t('Simulated costs · User profile · OSM 2026 when active','ចំណាយសន្មត · ព័ត៌មានអ្នកប្រើ · OSM 2026 ពេលប្រើ')+'</p><p>'+t('Context only · Census 2022 and MoC registry 2026','ព័ត៌មានបន្ថែម · ជំរឿន 2022 និងបញ្ជីពាណិជ្ជកម្ម 2026')+'</p>'
}
function datasetView(){
 if(!intelligence)return '<section>'+t('Inventory unavailable. Refresh to retry.','សូមផ្ទុកទិន្នន័យឡើងវិញ។')+'</section>'
 const rows=intelligence.datasets
 return head(title(page),t('Research sources and derived tables overlap. Do not add their counts.','ទិន្នន័យអាចស្ទួនគ្នា។ សូមកុំបូកចំនួនជួរ។'))+
 '<section><h2>'+t('Ranking factors','កត្តាចំណាត់ថ្នាក់')+'</h2><p>'+intelligence.active_features.map(factorName).map(e).join(' · ')+'</p></section><section><h2>'+rows.length+' · '+title(page)+'</h2>'+
 table([t('Dataset','សំណុំទិន្នន័យ'),t('Usage','ការប្រើប្រាស់'),t('Records','កំណត់ត្រា'),t('Year','ឆ្នាំ'),t('Coverage','វិសាលភាព'),t('Missing cells','ក្រឡាខ្វះ'),t('Scope and limitations','ដែនកំណត់')],rows.map(x=>[x.dataset,x.status,fmt(x.records),x.year,x.geography,x.missing_cells,x.limitations]))+'</section>'
}
function locationView(d){
 const m=d.selected,c=d.context
 const labels={school:'សាលារៀន',college:'មហាវិទ្យាល័យ',university:'សាកលវិទ្យាល័យ',hospital:'មន្ទីរពេទ្យ',clinic:'គ្លីនិក',factory:'រោងចក្រ',industrial:'ឧស្សាហកម្ម',market:'ផ្សារ',hotel:'សណ្ឋាគារ',residential:'លំនៅដ្ឋាន',office:'ការិយាល័យ',attraction:'ទេសចរណ៍',mall:'ផ្សារទំនើប',guest_house:'ផ្ទះសំណាក់',museum:'សារមន្ទីរ',bus_station:'ស្ថានីយឡាន',terminal:'ស្ថានីយ',doctors:'វេជ្ជបណ្ឌិត'}
 const name=k=>t(k.replaceAll('_',' '),labels[k]||k)
 return '<section><div class="row"><h2>'+e(d.province)+' · '+e(catName(d.category))+' · '+m.radius_m+' m</h2>'+badge(m.coverage,'amber')+'</div>'+
 facts(Object.keys(labels).map(k=>[name(k),d.counts[k]||0]))+'<h3>'+t('Potential complements','ទីតាំងអាចគាំទ្រ')+'</h3>'+facts(Object.entries(m.complements).map(([k,n])=>[name(k),n]))+
 table(['m',t('Competitors','គូប្រកួត'),t('Rivals / km²','គូប្រកួត / km²'),t('Complements / km²','ទីតាំងគាំទ្រ / km²'),t('Transport','ដឹកជញ្ជូន'),t('Road midpoints','ចំណុចកណ្ដាលផ្លូវ')],Object.values(d.radii).map(x=>[x.radius_m,x.competitors,fmt(x.competitor_density),fmt(x.complement_density),x.transport,x.road_midpoints]))+
 facts([[t('v3 PBF · non-road features','v3 PBF · ទីតាំងក្រៅផ្លូវ'),m.features],[t('Nearest recorded competitor','គូប្រកួតជិតបំផុត'),d.nearest_competitor_m==null?na():fmt(d.nearest_competitor_m)+' m'],[t('Census establishments · 2022','អង្គភាពសេដ្ឋកិច្ច · 2022'),c.census.bos_est],[t('Registered offices · partial sample','ការិយាល័យចុះបញ្ជី · គំរូ'),c.registry.companies],[t('Provisional sector links','វិស័យត្រូវផ្ទៀងផ្ទាត់'),c.provisional_sector?.linked??na()]])+
 '<p>© OpenStreetMap contributors · '+t('Records may be incomplete. Nearby facilities are hypotheses. Verify actual demand and operating sites locally.','កំណត់ត្រាអាចមិនពេញលេញ។ សូមផ្ទៀងផ្ទាត់តម្រូវការ និងទីតាំងអាជីវកម្មផ្ទាល់។')+'</p></section>'
}
function resultView(d) {
  if(page==='location-intelligence')return locationView(d)
  if (isProfile()) return rankings(d)
  if (page === fin) return financeView(d)
  if (page === risk)
  return `<section>${risks(d.risk)}${facts([[t('Market risk','ហានិភ័យទីផ្សារ'),na()],[t('Source','ប្រភព'),d.financial_source]])}
 <p>${t('Check the funding gap and monthly cash flow in Financial Analysis.','សូមពិនិត្យទុនខ្វះ និងលំហូរសាច់ប្រាក់។')}</p>${button('calculator',title(fin),'wallet')}</section>`
  if (page === model) return json(d)
  const counts = d.cell_counts || d.category_counts
  const place = [current.province, current.latitude, current.longitude].join(' · ')
  return `<div class="pair"><section class="map-card"><h2>${e(place)}</h2>${mapView(geo,current)}<p>© OpenStreetMap contributors · ${t('Recorded locations may be incomplete.','ទីតាំងបានកត់ត្រាអាចមិនពេញលេញ។')}</p></section><section>` +
    (d.market ? '<h2>' + e(catName(current.category)) + '</h2>' + competition(d.market) :
      page === 'business-cluster' ? d.cluster == null ? '<p>' + e(d.reason) + '</p>' : '<h2>' + t(
        'Cluster', 'ចង្កោម') + ' ' + d.cluster + '</h2><p>' + e(d.method) + ' · ' + t(
        'Cell composition only. No demand or grid ID returned.',
        'សមាសភាពក្រឡាប៉ុណ្ណោះ។ គ្មានទិន្នន័យតម្រូវការ ឬលេខក្រឡា។') + '</p>' + facts([
        [t('Recorded businesses', 'ចំនួនអាជីវកម្ម'), fmt(Object.values(counts).reduce((a, b) => a + b,
          0))]
      ]) :
      '<h2>' + e(d.province) + '</h2>' + facts(['nearby_pois', 'coverage', 'establishments',
        'people_engaged', 'census_year', 'co_located_extra_records'
      ].map(k => [label(k), k === 'coverage' ? label(d[k]) : k === 'census_year' ? d[k] : fmt(d[k])])) +
      '<div class="actions"><select aria-label="Business category" id="marketCategory">' + cats.map(c =>
        '<option value="' + e(c.category) + '">' + e(catName(c.category)) + '</option>').join('') +
      '</select>' + button('competitors', title('competition-analysis'), 'users') + '</div>') +
    '</section></div>' +
    (counts ? '<section><h2>' + t('Recorded categories', 'ប្រភេទដែលបានកត់ត្រា') + '</h2>' + bars(Object
        .entries(counts).sort((a, b) => b[1] - a[1]).map(([k, v]) => [catName(k), v])) + '</section>' :
      '')
}

function models() {
  return head(title(model), t('Deployment status and offline research',
      'ស្ថានភាពប្រព័ន្ធ និងលទ្ធផលស្រាវជ្រាវ'), pill()) +
    `<div class="pair"><section>${statusList()}</section><section><h2>${t('Profitability prediction','ព្យាករណ៍ប្រាក់ចំណេញ')}</h2>${facts([[t('Model version','កំណែម៉ូដែល'),info.prediction.model_version]])}<p>${e(info.prediction.reason)}</p>${button('predict',t('Test prediction endpoint','សាកល្បងការព្យាករណ៍'),'pulse','primary')}</section></div>
 <div id="results"></div><section><h2>${t('Research results · Experiment D','លទ្ធផលស្រាវជ្រាវ · ការពិសោធន៍ D')}</h2><p>${t('Reported profit at existing businesses. Research only. Higher random scores did not transfer reliably across cities.','លទ្ធផលចំណេញអាជីវកម្មកំពុងដំណើរការ សម្រាប់ស្រាវជ្រាវប៉ុណ្ណោះ។ លទ្ធផលខុសគ្នាតាមទីក្រុង។')}</p>${research.length?table([t('Model','ម៉ូដែល'),t('Random CV ROC-AUC','ការបែងចែកចៃដន្យ ROC-AUC'),t('Held-out city ROC-AUC','តេស្តតាមទីក្រុង ROC-AUC')],research.map(r=>[r.name,r.random.toFixed(4),r.city.toFixed(4)])):na()}</section>`
}
const responseActions = () => button('copy', t('Copy JSON', 'ចម្លង JSON')) + button('download', t(
  'Download JSON', 'ទាញយក JSON')) + button('clearResponse', t('Clear response', 'សម្អាតចម្លើយ'))

function responsePane() {
  const r = playResult
  return r ?
    `<div class="row"><b>${badge('HTTP '+r.status,r.ok?'green':'red')} ${r.ms} ms</b><small>Request ID · ${e(r.id)}</small></div>${json(r.data)}<div class="actions">${responseActions()}</div>` :
    '<p>' + t('Run a request to inspect the response.', 'ផ្ញើសំណើដើម្បីមើលចម្លើយ។') + '</p>'
}

function playground() {
  return head(title('api'), t('Send requests to this FastAPI service.', 'ផ្ញើសំណើទៅកាន់សេវា FastAPI។')) +
    `<section><div class="actions">${badge(method(playKey),'mint')}<select id="endpoint" aria-label="Endpoint">${endpoints.map(k=>`<option value="${k}" ${playKey===k?'selected':''}>/api/${k.startsWith('v3/')?k:k==='location-intelligence'?'v3/'+k:'v2/'+k}</option>`).join('')}</select>${button('example',t('Load example','ប្រើគំរូ'))}${button('send',t('Execute request','ផ្ញើសំណើ'),'arrow','primary run')}</div></section>
 <div class="pair"><section><h2>${t('Request body','ខ្លឹមសារសំណើ')}</h2><textarea id="body" aria-label="Request JSON" spellcheck="false" ${method(playKey)==='GET'?'disabled':''}>${e(playText)}</textarea></section><section><h2>${t('Response','ចម្លើយ')}</h2><div id="response">${responsePane()}</div></section></div>`
}

function historyList(short = false) {
  if (!history.length)
  return `<div class="empty">${icon('history')}<b>${t('No tests yet','មិនទាន់មានការសាកល្បង')}</b><p>${t('Your API tests will appear here.','ការសាកល្បង API នឹងបង្ហាញនៅទីនេះ។')}</p></div>`
  return history.slice(0, short ? 3 : 40).map((r, i) =>
    `<div class="record"><div><b>${e(r.key)} ${badge(r.status||'Offline',r.ok?'green':'red')}</b><p>${e(new Date(r.date).toLocaleString())} · ${e(r.ms)} ms · ${e(catName(r.body?.category||r.data?.recommendations?.[0]?.category||'—'))}</p></div><div class="actions">${button('replay-'+i,t('Replay','សាកម្តងទៀត'),'refresh')}${short?'':button('file-'+i,t('Download','ទាញយក'))+button('remove-'+i,t('Delete','លុប'))}</div></div>`
    ).join('')
}

function historyPage() {
  return head(title('history'), t('Up to 40 requests in this tab. Reloading clears unsaved history.',
      'រក្សាសំណើ ៤០ ក្នុងផ្ទាំងនេះ។ ផ្ទុកឡើងវិញដើម្បីលុបប្រវត្តិមិនបានរក្សា។'), button('clearHistory',
      t('Clear history', 'លុបប្រវត្តិ'))) +
    `<section><label class="consent"><input type="checkbox" id="persist" ${persist?'checked':''}>${t('Save history on this browser, including exact GPS, financial inputs and responses.','រក្សាប្រវត្តិលើកម្មវិធីរុករក រួមទាំង GPS ច្បាស់លាស់ ហិរញ្ញវត្ថុ និងចម្លើយ។')}</label>${historyList()}</section>`
}

function download(value, name) {
  const url = URL.createObjectURL(new Blob([pretty(value)], {
    type: 'application/json'
  }))
  const a = document.createElement('a');
  a.href = url;
  a.download = 'smartrobor-' + name + '.json';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function clearSiteResults(){
  active?.abort()
  warn('')
  reply=null
  current=null
  dispose()
  $('#results').innerHTML=''
  $('#formError').textContent=''
  drafts[page]=readForm()
}

function render() {
  unmountLocation()
  dispose();
  shell()
  if (!health) {
    view.innerHTML = '<p>' + t('Waiting for the API connection.', 'កំពុងរង់ចាំការភ្ជាប់ API។') + '</p>';
    return
  }
  if(hasV75&&v75Pages.some(x=>x[0]===page)){view.innerHTML='<div id="v75root"></div>';const node=view.firstChild;mountV75(node,page,title(page)).catch(err=>node.textContent=err.message);return}
  if(hasV7&&v7Pages.some(x=>x[0]===page)){view.innerHTML='<div id="v7root"></div>';const node=view.firstChild;mountV7(node,page,title(page)).catch(err=>node.textContent=err.message);return}
  if(hasV66&&v66Pages.some(x=>x[0]===page)){view.innerHTML='<div id="v66root"></div>';const node=view.firstChild;mountV66(node,page,title(page)).catch(err=>node.textContent=err.message);return}
  if(lab.some(x=>x[0]===page)){view.innerHTML='<div id="lab65"></div>';const node=view.firstChild;mountLab(node,page,title(page)).catch(err=>node.textContent=err.message);return}
  if(six.some(x=>x[0]===page)){view.innerHTML='<div id=six></div>';const node=view.firstChild;mountSix(node,page,title(page)).catch(err=>node.textContent=err.message);return}
  if(aiPages.some(x=>x[0]===page)){
    view.innerHTML='<div id="vfive"></div>'
    const node=view.firstChild
    mountAI(node,page,title(page),table).catch(err=>node.textContent=err.message)
    return
  }
  if(directoryPages.some(x=>x[0]===page)){
    view.innerHTML='<div id="directory"></div>'
    mountDirectory(view.firstChild,page,title(page),geo,table,cats).catch(err=>{if($('#directory'))$('#directory').textContent=err.message})
    return
  }
  view.innerHTML = page === 'home' ? home() : page === 'api' ? playground() : page === 'history' ?
    historyPage() : page==='datasets'?datasetView():page === model ? models() : formPage()
  mountLocation(refs,geo,clearSiteResults)
  if (reply && $('#results')) $('#results').innerHTML = resultView(reply)
  renderCharts()
}

function go(k) {
  active?.abort();
  active = null;
  reply = null;
  current = null;
  page = k
  document.body.classList.remove('open');
  dialog.close();
  warn('');
  render();
  window.scrollTo(0, 0)
}

function navigate(k) {
  if (location.hash === '#' + k) go(k);
  else location.hash = k
}

function route() {
  const k = location.hash.slice(1)||(hasV75?'recommend75':(hasV66?'assistant66':'advisor'));
  go(pages.some(p => p[0] === k) ? k : (hasV75?'recommend75':(hasV66?'dashboard66':'home')))
}
async function run(key, body) {
  active?.abort()
  const ctrl = active = new AbortController()
  warn('')
  retry = () => run(key, body)
  const runner = $('.run') || $('[data-do=predict]')
  if (runner) {
    runner.disabled = true;
    runner.classList.add('busy');
    runner.insertAdjacentHTML('afterend', button('cancel', t('Cancel', 'បោះបង់')))
  }
  if ($('#results')) {
    dispose();
    $('#results').innerHTML = '';
    reply = null
  }
  const r = await request(key, body, ctrl.signal)
  if (active !== ctrl) return
  active = null
  if (runner) {
    runner.disabled = $('#site')?.dataset.ready==='false';
    runner.classList.remove('busy');
    $('[data-do=cancel]')?.remove()
  }
  if (ctrl.signal.aborted) return
  connection(r.status === 401 ? 'locked' : r.status ? 'on' : 'off')
  record(r)
  if (page === 'api') {
    playResult = r;
    $('#response').innerHTML = responsePane()
  }
  if (!r.ok) {
    warn(message(r), true);
    if (r.status === 401) auth();
    return
  }
  if (page !== 'api') {
    current = body;
    reply = r.data
    $('#results').innerHTML = resultView(reply);
    renderCharts()
    $('#results').scrollIntoView({
      block: 'start'
    })
  }
}

function loadExample(key) {
  playKey = key;
  playText = method(key) === 'GET' ? '' : pretty(samples[key]);
  playResult = null
}

function selectProfile(i) {
  drafts[page] = {
    ...profile(i),
    ...(page === cmp ? {
      categories_to_compare: ['cafe', 'fast_food']
    } : {})
  }
  go(page)
}

function updateMap(el) {
  const hint = el.closest('.map').querySelector('.map-hint')
  hint.textContent = el.dataset.region
}
document.addEventListener('pointerover', ev => {
  if (ev.target.dataset.region) updateMap(ev.target)
})
document.addEventListener('focusin', ev => {
  if (ev.target.dataset.region) updateMap(ev.target)
})
document.addEventListener('submit', ev => {
  ev.preventDefault()
  if (ev.target.id === 'auth') {
    authorize(ev.target.querySelector('input').value);
    dialog.close();
    dialog.innerHTML = '';
    refresh();
    return
  }
  if (ev.target.id !== 'analysis'||$('#site')?.dataset.ready==='false') return
  const d = readForm(),
    error = validation(d)
  $('#formError').textContent = error || ''
  if (!error) run(isProfile()?$('#engine').value+'/'+page:page, d)
})
document.addEventListener('input', ev => {
  const el = ev.target
  if (el.closest('#analysis,#body')) warn('')
  if (el.id === 'body') {
    playText = el.value;
    active?.abort()
  }
  if (el.closest('#analysis')) {
    if (active) active.abort()
    drafts[page] = readForm()
    $('#formError').textContent = ''
    if ($('.preview')) $('.preview').innerHTML = preview(drafts[page])
    if (reply) {
      dispose();
      $('#results').innerHTML = '';
      reply = null
    }
  }
  if (el.hasAttribute('data-custom')) {
    custom[el.dataset.custom] = el.value === '' ? 0 : Number(el.value)
    const box = document.createElement('div');
    box.innerHTML = quick()
    $('.allocation').replaceWith(box.querySelector('.allocation'))
    $('[data-do=find]').disabled = box.querySelector('[data-do=find]').disabled || $$('[data-custom]')
      .some(n => !n.value || !n.validity.valid)
  }
})
document.addEventListener('change', ev => {
  const el = ev.target
  if (el.id === 'language') {
    active?.abort();
    warn('')
    document.documentElement.lang = el.value
    drafts[rec].language = drafts[cmp].language = lang()
    render()
  }
  if (el.id === 'preset') {
    selection = +el.value;
    render()
  }
  if (el.id === 'formPreset' && el.value !== '') selectProfile(+el.value)
  if (el.id === 'endpoint') {
    active?.abort();
    loadExample(el.value);
    warn('');
    render()
  }
  if (el.id === 'persist') {
    persist = el.checked;
    saveHistory()
  }
})
document.addEventListener('click', async ev => {
  if (ev.target.dataset.region) updateMap(ev.target)
  if (ev.target.closest('#side a')) document.body.classList.remove('open')
  const el = ev.target.closest('[data-do]')
  if (!el) return
  const key = el.dataset.do,
    [action, n] = key.split('-'),
    i = Number(n)
  const item = reply?.recommendations?.[i]
  switch (action) {
    case 'menu':
      document.body.classList.toggle('open');
      break
    case 'close':
      dialog.close();
      break
    case 'auth':
      auth();
      break
    case 'refresh':
      active?.abort();
      refresh();
      break
    case 'retry':
      retry();
      break
    case 'cancel':
      active?.abort();
      break
    case 'market':
      navigate('location-analysis');
      break
    case 'models':
      navigate(model);
      break
    case 'history':
      navigate('history');
      break
    case 'pick':
      selection = i;
      render();
      break
    case 'find':
      drafts[rec] = selection === 5 ? {
        ...profile(1),
        investment_budget: custom[0],
        emergency_reserve: custom[1]
      } : profile(selection)
      navigate(rec);
      break
    case 'zoom': {
      const svg = el.closest('.map').querySelector('.country')
      const scale = Math.min(4, Math.max(1, Number(svg.dataset.scale || 1) * (n === 'in' ? 1.3 : 1 /
        1.3)))
      svg.dataset.scale = scale;
      svg.style.transform = 'scale(' + scale + ')';
      break
    }
    case 'sample':
      drafts[page] = {
        ...defaults,
        ...(isProfile() ? profile(1) : {}),
        ...samples[page]
      };
      go(page);
      break
    case 'reset':
      drafts[page] = isProfile() ? profile(5) : isFinance() ? {
        ...defaults
      } : {
        ...homeLoc,
        category: 'cafe'
      };
      go(page);
      break
    case 'inspect':
      modal(t('Request JSON', 'សំណើ JSON'), json(readForm()));
      break
    case 'detail':
      modal(item.business_name, details(item));
      break
    case 'finance':
      modal(title(fin), financialFacts(item.financial, [...costKeys, 'funding_gap',
        'available_budget', 'monthly_revenue', 'operating_profit', 'net_profit',
        'payback_months', 'roi_annual_pct'
      ]) + '<p>' + e(item.limitations.join(' ')) + '</p>');
      break
    case 'compare':
      drafts[cmp] = {
        ...current,
        categories_to_compare: [item.category, ...reply.recommendations.filter(v => v !== item)
          .slice(0, 1).map(v => v.category)
        ]
      };
      navigate(cmp);
      break
    case 'save':
      download(item, item.category);
      break
    case 'calculator':
      drafts[fin] = {
        ...current
      };
      navigate(fin);
      break
    case 'competitors':
      drafts['competition-analysis'] = {
        ...current,
        category: $('#marketCategory').value
      };
      navigate('competition-analysis');
      break
    case 'predict':
      run('profitability-prediction', {});
      break
    case 'example':
      active?.abort();
      warn('');
      loadExample(playKey);
      render();
      break
    case 'send': {
      let body
      try {
        if (method(playKey) === 'POST') {
          body = JSON.parse(playText);
          if (!body || Array.isArray(body) || typeof body !== 'object') throw Error()
        }
      } catch {
        return warn(t('Enter a valid JSON object.', 'សូមបញ្ចូល JSON ត្រឹមត្រូវ។'))
      }
      run(playKey, body);
      break
    }
    case 'copy':
      try {
        await navigator.clipboard.writeText(pretty(playResult.data));
        toast(t('Copied', 'បានចម្លង'))
      } catch {
        toast(t('Clipboard unavailable', 'មិនអាចចម្លងបាន'))
      }
      break
    case 'download':
      download(playResult.data, playResult.key);
      break
    case 'clearResponse':
      playResult = null;
      render();
      break
    case 'file':
      download(history[i].data, history[i].key);
      break
    case 'remove':
      history.splice(i, 1);
      saveHistory();
      render();
      break
    case 'clearHistory':
      history = [];
      playResult = null;
      loadExample(playKey);
      saveHistory();
      render();
      break
    case 'replay': {
      const r = history[i];
      loadExample(r.key);
      playText = pretty(r.body) || ''
      window.history.pushState(null, '', '#api');
      go('api');
      run(r.key, r.body);
      break
    }
  }
})
window.addEventListener('hashchange', route)
window.addEventListener('keydown', ev => {
  if (ev.key === 'Escape') document.body.classList.remove('open')
})
route();
refresh();
if (docVer === '7.5' || docVer === '7.3') {
  fetch(docVer === '7.5' ? '/api/v7_5/diagnostics' : '/api/v7_3/health').then(r => r.ok ? r.json() : null).then(h => {
    if (!h?.version) return
    liveAppVersion = `v${h.version}`
    const badge = document.querySelector('#app-ver-badge')
    if (badge) badge.textContent = liveAppVersion
    document.title = `SmartRobor AI v${h.version} — Intelligent Business Recommendation & Decision Support`
  }).catch(() => {})
}
