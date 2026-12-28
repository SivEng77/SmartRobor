/* SmartRobor AI V7 — Intelligent Business Planning & Export Workspace */
import { directoryAuth } from './api.js'
import { t, esc as e } from './locale.js'

export const v7Pages = [
  ['projects7', 'dashboard', 'My Business Projects', 'គម្រោងអាជីវកម្មរបស់ខ្ញុំ'],
  ['wizard7', 'spark', 'Create Business Plan', 'បង្កើតផែនការអាជីវកម្ម'],
  ['editor7', 'edit', 'AI Plan Editor', 'កែសម្រួលផែនការ AI'],
  ['canvas7', 'grid', 'Business Model Canvas', 'ផ្ទាំងគំរូអាជីវកម្ម'],
  ['swot7', 'shield', 'SWOT Analysis', 'ការវិភាគ SWOT'],
  ['marketing7', 'market', 'Marketing Strategy', 'យុទ្ធសាស្ត្រទីផ្សារ'],
  ['financial7', 'wallet', 'Financial Projection', 'ការព្យាករណ៍ហិរញ្ញវត្ថុ'],
  ['suppliers7', 'cluster', 'Supplier Planning', 'ផែនការអ្នកផ្គត់ផ្គង់'],
  ['roadmap7', 'history', 'Business Roadmap', 'ផែនទីសកម្មភាពអាជីវកម្ម'],
  ['exports7', 'document', 'Export Center', 'មជ្ឈមណ្ឌលនាំចេញឯកសារ'],
]

export const v7NavGroup = {
  en: 'BUSINESS PLANNING',
  km: 'ការរៀបចំផែនការអាជីវកម្ម',
  items: v7Pages,
}

const fmtMoney = (v, cur = 'USD') =>
  v === null || v === undefined ? '—' : (cur === 'KHR' ? 'KHR ' : '$') + Number(v).toLocaleString(undefined, { maximumFractionDigits: 2 })

const badge = (txt, cls = 'info') => `<span class="v66-badge ${cls}">${e(txt)}</span>`

let activeProjectId = localStorage.getItem('sr7_active_project') || ''
let wizardStep = 1
let wizardDraft = {
  creation_source: 'category',
  project_name: '',
  business_name: '',
  business_category: 'cafe',
  business_description: '',
  business_objectives: [],
  products_services_summary: [],
  province: 'Battambang',
  district: '',
  available_premises: 'rent',
  business_type: 'PHYSICAL',
  investment_budget: 5000,
  emergency_reserve: 1000,
  currency: 'USD',
  experience_years: 0,
  skills: [],
  working_hours_per_week: 40,
  team_size: 1,
  existing_equipment: [],
  target_customers: [],
  customer_problems: [],
  unique_selling_proposition: '',
  preferred_language: 'en',
  apply_simulated_template: true,
  equipment: 1500,
  initial_inventory: 300,
  renovation: 200,
  setup_expenses: 300,
  rental_deposit: 250,
  marketing_launch: 100,
  rent: 250,
  salaries: 150,
  electricity: 60,
  marketing: 40,
  other_fixed: 60,
  product_name: 'Signature Product / Service',
  selling_price: 3.5,
  unit_cost: 1.4,
  expected_daily_sales: 30,
  operating_days: 26,
}

export function seedV7WizardFromRecommendation(rec, profile = {}) {
  wizardDraft = {
    ...wizardDraft,
    creation_source: 'recommendation',
    source_recommendation_id: rec.recommendation_id || null,
    project_name: `${rec.business_name} Plan (${profile.province || 'Cambodia'})`,
    business_name: rec.business_name,
    business_category: rec.business_id || 'cafe',
    province: profile.province || 'Battambang',
    investment_budget: Number(profile.investment_budget || 5000),
    emergency_reserve: Number(profile.emergency_reserve || 1000),
    currency: profile.currency || 'USD',
    available_premises: profile.premises || 'rent',
    apply_simulated_template: true,
  }
  wizardStep = 2
}

export async function mountV7(node, page, title) {
  const $ = s => node.querySelector(s)
  let charts = []
  let activeSection = 'executive_summary'

  const destroyCharts = () => {
    charts.forEach(c => c.destroy())
    charts = []
  }

  async function api(path, body = null, method = body ? 'POST' : 'GET', raw = false, prefix = '/api/v7/') {
    const r = await fetch(prefix + path, {
      method,
      headers: { ...directoryAuth(), 'Content-Type': 'application/json' },
      body: body !== null ? JSON.stringify(body) : undefined,
    })
    if (!r.ok) {
      let msg = r.statusText
      try {
        const j = await r.json()
        const d = j.detail
        msg = Array.isArray(d) ? d.map(x => `${(x.loc || []).slice(1).join('.')} ${x.msg}`.trim()).join(' · ') : (d || msg)
      } catch {}
      throw new Error(`HTTP ${r.status} · ${msg}`)
    }
    return raw ? r : r.json()
  }

  async function loadProjectsAndActive() {
    const res = await api('projects?size=50')
    const items = res.items || []
    if (!items.length) {
      activeProjectId = ''
      return { items, active: null }
    }
    if (!activeProjectId || !items.some(x => x.id === activeProjectId)) {
      activeProjectId = items[0].id
      localStorage.setItem('sr7_active_project', activeProjectId)
    }
    const active = await api('projects/' + encodeURIComponent(activeProjectId))
    return { items, active }
  }

  function projectSwitcherHtml(items, active) {
    if (!items.length) {
      return `<div class="v66-notice">${t('No business project yet. Create one in the 8-step wizard to unlock all V7 planning tools.', 'មិនទាន់មានគម្រោងអាជីវកម្មទេ។ សូមបង្កើតគម្រោងថ្មីក្នុងជំហានទាំង ៨។')} <a class="v66-btn primary sm" href="#wizard7">+ ${t('Create Business Plan', 'បង្កើតផែនការ')}</a></div>`
    }
    return `<div class="v7-project-bar">
      <div class="v66-row">
        <strong>${t('Active Project:', 'គម្រោងកំពុងប្រើ៖')}</strong>
        <select id="v7-proj-select" aria-label="Active project">${items.map(p => `<option value="${e(p.id)}" ${p.id === active?.id ? 'selected' : ''}>${e(p.business_name)} (${e(p.data?.province || '')} · ${e(p.status)})</option>`).join('')}</select>
        ${active ? badge('V' + active.version, 'teal') : ''}
      </div>
      <div class="v66-row">
        <button type="button" class="v66-btn primary sm" data-v7="gen-plan">${t('Generate 17-Section Plan', 'បង្កើតផែនការ ១៧ ផ្នែក')}</button>
        <a class="v66-btn sm" href="#wizard7">+ ${t('New Project', 'គម្រោងថ្មី')}</a>
        <a class="v66-btn sm" href="#exports7">${t('Export Center', 'នាំចេញឯកសារ')} →</a>
      </div>
    </div>`
  }

  function summaryPanelHtml(active, qScore = null) {
    if (!active) return ''
    const fin = active.financial
    const cap = fin?.capital_summary
    const bm = fin?.base_metrics
    const cur = active.data.currency || 'USD'
    const qVal = qScore ? `${qScore.overall_quality_score}/100` : `${active.completeness.completeness_pct}%`
    const evVal = qScore ? `${qScore.summary_pillars.market_evidence}%` : (fin?.evidence_status || 'UNAVAILABLE')
    const gap = cap?.funding_gap ?? 0
    return `<section class="v71-summary-panel" aria-label="Business Plan Summary">
      <div class="v66-row" style="justify-content:space-between">
        <strong>${t('Business Plan Summary', 'សង្ខេបផែនការអាជីវកម្ម')}</strong>
        <span style="font-size:12px;color:#64748b">${t('Updated:', 'កែសម្រួលចុងក្រោយ៖')} ${e((active.updated_at || '').slice(0, 16).replace('T', ' '))}</span>
      </div>
      <div class="v71-summary-grid">
        <div class="v71-summary-item"><small>${t('Business Name', 'ឈ្មោះអាជីវកម្ម')}</small><strong>${e(active.business_name)}</strong></div>
        <div class="v71-summary-item"><small>${t('Category', 'ប្រភេទ')}</small><strong>${e(active.business_category)}</strong></div>
        <div class="v71-summary-item"><small>${t('Location', 'ទីតាំង')}</small><strong>${e(active.data.province)}</strong></div>
        <div class="v71-summary-item"><small>${t('Investment Budget', 'ដើមទុនសរុប')}</small><strong>${fmtMoney(cap?.investment_budget ?? active.data.investment_budget, cur)}</strong></div>
        <div class="v71-summary-item"><small>${t('Protected Reserve', 'ប្រាក់បម្រុង')}</small><strong>${fmtMoney(active.data.emergency_reserve, cur)}</strong></div>
        <div class="v71-summary-item ok"><small>${t('Available Capital', 'ទុនប្រើប្រាស់បាន')}</small><strong>${fmtMoney(cap?.available_investment_capital ?? ((active.data.investment_budget || 0) - (active.data.emergency_reserve || 0)), cur)}</strong></div>
        <div class="v71-summary-item"><small>${t('Required Investment', 'ទុនត្រូវការសរុប')}</small><strong>${fmtMoney(cap?.total_required_capital, cur)}</strong></div>
        <div class="v71-summary-item ${gap > 0 ? 'warn' : 'ok'}"><small>${t('Funding Gap', 'កង្វះដើមទុន')}</small><strong>${fmtMoney(gap, cur)}</strong></div>
        <div class="v71-summary-item"><small>${t('Break-Even / Month', 'ចំណុចរួចថ្លៃដើម/ខែ')}</small><strong>${fmtMoney(bm?.break_even_revenue, cur)}</strong></div>
        <div class="v71-summary-item ok"><small>${t('Plan Completeness', 'ភាពពេញលេញផែនការ')}</small><strong>${e(qVal)}</strong></div>
        <div class="v71-summary-item"><small>${t('Evidence Coverage', 'ភស្តុតាងគាំទ្រ')}</small><strong>${e(evVal)}</strong></div>
        <div class="v71-summary-item"><small>${t('Status', 'ស្ថានភាព')}</small><strong>${e(active.status)}</strong></div>
      </div>
    </section>`
  }

  async function renderProjects() {
    const { items, active } = await loadProjectsAndActive()
    const qScore = active ? await api(`projects/${active.id}/quality-score`, null, 'GET', false, '/api/v7_1/').catch(() => null) : null
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div>
          <h1>${t('My Business Projects (V7 / V7.1 Planning Engine)', 'គម្រោងអាជីវកម្មរបស់ខ្ញុំ (ម៉ាស៊ីនផែនការ V7 / V7.1)')}</h1>
          <p>${t('Manage business plans, track completeness, compare ventures, and jump to financial projections or exports.', 'គ្រប់គ្រងផែនការអាជីវកម្ម តាមដានភាពពេញលេញ ប្រៀបធៀបគម្រោង និងនាំចេញឯកសារ។')}</p>
        </div>
        <a class="v66-btn primary" href="#wizard7">+ ${t('Create Business Plan', 'បង្កើតផែនការថ្មី')}</a>
      </div>
      ${projectSwitcherHtml(items, active)}
      ${summaryPanelHtml(active, qScore)}
      <section class="v66-card">
        <h2>${t('Saved Business Projects', 'បញ្ជីគម្រោងអាជីវកម្ម')} (${items.length})</h2>
        ${items.length ? `<div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Business</th><th>Category</th><th>Province</th><th>Status</th><th>Completeness</th><th>Actions</th></tr></thead><tbody>
          ${items.map(p => `<tr>
            <td><strong>${e(p.business_name)}</strong><br><small style="color:#64748b">${e(p.project_name)}</small></td>
            <td>${e(p.business_category)}</td>
            <td>${e(p.data.province)}</td>
            <td>${badge(p.status, p.status === 'GENERATED' ? 'ok' : 'info')}</td>
            <td>${p.completeness.completeness_pct}%</td>
            <td><div class="v66-row">
              <button type="button" class="v66-btn sm primary" data-v7="select-proj|${e(p.id)}">Open</button>
              <button type="button" class="v66-btn sm" data-v7="dup-proj|${e(p.id)}">Duplicate</button>
              <button type="button" class="v66-btn sm" data-v7="arch-proj|${e(p.id)}">Archive</button>
              <button type="button" class="v66-btn sm" data-v7="del-proj|${e(p.id)}">Delete</button>
            </div></td>
          </tr>`).join('')}
        </tbody></table></div>` : `<p style="color:#526071">${t('Click "Create Business Plan" above to launch the 8-step wizard.', 'ចុច "បង្កើតផែនការថ្មី" ដើម្បីចាប់ផ្តើម។')}</p>`}
      </section>
    </div>`
  }

  async function renderWizard() {
    const provinces = (await api('provinces', null, 'GET', false, '/')).provinces || ['Phnom Penh', 'Battambang']
    const cats = (await api('categories?size=200', null, 'GET', false, '/api/v6_5/')).items || []
    const steps = [
      ['1. Business', '១. អាជីវកម្ម'],
      ['2. Details', '២. ព័ត៌មាន'],
      ['3. Location', '៣. ទីតាំង'],
      ['4. Owner', '៤. ម្ចាស់អាជីវកម្ម'],
      ['5. Finance', '៥. ហិរញ្ញវត្ថុ'],
      ['6. Sales', '៦. ការលក់'],
      ['7. Market', '៧. ទីផ្សារ'],
      ['8. Review', '៨. ពិនិត្យ & បង្កើត'],
    ]
    const w = wizardDraft
    let body = ''
    if (wizardStep === 1) {
      body = `<div class="v66-form-grid">
        <label>Creation Source<select name="creation_source">${[['recommendation','From AI Recommendation'],['category','From 115 Categories'],['custom','Custom Business Idea']].map(([v,l])=>`<option value="${v}" ${w.creation_source===v?'selected':''}>${l}</option>`).join('')}</select></label>
        <label>Business Category<select name="business_category"><option value="custom">Custom Business Idea</option>${cats.map(c=>`<option value="${e(c.id)}" ${w.business_category===c.id?'selected':''}>${e(c.name)} (${e(c.financial)})</option>`).join('')}</select></label>
        <label>Preferred Plan Language<select name="preferred_language"><option value="en" ${w.preferred_language==='en'?'selected':''}>English</option><option value="km" ${w.preferred_language==='km'?'selected':''}>ខ្មែរ (Khmer)</option></select></label>
      </div>`
    } else if (wizardStep === 2) {
      body = `<div class="v66-form-grid">
        <label>Project Name *<input name="project_name" required value="${e(w.project_name || `${w.business_name || 'New Business'} Plan`)}"></label>
        <label>Business Name *<input name="business_name" required value="${e(w.business_name || 'Smart Coffee Battambang')}"></label>
        <label>Business Type<select name="business_type">${['PHYSICAL','ONLINE','HYBRID'].map(x=>`<option value="${x}" ${w.business_type===x?'selected':''}>${x}</option>`).join('')}</select></label>
        <label style="grid-column:span 2">Business Description<textarea name="business_description" rows="3">${e(w.business_description)}</textarea></label>
        <label>Objectives (comma-separated)<input name="business_objectives" value="${e((w.business_objectives||[]).join(', '))}"></label>
      </div>`
    } else if (wizardStep === 3) {
      body = `<div class="v66-form-grid">
        <label>Province *<select name="province">${provinces.map(p=>`<option value="${e(p)}" ${w.province===p?'selected':''}>${e(p)}</option>`).join('')}</select></label>
        <label>District (optional)<input name="district" value="${e(w.district)}"></label>
        <label>Premises<select name="available_premises">${['rent','own','home','online'].map(x=>`<option value="${x}" ${w.available_premises===x?'selected':''}>${x}</option>`).join('')}</select></label>
      </div>`
    } else if (wizardStep === 4) {
      body = `<div class="v66-form-grid">
        <label>Experience (Years)<input name="experience_years" type="number" min="0" step="0.5" value="${e(w.experience_years ?? 0)}"></label>
        <label>Working Hours / Week<input name="working_hours_per_week" type="number" min="0" max="168" value="${e(w.working_hours_per_week ?? 40)}"></label>
        <label>Team Size<input name="team_size" type="number" min="1" value="${e(w.team_size ?? 1)}"></label>
        <label>Skills (comma-separated)<input name="skills" value="${e((w.skills||[]).join(', '))}" placeholder="barista, it, sales"></label>
        <label>Existing Equipment<input name="existing_equipment" value="${e((w.existing_equipment||[]).join(', '))}"></label>
      </div>`
    } else if (wizardStep === 5) {
      body = `<p style="font-size:12.5px;color:#526071;margin-bottom:10px">Enter user-provided financial assumptions. Reserve must never exceed total investment budget.</p>
      <div class="v66-form-grid">
        <label>Currency<select name="currency"><option value="USD" ${w.currency==='USD'?'selected':''}>USD</option><option value="KHR" ${w.currency==='KHR'?'selected':''}>KHR</option></select></label>
        <label>Investment Budget<input name="investment_budget" type="number" min="0" step="any" value="${e(w.investment_budget)}"></label>
        <label>Emergency Reserve<input name="emergency_reserve" type="number" min="0" step="any" value="${e(w.emergency_reserve)}"></label>
        <label>Equipment Cost<input name="equipment" type="number" min="0" step="any" value="${e(w.equipment)}"></label>
        <label>Initial Inventory<input name="initial_inventory" type="number" min="0" step="any" value="${e(w.initial_inventory)}"></label>
        <label>Renovation<input name="renovation" type="number" min="0" step="any" value="${e(w.renovation)}"></label>
        <label>Setup Expenses<input name="setup_expenses" type="number" min="0" step="any" value="${e(w.setup_expenses)}"></label>
        <label>Monthly Rent<input name="rent" type="number" min="0" step="any" value="${e(w.rent)}"></label>
        <label>Monthly Salaries<input name="salaries" type="number" min="0" step="any" value="${e(w.salaries)}"></label>
        <label>Monthly Electricity<input name="electricity" type="number" min="0" step="any" value="${e(w.electricity)}"></label>
        <label>Monthly Marketing<input name="marketing" type="number" min="0" step="any" value="${e(w.marketing)}"></label>
        <label>Other Monthly Fixed<input name="other_fixed" type="number" min="0" step="any" value="${e(w.other_fixed)}"></label>
      </div>`
    } else if (wizardStep === 6) {
      body = `<div class="v66-form-grid">
        <label>Primary Product / Service<input name="product_name" value="${e(w.product_name)}"></label>
        <label>Selling Price<input name="selling_price" type="number" min="0.01" step="any" value="${e(w.selling_price)}"></label>
        <label>Unit Cost (COGS)<input name="unit_cost" type="number" min="0" step="any" value="${e(w.unit_cost)}"></label>
        <label>Expected Daily Sales<input name="expected_daily_sales" type="number" min="0" value="${e(w.expected_daily_sales)}"></label>
        <label>Operating Days / Month<input name="operating_days" type="number" min="1" max="31" value="${e(w.operating_days)}"></label>
      </div>`
    } else if (wizardStep === 7) {
      body = `<div class="v66-form-grid">
        <label>Target Customers (comma-separated)<input name="target_customers" value="${e((w.target_customers||[]).join(', '))}" placeholder="Students, Office workers"></label>
        <label>Customer Problems<input name="customer_problems" value="${e((w.customer_problems||[]).join(', '))}"></label>
        <label style="grid-column:span 2">Unique Selling Proposition<input name="unique_selling_proposition" value="${e(w.unique_selling_proposition)}"></label>
      </div>`
    } else {
      const avail = Number(w.investment_budget || 0) - Number(w.emergency_reserve || 0)
      body = `<div class="v66-kpis" style="margin-bottom:12px">
        <div class="v66-kpi"><small>Business</small><strong>${e(w.business_name || 'Untitled')}</strong><span class="sub">${e(w.business_category)} · ${e(w.province)}</span></div>
        <div class="v66-kpi"><small>Available Capital</small><strong>${fmtMoney(avail, w.currency)}</strong><span class="sub">Reserve: ${fmtMoney(w.emergency_reserve, w.currency)}</span></div>
        <div class="v66-kpi"><small>Language</small><strong>${w.preferred_language === 'km' ? 'Khmer (ខ្មែរ)' : 'English'}</strong></div>
      </div>
      ${avail < 0 ? `<div class="v66-error">Emergency reserve exceeds total investment budget! Return to Step 5 to correct.</div>` : ''}
      <div class="v66-notice">Preliminary or full 17-section plan will be generated deterministically with clear provenance labels. Missing fields are explicitly noted rather than fabricated.</div>
      <label style="display:flex;align-items:center;gap:8px;margin-top:10px;border:none;padding:0"><input type="checkbox" id="v7-wiz-llm"> Polish narrative summaries with local Ollama Qwen3 4B (falls back safely if offline)</label>`
    }

    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header"><div><h1>${t('8-Step Business Plan Wizard', 'កម្មវិធីបង្កើតផែនការអាជីវកម្ម ៨ ជំហាន')}</h1><p>${t('Create from AI recommendations, 115 categories, or custom ideas. Skip optional steps anytime.', 'បង្កើតពីអនុសាសន៍ AI ប្រភេទទាំង ១១៥ ឬគំនិតផ្ទាល់ខ្លួន។')}</p></div></div>
      <div class="v7-stepper">${steps.map(([en, km], i) => `<button type="button" class="v7-step-pill ${i + 1 === wizardStep ? 'active' : i + 1 < wizardStep ? 'done' : ''}" data-v7="wiz-jump|${i + 1}">${t(en, km)}</button>`).join('')}</div>
      <form class="v66-card" id="v7-wizard-form">
        <h2>${t(steps[wizardStep - 1][0], steps[wizardStep - 1][1])}</h2>
        ${body}
        <div id="v7-wiz-err"></div>
        <div class="v66-row" style="margin-top:14px;justify-content:space-between">
          <div>${wizardStep > 1 ? `<button type="button" class="v66-btn" data-v7="wiz-prev">← ${t('Back', 'ថយក្រោយ')}</button>` : ''}</div>
          <div class="v66-row">
            ${wizardStep < 8 ? `<button type="button" class="v66-btn" data-v7="wiz-skip">${t('Skip Optional', 'រំលង')}</button><button type="submit" class="v66-btn primary">${t('Next Step', 'បន្ទាប់')} →</button>` : `<button type="submit" class="v66-btn primary">${t('Create Project & Generate 17-Section Plan', 'បង្កើតគម្រោង និងផែនការ ១៧ ផ្នែក')}</button>`}
          </div>
        </div>
      </form>
    </div>`
  }

  function captureWizardForm(form) {
    if (!form) return
    const fd = Object.fromEntries(new FormData(form))
    for (const [k, v] of Object.entries(fd)) {
      if (['business_objectives', 'skills', 'existing_equipment', 'target_customers', 'customer_problems'].includes(k)) {
        wizardDraft[k] = v ? v.split(',').map(s => s.trim()).filter(Boolean) : []
      } else if (['investment_budget','emergency_reserve','experience_years','working_hours_per_week','team_size','equipment','initial_inventory','renovation','setup_expenses','rent','salaries','electricity','marketing','other_fixed','selling_price','unit_cost','expected_daily_sales','operating_days'].includes(k)) {
        if (v !== '') wizardDraft[k] = Number(v)
      } else {
        wizardDraft[k] = v
      }
    }
  }

  let showFullPreview = false
  let autosaveState = 'Saved'
  let activeJobId = ''

  async function pollBackgroundJob(jobId) {
    activeJobId = jobId
    const box = $('#v71-job-box')
    while (activeJobId === jobId) {
      const job = await api(`jobs/${jobId}`, null, 'GET', false, '/api/v7_1/')
      if (box) {
        box.innerHTML = `<div class="v71-progress-box">
          <div class="v66-row" style="justify-content:space-between"><strong>${e(job.current_stage)}</strong><span>${job.progress_pct}% (${e(job.status)})</span></div>
          <div class="v71-progress-bar"><div class="v71-progress-fill" style="width:${job.progress_pct}%"></div></div>
          ${['QUEUED','RUNNING'].includes(job.status) ? `<button type="button" class="v66-btn sm" data-v7="cancel-job|${e(jobId)}">Cancel Generation</button>` : ''}
        </div>`
      }
      if (!['QUEUED', 'RUNNING'].includes(job.status)) {
        activeJobId = ''
        if (job.status === 'COMPLETED') await renderEditor()
        break
      }
      await new Promise(r => setTimeout(r, 450))
    }
  }

  async function renderEditor() {
    const { items, active } = await loadProjectsAndActive()
    if (!active) { node.innerHTML = `<div class="v66-wrap">${projectSwitcherHtml(items, null)}</div>`; return }
    const plan = active.plan
    const sections = plan?.sections || {}
    const keys = plan?.section_order || Object.keys(sections)
    if (keys.length && !sections[activeSection]) activeSection = keys[0]
    const curSec = sections[activeSection]
    const versions = (await api(`projects/${active.id}/versions`)).versions || []
    const qScore = await api(`projects/${active.id}/quality-score`, null, 'GET', false, '/api/v7_1/').catch(() => null)

    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div>
          <h1>${t('AI Business Plan Editor', 'កម្មវិធីកែសម្រួលផែនការ AI')}</h1>
          <p>${t('3-pane workspace: section navigation, editable business plan, and AI assistance with real-time progress.', 'តំបន់ការងារ ៣ ផ្នែក៖ បញ្ជីផ្នែក ឯកសារកែសម្រួល និងជំនួយការ AI។')}</p>
        </div>
        <div class="v66-row">
          <button type="button" class="v66-btn sm" data-v7="toggle-preview">${showFullPreview ? t('Hide Full Preview', 'បិទមើលឯកសារពេញ') : t('Full-Document Preview', 'មើលឯកសារពេញ')}</button>
          <a class="v66-btn primary sm" href="#exports7">${t('Export Plan', 'នាំចេញឯកសារ')} →</a>
        </div>
      </div>
      ${projectSwitcherHtml(items, active)}
      ${summaryPanelHtml(active, qScore)}
      ${!plan ? `<div class="v66-card"><p>No generated plan yet. Click <strong>Generate 17-Section Plan</strong> above or start a background job.</p><button type="button" class="v66-btn primary" data-v7="start-bg-job|false">Start Background Generation</button><div id="v71-job-box" style="margin-top:10px"></div></div>` : `
      <div class="v7-editor-grid">
        <aside class="v7-sec-nav" aria-label="Business Plan Sections">
          <strong style="font-size:12px;color:#64748b;padding:4px 8px">17 SECTIONS</strong>
          ${keys.map(k => `<button type="button" class="v7-sec-btn ${k === activeSection ? 'active' : ''}" data-v7="sec|${e(k)}">${e(sections[k].title)}${sections[k].edited_manually ? ' ✎' : ''}</button>`).join('')}
        </aside>
        <div style="display:flex;flex-direction:column;gap:14px">
          <section class="v66-card">
            <div class="v66-row" style="justify-content:space-between;margin-bottom:8px">
              <h2>${e(curSec.title)}</h2>
              <div class="v66-row">
                <span id="v71-autosave" class="v66-badge ok">${e(autosaveState)}</span>
                ${badge(curSec.edited_manually ? 'Manual Edit' : (curSec.provider === 'ollama' ? `AI (${curSec.model})` : 'Deterministic'), curSec.edited_manually ? 'teal' : 'info')}
                <button type="button" class="v66-btn sm" data-v7="regen-sec|${e(activeSection)}">${t('Regenerate Section', 'បង្កើតផ្នែកនេះឡើងវិញ')}</button>
              </div>
            </div>
            <form id="v7-manual-edit">
              <textarea id="v71-narr-box" name="narrative" rows="8" style="width:100%">${e(curSec.narrative)}</textarea>
              <div class="v66-row" style="margin-top:8px;justify-content:space-between">
                <button type="submit" class="v66-btn primary sm">${t('Save Manual Edit', 'រក្សាទុកការកែ')}</button>
                <span style="font-size:12px;color:#64748b">Updated: ${e((curSec.updated_at || '').slice(0, 16).replace('T', ' '))}</span>
              </div>
            </form>
          </section>
          ${showFullPreview ? `<section class="v71-preview-sheet"><h2>${t('Full-Document Preview', 'មើលឯកសារពេញ')} — ${e(active.business_name)}</h2>${keys.map(k => `<h3>${e(sections[k].title)}</h3><p style="white-space:pre-wrap">${e(sections[k].narrative)}</p>`).join('')}</section>` : ''}
        </div>
        <aside style="display:flex;flex-direction:column;gap:12px">
          <section class="v66-card">
            <h3>${t('AI Assistance Panel', 'ជំនួយការកែសម្រួល AI')}</h3>
            <div class="v66-row" style="margin-bottom:8px">${['Make this section shorter','Translate this section into Khmer','Explain the financial risks','Change my investment budget to $8,000','Compare renting and owning a shop','Regenerate only the SWOT analysis'].map(c => `<button type="button" class="v66-chip" data-v7="ai-chip|${e(c)}">${e(c)}</button>`).join('')}</div>
            <form id="v7-ai-cmd" style="display:flex;flex-direction:column;gap:8px">
              <input id="v7-ai-input" name="instruction" required placeholder="Type instruction…">
              <button type="submit" class="v66-btn primary sm">${t('Apply Instruction', 'អនុវត្ត')}</button>
            </form>
            <div id="v7-ai-out" style="margin-top:8px"></div>
            <div style="margin-top:10px;border-top:1px solid #e2e8f0;padding-top:10px">
              <strong style="font-size:12.5px">Background Plan Generation</strong>
              <div class="v66-row" style="margin-top:6px">
                <button type="button" class="v66-btn sm" data-v7="start-bg-job|false">Fast Refresh</button>
                <button type="button" class="v66-btn sm primary" data-v7="start-bg-job|true">AI Polish (Qwen3)</button>
              </div>
              <div id="v71-job-box" style="margin-top:8px"></div>
            </div>
          </section>
          <section class="v66-card">
            <h3>Version History (${versions.length})</h3>
            ${versions.slice(0, 6).map(v => `<div style="display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-bottom:1px solid #f1f5f9;font-size:12px">
              <div><strong>V${v.version_number}</strong> · ${e(v.change_summary.slice(0, 42))}</div>
              <button type="button" class="v66-btn sm" data-v7="restore-ver|${v.version_number}">Restore</button>
            </div>`).join('')}
          </section>
        </aside>
      </div>`}
    </div>`
    const box = $('#v71-narr-box')
    if (box) {
      box.oninput = () => {
        autosaveState = 'Unsaved edits'
        if ($('#v71-autosave')) $('#v71-autosave').textContent = autosaveState
      }
    }
  }

  async function renderCanvas() {
    const { items, active } = await loadProjectsAndActive()
    if (!active) { node.innerHTML = `<div class="v66-wrap">${projectSwitcherHtml(items, null)}</div>`; return }
    const canvas = await api(`projects/${active.id}/canvas`)
    const areas = { key_partners:'kp', key_activities:'ka', key_resources:'kr', value_propositions:'vp', customer_relationships:'cr', channels:'ch', customer_segments:'cs', cost_structure:'co', revenue_streams:'rv' }
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div><h1>${t('Interactive Business Model Canvas', 'ផ្ទាំងគំរូអាជីវកម្ម (9 Blocks)')}</h1><p>${e(canvas.confirmation_note)}</p></div>
        <div class="v66-row">
          <button type="button" class="v66-btn sm" data-v7="dl|canvas|png">Export PNG</button>
          <button type="button" class="v66-btn sm primary" data-v7="dl|canvas|pdf">Export PDF</button>
        </div>
      </div>
      ${projectSwitcherHtml(items, active)}
      <div class="v7-bmc-grid">${Object.entries(areas).map(([bk, area]) => `
        <div class="v7-bmc-block" style="grid-area:${area}">
          <h3><span>${e(bk.replaceAll('_', ' ').toUpperCase())}</span><button type="button" class="v66-btn sm" data-v7="bmc-regen|${bk}">↻</button></h3>
          ${(canvas.blocks[bk] || []).map(it => `<div class="v7-bmc-item"><div>${e(it.text)}${it.needs_confirmation ? ' ' + badge('Confirm', 'sim') : ''}</div></div>`).join('')}
        </div>`).join('')}
      </div>
    </div>`
  }

  async function renderSwot() {
    const { items, active } = await loadProjectsAndActive()
    if (!active) { node.innerHTML = `<div class="v66-wrap">${projectSwitcherHtml(items, null)}</div>`; return }
    const swot = await api(`projects/${active.id}/swot`)
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header"><div><h1>${t('Intelligent SWOT Analysis', 'ការវិភាគ SWOT')}</h1><p>${e(swot.methodology_note)}</p></div><button type="button" class="v66-btn primary sm" data-v7="regen-swot">Regenerate SWOT</button></div>
      ${projectSwitcherHtml(items, active)}
      <div class="v7-swot-grid">${[['strengths','Strengths · ចំណុចខ្លាំង'],['weaknesses','Weaknesses · ចំណុចខ្សោយ'],['opportunities','Opportunities · ឱកាស'],['threats','Threats · ឧបសគ្គ']].map(([k, lbl]) => `
        <section class="v7-swot-quad ${k}">
          <h2>${lbl}</h2>
          ${(swot[k] || []).map(it => `<div class="v7-swot-card">
            <div class="v66-row" style="justify-content:space-between;margin-bottom:4px"><strong>${e(it.description)}</strong>${badge(it.verification_status, it.verification_status === 'OBSERVED_EVIDENCE' ? 'ok' : it.verification_status === 'AI_HYPOTHESIS' ? 'sim' : 'info')}</div>
            <div style="font-size:12px;color:#526071">${e(it.reason)}</div>
            <div style="font-size:12px;margin-top:4px;color:#0f766e"><strong>Action:</strong> ${e(it.suggested_action)}</div>
          </div>`).join('')}
        </section>`).join('')}
      </div>
    </div>`
  }

  async function renderMarketing() {
    const { items, active } = await loadProjectsAndActive()
    if (!active) { node.innerHTML = `<div class="v66-wrap">${projectSwitcherHtml(items, null)}</div>`; return }
    const mk = await api(`projects/${active.id}/marketing`)
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header"><div><h1>${t('Marketing Strategy Generator', 'យុទ្ធសាស្ត្រទីផ្សារ')}</h1><p>${e(mk.brand_positioning)}</p></div></div>
      ${projectSwitcherHtml(items, active)}
      <div class="v66-kpis">
        <div class="v66-kpi"><small>Launch Marketing Budget</small><strong>${fmtMoney(mk.budget_alignment.launch_marketing_budget, mk.budget_alignment.currency)}</strong></div>
        <div class="v66-kpi"><small>Monthly Marketing Budget</small><strong>${fmtMoney(mk.budget_alignment.monthly_marketing_budget, mk.budget_alignment.currency)}</strong><span class="sub">Synced with Financial Plan</span></div>
        <div class="v66-kpi"><small>Annual Ongoing Budget</small><strong>${fmtMoney(mk.budget_alignment.annual_ongoing_marketing_budget, mk.budget_alignment.currency)}</strong></div>
      </div>
      <div class="v66-grid-2">
        <section class="v66-card"><h2>Cambodia Channels</h2><div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Channel</th><th>Role</th><th>Share %</th></tr></thead><tbody>${mk.channels.map(c => `<tr><td><strong>${e(c.channel)}</strong></td><td>${e(c.role)}</td><td>${c.budget_share_pct}%</td></tr>`).join('')}</tbody></table></div></section>
        <section class="v66-card"><h2>30-Day Marketing Calendar</h2>${mk.calendar_30_days.map(w => `<div style="margin-bottom:10px"><strong>${e(w.week)} — ${e(w.focus)}</strong><ul style="margin:4px 0 0 18px;font-size:12.5px">${w.activities.map(a => `<li>${e(a)}</li>`).join('')}</ul></div>`).join('')}</section>
      </div>
      <div class="v66-notice">${e(mk.disclaimer)}</div>
    </div>`
  }

  async function renderFinancial() {
    const { items, active } = await loadProjectsAndActive()
    if (!active) { node.innerHTML = `<div class="v66-wrap">${projectSwitcherHtml(items, null)}</div>`; return }
    const fin = await api(`projects/${active.id}/financial-projection`, null, 'POST')
    if (fin.status !== 'COMPUTED') {
      node.innerHTML = `<div class="v66-wrap">${projectSwitcherHtml(items, active)}<div class="v66-error">${e((fin.warnings || []).join(' '))}</div></div>`
      return
    }
    const cap = fin.capital_summary, base = fin.scenarios.base, cur = fin.currency
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header"><div><h1>${t('12-Month Financial Projection & Stress Testing', 'ការព្យាករណ៍ហិរញ្ញវត្ថុ ១២ ខែ')}</h1><p>${e(fin.disclaimer)}</p></div><button type="button" class="v66-btn primary sm" data-v7="dl|xlsx">Download 13-Sheet Excel</button></div>
      ${projectSwitcherHtml(items, active)}
      <div class="v66-kpis">
        <div class="v66-kpi"><small>Startup Investment</small><strong>${fmtMoney(cap.total_startup_investment, cur)}</strong></div>
        <div class="v66-kpi"><small>Total Required</small><strong>${fmtMoney(cap.total_required_capital, cur)}</strong><span class="sub">Gap: ${fmtMoney(cap.funding_gap, cur)}</span></div>
        <div class="v66-kpi"><small>Base Annual Revenue</small><strong>${fmtMoney(base.annual_revenue, cur)}</strong></div>
        <div class="v66-kpi"><small>Base Operating Profit</small><strong>${fmtMoney(base.annual_operating_profit, cur)}</strong></div>
        <div class="v66-kpi"><small>Month-12 Closing Cash</small><strong>${fmtMoney(base.ending_cash_month_12, cur)}</strong><span class="sub">Reconciled: ${base.cash_flow_reconciled ? 'YES' : 'NO'}</span></div>
        <div class="v66-kpi"><small>Break-Even / Month</small><strong>${fmtMoney(fin.base_metrics.break_even_revenue, cur)}</strong><span class="sub">${fin.base_metrics.required_daily_sales ?? '—'} sales/day</span></div>
      </div>
      <div class="v66-grid-2">
        <section class="v66-card"><h2>12-Month Closing Cash Flow (Scenarios)</h2><div class="v66-chart-box"><canvas id="v7-cf-chart"></canvas></div></section>
        <section class="v66-card"><h2>Startup Cost Distribution</h2><div class="v66-chart-box"><canvas id="v7-st-chart"></canvas></div></section>
      </div>
      <section class="v66-card"><h2>Stress Testing Summary</h2><div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Stress Case</th><th>Annual Revenue</th><th>Operating Profit</th><th>M12 Closing Cash</th><th>Peak Shortage</th></tr></thead><tbody>
        ${Object.entries(fin.stress_tests).map(([k, v]) => `<tr><td>${e(k.replaceAll('_', ' '))}</td><td>${fmtMoney(v.annual_revenue, cur)}</td><td>${fmtMoney(v.annual_operating_profit, cur)}</td><td>${fmtMoney(v.ending_cash_month_12, cur)}</td><td>${fmtMoney(v.peak_cash_shortage, cur)}</td></tr>`).join('')}
      </tbody></table></div></section>
    </div>`
    destroyCharts()
    charts.push(new Chart($('#v7-cf-chart'), {
      type: 'line',
      data: {
        labels: base.months.map(m => m.month),
        datasets: [
          { label: 'Conservative', data: fin.scenarios.conservative.months.map(m => m.closing_cash), borderColor: '#d97706', tension: 0.2 },
          { label: 'Base', data: base.months.map(m => m.closing_cash), borderColor: '#0f766e', tension: 0.2 },
          { label: 'Optimistic', data: fin.scenarios.optimistic.months.map(m => m.closing_cash), borderColor: '#2563eb', tension: 0.2 },
        ],
      },
      options: { maintainAspectRatio: false },
    }))
    charts.push(new Chart($('#v7-st-chart'), {
      type: 'bar',
      data: {
        labels: Object.keys(fin.startup_breakdown).map(k => k.replaceAll('_', ' ')),
        datasets: [{ label: cur, data: Object.values(fin.startup_breakdown), backgroundColor: '#0f766e', borderRadius: 6 }],
      },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false } } },
    }))
  }

  async function renderSuppliers() {
    const { items, active } = await loadProjectsAndActive()
    if (!active) { node.innerHTML = `<div class="v66-wrap">${projectSwitcherHtml(items, null)}</div>`; return }
    const sup = await api(`projects/${active.id}/suppliers`)
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header"><div><h1>${t('Supplier & Procurement Planning', 'ផែនការអ្នកផ្គត់ផ្គង់')}</h1><p>${e(sup.disclaimer)}</p></div></div>
      ${projectSwitcherHtml(items, active)}
      <div class="v66-grid-2">
        <section class="v66-card"><h2>MoC Registered Candidates (${sup.directory_candidates.MoC.length})</h2>${sup.directory_candidates.MoC.length ? `<div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Company</th><th>Status</th><th>District</th></tr></thead><tbody>${sup.directory_candidates.MoC.map(x => `<tr><td>${e(x.company_name)}</td><td>${e(x.registration_status)}</td><td>${e(x.district || x.province)}</td></tr>`).join('')}</tbody></table></div>` : '<p>No direct MoC match in this province.</p>'}</section>
        <section class="v66-card"><h2>OSM Mapped Candidates (${sup.directory_candidates.OSM.length})</h2>${sup.directory_candidates.OSM.length ? `<div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Name</th><th>Province</th><th>Match</th></tr></thead><tbody>${sup.directory_candidates.OSM.map(x => `<tr><td>${e(x.company_name)}</td><td>${e(x.province)}</td><td>${e((x.matched_keywords || []).join(', '))}</td></tr>`).join('')}</tbody></table></div>` : '<p>No direct OSM match in this province.</p>'}</section>
      </div>
      <section class="v66-card"><h2>Supplier Quotation Worksheet · Total: ${fmtMoney(sup.total_quoted_procurement_cost, sup.currency)}</h2>
        <form id="v7-quote-form" class="v66-form-grid">
          <label>Item<input name="item_name" required placeholder="Espresso Machine"></label>
          <label>Supplier<input name="supplier_name" required placeholder="Verified Local Vendor"></label>
          <label>Unit Price<input name="unit_price" type="number" min="0" step="any" required></label>
          <label>Quantity<input name="quantity" type="number" min="1" value="1" required></label>
          <div style="align-self:end"><button type="submit" class="v66-btn primary">Add Quotation</button></div>
        </form>
        ${sup.quotation_worksheet.length ? `<div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Item</th><th>Supplier</th><th>Unit Price</th><th>Qty</th><th>Line Total</th></tr></thead><tbody>${sup.quotation_worksheet.map(q => `<tr><td>${e(q.item_name)}</td><td>${e(q.supplier_name)}</td><td>${fmtMoney(q.unit_price, sup.currency)}</td><td>${q.quantity}</td><td><strong>${fmtMoney(q.line_total, sup.currency)}</strong></td></tr>`).join('')}</tbody></table></div>` : '<p style="color:#526071">No manual supplier quotations entered yet.</p>'}
      </section>
    </div>`
  }

  async function renderRoadmap() {
    const { items, active } = await loadProjectsAndActive()
    if (!active) { node.innerHTML = `<div class="v66-wrap">${projectSwitcherHtml(items, null)}</div>`; return }
    const rm = await api(`projects/${active.id}/roadmap`)
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header"><div><h1>${t('30 / 60 / 90-Day Business Action Roadmap', 'ផែនទីសកម្មភាព ៣០ / ៦០ / ៩០ ថ្ងៃ')}</h1><p>Progress: <strong>${rm.progress_pct}%</strong> (${rm.completed_tasks}/${rm.total_tasks} tasks completed)</p></div></div>
      ${projectSwitcherHtml(items, active)}
      <progress max="100" value="${rm.progress_pct}" style="width:100%;height:12px"></progress>
      ${[['PHASE_A_30D','Phase A — First 30 Days'],['PHASE_B_60D','Phase B — Days 31–60'],['PHASE_C_90D','Phase C — Days 61–90']].map(([ph, lbl]) => `
        <section class="v66-card">
          <h2>${lbl} (${rm.by_phase[ph]?.progress_pct ?? 0}%)</h2>
          ${rm.tasks.filter(t => t.phase === ph).map(tk => `<div class="v7-task-row ${tk.completed ? 'done' : ''}">
            <input type="checkbox" ${tk.completed ? 'checked' : ''} data-v7="toggle-task|${e(tk.id)}|${!tk.completed}">
            <div style="flex:1"><strong>${e(tk.title)}</strong> ${badge(tk.priority, tk.priority === 'HIGH' ? 'off' : 'info')}<div style="font-size:12.5px;color:#526071">${e(tk.description)}</div></div>
          </div>`).join('')}
        </section>`).join('')}
      <section class="v66-card"><h2>Official Regulatory Verification Checklist</h2><ul>${rm.legal_verification_checklist.map(c => `<li>${e(c)}</li>`).join('')}</ul></section>
    </div>`
  }

  async function renderExports() {
    const { items, active } = await loadProjectsAndActive()
    if (!active) { node.innerHTML = `<div class="v66-wrap">${projectSwitcherHtml(items, null)}</div>`; return }
    const [evalRes, qScore] = await Promise.all([
      api(`projects/${active.id}/evaluate`),
      api(`projects/${active.id}/quality-score`, null, 'GET', false, '/api/v7_1/'),
    ])
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header"><div><h1>${t('Professional Document Export Center', 'មជ្ឈមណ្ឌលនាំចេញឯកសារ')}</h1><p>${t('Export Khmer & English A4 PDF, editable Word DOCX, 13-sheet formula Excel workbook, Canvas/SWOT PNG, and JSON.', 'នាំចេញ PDF ភាសាខ្មែរ/អង់គ្លេស Word DOCX Excel ១៣ សន្លឹក ផ្ទាំងគំរូ/SWOT PNG និង JSON។')}</p></div></div>
      ${projectSwitcherHtml(items, active)}
      <div class="v66-kpis">
        <div class="v66-kpi"><small>Business Plan Quality Score</small><strong>${qScore.overall_quality_score}/100</strong><span class="sub">${e(qScore.quality_tier)} (Not success prob.)</span></div>
        <div class="v66-kpi"><small>Financial Information</small><strong>${qScore.summary_pillars.financial_information}%</strong><span class="sub">Reconciled: ${evalRes.cash_flow_reconciled ? 'YES' : 'N/A'}</span></div>
        <div class="v66-kpi"><small>Market Evidence</small><strong>${qScore.summary_pillars.market_evidence}%</strong><span class="sub">Unsupported Claims: ${evalRes.unsupported_claim_count}</span></div>
        <div class="v66-kpi"><small>Operational Preparation</small><strong>${qScore.summary_pillars.operational_preparation}%</strong><span class="sub">${evalRes.sections_present}/${evalRes.sections_expected} sections</span></div>
      </div>
      <div class="v66-grid-2">
        <section class="v66-card"><h2>Business Plan Documents</h2><div class="v66-row">
          <button type="button" class="v66-btn primary" data-v7="dl|pdf|en">PDF (English · A4)</button>
          <button type="button" class="v66-btn primary" data-v7="dl|pdf|km">PDF (ខ្មែរ · A4)</button>
          <button type="button" class="v66-btn" data-v7="dl|docx|en">Word DOCX (EN)</button>
          <button type="button" class="v66-btn" data-v7="dl|docx|km">Word DOCX (ខ្មែរ)</button>
        </div></section>
        <section class="v66-card"><h2>Financial Workbook, Visuals &amp; JSON</h2><div class="v66-row">
          <button type="button" class="v66-btn primary" data-v7="dl|xlsx">Excel 13-Sheet Workbook (.xlsx)</button>
          <button type="button" class="v66-btn" data-v7="dl|canvas|png">BMC Image (.png)</button>
          <button type="button" class="v66-btn" data-v7="dl|canvas|pdf">BMC PDF (.pdf)</button>
          <button type="button" class="v66-btn" data-v7="dl-swot">SWOT Image (.png)</button>
          <button type="button" class="v66-btn" data-v7="dl|json">Structured JSON</button>
        </div></section>
      </div>
      <section class="v66-card">
        <h2>Explainable Plan Quality Breakdown &amp; Improvement Checklist</h2>
        <p style="font-size:12px;color:#64748b">${e(qScore.disclaimer)}</p>
        <div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Criterion</th><th>Weight</th><th>Score</th><th>Contribution</th><th>Status</th></tr></thead><tbody>
          ${Object.entries(qScore.breakdown).map(([k, v]) => `<tr><td>${e(k.replaceAll('_', ' '))}</td><td>${v.weight}%</td><td>${v.raw_score_pct}%</td><td>${v.contribution_points}</td><td>${badge(v.status, v.status === 'STRONG' ? 'ok' : v.status === 'MODERATE' ? 'info' : 'sim')}</td></tr>`).join('')}
        </tbody></table></div>
        ${qScore.improvement_suggestions.length ? `<h3 style="margin-top:12px">Practical Next Improvements</h3><ul style="font-size:12.5px">${qScore.improvement_suggestions.map(s => `<li>${e(s)}</li>`).join('')}</ul>` : ''}
      </section>
      <p id="v7-exp-status" role="status" style="color:#0f766e;font-size:13px"></p>
    </div>`
  }

  async function render() {
    destroyCharts()
    node.innerHTML = '<p>Loading SmartRobor V7…</p>'
    if (page === 'projects7') return renderProjects()
    if (page === 'wizard7') return renderWizard()
    if (page === 'editor7') return renderEditor()
    if (page === 'canvas7') return renderCanvas()
    if (page === 'swot7') return renderSwot()
    if (page === 'marketing7') return renderMarketing()
    if (page === 'financial7') return renderFinancial()
    if (page === 'suppliers7') return renderSuppliers()
    if (page === 'roadmap7') return renderRoadmap()
    if (page === 'exports7') return renderExports()
  }

  node.onchange = async ev => {
    if (ev.target.id === 'v7-proj-select') {
      activeProjectId = ev.target.value
      localStorage.setItem('sr7_active_project', activeProjectId)
      await render()
      return
    }
    const cb = ev.target.closest('[data-v7^="toggle-task|"]')
    if (cb) {
      const [, taskId, nextVal] = cb.dataset.v7.split('|')
      await api(`projects/${activeProjectId}/roadmap/${taskId}`, { completed: nextVal === 'true' }, 'PATCH')
      await renderRoadmap()
    }
  }

  node.onclick = async ev => {
    const btn = ev.target.closest('[data-v7]')
    if (!btn || btn.type === 'checkbox') return
    const [act, a, b] = btn.dataset.v7.split('|')
    try {
      if (act === 'wiz-jump') { captureWizardForm($('#v7-wizard-form')); wizardStep = Number(a); return renderWizard() }
      if (act === 'wiz-prev') { captureWizardForm($('#v7-wizard-form')); wizardStep = Math.max(1, wizardStep - 1); return renderWizard() }
      if (act === 'wiz-skip') { captureWizardForm($('#v7-wizard-form')); wizardStep = Math.min(8, wizardStep + 1); return renderWizard() }
      if (act === 'select-proj') { activeProjectId = a; localStorage.setItem('sr7_active_project', a); return render() }
      if (act === 'dup-proj') { const c = await api(`projects/${a}/duplicate`, {}); activeProjectId = c.id; return render() }
      if (act === 'arch-proj') { await api(`projects/${a}/archive`, {}); return render() }
      if (act === 'del-proj' && confirm('Delete this business project permanently?')) { await api(`projects/${a}`, null, 'DELETE'); return render() }
      if (act === 'gen-plan') { await api(`projects/${activeProjectId}/generate`, { use_llm: false }); return render() }
      if (act === 'sec') { activeSection = a; return renderEditor() }
      if (act === 'regen-sec') { await api(`projects/${activeProjectId}/generate-section`, { section_key: a }); return renderEditor() }
      if (act === 'ai-chip') { if ($('#v7-ai-input')) $('#v7-ai-input').value = a; return }
      if (act === 'restore-ver') { await api(`projects/${activeProjectId}/restore-version`, { version_number: Number(a) }); return renderEditor() }
      if (act === 'bmc-regen') { await api(`projects/${activeProjectId}/canvas/regenerate/${a}`, {}); return renderCanvas() }
      if (act === 'regen-swot') { await api(`projects/${activeProjectId}/generate-section`, { section_key: 'swot_analysis' }); return renderSwot() }
      if (act === 'toggle-preview') { showFullPreview = !showFullPreview; return renderEditor() }
      if (act === 'start-bg-job') {
        const job = await api(`projects/${activeProjectId}/jobs/generate`, { use_llm: a === 'true' }, 'POST', false, '/api/v7_1/')
        return pollBackgroundJob(job.job_id)
      }
      if (act === 'cancel-job') {
        await api(`jobs/${a}/cancel`, {}, 'POST', false, '/api/v7_1/')
        activeJobId = ''
        return renderEditor()
      }
      if (act === 'dl-swot') {
        if ($('#v7-exp-status')) $('#v7-exp-status').textContent = 'Generating SWOT PNG…'
        const res = await api(`projects/${activeProjectId}/export/swot`, {}, 'POST', true, '/api/v7_1/')
        const blob = await res.blob()
        const url = URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = url
        link.download = `smartrobor-${activeProjectId}-swot.png`
        link.click()
        setTimeout(() => URL.revokeObjectURL(url), 4000)
        if ($('#v7-exp-status')) $('#v7-exp-status').textContent = 'SWOT PNG ready.'
        return
      }
      if (act === 'dl') {
        if ($('#v7-exp-status')) $('#v7-exp-status').textContent = 'Generating document…'
        const payload = a === 'canvas' ? { canvas_format: b || 'png' } : (b ? { language: b } : {})
        const res = await api(`projects/${activeProjectId}/export/${a}`, payload, 'POST', true)
        const blob = await res.blob()
        const url = URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = url
        link.download = `smartrobor-${activeProjectId}.${a === 'canvas' ? (b || 'png') : a}`
        link.click()
        setTimeout(() => URL.revokeObjectURL(url), 4000)
        if ($('#v7-exp-status')) $('#v7-exp-status').textContent = 'Download ready.'
      }
    } catch (err) {
      alert(err.message)
    }
  }

  node.onsubmit = async ev => {
    ev.preventDefault()
    const id = ev.target.id
    if (id === 'v7-wizard-form') {
      captureWizardForm(ev.target)
      if (wizardStep < 8) { wizardStep++; return renderWizard() }
      try {
        const w = wizardDraft
        const payload = {
          project_name: w.project_name || `${w.business_name || 'My Business'} Plan`,
          business_name: w.business_name || 'My Business',
          business_category: w.business_category || 'custom',
          creation_source: w.creation_source || 'custom',
          business_description: w.business_description || '',
          business_objectives: w.business_objectives || [],
          province: w.province || 'Phnom Penh',
          district: w.district || null,
          available_premises: w.available_premises || 'rent',
          business_type: w.business_type || 'PHYSICAL',
          investment_budget: w.investment_budget,
          emergency_reserve: w.emergency_reserve ?? 0,
          currency: w.currency || 'USD',
          experience_years: w.experience_years ?? 0,
          skills: w.skills || [],
          working_hours_per_week: w.working_hours_per_week ?? 40,
          team_size: w.team_size || 1,
          existing_equipment: w.existing_equipment || [],
          target_customers: w.target_customers || [],
          customer_problems: w.customer_problems || [],
          unique_selling_proposition: w.unique_selling_proposition || '',
          preferred_language: w.preferred_language || 'en',
          financial_assumptions: {
            currency: w.currency || 'USD',
            equipment: w.equipment || 0,
            initial_inventory: w.initial_inventory || 0,
            renovation: w.renovation || 0,
            setup_expenses: w.setup_expenses || 0,
            rental_deposit: w.rental_deposit || 0,
            marketing_launch: w.marketing_launch || 0,
            rent: w.rent || 0,
            salaries: w.salaries || 0,
            electricity: w.electricity || 0,
            marketing: w.marketing || 0,
            other_fixed: w.other_fixed || 0,
            products: [{
              name: w.product_name || 'Primary Offering',
              selling_price: w.selling_price || 5,
              unit_cost: w.unit_cost || 2,
              expected_daily_sales: w.expected_daily_sales || 20,
              operating_days: w.operating_days || 26,
            }],
          },
        }
        const created = await api('projects', payload)
        activeProjectId = created.id
        localStorage.setItem('sr7_active_project', activeProjectId)
        await api(`projects/${activeProjectId}/generate`, { language: w.preferred_language, use_llm: $('#v7-wiz-llm')?.checked || false })
        wizardStep = 1
        location.hash = 'editor7'
      } catch (err) {
        $('#v7-wiz-err').innerHTML = `<div class="v66-error">${e(err.message)}</div>`
      }
      return
    }
    if (id === 'v7-manual-edit') {
      const fd = Object.fromEntries(new FormData(ev.target))
      await api(`projects/${activeProjectId}/edit-with-ai`, { instruction: 'Manual edit', section_key: activeSection, manual_content: { narrative: fd.narrative } })
      autosaveState = 'Saved'
      return renderEditor()
    }
    if (id === 'v7-ai-cmd') {
      const fd = Object.fromEntries(new FormData(ev.target))
      const res = await api(`projects/${activeProjectId}/edit-with-ai`, { instruction: fd.instruction, section_key: activeSection })
      if (res.comparison || res.conservative_scenario) {
        $('#v7-ai-out').innerHTML = `<pre style="font-size:12px;background:#f8fafc;padding:10px;border-radius:8px;overflow:auto">${e(JSON.stringify(res.comparison || res.conservative_scenario, null, 2))}</pre>`
      } else {
        await renderEditor()
      }
      return
    }
    if (id === 'v7-quote-form') {
      const fd = Object.fromEntries(new FormData(ev.target))
      const cur = await api(`projects/${activeProjectId}`)
      const quotes = [...(cur.data.supplier_quotes || []), { item_name: fd.item_name, supplier_name: fd.supplier_name, unit_price: Number(fd.unit_price), quantity: Number(fd.quantity), verified_by_user: true }]
      await api(`projects/${activeProjectId}`, { supplier_quotes: quotes }, 'PATCH')
      return renderSuppliers()
    }
  }

  await render()
}
