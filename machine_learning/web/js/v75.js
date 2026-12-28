/* SmartRobor AI V7.5 — Khmer-first Personalized Business Recommendation & Decision-Support Dashboard */
import { t, esc as e } from './locale.js'

export const v75Pages = [
  ['recommend75', 'spark', 'V7.5 Recommendations', 'អនុសាសន៍ V7.5'],
  ['compare75', 'compare', 'Compare Businesses', 'ប្រៀបធៀបអាជីវកម្ម'],
  ['market75', 'market', 'Location & MoC Search', 'ទីតាំង និងក្រុមហ៊ុន MoC'],
  ['finance75', 'wallet', 'Financial Scenarios', 'សេណារីយ៉ូហិរញ្ញវត្ថុ'],
  ['risk75', 'shield', 'Risk & 30-Day Plan', 'ហានិភ័យ និងផែនការ ៣០ ថ្ងៃ'],
  ['chat75', 'dashboard', 'V7.6 AI Advisor', 'ជំនួយការពិគ្រោះយោបល់ V7.6'],
]

export const v75NavGroup = {
  en: 'V7.5 DECISION SUPPORT',
  km: 'ប្រព័ន្ធសម្រេចចិត្ត V7.5',
  items: v75Pages,
}

const PROVINCES = [
  'Phnom Penh', 'Battambang', 'Siem Reap', 'Preah Sihanouk', 'Kampot', 'Kandal',
  'Kampong Cham', 'Takeo', 'Banteay Meanchey', 'Kampong Speu', 'Kampong Thom',
  'Kampong Chhnang', 'Prey Veng', 'Svay Rieng', 'Pursat', 'Kratie', 'Koh Kong',
  'Kep', 'Pailin', 'Preah Vihear', 'Stung Treng', 'Ratanak Kiri', 'Mondul Kiri',
  'Oddar Meanchey', 'Tboung Khmum',
]

let busy = false
let currentAbort = null
let catalogCache = null
let state75 = {
  profile: {
    investment_budget: 3000,
    emergency_reserve: 500,
    currency: 'USD',
    province: 'Phnom Penh',
    skills: 'it, sales',
    existing_equipment: ['laptop', 'internet'],
    operating_configuration: '',
    business_experience_years: 1,
    available_hours_per_week: 40,
    premises: 'home',
    risk_tolerance: 'moderate',
    excluded_categories: '',
    top_n: 5,
  },
  lastRec: null,
  selectedDetailId: null,
  compareIds: ['it_support_service', 'computer_repair_service', 'online_clothing_shop'],
  lastCompare: null,
  marketParams: { province: 'Phnom Penh', latitude: '11.5564', longitude: '104.9282', radius_m: 1000, business_id: 'cafe', moc_query: 'កាហ្វេ', moc_registration_id: '' },
  lastMarket: null,
  finParams: { business_id: 'it_support_service', investment_budget: 3000, emergency_reserve: 500, premises: 'home', currency: 'USD' },
  lastFin: null,
  lastWhatIf: null,
  riskBizId: 'it_support_service',
  lastRisk: null,
  lastPlan: null,
  chatLog: [],
  suggestedFollowups: [],
  chatMemory: null,
  lastFailedMsg: null,
  responseMode: 'detailed',
  useLlm: false,
}

async function postJson(url, body, signal = undefined) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    signal,
    body: JSON.stringify(body),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.detail ? (typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)) : `HTTP ${res.status}`)
  return data
}

async function getCatalog() {
  if (catalogCache) return catalogCache
  const res = await fetch('/api/v7_5/businesses')
  const data = await res.json()
  catalogCache = data.items || []
  return catalogCache
}

const pill = (txt, cls = 'info') => `<span class="v75-pill ${cls}">${e(txt)}</span>`
const riskCls = lvl => lvl === 'LOW' ? 'ok' : (lvl === 'HIGH' ? 'bad' : 'warn')
const usd = v => v === null || v === undefined ? '—' : '$' + Number(v).toLocaleString(undefined, { maximumFractionDigits: 2 })
const isKm = () => document.documentElement.lang === 'km'

function buildProfilePayload() {
  const p = state75.profile
  return {
    investment_budget: Number(p.investment_budget),
    emergency_reserve: Number(p.emergency_reserve || 0),
    currency: p.currency,
    province: p.province || null,
    preferred_language: isKm() ? 'km' : 'en',
    skills: String(p.skills || '').split(',').map(s => s.trim()).filter(Boolean),
    existing_equipment: Array.isArray(p.existing_equipment) ? p.existing_equipment : [],
    operating_configuration: p.operating_configuration || null,
    business_experience_years: p.business_experience_years === '' ? null : Number(p.business_experience_years),
    available_hours_per_week: p.available_hours_per_week === '' ? null : Number(p.available_hours_per_week),
    premises: p.premises || null,
    risk_tolerance: p.risk_tolerance || null,
    excluded_categories: String(p.excluded_categories || '').split(',').map(s => s.trim()).filter(Boolean),
  }
}

export async function mountV75(root, page, pageTitle) {
  const businesses = await getCatalog()

  function render() {
    const notice = `<div class="v75-notice">${t(
      'SmartRobor AI V7.6.0 Conversational Decision Support · Suitability scores (0–100) are explainable fit indicators, NOT probabilities of business success or profit. Startup profitability ML models remain DISABLED.',
      'ប្រព័ន្ធជំនួយការសម្រេចចិត្ត និងសន្ទនា AI SmartRobor V7.6.0 · ពិន្ទុភាពសមស្រប (0–100) ជាសូចនាករភាពត្រូវគ្នា មិនមែនជាប្រូបាប៊ីលីតេជោគជ័យ ឬចំណេញទេ។ គំរូព្យាករណ៍ប្រាក់ចំណេញត្រូវបានបិទ។'
    )}</div>`
    let body = ''
    if (page === 'recommend75') body = renderRecommend()
    else if (page === 'compare75') body = renderCompare(businesses)
    else if (page === 'market75') body = renderMarket(businesses)
    else if (page === 'finance75') body = renderFinance(businesses)
    else if (page === 'risk75') body = renderRiskAndPlan(businesses)
    else if (page === 'chat75') body = renderChat()

    root.innerHTML = `<div class="row heading"><div><h1>${e(pageTitle)}</h1></div></div>${notice}${body}`
    bindEvents(businesses)
  }

  function renderRecommend() {
    const p = state75.profile
    const r = state75.lastRec
    const detailItem = r?.recommendations?.find(x => x.business_id === state75.selectedDetailId) || r?.recommendations?.[0] || null
    const availPreview = Math.max(0, Number(p.investment_budget || 0) - Number(p.emergency_reserve || 0))
    const equipChoices = [
      ['laptop', t('Laptop / PC', 'កុំព្យូទ័រ')],
      ['smartphone', t('Smartphone', 'ទូរស័ព្ទ')],
      ['internet', t('Internet', 'អ៊ីនធឺណិត')],
      ['motorbike', t('Motorbike', 'ម៉ូតូ')],
      ['kitchen', t('Home Kitchen', 'ផ្ទះបាយ')],
      ['land', t('Yard / Land', 'ដី / សួន')],
      ['sewing machine', t('Sewing Machine', 'ម៉ាស៊ីនដេរ')],
    ]
    const opConfigs = [
      ['', t('Auto (Best Valid Config)', 'ស្វ័យប្រវត្តិ (សមស្របបំផុត)')],
      ['start_from_home', t('Start from Home', 'ចាប់ផ្តើមពីផ្ទះ')],
      ['online_only', t('Online Only', 'អនឡាញសុទ្ធ')],
      ['mobile_service', t('Mobile Service', 'សេវាចល័ត')],
      ['shared_workspace', t('Shared Workspace', 'កន្លែងរួម')],
      ['rented_physical_shop', t('Rented Shop', 'ជួលហាងផ្ទាល់')],
      ['existing_family_premises', t('Family Premises', 'ទីតាំងគ្រួសារ')],
      ['part_time_operation', t('Part-Time', 'ក្រៅម៉ោង')],
      ['full_time_operation', t('Full-Time', 'ពេញម៉ោង')],
    ]
    const erg = r?.empty_result_guidance
    return `
    <section class="v75-card">
      <h3>${t('1. Entrepreneur Profile, Owned Equipment & Operating Mode', '១. ព័ត៌មានសហគ្រិន ឧបករណ៍មានស្រាប់ និងទម្រង់ប្រតិបត្តិការ')}</h3>
      <div class="v75-actions">
        <button type="button" class="v75-btn v75-preset" data-preset="zero">${t('$0 Readiness', 'ទុន $0')}</button>
        <button type="button" class="v75-btn v75-preset" data-preset="100">${t('$100 Micro', 'ទុន $100')}</button>
        <button type="button" class="v75-btn v75-preset" data-preset="300_video">${t('$300 + Laptop + Video', '$300 + កុំព្យូទ័រ + វីដេអូ')}</button>
        <button type="button" class="v75-btn v75-preset" data-preset="1000_agri">${t('$1,000 + Agri + Land', '$1,000 + កសិកម្ម + ដី')}</button>
        <button type="button" class="v75-btn v75-preset" data-preset="3000_it">${t('$3,000 + IT', '$3,000 + IT')}</button>
      </div>
      <div class="v75-notice" style="background:#f0fdfa;border-color:#99f6e4;color:#115e59">
        ${t('Available Capital Preview', 'ទុនប្រើប្រាស់បាន')}: <b>${p.currency==='KHR'?'KHR ':'$'}${availPreview.toLocaleString()}</b> ·
        ${t('Protected Emergency Reserve', 'ប្រាក់បម្រុងគ្រាអាសន្នការពារ')}: <b>${p.currency==='KHR'?'KHR ':'$'}${Number(p.emergency_reserve||0).toLocaleString()}</b>
      </div>
      <div class="v75-form-grid">
        <label>${t('Investment Budget', 'ដើមទុនសរុប')}<input id="v75-budget" type="number" min="0" value="${e(p.investment_budget)}"></label>
        <label>${t('Emergency Reserve', 'ប្រាក់បម្រុងគ្រាអាសន្ន')}<input id="v75-reserve" type="number" min="0" value="${e(p.emergency_reserve)}"></label>
        <label>${t('Currency', 'រូបិយប័ណ្ណ')}<select id="v75-cur"><option value="USD" ${p.currency==='USD'?'selected':''}>USD ($)</option><option value="KHR" ${p.currency==='KHR'?'selected':''}>KHR (៛)</option></select></label>
        <label>${t('Province (25 Jurisdictions)', 'ខេត្ត / រាជធានី (២៥)')}<select id="v75-prov">${PROVINCES.map(pr => `<option value="${e(pr)}" ${p.province===pr?'selected':''}>${e(pr)}</option>`).join('')}</select></label>
        <label>${t('Skills (comma-separated)', 'ជំនាញ (បំបែកដោយក្បៀស)')}<input id="v75-skills" type="text" value="${e(p.skills)}"></label>
        <label>${t('Operating Configuration', 'ទម្រង់ប្រតិបត្តិការ')}<select id="v75-opcfg">${opConfigs.map(([k,lbl])=>`<option value="${k}" ${p.operating_configuration===k?'selected':''}>${e(lbl)}</option>`).join('')}</select></label>
        <label>${t('Experience (years)', 'បទពិសោធន៍ (ឆ្នាំ)')}<input id="v75-exp" type="number" min="0" step="0.5" value="${e(p.business_experience_years)}"></label>
        <label>${t('Hours / week', 'ម៉ោងធ្វើការ / សប្តាហ៍')}<input id="v75-hrs" type="number" min="0" max="112" value="${e(p.available_hours_per_week)}"></label>
        <label>${t('Premises', 'ទីតាំង')}<select id="v75-prem">${['home','rent','own','mobile','online'].map(v=>`<option value="${v}" ${p.premises===v?'selected':''}>${v}</option>`).join('')}</select></label>
        <label>${t('Risk Tolerance', 'កម្រិតទទួលហានិភ័យ')}<select id="v75-rtol">${['low','moderate','high'].map(v=>`<option value="${v}" ${p.risk_tolerance===v?'selected':''}>${v}</option>`).join('')}</select></label>
        <label>${t('Exclude Categories', 'ដកចេញប្រភេទអាជីវកម្ម')}<input id="v75-excl" type="text" placeholder="e.g. food, bar" value="${e(p.excluded_categories)}"></label>
        <label>${t('Top N', 'ចំនួនណែនាំ')}<select id="v75-topn">${[1,2,3,5,10].map(n=>`<option value="${n}" ${Number(p.top_n)===n?'selected':''}>Top ${n}</option>`).join('')}</select></label>
      </div>
      <div style="margin:6px 0 10px">
        <span class="v75-muted"><b>${t('Existing Equipment Already Owned (verified deductions):', 'ឧបករណ៍ដែលមានស្រាប់ (កាត់បន្ថយចំណាយដំបូង)៖')}</b></span>
        <div class="v75-actions">${equipChoices.map(([ek, elbl]) => `
          <label style="display:inline-flex;align-items:center;gap:4px;font-size:.82rem;padding:4px 8px;border:1px solid #cbd5e1;border-radius:6px">
            <input type="checkbox" class="v75-eq-cb" value="${e(ek)}" ${(p.existing_equipment||[]).includes(ek)?'checked':''}> ${e(elbl)}
          </label>
        `).join('')}</div>
      </div>
      <div class="v75-actions">
        <button id="v75-run-rec" class="v75-btn primary" ${busy?'disabled':''}>${t('Run 10-Stage Recommendation', 'ដំណើរការការណែនាំ ១០ ដំណាក់កាល')}</button>
        <button id="v75-val-prof" class="v75-btn" ${busy?'disabled':''}>${t('Validate Profile Provenance', 'ផ្ទៀងផ្ទាត់ព័ត៌មាន')}</button>
      </div>
      <div id="v75-rec-err"></div>
    </section>
    ${r ? `
      <section class="v75-card" style="margin-top:14px">
        <h3>${t('2. Personalized Recommendations', '២. អនុសាសន៍អាជីវកម្មផ្ទាល់ខ្លួន')} ${pill(r.recommendation_status || 'AVAILABLE', r.returned_count>0?'ok':'warn')} (${r.returned_count} ${t('eligible','សមស្រប')} / ${r.conditional_count} ${t('conditional','មានលក្ខខណ្ឌ')})</h3>
        <p class="v75-muted">${t('Available capital','ទុនប្រើប្រាស់បាន')}: <b>${usd(r.profile_validation.derived.available_capital_usd)}</b> · ${t('Latency','រយៈពេល')}: ${r.latency_ms} ms · ${t('Catalog','កាតាឡុក')}: ${r.catalog_summary?.documented_opportunity_profiles || 52} ${t('contexts','ប្រភេទ')} (${t('Illustrative assumptions — not verified prices','ការសន្មតគំរូ មិនមែនតម្លៃទីផ្សារផ្ទៀងផ្ទាត់')})</p>
        ${r.guidance_en ? `<div class="v75-notice"><b>${e(isKm() ? r.guidance_km : r.guidance_en)}</b>${erg?.min_additional_capital_usd ? `<br>${t('Estimated minimum additional capital for nearest option','ដើមទុនបន្ថែមអប្បបរមាប៉ាន់ស្មាន')}: <b>${usd(erg.min_additional_capital_usd)}</b>` : ''}${erg?.clarification_question_km ? `<br>${t('Clarification','សំណួរបន្ថែម')}: <i>${e(isKm() ? erg.clarification_question_km : erg.clarification_question_en)}</i>` : ''}</div>` : ''}
        <div class="v75-grid">
          ${(r.recommendations || []).map(item => `
            <article class="v75-card">
              <div>${pill('#' + item.rank, 'info')} ${pill(item.eligibility_status, 'ok')} ${pill(item.evidence_assessment.level, 'warn')}</div>
              <h3 style="margin-top:6px">${e(isKm() ? item.business_name_km : item.business_name)}</h3>
              <p class="v75-muted">${e(item.category)} · ${e(item.operating_configuration || item.business_model)}</p>
              <p><b>${t('Suitability','ភាពសមស្រប')}: ${item.suitability_score}/100</b> <span class="v75-muted">(${t('Not probability','មិនមែនប្រូបាប៊ីលីតេ')})</span></p>
              <div class="v75-bar-track"><div class="v75-bar-fill" style="width:${Math.min(100, item.suitability_score)}%"></div></div>
              <p style="margin:8px 0 4px">${t('Required Capital','ទុនត្រូវការ')}: <b>${usd(item.financial_feasibility.total_required_capital_usd)}</b>${item.financial_feasibility.existing_equipment_deduction_usd > 0 ? ' ' + pill(t('Saved ','សន្សំ ') + usd(item.financial_feasibility.existing_equipment_deduction_usd), 'ok') : ''} · ${t('Risk','ហានិភ័យ')}: ${pill(item.risk_assessment.business_risk_summary.overall_level, riskCls(item.risk_assessment.business_risk_summary.overall_level))}</p>
              <button class="v75-btn v75-pick-detail" data-bid="${e(item.business_id)}">${t('Inspect Details & Claims', 'មើលព័ត៌មានលម្អិត និងភស្តុតាង')}</button>
            </article>
          `).join('')}
        </div>
        ${(r.conditional_options || []).length ? `
          <div style="margin-top:12px">
            <h4>${t('Conditional Alternatives (NOT classified as Eligible — require funding gap closure or conditions)', 'ជម្រើសមានលក្ខខណ្ឌ (មិនទាន់ចាត់ជាសមស្របពេញលេញ — ត្រូវការទុនបន្ថែម ឬលក្ខខណ្ឌ)')}</h4>
            <div class="v75-table-wrap"><table class="v75-table">
              <thead><tr><th>${t('Business','អាជីវកម្ម')}</th><th>${t('Status','ស្ថានភាព')}</th><th>${t('Required','ទុនត្រូវការ')}</th><th>${t('Funding Gap','ទុននៅខ្វះ')}</th><th>${t('Condition','លក្ខខណ្ឌ')}</th></tr></thead>
              <tbody>${r.conditional_options.slice(0,4).map(c => `<tr><td>${e(isKm()?c.business_name_km:c.business_name)}</td><td>${pill(c.eligibility_status,'warn')}</td><td>${usd(c.financial_feasibility.total_required_capital_usd)}</td><td>${usd(c.financial_feasibility.funding_gap_usd)}</td><td>${e((c.conditional_requirements||[]).join('; '))}</td></tr>`).join('')}</tbody>
            </table></div>
          </div>` : ''}
      </section>
      ${detailItem ? `
        <section class="v75-card" style="margin-top:14px">
          <h3>${t('3. Details, 15 Factors & Claim-Level Evidence Verification', '៣. ព័ត៌មានលម្អិត កត្តា ១៥ និងការផ្ទៀងផ្ទាត់ភស្តុតាងតាមការអះអាង')} — ${e(isKm() ? detailItem.business_name_km : detailItem.business_name)}</h3>
          <p>${e(isKm() ? detailItem.explanation_km : detailItem.explanation_en)}</p>
          <div class="v75-table-wrap"><table class="v75-table">
            <thead><tr><th>${t('Factor','កត្តា')}</th><th>${t('Status','ស្ថានភាព')}</th><th>${t('Raw Score','ពិន្ទុដើម')}</th><th>${t('Weight','ទម្ងន់')}</th><th>${t('Points','ពិន្ទុរួម')}</th><th>${t('Detail','ការពន្យល់')}</th></tr></thead>
            <tbody>${Object.entries(detailItem.factor_contributions).map(([k, f]) => `
              <tr><td>${e(k)}</td><td>${f.available ? pill('Available','ok') : pill('Missing','warn')}</td><td>${f.raw_score ?? '—'}</td><td>${f.configured_weight}%</td><td>${f.contribution_points}</td><td>${e(f.detail)}</td></tr>
            `).join('')}</tbody>
          </table></div>
          ${detailItem.claim_verification ? `
            <h4 style="margin-top:12px">${t('Claim-Level Evidence Audit','ការផ្ទៀងផ្ទាត់ភស្តុតាង')} (${detailItem.claim_verification.supported_claims}/${detailItem.claim_verification.verifiable_claims} ${t('supported','មានភស្តុតាងគាំទ្រ')})</h4>
            <div class="v75-table-wrap"><table class="v75-table">
              <thead><tr><th>${t('Claim','ការអះអាង')}</th><th>${t('Source','ប្រភព')}</th><th>${t('Evidence Status','ស្ថានភាពភស្តុតាង')}</th><th>${t('Limitations','ដែនកំណត់')}</th></tr></thead>
              <tbody>${detailItem.claim_verification.claims.map(cl => `<tr><td>${e(cl.claim_text)}</td><td>${e(cl.source_id)}</td><td>${pill(cl.evidence_status, cl.evidence_status==='DIRECTLY_SUPPORTED'?'ok':'info')}</td><td>${e(cl.known_limitations)}</td></tr>`).join('')}</tbody>
            </table></div>` : ''}
        </section>` : ''}
    ` : `<p class="v75-muted">${t('Click "Run 10-Stage Recommendation" to generate explainable business options.', 'ចុច "ដំណើរការការណែនាំ ១០ ដំណាក់កាល" ដើម្បីមើលលទ្ធផលវិភាគ។')}</p>`}
    `
  }

  function renderCompare(businesses) {
    const c = state75.lastCompare
    return `
    <section class="v75-card">
      <h3>${t('Select 2 to 5 Businesses to Compare', 'ជ្រើសរើសអាជីវកម្មពី ២ ទៅ ៥ ដើម្បីប្រៀបធៀប')}</h3>
      <div class="v75-actions" style="max-height:170px;overflow:auto;padding:6px;border:1px solid #e2e8f0;border-radius:8px">
        ${businesses.map(b => `
          <label style="display:inline-flex;align-items:center;gap:4px;font-size:.82rem;padding:4px 8px;border:1px solid #cbd5e1;border-radius:6px">
            <input type="checkbox" class="v75-cmp-cb" value="${e(b.business_id)}" ${state75.compareIds.includes(b.business_id)?'checked':''}>
            ${e(isKm() ? b.name_km : b.name_en)}
          </label>
        `).join('')}
      </div>
      <div class="v75-actions"><button id="v75-run-cmp" class="v75-btn primary" ${busy?'disabled':''}>${t('Compare Selected (2–5)', 'ប្រៀបធៀបជម្រើស (២–៥)')}</button></div>
      <div id="v75-cmp-err"></div>
    </section>
    ${c ? `
      <section class="v75-card" style="margin-top:14px">
        <p class="v75-notice">${e(isKm() ? c.neutrality_statement_km : c.neutrality_statement)}</p>
        <div class="v75-table-wrap"><table class="v75-table">
          <thead><tr><th>${t('Business','អាជីវកម្ម')}</th><th>${t('Status','ស្ថានភាព')}</th><th>${t('Suitability','ភាពសមស្រប')}</th><th>${t('Required Capital','ទុនត្រូវការ')}</th><th>${t('Monthly Fixed','ចំណាយថេរ/ខែ')}</th><th>${t('Risk','ហានិភ័យ')}</th><th>${t('Evidence','ភស្តុតាង')}</th><th>${t('Complexity','ភាពស្មុគស្មាញ')}</th></tr></thead>
          <tbody>${c.comparisons.map(row => `
            <tr>
              <td><b>${e(isKm() ? row.business_name_km : row.business_name)}</b></td>
              <td>${pill(row.eligibility_status, row.eligibility_status==='ELIGIBLE'?'ok':'warn')}</td>
              <td>${row.suitability_score}/100<div class="v75-bar-track"><div class="v75-bar-fill" style="width:${row.suitability_score}%"></div></div></td>
              <td>${usd(row.total_required_capital_usd)}</td>
              <td>${usd(row.monthly_expenses_usd)}</td>
              <td>${pill(row.risk_level, riskCls(row.risk_level))}</td>
              <td>${pill(row.evidence_level, 'info')} (${row.evidence_coverage_pct}%)</td>
              <td>${e(row.operating_complexity)}</td>
            </tr>
          `).join('')}</tbody>
        </table></div>
        <div class="v75-grid" style="margin-top:12px">
          <div class="v75-card"><b>${t('Best Profile Match','សមស្របតាមព័ត៌មានបំផុត')}</b><p>${e(c.tradeoff_highlights.best_profile_match.business_name)} — ${e(c.tradeoff_highlights.best_profile_match.reason)}</p></div>
          <div class="v75-card"><b>${t('Lowest Initial Capital','ប្រើដើមទុនទាបជាងគេ')}</b><p>${e(c.tradeoff_highlights.lowest_initial_capital.business_name)} — ${e(c.tradeoff_highlights.lowest_initial_capital.reason)}</p></div>
          <div class="v75-card"><b>${t('Lowest Complexity','ភាពស្មុគស្មាញទាបជាងគេ')}</b><p>${e(c.tradeoff_highlights.lowest_operating_complexity.business_name)} — ${e(c.tradeoff_highlights.lowest_operating_complexity.reason)}</p></div>
        </div>
      </section>
    ` : ''}
    `
  }

  function renderMarket(businesses) {
    const m = state75.marketParams
    const res = state75.lastMarket
    return `
    <section class="v75-card">
      <h3>${t('Location Intelligence (25 Provinces + 500m–10km GPS) & MoC Registry Search', 'ព័ត៌មានទីតាំង (២៥ ខេត្ត + GPS) និងការស្វែងរកក្រុមហ៊ុន MoC')}</h3>
      <div class="v75-form-grid">
        <label>${t('Province','ខេត្ត')}<select id="v75-m-prov">${PROVINCES.map(pr => `<option value="${e(pr)}" ${m.province===pr?'selected':''}>${e(pr)}</option>`).join('')}</select></label>
        <label>${t('Latitude (optional)','រយៈទទឹង GPS')}<input id="v75-m-lat" type="text" value="${e(m.latitude)}"></label>
        <label>${t('Longitude (optional)','រយៈបណ្តោយ GPS')}<input id="v75-m-lon" type="text" value="${e(m.longitude)}"></label>
        <label>${t('Radius','កាំស្វែងរក')}<select id="v75-m-rad">${[500,1000,3000,5000,10000].map(r => `<option value="${r}" ${Number(m.radius_m)===r?'selected':''}>${r>=1000?(r/1000)+' km':r+' m'}</option>`).join('')}</select></label>
        <label>${t('Business Context','ប្រភេទអាជីវកម្ម')}<select id="v75-m-bid">${businesses.map(b => `<option value="${e(b.business_id)}" ${m.business_id===b.business_id?'selected':''}>${e(isKm()?b.name_km:b.name_en)}</option>`).join('')}</select></label>
        <label>${t('MoC Keyword (KM/EN)','ពាក្យស្វែងរក MoC (ខ្មែរ/អង់គ្លេស)')}<input id="v75-m-moc" type="text" value="${e(m.moc_query)}"></label>
        <label>${t('MoC Registration ID','លេខចុះបញ្ជី MoC')}<input id="v75-m-rid" type="text" value="${e(m.moc_registration_id)}"></label>
      </div>
      <div class="v75-actions"><button id="v75-run-mkt" class="v75-btn primary" ${busy?'disabled':''}>${t('Analyze Market & Search MoC', 'វិភាគទីផ្សារ និងស្វែងរក MoC')}</button></div>
      <div id="v75-mkt-err"></div>
    </section>
    ${res ? `
      <div class="v75-grid" style="margin-top:14px">
        <div class="v75-card"><h3>OSM (${t('Observed Mapped','ទីតាំងលើផែនទី')})</h3><p>${t('Province POIs','សរុបក្នុងខេត្ត')}: <b>${res.observed_mapped_businesses_osm.province_total_pois.toLocaleString()}</b></p><p>${t('Category Peers','គូប្រកួតក្នុងខេត្ត')}: <b>${res.observed_mapped_businesses_osm.province_same_category_pois ?? '—'}</b></p>${res.observed_mapped_businesses_osm.gps_radius_analysis ? `<p>${t('Within radius','ក្នុងកាំ')}: <b>${res.observed_mapped_businesses_osm.gps_radius_analysis.nearby_competitors_osm}</b> / ${res.observed_mapped_businesses_osm.gps_radius_analysis.nearby_total_mapped_pois_osm} POIs</p>` : ''}</div>
        <div class="v75-card"><h3>MoC (${t('Registered, No GPS','ចុះបញ្ជី គ្មាន GPS')})</h3><p>${t('Province Registered','សរុបក្នុងខេត្ត')}: <b>${res.registered_companies_moc.province_total_registered.toLocaleString()}</b></p><p>${t('Matching Similar','ក្រុមហ៊ុនស្រដៀងគ្នា')}: <b>${res.registered_companies_moc.matching_similar_count.toLocaleString()}</b></p></div>
        <div class="v75-card"><h3>Economic Census 2022</h3><p>${t('Establishments','អង្គភាពសេដ្ឋកិច្ច')}: <b>${(res.estimated_geographic_context_census_2022.province_establishments_2022 || 0).toLocaleString()}</b></p><p>${t('Coverage','កម្រិតភស្តុតាង')}: ${pill(res.location_evidence_coverage, 'info')}</p></div>
      </div>
      ${res.moc_directory_search ? `
        <section class="v75-card">
          <h3>${t('MoC Search Results','លទ្ធផលស្វែងរក MoC')} (${res.moc_directory_search.total.toLocaleString()} ${t('matches','រកឃើញ')} · ${res.moc_directory_search.latency_ms} ms)</h3>
          <p class="v75-muted">${e(res.moc_directory_search.disclaimer)}</p>
          <div class="v75-table-wrap"><table class="v75-table">
            <thead><tr><th>ID</th><th>${t('Company Name','ឈ្មោះក្រុមហ៊ុន')}</th><th>${t('Registered Location','ទីតាំងចុះបញ្ជី')}</th><th>${t('Activity','សកម្មភាពអាជីវកម្ម')}</th><th>GPS</th></tr></thead>
            <tbody>${res.moc_directory_search.items.map(it => `<tr><td>${e(it.registration_number)}</td><td>${e(it.company_name)}</td><td>${e(it.registered_location)}</td><td>${e(it.business_activity)}</td><td>${pill('No GPS','warn')}</td></tr>`).join('')}</tbody>
          </table></div>
        </section>` : ''}
    ` : ''}
    `
  }

  function renderFinance(businesses) {
    const f = state75.finParams
    const res = state75.lastFin
    const wif = state75.lastWhatIf
    const sym = f.currency === 'KHR' ? 'KHR ' : '$'
    const fm = obj => obj ? sym + Number(obj.amount).toLocaleString(undefined, { maximumFractionDigits: 2 }) : '—'
    return `
    <section class="v75-card">
      <h3>${t('Financial Scenarios (Conservative / Base / Optimistic) & 7 Interactive What-If Tests', 'សេណារីយ៉ូហិរញ្ញវត្ថុ និងការសាកល្បងសម្ពាធ ៧ ករណី')}</h3>
      <div class="v75-form-grid">
        <label>${t('Business','អាជីវកម្ម')}<select id="v75-f-bid">${businesses.map(b => `<option value="${e(b.business_id)}" ${f.business_id===b.business_id?'selected':''}>${e(isKm()?b.name_km:b.name_en)}</option>`).join('')}</select></label>
        <label>${t('Budget','ដើមទុន')}<input id="v75-f-bud" type="number" min="0" value="${e(f.investment_budget)}"></label>
        <label>${t('Reserve','ប្រាក់បម្រុង')}<input id="v75-f-res" type="number" min="0" value="${e(f.emergency_reserve)}"></label>
        <label>${t('Premises','ទីតាំង')}<select id="v75-f-prem">${['rent','home','own','online','mobile'].map(v=>`<option value="${v}" ${f.premises===v?'selected':''}>${v}</option>`).join('')}</select></label>
        <label>${t('Currency','រូបិយប័ណ្ណ')}<select id="v75-f-cur"><option value="USD" ${f.currency==='USD'?'selected':''}>USD</option><option value="KHR" ${f.currency==='KHR'?'selected':''}>KHR</option></select></label>
      </div>
      <div class="v75-actions">
        <button id="v75-run-fin" class="v75-btn primary" ${busy?'disabled':''}>${t('Calculate 3 Scenarios', 'គណនាសេណារីយ៉ូទាំង ៣')}</button>
        <button class="v75-btn v75-wif" data-wif="rent_increase_pct" data-param="20">${t('Rent +20%','ថ្លៃជួល +20%')}</button>
        <button class="v75-btn v75-wif" data-wif="sales_decrease_pct" data-param="30">${t('Sales -30%','ការលក់ -30%')}</button>
        <button class="v75-btn v75-wif" data-wif="hire_employee" data-param="220">${t('Hire +1 Staff','ជួលបុគ្គលិក +1')}</button>
        <button class="v75-btn v75-wif" data-wif="reduce_starting_capital" data-param="20">${t('Capital -20%','ទុន -20%')}</button>
        <button class="v75-btn v75-wif" data-wif="own_equipment">${t('Own Equipment','មានឧបករណ៍ស្រាប់')}</button>
        <button class="v75-btn v75-wif" data-wif="start_from_home">${t('Start From Home','ចាប់ផ្តើមពីផ្ទះ')}</button>
        <button class="v75-btn v75-wif" data-wif="change_location" data-param="Siem Reap">${t('Move to Siem Reap','ប្ដូរទៅសៀមរាប')}</button>
      </div>
      <div id="v75-fin-err"></div>
    </section>
    ${wif ? `<section class="v75-card" style="margin-top:14px"><h3>${t('What-If Result','លទ្ធផលការសាកល្បង')} (${e(wif.what_if_type)})</h3><p>${e(isKm()?wif.summary_km:wif.summary_en)}</p></section>` : ''}
    ${res ? `
      <section class="v75-card" style="margin-top:14px">
        <h3>${e(isKm()?res.business_name_km:res.business_name)} (${pill(res.evidence_status, 'warn')})</h3>
        <div class="v75-table-wrap"><table class="v75-table">
          <thead><tr><th>${t('Scenario','សេណារីយ៉ូ')}</th><th>${t('Monthly Revenue','ចំណូល/ខែ')}</th><th>${t('Fixed Costs','ចំណាយថេរ')}</th><th>${t('Net Operating Profit','ចំណេញប្រតិបត្តិការ')}</th><th>${t('Break-even Sales','ចំណុចរួចថ្លៃដើម')}</th><th>${t('Payback (mo)','រួចដើម (ខែ)')}</th><th>${t('Runway (mo)','សាច់ប្រាក់ទ្រាំទ្រ')}</th></tr></thead>
          <tbody>${['conservative','base','optimistic'].map(k => {
            const s = res.scenarios[k]
            return `<tr><td><b>${e(s.scenario)}</b></td><td>${fm(s.monthly_revenue)}</td><td>${fm(s.monthly_fixed_costs)}</td><td>${fm(s.net_operating_profit)}</td><td>${fm(s.break_even_sales)}</td><td>${s.payback_period_months ?? t('Undefined','មិនអាចកំណត់')}</td><td>${s.zero_revenue_cash_runway_months ?? '—'}</td></tr>`
          }).join('')}</tbody>
        </table></div>
      </section>` : ''}
    `
  }

  function renderRiskAndPlan(businesses) {
    const rk = state75.lastRisk
    const pl = state75.lastPlan
    return `
    <section class="v75-card">
      <h3>${t('12-Category Risk Assessment & Personalized 30-Day Preparation Plan', 'ការវាយតម្លៃហានិភ័យ ១២ ប្រភេទ និងផែនការត្រៀមរៀបចំ ៣០ ថ្ងៃ')}</h3>
      <div class="v75-form-grid">
        <label>${t('Select Business','ជ្រើសរើសអាជីវកម្ម')}<select id="v75-rk-bid">${businesses.map(b => `<option value="${e(b.business_id)}" ${state75.riskBizId===b.business_id?'selected':''}>${e(isKm()?b.name_km:b.name_en)}</option>`).join('')}</select></label>
      </div>
      <div class="v75-actions">
        <button id="v75-run-rk" class="v75-btn primary" ${busy?'disabled':''}>${t('Assess 12 Risk Categories & 30-Day Plan', 'វិភាគហានិភ័យ ១២ ប្រភេទ និងបង្កើតផែនការ ៣០ ថ្ងៃ')}</button>
      </div>
      <div id="v75-rk-err"></div>
    </section>
    ${rk ? `
      <section class="v75-card" style="margin-top:14px">
        <h3>${t('Business Risk vs Data Uncertainty','ហានិភ័យអាជីវកម្ម ធៀបនឹងភាពមិនច្បាស់នៃទិន្នន័យ')} — ${e(isKm()?rk.business_name_km:rk.business_name)}</h3>
        <p>${t('Business Risk','ហានិភ័យអាជីវកម្ម')}: ${pill(rk.business_risk_summary.overall_level, riskCls(rk.business_risk_summary.overall_level))} · ${t('Data Uncertainty','ភាពមិនច្បាស់ទិន្នន័យ')}: ${pill(rk.data_uncertainty_summary.overall_level, riskCls(rk.data_uncertainty_summary.overall_level))}</p>
        <div class="v75-table-wrap"><table class="v75-table">
          <thead><tr><th>${t('Category','ប្រភេទ')}</th><th>${t('Type','ប្រភេទហានិភ័យ')}</th><th>${t('Level','កម្រិត')}</th><th>${t('Description','ការពន្យល់')}</th><th>${t('Mitigation','វិធីកាត់បន្ថយ')}</th></tr></thead>
          <tbody>${rk.risks.map(x => `<tr><td><b>${e(x.category)}</b></td><td>${pill(x.risk_type, x.risk_type==='DATA_UNCERTAINTY'?'info':'warn')}</td><td>${pill(x.level, riskCls(x.level))}</td><td>${e(x.description)}</td><td>${e(x.suggested_mitigation)}</td></tr>`).join('')}</tbody>
        </table></div>
      </section>` : ''}
    ${pl ? `
      <section class="v75-card" style="margin-top:14px">
        <h3>${t('30-Day Preparation Roadmap','ផែនការត្រៀមរៀបចំ ៣០ ថ្ងៃ')} — ${e(isKm()?pl.business_name_km:pl.business_name)} (${e(pl.province)})</h3>
        <div class="v75-grid">${pl.weeks.map(w => `
          <div class="v75-card">
            <h4>${e(isKm()?w.theme_km:w.theme_en)}</h4>
            <ul>${w.tasks.map(tk => `<li><b>${e(isKm()?tk.title_km:tk.title_en)}</b><br><span class="v75-muted">${e(isKm()?tk.detail_km:tk.detail_en)}</span></li>`).join('')}</ul>
          </div>
        `).join('')}</div>
      </section>` : ''}
    `
  }

  function renderChat() {
    const prompts = [
      'ខ្ញុំមានដើមទុនចន្លោះ ៥០០ និង ៨០០ ដុល្លារ នៅភ្នំពេញ គួររកស៊ីអ្វី?',
      'ខ្ញុំមាន ៣០០០ ដុល្លារ ទុកបម្រុង ៥០០ ដុល្លារ នៅភ្នំពេញ គួររកស៊ីអ្វី?',
      'ខ្ញុំលក់កាហ្វេមួយកែវ ៥០០០ រៀល មួយថ្ងៃលក់បាន ៥០ កែវ មួយខែលក់ ២៦ ថ្ងៃ។',
      'បើថ្លៃជួលកើនឡើង ២០% វិញ?',
      'ទុនបង្វិលមានន័យដូចម្តេច?',
      'ប្រៀបធៀបពីរនោះ',
    ]
    const modes = [
      ['concise', t('Concise', 'ខ្លីច្បាស់')],
      ['detailed', t('Detailed', 'លម្អិត')],
      ['beginner', t('Beginner', 'អ្នកចាប់ផ្តើម')],
      ['research', t('Research', 'ស្រាវជ្រាវ')],
    ]
    const cp = state75.chatMemory?.layer_2_confirmed_profile || {}
    const hasProf = Object.keys(cp).length > 0
    const activeHyp = state75.chatMemory?.seven_layers?.layer_6_active_hypothetical_index !== null && state75.chatMemory?.seven_layers?.layer_6_active_hypothetical_index !== undefined
    return `
    <section class="v75-card">
      <h3>${t('V7.6.2 Conversational Business Advisor (Khmer & English + 7-Layer Memory + Hybrid RAG)', 'ជំនួយការសន្ទនាអាជីវកម្ម AI V7.6.2 (ខ្មែរ/អង់គ្លេស + ការចងចាំ ៧ ស្រទាប់ + Hybrid RAG)')}</h3>
      <div class="v75-actions">${prompts.map((pr, idx) => `<button type="button" class="v75-btn v75-quick-msg" data-msg="${e(pr)}" ${busy?'disabled':''}>${idx + 1}. ${e(pr)}</button>`).join('')}</div>
      ${hasProf ? `<div class="v75-profile-bar" id="v75-profile-bar">
        <b>${t('Confirmed Profile','ព័ត៌មានបញ្ជាក់')}:</b>
        ${cp.investment_budget !== undefined ? pill((cp.currency === 'KHR' ? 'KHR ' : '$') + Number(cp.budget_qualifier === 'range' && cp.budget_min !== undefined ? cp.budget_min : cp.investment_budget).toLocaleString() + (cp.budget_qualifier === 'range' && cp.budget_max ? `–${Number(cp.budget_max).toLocaleString()}` : ''), 'ok') : ''}
        ${cp.emergency_reserve !== undefined ? pill(t('Reserve ','បម្រុង ') + (cp.currency === 'KHR' ? 'KHR ' : '$') + Number(cp.emergency_reserve).toLocaleString(), 'info') : ''}
        ${cp.available_capital_min !== undefined ? pill(t('Available ','ទុនប្រើបាន ') + (cp.currency === 'KHR' ? 'KHR ' : '$') + Number(cp.available_capital_min).toLocaleString() + (cp.available_capital_max !== undefined && cp.available_capital_max !== cp.available_capital_min ? `–${Number(cp.available_capital_max).toLocaleString()}` : ''), 'ok') : ''}
        ${cp.province ? pill(cp.province, 'info') : ''}
        ${(cp.existing_equipment || []).length ? pill((cp.existing_equipment || []).join(', '), 'ok') : ''}
        ${(cp.excluded_categories || []).length ? pill(t('Excluded: ','ដកចេញ៖ ') + (cp.excluded_categories || []).join(', '), 'warn') : ''}
        ${activeHyp ? `${pill(t('Hypothetical Scenario Active','កំពុងសាកល្បងសេណារីយ៉ូ'), 'warn')} <button type="button" class="v75-copy-btn v75-quick-msg" data-msg="${e(isKm() ? `ត្រឡប់ទៅគម្រោងនៅ${cp.province || 'ភ្នំពេញ'}វិញ` : `Return to my confirmed ${cp.province || ''} plan`)}">${t('Return to Confirmed','ត្រឡប់ទៅគម្រោងដើម')}</button>` : ''}
        <button type="button" class="v75-copy-btn" id="v75-quick-correct">${t('Correct Budget','កែដើមទុន')}</button>
      </div>` : ''}
      <div class="v75-chat-log" id="v75-chat-log">
        ${state75.chatLog.length ? state75.chatLog.map((m, idx) => {
          if (m.role === 'user') return `<div class="v75-msg user">${e(m.text)}</div>`
          const recs = m.recommendations || []
          const cits = m.citations || []
          const claims = m.claims || []
          const fin = m.financial || null
          const verifOk = claims.filter(c => c.v76_claim_class !== 'UNSUPPORTED').length
          return `<div class="v75-msg ai">
            <div>${e(m.text)}</div>
            ${fin && (fin.monthly_revenue !== undefined || fin.remaining_capital !== undefined || fin.available_capital !== undefined) ? `
              <div class="v75-fin-box">
                <b>${t('Decimal Financial Summary','សង្ខេបគណនាហិរញ្ញវត្ថុ Decimal')}:</b>
                ${fin.monthly_revenue !== undefined ? ` ${t('Monthly Revenue','ចំណូល/ខែ')}: <b>${Number(fin.monthly_revenue).toLocaleString()} ${e(fin.currency || '')}</b>` : ''}
                ${fin.remaining_capital !== undefined ? ` ${t('Remaining Capital','ដើមទុននៅសល់')}: <b>${Number(fin.remaining_capital).toLocaleString()} ${e(fin.currency || '')}</b>` : ''}
                ${fin.available_capital !== undefined ? ` ${t('Available Capital','ដើមទុនប្រើប្រាស់បាន')}: <b>${Number(fin.available_capital).toLocaleString()} ${e(fin.currency || '')}</b>` : ''}
              </div>` : ''}
            ${recs.length ? `<div class="v75-chat-cards">${recs.slice(0, 5).map(r => `
              <button type="button" class="v75-chat-biz-card v75-chat-card-pick" data-biz="${e(isKm() ? (r.business_name_km || r.business_name) : r.business_name)}">
                <b>${e(isKm() ? (r.business_name_km || r.business_name) : r.business_name)}</b><br>
                <span class="v75-muted">${t('Capital','ដើមទុន')}: ${usd(r.financial_feasibility?.total_required_capital_usd)} · ${t('Fit','សមស្រប')}: ${r.suitability_score}/100</span>
              </button>
            `).join('')}</div>` : ''}
            ${cits.length ? `<details class="v75-cit-details v75-citations"><summary>${t('View Source Evidence','មើលប្រភពភស្តុតាង')} (${cits.length})</summary><div>${cits.slice(0, 4).map(c => `• <b>${e(c.title)}</b> (${e(c.evidence_status)}) — ${e(c.limitations || '')}`).join('<br>')}</div></details>` : ''}
            <div class="v75-msg-meta">
              ${m.intent ? pill(m.intent, 'info') : ''}
              ${m.is_hypothetical ? pill(t('Hypothetical','សេណារីយ៉ូសាកល្បង'), 'warn') : ''}
              ${m.generation_mode ? pill(m.generation_mode, m.generation_mode === 'llm_generated' ? 'ok' : 'warn') : ''}
              ${claims.length ? pill(`${verifOk}/${claims.length} verified`, 'ok') : ''}
              ${m.latency_ms ? `<span>${m.latency_ms} ms</span>` : ''}
              <button type="button" class="v75-copy-btn" data-copy-idx="${idx}">${t('Copy','ចម្លង')}</button>
            </div>
          </div>`
        }).join('') : `<p class="v75-muted">${t('Start a Khmer or English consultation using the quick turns above or type your own question below (Enter to send, Shift+Enter for new line).', 'ចាប់ផ្តើមសួរជាភាសាខ្មែរ ឬអង់គ្លេស ដោយចុចប៊ូតុងគំរូខាងលើ ឬវាយសំណួរខាងក្រោម (ចុច Enter ដើម្បីផ្ញើ, Shift+Enter ដើម្បីចុះបន្ទាត់)។')}</p>`}
        ${busy ? `<div class="v75-typing" id="v75-typing">${t('SmartRobor AI is analyzing your question...', 'SmartRobor AI កំពុងវិភាគសំណួររបស់អ្នក...')}</div>` : ''}
      </div>
      ${state75.suggestedFollowups.length ? `
        <div class="v75-chip-row" id="v75-followups">
          ${state75.suggestedFollowups.map(f => `<button type="button" class="v75-chip v75-quick-msg" data-msg="${e(f)}" ${busy?'disabled':''}>${e(f)}</button>`).join('')}
        </div>` : ''}
      <div class="v75-chat-compose">
        <textarea id="v75-chat-input" class="v75-chat-textarea" rows="1" placeholder="${t('Type your business question in Khmer or English... (Enter to send, Shift+Enter for newline)', 'វាយសំណួរអាជីវកម្មរបស់អ្នកជាភាសាខ្មែរ ឬអង់គ្លេស... (Enter ផ្ញើ, Shift+Enter ចុះបន្ទាត់)')}"></textarea>
        <button id="v75-chat-send" type="button" class="v75-btn primary" ${busy?'disabled':''}>${t('Send','ផ្ញើ')}</button>
        ${busy ? `<button id="v75-chat-stop" type="button" class="v75-btn danger">${t('Stop','បញ្ឈប់')}</button>` : ''}
      </div>
      <div class="v75-actions">
        <label style="display:inline-flex;align-items:center;gap:6px;font-size:.84rem">${t('Style','ទម្រង់ចម្លើយ')}:
          <select id="v75-resp-mode">${modes.map(([k, lbl]) => `<option value="${k}" ${state75.responseMode===k?'selected':''}>${e(lbl)}</option>`).join('')}</select>
        </label>
        <label style="display:inline-flex;align-items:center;gap:6px;font-size:.84rem"><input type="checkbox" id="v75-use-llm" ${state75.useLlm?'checked':''}> ${t('Polish with Ollama Qwen3 4B (falls back deterministically if offline)', 'កែសម្រួលភាសាដោយ Ollama Qwen3 4B')}</label>
        <button id="v75-chat-reset" type="button" class="v75-btn">${t('New Conversation','សន្ទនាថ្មី')}</button>
      </div>
      ${state75.lastFailedMsg ? `<div class="v75-error" id="v75-chat-err">${t('Last request failed.','សំណើចុងក្រោយមិនជោគជ័យទេ។')} <button type="button" class="v75-copy-btn" id="v75-retry-btn">${t('Retry','សាកល្បងម្តងទៀត')}</button></div>` : `<div id="v75-chat-err"></div>`}
    </section>
    `
  }

  function bindEvents() {
    const syncProfile = () => {
      if (!root.querySelector('#v75-budget')) return
      state75.profile = {
        investment_budget: root.querySelector('#v75-budget').value,
        emergency_reserve: root.querySelector('#v75-reserve').value,
        currency: root.querySelector('#v75-cur').value,
        province: root.querySelector('#v75-prov').value,
        skills: root.querySelector('#v75-skills').value,
        existing_equipment: [...root.querySelectorAll('.v75-eq-cb:checked')].map(el => el.value),
        operating_configuration: root.querySelector('#v75-opcfg').value,
        business_experience_years: root.querySelector('#v75-exp').value,
        available_hours_per_week: root.querySelector('#v75-hrs').value,
        premises: root.querySelector('#v75-prem').value,
        risk_tolerance: root.querySelector('#v75-rtol').value,
        excluded_categories: root.querySelector('#v75-excl').value,
        top_n: Number(root.querySelector('#v75-topn').value),
      }
    }

    root.querySelectorAll('.v75-preset').forEach(btn => {
      btn.addEventListener('click', () => {
        const k = btn.dataset.preset
        if (k === 'zero') state75.profile = { ...state75.profile, investment_budget: 0, emergency_reserve: 0, skills: '', existing_equipment: [], premises: 'home', operating_configuration: '' }
        else if (k === '100') state75.profile = { ...state75.profile, investment_budget: 100, emergency_reserve: 0, skills: 'sales', existing_equipment: ['smartphone'], premises: 'home', operating_configuration: 'start_from_home' }
        else if (k === '300_video') state75.profile = { ...state75.profile, investment_budget: 300, emergency_reserve: 0, skills: 'video editing', existing_equipment: ['laptop', 'internet'], premises: 'home', operating_configuration: 'online_only' }
        else if (k === '1000_agri') state75.profile = { ...state75.profile, investment_budget: 1000, emergency_reserve: 100, province: 'Battambang', skills: 'agricultural', existing_equipment: ['land'], premises: 'own', operating_configuration: 'existing_family_premises' }
        else if (k === '3000_it') state75.profile = { ...state75.profile, investment_budget: 3000, emergency_reserve: 500, province: 'Phnom Penh', skills: 'it, sales', existing_equipment: ['laptop', 'internet'], premises: 'home', operating_configuration: '' }
        render()
      })
    })

    root.querySelector('#v75-run-rec')?.addEventListener('click', async () => {
      if (busy) return
      syncProfile()
      busy = true; render()
      try {
        state75.lastRec = await postJson('/api/v7_5/recommend', { profile: buildProfilePayload(), top_n: state75.profile.top_n })
        state75.selectedDetailId = state75.lastRec.recommendations?.[0]?.business_id || null
      } catch (err) {
        busy = false; render()
        root.querySelector('#v75-rec-err').innerHTML = `<div class="v75-error">${e(err.message)}</div>`
        return
      }
      busy = false; render()
    })

    root.querySelector('#v75-val-prof')?.addEventListener('click', async () => {
      if (busy) return
      syncProfile()
      busy = true; render()
      try {
        const v = await postJson('/api/v7_5/profile/validate', { profile: buildProfilePayload() })
        busy = false; render()
        root.querySelector('#v75-rec-err').innerHTML = `<div class="v75-notice">${t('Profile Valid','ព័ត៌មានត្រឹមត្រូវ')} · ${t('Completeness','ភាពពេញលេញ')}: ${v.derived.completeness_pct}% · ${t('Available USD','ទុនប្រើបាន')}: ${usd(v.derived.available_capital_usd)}</div>`
      } catch (err) {
        busy = false; render()
        root.querySelector('#v75-rec-err').innerHTML = `<div class="v75-error">${e(err.message)}</div>`
      }
    })

    root.querySelectorAll('.v75-pick-detail').forEach(btn => {
      btn.addEventListener('click', () => { state75.selectedDetailId = btn.dataset.bid; render() })
    })

    root.querySelector('#v75-run-cmp')?.addEventListener('click', async () => {
      if (busy) return
      const picked = [...root.querySelectorAll('.v75-cmp-cb:checked')].map(el => el.value)
      state75.compareIds = picked
      busy = true; render()
      try {
        state75.lastCompare = await postJson('/api/v7_5/business/compare', { business_ids: picked, profile: buildProfilePayload() })
      } catch (err) {
        busy = false; render()
        root.querySelector('#v75-cmp-err').innerHTML = `<div class="v75-error">${e(err.message)}</div>`
        return
      }
      busy = false; render()
    })

    root.querySelector('#v75-run-mkt')?.addEventListener('click', async () => {
      if (busy) return
      const latRaw = root.querySelector('#v75-m-lat').value.trim()
      const lonRaw = root.querySelector('#v75-m-lon').value.trim()
      state75.marketParams = {
        province: root.querySelector('#v75-m-prov').value,
        latitude: latRaw, longitude: lonRaw,
        radius_m: Number(root.querySelector('#v75-m-rad').value),
        business_id: root.querySelector('#v75-m-bid').value,
        moc_query: root.querySelector('#v75-m-moc').value.trim(),
        moc_registration_id: root.querySelector('#v75-m-rid').value.trim(),
      }
      const payload = {
        province: state75.marketParams.province,
        radius_m: state75.marketParams.radius_m,
        business_id: state75.marketParams.business_id,
        moc_query: state75.marketParams.moc_query || null,
        moc_registration_id: state75.marketParams.moc_registration_id || null,
      }
      if (latRaw && lonRaw) { payload.latitude = Number(latRaw); payload.longitude = Number(lonRaw) }
      busy = true; render()
      try {
        state75.lastMarket = await postJson('/api/v7_5/market/analyze', payload)
      } catch (err) {
        busy = false; render()
        root.querySelector('#v75-mkt-err').innerHTML = `<div class="v75-error">${e(err.message)}</div>`
        return
      }
      busy = false; render()
    })

    const syncFin = () => {
      state75.finParams = {
        business_id: root.querySelector('#v75-f-bid').value,
        investment_budget: Number(root.querySelector('#v75-f-bud').value),
        emergency_reserve: Number(root.querySelector('#v75-f-res').value),
        premises: root.querySelector('#v75-f-prem').value,
        currency: root.querySelector('#v75-f-cur').value,
      }
    }
    root.querySelector('#v75-run-fin')?.addEventListener('click', async () => {
      if (busy) return
      syncFin()
      busy = true; render()
      try {
        state75.lastFin = await postJson('/api/v7_5/financial/scenarios', state75.finParams)
      } catch (err) {
        busy = false; render()
        root.querySelector('#v75-fin-err').innerHTML = `<div class="v75-error">${e(err.message)}</div>`
        return
      }
      busy = false; render()
    })

    root.querySelectorAll('.v75-wif').forEach(btn => {
      btn.addEventListener('click', async () => {
        if (busy) return
        syncFin()
        busy = true; render()
        try {
          const pVal = btn.dataset.param
          const param = pVal === undefined ? null : (isNaN(Number(pVal)) ? pVal : Number(pVal))
          state75.lastWhatIf = await postJson('/api/v7_5/financial/what-if', {
            ...state75.finParams,
            what_if_type: btn.dataset.wif,
            parameter: param,
            province: state75.profile.province,
            language: isKm() ? 'km' : 'en',
          })
        } catch (err) {
          busy = false; render()
          root.querySelector('#v75-fin-err').innerHTML = `<div class="v75-error">${e(err.message)}</div>`
          return
        }
        busy = false; render()
      })
    })

    root.querySelector('#v75-run-rk')?.addEventListener('click', async () => {
      if (busy) return
      state75.riskBizId = root.querySelector('#v75-rk-bid').value
      busy = true; render()
      try {
        const prof = buildProfilePayload()
        const [rk, pl] = await Promise.all([
          postJson('/api/v7_5/risk/assess', { business_id: state75.riskBizId, profile: prof }),
          postJson('/api/v7_5/action-plan', { business_id: state75.riskBizId, profile: prof, language: isKm() ? 'km' : 'en' }),
        ])
        state75.lastRisk = rk
        state75.lastPlan = pl
      } catch (err) {
        busy = false; render()
        root.querySelector('#v75-rk-err').innerHTML = `<div class="v75-error">${e(err.message)}</div>`
        return
      }
      busy = false; render()
    })

    const sendChat = async (text) => {
      if (busy || !text.trim()) return
      state75.useLlm = !!root.querySelector('#v75-use-llm')?.checked
      const rmSel = root.querySelector('#v75-resp-mode')
      if (rmSel) state75.responseMode = rmSel.value
      state75.lastFailedMsg = null
      state75.chatLog.push({ role: 'user', text: text.trim() })
      currentAbort = new AbortController()
      busy = true; render()
      try {
        const res = await postJson(
          '/api/v7_6/chat',
          { message: text.trim(), use_llm: state75.useLlm, response_mode: state75.responseMode },
          currentAbort.signal
        )
        state75.chatLog.push({
          role: 'ai',
          text: res.answer,
          intent: res.primary_intent,
          is_hypothetical: !!res.is_hypothetical_scenario,
          generation_mode: res.generation_mode,
          latency_ms: res.latency_ms,
          recommendations: res.recommendations || [],
          citations: res.citations || [],
          claims: res.claim_verification || [],
          financial: res.structured_data?.financial || null,
        })
        state75.suggestedFollowups = res.suggested_followups || []
        state75.chatMemory = res.memory_summary || null
      } catch (err) {
        const msg = err.name === 'AbortError'
          ? t('Generation stopped by user.', 'បានបញ្ឈប់ការបង្កើតចម្លើយតាមសំណើរបស់អ្នក។')
          : `Error: ${err.message}`
        if (err.name !== 'AbortError') state75.lastFailedMsg = text.trim()
        state75.chatLog.push({ role: 'ai', text: msg })
      }
      currentAbort = null
      busy = false; render()
      const log = root.querySelector('#v75-chat-log')
      if (log) log.scrollTop = log.scrollHeight
    }

    root.querySelector('#v75-chat-send')?.addEventListener('click', () => {
      const inp = root.querySelector('#v75-chat-input')
      if (inp) sendChat(inp.value)
    })
    root.querySelector('#v75-chat-stop')?.addEventListener('click', () => {
      if (currentAbort) currentAbort.abort()
    })
    root.querySelector('#v75-resp-mode')?.addEventListener('change', ev => {
      state75.responseMode = ev.target.value
    })
    root.querySelector('#v75-chat-input')?.addEventListener('keydown', ev => {
      if (ev.key === 'Enter' && !ev.shiftKey && !ev.isComposing && ev.keyCode !== 229) {
        ev.preventDefault()
        sendChat(ev.target.value)
      }
    })
    root.querySelector('#v75-quick-correct')?.addEventListener('click', () => {
      const inp = root.querySelector('#v75-chat-input')
      if (inp) {
        inp.value = isKm() ? 'កែដើមទុនខ្ញុំទៅ 2500 ដុល្លារ' : 'Actually I meant $2500 budget'
        inp.focus()
      }
    })
    root.querySelector('#v75-retry-btn')?.addEventListener('click', () => {
      if (state75.lastFailedMsg) sendChat(state75.lastFailedMsg)
    })
    root.querySelectorAll('.v75-quick-msg').forEach(btn => {
      btn.addEventListener('click', () => sendChat(btn.dataset.msg))
    })
    root.querySelectorAll('.v75-chat-card-pick').forEach(btn => {
      btn.addEventListener('click', () => {
        const nm = btn.dataset.biz
        sendChat(isKm() ? `ចង់ដឹងលម្អិតពី ${nm}` : `Tell me more about ${nm}`)
      })
    })
    root.querySelectorAll('.v75-copy-btn[data-copy-idx]').forEach(btn => {
      btn.addEventListener('click', async () => {
        const item = state75.chatLog[Number(btn.dataset.copyIdx)]
        if (!item) return
        try { await navigator.clipboard.writeText(item.text) } catch (_) {}
        btn.textContent = t('Copied', 'បានចម្លង')
        setTimeout(() => { btn.textContent = t('Copy', 'ចម្លង') }, 1200)
      })
    })
    root.querySelector('#v75-chat-reset')?.addEventListener('click', async () => {
      if (currentAbort) currentAbort.abort()
      state75.chatLog = []
      state75.suggestedFollowups = []
      state75.chatMemory = null
      state75.lastFailedMsg = null
      await postJson('/api/v7_6/chat', { message: 'new conversation', use_llm: false }).catch(() => {})
      render()
    })
  }

  render()
}
