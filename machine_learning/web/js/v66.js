/* SmartRobor AI V6.6 — Fintech Dashboard & Interactive AI Assistant Module */
import { directoryAuth } from './api.js'
import { t, esc as e } from './locale.js'

export const v66Pages = [
  ['dashboard66', 'dashboard', 'Dashboard', 'ផ្ទាំងគ្រប់គ្រង'],
  ['assistant66', 'spark', 'AI Business Assistant', 'ជំនួយការអាជីវកម្ម AI'],
  ['recommend66', 'market', 'Business Recommendations', 'អនុសាសន៍អាជីវកម្ម'],
  ['finance66', 'wallet', 'Financial Analysis', 'វិភាគហិរញ្ញវត្ថុ'],
  ['simulator66', 'wallet', 'Business Simulator', 'គំរូហិរញ្ញវត្ថុ'],
  ['categories66', 'cluster', 'Business Categories', 'ប្រភេទអាជីវកម្ម'],
  ['models66', 'cpu', 'Model Evaluation', 'វាយតម្លៃម៉ូដែល'],
  ['evidence66', 'book', 'Knowledge Base', 'មូលដ្ឋានចំណេះដឹង'],
  ['status66', 'shield', 'System Status', 'ស្ថានភាពប្រព័ន្ធ'],
  ['settings66', 'edit', 'Settings', 'ការកំណត់'],
  ['previous66', 'history', 'Previous Versions', 'កំណែមុនៗ'],
]

export const v66Sidebar = [
  {
    en: 'MAIN MENU',
    km: 'ម៉ឺនុយមេ',
    items: [
      ['dashboard66', 'dashboard', 'Dashboard', 'ផ្ទាំងគ្រប់គ្រង'],
      ['assistant66', 'spark', 'AI Business Assistant', 'ជំនួយការអាជីវកម្ម AI'],
      ['profile6', 'users', 'My Profile', 'ព័ត៌មានផ្ទាល់ខ្លួន'],
      ['recommend66', 'market', 'Business Recommendations', 'អនុសាសន៍អាជីវកម្ម'],
      ['saved', 'book', 'Saved Businesses', 'អាជីវកម្មបានរក្សាទុក'],
    ],
  },
  {
    en: 'ANALYSIS',
    km: 'ការវិភាគ',
    items: [
      ['finance66', 'wallet', 'Financial Analysis', 'វិភាគហិរញ្ញវត្ថុ'],
      ['simulator66', 'wallet', 'Business Simulator', 'គំរូហិរញ្ញវត្ថុ'],
      ['location-analysis', 'market', 'Market Analysis', 'វិភាគទីផ្សារ'],
      ['competition-analysis', 'users', 'Competitor Analysis', 'វិភាគគូប្រកួត'],
      ['compare-businesses', 'compare', 'Business Comparison', 'ប្រៀបធៀបអាជីវកម្ម'],
      ['screen', 'shield', 'Risk Assessment', 'វាយតម្លៃហានិភ័យ'],
    ],
  },
  {
    en: 'DISCOVERY',
    km: 'ការស្វែងរក',
    items: [
      ['directory', 'book', 'Business Directory', 'បញ្ជីអាជីវកម្ម'],
      ['categories66', 'cluster', 'Business Categories', 'ប្រភេទអាជីវកម្ម'],
      ['supply', 'cluster', 'Supplier Discovery', 'ស្វែងរកអ្នកផ្គត់ផ្គង់'],
    ],
  },
  {
    en: 'RESEARCH',
    km: 'ការស្រាវជ្រាវ',
    items: [
      ['overview65', 'dashboard', 'Dataset Management', 'ការគ្រប់គ្រងទិន្នន័យ'],
      ['collect65', 'users', 'Business Survey', 'ស្ទង់មតិអាជីវកម្ម'],
      ['models66', 'cpu', 'Model Evaluation', 'វាយតម្លៃម៉ូដែល'],
      ['evidence66', 'book', 'Knowledge Base', 'មូលដ្ឋានចំណេះដឹង'],
    ],
  },
  {
    en: 'DEVELOPER',
    km: 'អ្នកអភិវឌ្ឍ',
    items: [
      ['api', 'code', 'API Testing', 'សាកល្បង API'],
      ['status66', 'shield', 'System Status', 'ស្ថានភាពប្រព័ន្ធ'],
      ['settings66', 'edit', 'Settings', 'ការកំណត់'],
      ['previous66', 'history', 'Previous Versions', 'កំណែមុនៗ'],
    ],
  },
]

const money = (v, cur = 'USD') =>
  v === null || v === undefined ? '—' : (cur === 'KHR' ? 'KHR ' : '$') + Number(v).toLocaleString(undefined, { maximumFractionDigits: 2 })

const statusBadge = st => {
  const s = String(st || 'Unavailable')
  const cls =
    ['Operational', 'VERIFIED', 'EXACT_CODE'].includes(s) ? 'ok' :
    ['Simulated', 'RULE_BASED', 'SEMANTIC_CANDIDATE', 'PRELIMINARY', 'Degraded'].includes(s) ? 'sim' :
    ['Research only', 'MANUAL_REVIEW', 'MODERATE'].includes(s) ? 'info' :
    ['Disabled', 'Unavailable', 'Missing dependency', 'UNCLASSIFIED', 'LOW'].includes(s) ? 'off' : 'muted'
  return `<span class="v66-badge ${cls}">${e(s)}</span>`
}

let researchToken = ''

export async function mountV66(node, page, heading) {
  const $ = s => node.querySelector(s)
  let charts = []
  let ctrl = null
  let historyCollapsed = false
  let lastChatResult = null
  let clsPage = 1

  const destroyCharts = () => {
    charts.forEach(c => c.destroy())
    charts = []
  }

  async function api(path, body = null, method = body ? 'POST' : 'GET', stream = false, prefix = '/api/v6_6/') {
    const headers = { ...directoryAuth(), 'Content-Type': 'application/json' }
    if (researchToken) headers['X-Research-Token'] = researchToken
    const r = await fetch(prefix + path, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
      signal: stream && ctrl ? ctrl.signal : undefined,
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
    if (!stream) return r.json()
    const reader = r.body.pipeThrough(new TextDecoderStream()).getReader()
    let buf = ''
    for (;;) {
      const { value, done } = await reader.read()
      if (done) break
      buf += value
      const parts = buf.split('\n\n')
      buf = parts.pop()
      for (const part of parts) {
        const [ev, dat] = part.split('\ndata: ')
        if (ev === 'event: result') return JSON.parse(dat)
        if (ev === 'event: delta' && $('#v66-typing')) {
          $('#v66-typing').textContent += JSON.parse(dat) + '\n'
        }
      }
    }
    throw new Error('Incomplete stream response')
  }

  function renderRecCards(rows, showFeedback = true) {
    if (!rows || !rows.length) return ''
    return `<div class="v66-rec-grid">${rows.map(r => {
      const f = r.financial || {}
      const cov = r.evidence_coverage?.coverage_pct ?? r.evidence_coverage_pct ?? 0
      const conf = r.data_confidence?.level || 'PRELIMINARY'
      const contribs = Object.entries(r.factor_contributions || {})
      return `<article class="v66-rec-card">
        <div class="v66-rec-head">
          <div>
            <small class="v66-badge teal">#${e(r.rank)} · ${e(r.category || '')}</small>
            <h3>${e(t(r.business_name, r.business_name_km || r.business_name))}</h3>
          </div>
          ${statusBadge(r.evidence_status || 'SIMULATED')}
        </div>
        <div>
          <div class="v66-row" style="justify-content:space-between;font-size:12.5px;margin-bottom:4px">
            <span>${t('Suitability fit', 'ភាពសមស្រប')}</span>
            <strong>${Number(r.suitability_score || 0).toFixed(1)} / 100</strong>
          </div>
          <div class="v66-score-bar"><span style="width:${Math.min(100, Math.max(0, r.suitability_score || 0))}%"></span></div>
        </div>
        <div class="v66-fin-strip">
          <div><small>${t('Required capital', 'ទុនត្រូវការ')}</small><strong>${money(f.total_required)}</strong></div>
          <div><small>${t('Remaining budget', 'ប្រាក់សល់')}</small><strong>${money(f.remaining_available_budget)}</strong></div>
          <div><small>${t('Startup cost', 'ចំណាយចាប់ផ្តើម')}</small><strong>${money(f.startup_cost)}</strong></div>
          <div><small>${t('Working capital', 'ទុនបង្វិល')}</small><strong>${money(f.working_capital)}</strong></div>
        </div>
        <div class="v66-row">
          <span class="v66-badge info">${t('Evidence', 'ទិន្នន័យ')} ${cov}%</span>
          ${statusBadge(conf)}
          ${r.recorded_competition_osm !== null && r.recorded_competition_osm !== undefined ? `<span class="v66-badge muted">OSM: ${r.recorded_competition_osm}</span>` : ''}
        </div>
        ${showFeedback ? `<div class="v66-row">
          <button type="button" class="v66-btn sm primary" data-v66="create-plan|${e(r.business_id)}|${e(r.business_name)}">${t('Create Business Plan', 'បង្កើតផែនការអាជីវកម្ម')}</button>
          <button type="button" class="v66-btn sm" data-v66="fb|save|${e(r.business_id)}">★ ${t('Save', 'រក្សាទុក')}</button>
          <a class="v66-btn sm" href="#compare-businesses">${t('Compare', 'ប្រៀបធៀប')}</a>
          <a class="v66-btn sm" href="#simulator66">${t('Simulate', 'គណនា')}</a>
          <a class="v66-btn sm" href="#supply">${t('Find Suppliers', 'អ្នកផ្គត់ផ្គង់')}</a>
          <a class="v66-btn sm" href="#evidence66">${t('View Evidence', 'ភស្តុតាង')}</a>
        </div>` : `<div class="v66-row">
          <button type="button" class="v66-btn sm primary" data-v66="create-plan|${e(r.business_id)}|${e(r.business_name)}">${t('Create Business Plan', 'បង្កើតផែនការអាជីវកម្ម')}</button>
          <a class="v66-btn sm" href="#simulator66">${t('Simulate', 'គណនា')}</a>
          <a class="v66-btn sm" href="#supply">${t('Find Suppliers', 'អ្នកផ្គត់ផ្គង់')}</a>
        </div>`}
        <details>
          <summary>${t('Factor breakdown & sources', 'ការបំបែកកត្តា និងប្រភព')}</summary>
          <div style="margin-top:8px;font-size:12.5px">
            ${contribs.map(([k, v]) => `<div style="display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid #f1f5f9">
              <span>${e(k.replaceAll('_', ' '))}</span>
              <strong>${v.available ? `${v.contribution_points} pts (w=${v.weight}%)` : t('Unavailable', 'គ្មានទិន្នន័យ')}</strong>
            </div>`).join('')}
            <p style="margin-top:8px;color:#526071">${e((r.citations || []).join(' · '))}</p>
          </div>
        </details>
      </article>`
    }).join('')}</div>`
  }

  async function renderDashboard() {
    const [st, cov, d73] = await Promise.all([
      api('system/status'),
      api('datasets/coverage'),
      api('diagnostics', null, 'GET', false, '/api/v7_3/').catch(() => null),
    ])
    const appVer = d73?.version || st.application_version || '7.3.1'
    const fin = cov.financial
    const cls = cov.classification
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div>
          <h1>${t(`SmartRobor AI v${appVer} — Business Intelligence`, `SmartRobor AI v${appVer} — ព័ត៌មានអាជីវកម្មឆ្លាតវៃ`)}</h1>
          <p>${t('V7.3 AI Assistant & 15-factor screening · V7.1 Business Planning · V6.6 Research Modules.', 'ជំនួយការ AI និងការវិភាគ ១៥ កត្តា V7.3 · ផែនការអាជីវកម្ម V7.1 · ម៉ូឌុលស្រាវជ្រាវ V6.6។')}</p>
        </div>
        <div class="v66-row">
          ${statusBadge('Operational')}
          <a class="v66-btn primary" href="#assistant66">${t('Open AI Assistant', 'បើកជំនួយការ AI')} →</a>
        </div>
      </div>
      <div class="v66-kpis">
        <div class="v66-kpi"><small>${t('MoC Registered Companies', 'ក្រុមហ៊ុនចុះបញ្ជី MoC')}</small><strong>${(st.database.counts.moc_companies || 0).toLocaleString()}</strong><span class="sub">${t('No GPS coordinates', 'គ្មានកូអរដោនេ GPS')}</span></div>
        <div class="v66-kpi"><small>${t('OSM Mapped Businesses', 'អាជីវកម្មលើផែនទី OSM')}</small><strong>${(st.database.counts.osm_mapped || 0).toLocaleString()}</strong><span class="sub">${t('Separate mapped layer', 'បង្ហាញដាច់ដោយឡែក')}</span></div>
        <div class="v66-kpi"><small>${t('Activity Classification', 'ចំណាត់ថ្នាក់សកម្មភាព')}</small><strong>${cls.after_v6_6.deterministic_record_pct}%</strong><span class="sub">${t('Up from', 'កើនពី')} ${cls.before_v6_5.suggested_record_pct}% (V6.5)</span></div>
        <div class="v66-kpi"><small>${t('Financial Templates', 'គំរូហិរញ្ញវត្ថុ')}</small><strong>${fin.simulated_startup_templates} / ${fin.total_taxonomy_categories}</strong><span class="sub">${fin.categories_without_startup_costs} ${t('via user builder', 'ប្រើកម្មវិធីសន្មត')}</span></div>
        <div class="v66-kpi"><small>${t('ISBS Operating Interviews', 'សម្ភាសន៍ ISBS')}</small><strong>${fin.isbs_interviews_with_monetary_amounts.toLocaleString()}</strong><span class="sub">${t('4 cities · existing firms', '៤ ក្រុង · អាជីវកម្មកំពុងដំណើរការ')}</span></div>
        <div class="v66-kpi"><small>${t('Local LLM (Ollama)', 'ម៉ូដែល LLM ក្នុងម៉ាស៊ីន')}</small><strong>${e(st.ollama.active_llm || 'Offline')}</strong><span class="sub">${st.ollama.status}</span></div>
      </div>
      <div class="v66-grid-2">
        <section class="v66-card">
          <h2>${t('Activity Classification Progress (120,009 records)', 'វឌ្ឍនភាពចំណាត់ថ្នាក់សកម្មភាព')}</h2>
          <div class="v66-chart-box"><canvas id="v66-dash-cls"></canvas></div>
        </section>
        <section class="v66-card">
          <h2>${t('Quick Actions', 'សកម្មភាពរហ័ស')}</h2>
          <p style="color:#526071;font-size:13px;margin-bottom:12px">${t('Explore recommendations, validate financial scenarios, or inspect system health.', 'ស្វែងរកអនុសាសន៍ ផ្ទៀងផ្ទាត់ហិរញ្ញវត្ថុ ឬពិនិត្យស្ថានភាពប្រព័ន្ធ។')}</p>
          <div class="v66-row">
            <a class="v66-btn primary" href="#assistant66">${t('AI Business Assistant', 'ជំនួយការ AI')}</a>
            <a class="v66-btn" href="#recommend66">${t('Multi-Factor Recommendations', 'អនុសាសន៍ពហុកត្តា')}</a>
            <a class="v66-btn" href="#simulator66">${t('115-Category Simulator', 'គំរូហិរញ្ញវត្ថុ ១១៥ ប្រភេទ')}</a>
            <a class="v66-btn" href="#categories66">${t('Activity Classification Review', 'ពិនិត្យចំណាត់ថ្នាក់')}</a>
            <a class="v66-btn" href="#status66">${t('System Diagnostics', 'ស្ថានភាពប្រព័ន្ធ')}</a>
          </div>
          <div class="v66-notice" style="margin-top:14px">
            <strong>${t('Research transparency:', 'តម្លាភាពស្រាវជ្រាវ៖')}</strong>
            ${t('Startup profitability prediction remains intentionally disabled. Costs are simulated USD templates or user assumptions. Suitability scores are not probabilities of success.', 'ការព្យាករណ៍ប្រាក់ចំណេញអាជីវកម្មថ្មីនៅតែបិទដោយចេតនា។ ចំណាយជាគំរូសន្មត ឬការសន្មតរបស់អ្នកប្រើប្រាស់។')}
          </div>
        </section>
      </div>
    </div>`
    destroyCharts()
    const bs = cls.after_v6_6.by_status
    charts.push(new Chart($('#v66-dash-cls'), {
      type: 'bar',
      data: {
        labels: Object.keys(bs),
        datasets: [{
          label: 'Records',
          data: Object.values(bs).map(x => x.records),
          backgroundColor: ['#059669', '#0f766e', '#14b8a6', '#f59e0b', '#6366f1', '#94a3b8'],
          borderRadius: 6,
        }],
      },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
    }))
  }

  async function renderAssistant() {
    const [prof, conv] = await Promise.all([
      api('profile', null, 'GET', false, '/api/v6/'),
      api('conversations/active', null, 'GET', false, '/api/v6/'),
    ])
    const p = prof.profile || {}
    const hist = conv.history || []
    const lastRecs = lastChatResult?.recommendations || conv.last || []
    const avail = p.investment_budget != null ? Math.max(0, Number(p.investment_budget) - Number(p.emergency_reserve || 0)) : null

    const chips = [
      'សូមណែនាំអាជីវកម្មចំនួន ៣ នៅបាត់ដំបង មានលុយ ៥០០០ ដុល្លារ ទុកបម្រុង ១០០០ ដុល្លារ',
      'ខ្ញុំមានផ្ទះស្រាប់ ហើយអាចធ្វើបានតែពេលល្ងាច',
      'ហេតុអ្វីបានជាអ្នកណែនាំមុខរបរនេះ?',
      'មួយណាមានហានិភ័យតិចជាង?',
      'What happens if sales decrease by 20%?',
      'What if my rent increases by $100?',
      'Compare number 1 and 3',
    ]

    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div>
          <h1>${t('AI Business Assistant', 'ជំនួយការអាជីវកម្ម AI')}</h1>
          <p>${t('Ask naturally in Khmer or English. Numbers are always computed deterministically.', 'សួរជាភាសាខ្មែរ ឬអង់គ្លេស។ ការគណនាហិរញ្ញវត្ថុទាំងអស់មានភាពជាក់លាក់។')}</p>
        </div>
        <div class="v66-row">
          <button type="button" class="v66-btn sm" data-v66="toggle-hist">${t('Toggle History', 'បង្ហាញ/លាក់ប្រវត្តិ')}</button>
          <button type="button" class="v66-btn primary sm" data-v66="new-chat">+ ${t('New Conversation', 'សន្ទនាថ្មី')}</button>
        </div>
      </div>

      <div class="v66-profile-strip">
        <div><small>${t('Estimated Capital', 'ដើមទុនសរុប')}</small><strong>${money(p.investment_budget, p.currency || 'USD')}</strong></div>
        <div><small>${t('Protected Reserve', 'ប្រាក់បម្រុង')}</small><strong>${money(p.emergency_reserve ?? 0, p.currency || 'USD')}</strong></div>
        <div><small>${t('Remaining Budget', 'ទុនប្រើប្រាស់បាន')}</small><strong>${money(avail, p.currency || 'USD')}</strong></div>
        <div><small>${t('Province', 'ខេត្ត / រាជធានី')}</small><strong>${e(p.province || '—')}</strong></div>
        <div><small>${t('Profile Completeness', 'ភាពពេញលេញ')}</small><strong>${prof.completeness || 0}%</strong></div>
      </div>

      <div class="v66-chat-shell ${historyCollapsed ? 'history-collapsed' : ''}">
        <aside class="v66-history-pane">
          <div class="v66-row" style="justify-content:space-between">
            <strong>${t('Conversation History', 'ប្រវត្តិសន្ទនា')}</strong>
            <span class="v66-badge muted">${hist.length}</span>
          </div>
          ${hist.length ? hist.slice().reverse().map((h, i) => `<details>
            <summary style="font-size:12.5px;cursor:pointer">${e(String(h.question || '').slice(0, 48))}</summary>
            <p style="font-size:12px;color:#526071;margin-top:4px;white-space:pre-wrap">${e(String(h.answer || '').slice(0, 220))}</p>
          </details>`).join('') : `<p style="font-size:12.5px;color:#64748b">${t('No previous turns yet.', 'មិនទាន់មានប្រវត្តិសន្ទនា។')}</p>`}
          <a class="v66-btn sm" href="#profile6">${t('Edit Full Profile', 'កែព័ត៌មានផ្ទាល់ខ្លួន')} →</a>
        </aside>

        <section class="v66-chat-main">
          <div class="v66-chat-toolbar">
            <div class="v66-row">
              <label style="display:flex;align-items:center;gap:6px;font-size:12.5px;border:none;padding:0">
                <input type="checkbox" id="v66-use-llm"> ${t('Use local Qwen3 4B polish (when online)', 'ប្រើ Qwen3 4B ក្នុងម៉ាស៊ីន')}
              </label>
            </div>
            <div class="v66-row">
              <button type="button" class="v66-btn sm" data-v66="edit-last">${t('Edit Previous', 'កែសំណួរមុន')}</button>
              <button type="button" class="v66-btn sm" data-v66="regen">${t('Regenerate', 'បង្កើតឡើងវិញ')}</button>
              <button type="button" class="v66-btn sm" data-v66="copy-last">${t('Copy', 'ចម្លង')}</button>
              <button type="button" class="v66-btn sm" data-v66="forget-fin">${t('Clear Finances', 'លុបហិរញ្ញវត្ថុ')}</button>
            </div>
          </div>

          <div class="v66-messages" id="v66-messages">
            ${hist.length ? hist.slice(-6).map(h => `
              <div class="v66-msg user">
                <div class="v66-avatar user">You</div>
                <div class="v66-bubble">${e(h.question)}</div>
              </div>
              <div class="v66-msg ai">
                <div class="v66-avatar ai">AI</div>
                <div style="flex:1;min-width:0">
                  <div class="v66-bubble">${e(h.answer)}</div>
                  <div class="v66-msg-meta">
                    ${statusBadge(h.generation_mode === 'llm' ? 'Operational' : 'Simulated')}
                    <span>${t('Provider:', 'ប្រភព៖')} ${e(h.provider || 'deterministic')}${h.model ? ` (${e(h.model)})` : ''}</span>
                  </div>
                </div>
              </div>
            `).join('') : `<div class="v66-msg ai">
              <div class="v66-avatar ai">AI</div>
              <div class="v66-bubble">${t('Hello! Tell me your budget, emergency reserve, province, skills, or preferred business count (e.g., Top 3 or Top 5). I will screen options transparently using deterministic math.', 'សួស្តី! សូមប្រាប់ខ្ញុំអំពីដើមទុន ប្រាក់បម្រុង ខេត្ត ជំនាញ ឬចំនួនអាជីវកម្មដែលអ្នកចង់បាន (ឧ. ចំនួន ៣ ឬ ៥)។ ខ្ញុំនឹងវិភាគជូនដោយមានភាពជាក់លាក់ និងតម្លាភាព។')}</div>
            </div>`}
            <div id="v66-typing" aria-live="polite" style="font-size:13px;color:#0f766e;white-space:pre-wrap"></div>
          </div>

          <div class="v66-chips">
            ${chips.map(c => `<button type="button" class="v66-chip" data-v66="chip|${e(c)}">${e(c)}</button>`).join('')}
          </div>

          <form class="v66-composer" id="v66-chat-form">
            <div id="v66-chat-err"></div>
            <div class="v66-composer-row">
              <textarea id="v66-input" required maxlength="2500" aria-label="Message" placeholder="${t('Ask in Khmer or English… (e.g. សូមណែនាំអាជីវកម្មចំនួន ៣ នៅបាត់ដំបង មានលុយ ៥០០០ ដុល្លារ)', 'សួរជាភាសាខ្មែរ ឬអង់គ្លេស…')}"></textarea>
              <button type="submit" class="v66-btn primary">${t('Send', 'ផ្ញើ')}</button>
              <button type="button" class="v66-btn" data-v66="stop-chat">${t('Stop', 'ឈប់')}</button>
            </div>
          </form>
        </section>
      </div>

      ${lastRecs.length ? `<section class="v66-card">
        <div class="v66-row" style="justify-content:space-between">
          <h2>${t('Recommended Options', 'ជម្រើសអាជីវកម្មដែលបានណែនាំ')} (${lastRecs.length})</h2>
          <span class="v66-badge sim">${t('Simulated USD templates · Not a success probability', 'គំរូសន្មតជាដុល្លារ · មិនមែនជាប្រូបាប៊ីលីតេជោគជ័យ')}</span>
        </div>
        ${renderRecCards(lastRecs, true)}
      </section>` : ''}

      ${lastChatResult?.self_check ? `<div class="v66-row" style="margin-top:6px;font-size:12px;color:#526071">
        ${statusBadge(lastChatResult.self_check.passed ? 'Operational' : 'Degraded')}
        <span>${t('Self-Check:', 'ត្រួតពិនិត្យដោយខ្លួនឯង៖')} ${e(lastChatResult.self_check.status)}</span>
        ${lastChatResult.llm_latency_ms ? `<span>· LLM ${e(lastChatResult.llm_latency_ms)} ms</span>` : ''}
        ${lastChatResult.fallback_reason ? `<span>· ${t('Fallback:', 'មូលហេតុជំនួស៖')} ${e(lastChatResult.fallback_reason)}</span>` : ''}
      </div>` : ''}
      ${lastChatResult?.sources?.length ? `<details class="v66-card">
        <summary><strong>${t('Supporting Sources', 'ប្រភពគាំទ្រ')} (${lastChatResult.sources.length})</strong></summary>
        <div style="margin-top:10px;display:flex;flex-direction:column;gap:8px">
          ${lastChatResult.sources.map(s => `<div style="padding:8px 10px;background:#f8fafc;border-radius:8px;font-size:12.5px">
            <div>${e(s.text)}</div>
            <small style="color:#64748b">${e(s.source_name || s.source_label)} · ${e(s.evidence_status)} · score ${e(s.score)}</small>
          </div>`).join('')}
        </div>
      </details>` : ''}
    </div>`
  }

  async function renderRecommendations() {
    const prof = await api('profile', null, 'GET', false, '/api/v6/')
    const p = prof.profile || {}
    const provinces = (await api('provinces', null, 'GET', false, '/')).provinces || []
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div>
          <h1>${t('Business Recommendations (V7.3 15-Factor)', 'អនុសាសន៍អាជីវកម្ម (១៥ កត្តា V7.3)')}</h1>
          <p>${t('Powered by /api/v7_3/recommend — separates hard constraints, 15 personalized factors, sector diversity, evidence coverage, and risks.', 'ដំណើរការដោយ /api/v7_3/recommend — ញែកលក្ខខណ្ឌចាំបាច់ កត្តា ១៥ ភាពចម្រុះវិស័យ ទិន្នន័យគ្របដណ្តប់ និងហានិភ័យ។')}</p>
        </div>
      </div>
      <form class="v66-card" id="v66-rec-form">
        <div class="v66-form-grid">
          <label>${t('Investment Budget (USD)', 'ដើមទុនវិនិយោគ (USD)')}<input name="investment_budget" type="number" step="any" required value="${e(p.investment_budget ?? 5000)}"></label>
          <label>${t('Emergency Reserve (USD)', 'ប្រាក់បម្រុង (USD)')}<input name="emergency_reserve" type="number" step="any" required value="${e(p.emergency_reserve ?? 1000)}"></label>
          <label>${t('Province', 'ខេត្ត / រាជធានី')}<select name="province">${provinces.map(pr => `<option value="${e(pr)}" ${pr === (p.province || 'Battambang') ? 'selected' : ''}>${e(pr)}</option>`).join('')}</select></label>
          <label>${t('Count (Top N)', 'ចំនួនលទ្ធផល')}<select name="top_n">${[1, 2, 3, 5, 10].map(n => `<option value="${n}" ${n === 3 ? 'selected' : ''}>Top ${n}</option>`).join('')}</select></label>
          <label>${t('Premises', 'ទីតាំង')}<select name="premises"><option value="">—</option><option value="rent" ${p.premises === 'rent' ? 'selected' : ''}>Rent</option><option value="own" ${p.premises === 'own' ? 'selected' : ''}>Own</option></select></label>
          <label>${t('Skills (comma-separated)', 'ជំនាញ')}<input name="skills" value="${e((p.skills || []).join(', '))}" placeholder="barista, cooking, it"></label>
          <label>${t('Hours / Week', 'ម៉ោងក្នុងមួយសប្ដាហ៍')}<input name="hours_per_week" type="number" min="0" max="168" value="${e(p.hours_per_week ?? '')}"></label>
          <label>${t('Excluded Categories', 'ប្រភេទដែលមិនចង់')}<input name="excluded_categories" value="${e((p.excluded_categories || []).join(', '))}" placeholder="food, bar"></label>
        </div>
        <div class="v66-row">
          <button type="submit" class="v66-btn primary">${t('Run V7.3 15-Factor Ranking', 'ដំណើរការវិភាគ V7.3')}</button>
        </div>
      </form>
      <div id="v66-rec-out"></div>
    </div>`
    await runRecForm($('#v66-rec-form'))
  }

  async function runRecForm(form) {
    const fd = Object.fromEntries(new FormData(form))
    const out = $('#v66-rec-out')
    try {
      const profile = {
        investment_budget: fd.investment_budget,
        emergency_reserve: fd.emergency_reserve,
        currency: 'USD',
        province: fd.province,
        skills: fd.skills ? fd.skills.split(',').map(x => x.trim()).filter(Boolean) : [],
        excluded_categories: fd.excluded_categories ? fd.excluded_categories.split(',').map(x => x.trim()).filter(Boolean) : [],
      }
      if (fd.premises) profile.premises = fd.premises
      if (fd.hours_per_week) profile.hours_per_week = Number(fd.hours_per_week)
      const res = await api('recommend', { profile, top_n: Number(fd.top_n) }, 'POST', false, '/api/v7_3/')
      out.innerHTML = `${res.limitation_note ? `<div class="v66-notice">${e(res.limitation_note)}</div>` : ''}
        ${renderRecCards(res.recommendations, false)}
        ${res.matching_discoverable_categories?.length ? `<section class="v66-card" style="margin-top:14px">
          <h3>${t('Matching Categories Without Pre-Built Cost Templates', 'ប្រភេទអាជីវកម្មដែលគ្មានគំរូថ្លៃដើមស្រាប់')}</h3>
          <div class="v66-row" style="margin-top:8px">${res.matching_discoverable_categories.map(d => `<span class="v66-badge info">${e(d.business_name)} · ${t('Use Simulator', 'ប្រើកម្មវិធីសន្មត')}</span>`).join('')}</div>
        </section>` : ''}`
    } catch (err) {
      out.innerHTML = `<div class="v66-error">${e(err.message)}</div>`
    }
  }

  async function renderFinanceCoverage() {
    const fin = await api('financial/coverage')
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div>
          <h1>${t('Financial Evidence & Coverage Dashboard', 'ផ្ទាំងគ្របដណ្តប់ទិន្នន័យហិរញ្ញវត្ថុ')}</h1>
          <p>${t('Strict separation between observed historical operating data, simulated startup templates, and user-defined assumptions.', 'ញែកដាច់ទិន្នន័យសង្កេតប្រតិបត្តិការ គំរូសន្មត និងការសន្មតរបស់អ្នកប្រើប្រាស់។')}</p>
        </div>
        <a class="v66-btn primary" href="#simulator66">${t('Open 115-Category Simulator', 'បើកកម្មវិធីគណនា ១១៥ ប្រភេទ')} →</a>
      </div>
      <div class="v66-kpis">
        <div class="v66-kpi"><small>ISBS Interviews (Monetary)</small><strong>${fin.isbs_interviews_with_monetary_amounts.toLocaleString()}</strong><span class="sub">of ${fin.isbs_total_interviews.toLocaleString()} existing firms</span></div>
        <div class="v66-kpi"><small>Verified Startup Templates</small><strong>${fin.verified_startup_templates}</strong><span class="sub">Requires field survey</span></div>
        <div class="v66-kpi"><small>Simulated USD Templates</small><strong>${fin.simulated_startup_templates}</strong><span class="sub">Illustrative only</span></div>
        <div class="v66-kpi"><small>Missing Startup Costs</small><strong>${fin.categories_without_startup_costs}</strong><span class="sub">Supported via Assumption Builder</span></div>
      </div>
      <section class="v66-card">
        <h2>${t('ISBS 2024 Field Availability (Existing Enterprises Only)', 'ភាពមានទិន្នន័យ ISBS 2024')}</h2>
        <div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Field</th><th>Available</th><th>Missing</th><th>Coverage %</th><th>Evidence Type</th></tr></thead><tbody>
          ${fin.field_availability.map(r => `<tr><td>${e(r.field)}</td><td>${r.available_rows}</td><td>${r.missing_rows}</td><td>${r.coverage_pct}%</td><td>${statusBadge(r.evidence_type === 'OBSERVED_OPERATING' ? 'Operational' : 'Unavailable')}</td></tr>`).join('')}
        </tbody></table></div>
      </section>
      <section class="v66-card">
        <h2>${t('Cross-City Monetary Scale Verification (Unscaled Raw KHR)', 'ការពិនិត្យមាត្រដ្ឋានប្រាក់តាមក្រុង')}</h2>
        <div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>City</th><th>Interviews</th><th>Revenue Rows</th><th>Median Monthly Revenue</th><th>Median Salary</th><th>Note</th></tr></thead><tbody>
          ${fin.city_scale_check.map(c => `<tr><td>${e(c.city)}</td><td>${c.interviews}</td><td>${c.revenue_rows}</td><td>${c.median_monthly_revenue_raw ?? '—'}</td><td>${c.median_monthly_salary_raw ?? '—'}</td><td style="font-size:12px;color:#526071">${e(c.scale_warning)}</td></tr>`).join('')}
        </tbody></table></div>
      </section>
    </div>`
  }

  async function renderSimulator() {
    const cats = (await api('categories?size=200', null, 'GET', false, '/api/v6_5/')).items || []
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div>
          <h1>${t('Interactive Financial Assumption Builder (All 115 Categories)', 'កម្មវិធីគណនាហិរញ្ញវត្ថុសម្រាប់ ១១៥ ប្រភេទអាជីវកម្ម')}</h1>
          <p>${t('Build deterministic 12-month & seasonal cash-flow scenarios for any business — including the 103 categories without pre-built cost templates.', 'គណនាលំហូរសាច់ប្រាក់ ១២ ខែសម្រាប់អាជីវកម្មណាមួយ ដោយផ្អែកលើការសន្មតរបស់អ្នក។')}</p>
        </div>
      </div>
      <form class="v66-card" id="v66-sim-form">
        <div class="v66-form-grid">
          <label>Business Category<input name="business_name" required list="v66-catlist" value="Computer & IT Repair Service"><datalist id="v66-catlist">${cats.map(c => `<option value="${e(c.name)}">`).join('')}</datalist></label>
          <label>Currency<select name="currency"><option value="USD">USD</option><option value="KHR">KHR</option></select></label>
          <label>Premises<select name="premises"><option value="rent">Rent</option><option value="own">Own (Rent = 0)</option></select></label>
          <label>Investment Budget<input name="investment_budget" type="number" step="any" required value="3000"></label>
          <label>Emergency Reserve<input name="emergency_reserve" type="number" step="any" required value="500"></label>
          <label>Equipment Cost<input name="equipment" type="number" step="any" required value="800"></label>
          <label>Starting Inventory<input name="inventory" type="number" step="any" required value="300"></label>
          <label>Setup Costs<input name="setup" type="number" step="any" required value="200"></label>
          <label>Monthly Rent<input name="rent" type="number" step="any" required value="150"></label>
          <label>Employee Salaries<input name="salary" type="number" step="any" required value="0"></label>
          <label>Electricity & Utilities<input name="electricity" type="number" step="any" required value="40"></label>
          <label>Marketing Costs<input name="marketing" type="number" step="any" required value="30"></label>
          <label>Selling Price / Sale<input name="selling_price" type="number" step="any" required value="15"></label>
          <label>Variable Cost / Sale<input name="variable_cost_per_sale" type="number" step="any" required value="4"></label>
          <label>Daily Customers<input name="daily_customers" type="number" min="0" required value="4"></label>
          <label>Operating Days / Month<input name="operating_days" type="number" min="1" max="31" required value="24"></label>
          <label>Working Capital Months<input name="working_capital_months" type="number" min="0" max="60" required value="3"></label>
        </div>
        <button type="submit" class="v66-btn primary">${t('Calculate Deterministic Scenarios', 'គណនាហិរញ្ញវត្ថុ')}</button>
      </form>
      <div id="v66-sim-out"></div>
    </div>`
  }

  async function renderCategories() {
    const cov = await api('categories/classification/coverage')
    const list = await api(`categories/classification?page=${clsPage}&size=15`)
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div>
          <h1>${t('Business Activity Classification & Researcher Review', 'ចំណាត់ថ្នាក់សកម្មភាពអាជីវកម្ម និងការពិនិត្យ')}</h1>
          <p>${t('Hierarchical CSIC/ISIC + Khmer/English normalized rules + multilingual semantic candidates (never auto-accepted).', 'ចំណាត់ថ្នាក់តាមលំដាប់ថ្នាក់ CSIC/ISIC និងការផ្ទៀងផ្ទាត់ដោយអ្នកស្រាវជ្រាវ។')}</p>
        </div>
      </div>
      <div class="v66-kpis">
        <div class="v66-kpi"><small>Before V6.5 (Records)</small><strong>${cov.before_v6_5.suggested_record_pct}%</strong><span class="sub">${cov.before_v6_5.suggested_codes} / ${cov.total_distinct_codes} codes</span></div>
        <div class="v66-kpi"><small>After V6.6 Deterministic</small><strong>${cov.after_v6_6.deterministic_record_pct}%</strong><span class="sub">${cov.after_v6_6.deterministic_mapped_codes} / ${cov.total_distinct_codes} codes</span></div>
        <div class="v66-kpi"><small>Pending Human Review</small><strong>${cov.after_v6_6.pending_review_codes}</strong><span class="sub">${cov.after_v6_6.pending_review_records.toLocaleString()} records</span></div>
        <div class="v66-kpi"><small>Researcher Verified</small><strong>${cov.after_v6_6.verified_codes}</strong><span class="sub">Original MoC rows preserved</span></div>
      </div>
      <section class="v66-card">
        <form id="v66-cls-filter" class="v66-row" style="margin-bottom:12px">
          <input name="q" placeholder="${t('Search code, description, sector…', 'ស្វែងរកកូដ ឬការពិពណ៌នា…')}" style="flex:1;min-width:180px">
          <select name="status"><option value="">All statuses</option>${list.statuses.map(s => `<option value="${e(s)}">${e(s)}</option>`).join('')}</select>
          <button type="submit" class="v66-btn primary">${t('Filter', 'ត្រង')}</button>
        </form>
        <details style="margin-bottom:12px">
          <summary>${t('Researcher authorization (for approve/reject/correct)', 'ការអនុញ្ញាតអ្នកស្រាវជ្រាវ')}</summary>
          <div class="v66-row" style="margin-top:8px">
            <input type="password" id="v66-rtoken" placeholder="SMARTROBOR_RESEARCH_TOKEN">
            <button type="button" class="v66-btn sm primary" data-v66="set-token">Unlock</button>
          </div>
        </details>
        <div id="v66-cls-table">${clsTableHtml(list)}</div>
      </section>
    </div>`
  }

  function clsTableHtml(list) {
    return `<p style="font-size:12.5px;color:#526071;margin-bottom:8px">${list.total} codes · Page ${list.page}</p>
      <div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Code</th><th>Sector</th><th>Example Description</th><th>Records</th><th>Candidate</th><th>Status</th><th>Action</th></tr></thead><tbody>
        ${list.items.map(r => `<tr>
          <td><strong>${e(r.code)}</strong></td>
          <td>${e(r.sector)}</td>
          <td style="max-width:300px">${e(r.example)}</td>
          <td>${Number(r.records).toLocaleString()}</td>
          <td>${e(r.final_category || r.candidate || '—')}</td>
          <td>${statusBadge(r.status)}</td>
          <td><div class="v66-row">
            <button type="button" class="v66-btn sm" data-v66="inspect-code|${e(r.code)}">Inspect</button>
            <button type="button" class="v66-btn sm" data-v66="rev-code|${e(r.code)}|approve|${e(r.candidate || r.sector)}">Approve</button>
            <button type="button" class="v66-btn sm" data-v66="rev-code|${e(r.code)}|reject|">Reject</button>
          </div></td>
        </tr>`).join('')}
      </tbody></table></div>
      <div class="v66-row" style="margin-top:10px">
        ${list.page > 1 ? `<button type="button" class="v66-btn sm" data-v66="cls-page|${list.page - 1}">Previous</button>` : ''}
        ${list.page * list.size < list.total ? `<button type="button" class="v66-btn sm" data-v66="cls-page|${list.page + 1}">Next</button>` : ''}
      </div>`
  }

  async function renderModels() {
    const m = await api('models')
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div>
          <h1>${t('Machine Learning Model Usage Audit', 'សវនកម្មការប្រើប្រាស់ម៉ូដែល ML')}</h1>
          <p>${t('Honest distinction between deterministic rules, live embeddings, research-only models, and disabled predictors.', 'ការញែកដាច់ច្បាស់លាស់រវាងក្បួនជាក់លាក់ ម៉ូដែលកំពុងប្រើ ម៉ូដែលស្រាវជ្រាវ និងម៉ូដែលដែលបានបិទ។')}</p>
        </div>
      </div>
      <div class="v66-kpis">
        <div class="v66-kpi"><small>Total Artifacts Audited</small><strong>${m.summary.total_artifacts}</strong></div>
        <div class="v66-kpi"><small>Live Operational ML</small><strong>${m.summary.live_operational}</strong><span class="sub">E5-small embeddings (RAG)</span></div>
        <div class="v66-kpi"><small>Research Only</small><strong>${m.summary.research_only}</strong><span class="sub">Not used in live API</span></div>
        <div class="v66-kpi"><small>Disabled Predictors</small><strong>${m.summary.disabled}</strong><span class="sub">Profit prediction OFF</span></div>
      </div>
      <section class="v66-card">
        <h2>Local LLM Compatibility (Ollama · GTX 1660 Ti 6 GB VRAM / 15.8 GB RAM)</h2>
        <div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Model</th><th>Parameters</th><th>Disk GB</th><th>Est. VRAM GB</th><th>Installed</th><th>Compatibility</th></tr></thead><tbody>
          ${Object.entries(m.ollama.optional_comparisons || {}).map(([k, v]) => `<tr><td><strong>${e(k)}</strong></td><td>${e(v.parameters)}</td><td>${v.disk_gb}</td><td>${v.est_vram_gb}</td><td>${statusBadge(v.installed ? 'Operational' : 'Unavailable')}</td><td>${e(v.status_note)}</td></tr>`).join('')}
        </tbody></table></div>
      </section>
      <section class="v66-card">
        <h2>Complete Model Usage Matrix</h2>
        <div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Artifact</th><th>Algorithm</th><th>Live?</th><th>Status</th><th>Target / Task</th><th>Notes</th></tr></thead><tbody>
          ${m.models.map(x => `<tr><td style="font-size:12px">${e(x.artifact)}</td><td>${e(x.algorithm)}</td><td>${x.used_in_live_requests ? 'Yes' : 'No'}</td><td>${statusBadge(x.status)}</td><td>${e(x.target_or_task)}</td><td style="font-size:12px;color:#526071">${e(x.notes)}</td></tr>`).join('')}
        </tbody></table></div>
      </section>
    </div>`
  }

  async function renderEvidence() {
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div>
          <h1>${t('Knowledge Base & Audited Evidence Search', 'មូលដ្ឋានចំណេះដឹង និងការស្វែងរកភស្តុតាង')}</h1>
          <p>${t('Hybrid E5 + BM25 search with minimum relevance thresholds and strictly separated MoC vs OSM directory queries.', 'ស្វែងរកភស្តុតាងដោយប្រើ E5 + BM25 និងញែកដាច់បញ្ជី MoC និង OSM។')}</p>
        </div>
      </div>
      <form class="v66-card" id="v66-ev-form">
        <div class="v66-form-grid">
          <label style="grid-column:span 2">Query<input name="query" required placeholder="e.g. ប្រាក់បម្រុង, startup capital, coffee shop, or company name"></label>
          <label>Mode<select name="mode"><option value="reranked">Reranked (Hybrid+Lexical)</option><option value="hybrid">Hybrid</option><option value="bm25">BM25</option><option value="vector">Vector (E5)</option><option value="keyword">Keyword</option></select></label>
          <label>Directory Mode<select name="dir_mode"><option value="">Knowledge Base (RAG)</option><option value="MoC">MoC Companies (No GPS)</option><option value="OSM">OSM Mapped Features</option></select></label>
        </div>
        <button type="submit" class="v66-btn primary">${t('Search Evidence', 'ស្វែងរក')}</button>
      </form>
      <div id="v66-ev-out"></div>
    </div>`
  }

  async function renderSystemStatus() {
    const [st, d73] = await Promise.all([
      api('system/status'),
      api('diagnostics', null, 'GET', false, '/api/v7_3/').catch(() => null),
    ])
    const llm = d73?.llm || {}
    const cat = d73?.catalog_coverage || {}
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header">
        <div>
          <h1>${t('System Status & V7.3 AI Diagnostics', 'ស្ថានភាពប្រព័ន្ធ និងវិភាគ AI V7.3')}</h1>
          <p>${t('Real-time FastAPI, Ollama LLM, RAG, and dataset telemetry. Unavailable or disabled capabilities are reported honestly.', 'ស្ថានភាពជាក់ស្តែងនៃប្រព័ន្ធ។ មុខងារដែលមិនទាន់មាន ឬត្រូវបានបិទ ត្រូវបានបង្ហាញដោយស្មោះត្រង់។')}</p>
        </div>
        <div class="v66-row">
          <span class="v66-badge teal">v${e(d73?.version || st.application_version)}</span>
          <span class="v66-badge muted">${st.diagnostics_latency_ms} ms</span>
          <button type="button" class="v66-btn sm primary" data-v66="warmup-llm">${t('Warm Up Local LLM', 'បើកដំណើរការ LLM')}</button>
        </div>
      </div>
      <div class="v66-kpis">
        <div class="v66-kpi"><small>FastAPI Status</small><strong>${e(d73?.fastapi?.status || st.fastapi_status)}</strong><span class="sub">Engine ${e(d73?.engine || '7.3')}</span></div>
        <div class="v66-kpi"><small>Ollama Local LLM</small><strong>${e(llm.model || st.ollama.active_llm || 'Offline')}</strong><span class="sub">${e(llm.status || st.ollama.status)} · ${e(llm.generation_mode || 'deterministic_fallback')}</span></div>
        <div class="v66-kpi"><small>LLM Latency / Fallback</small><strong>${llm.last_latency_ms != null ? `${llm.last_latency_ms} ms` : `${llm.probe_latency_ms ?? '—'} ms`}</strong><span class="sub">${e(llm.fallback_reason || 'No fallback active')}</span></div>
        <div class="v66-kpi"><small>RAG Knowledge Index</small><strong>${st.rag.knowledge_chunks} chunks</strong><span class="sub">${e(st.rag.status)}</span></div>
        <div class="v66-kpi"><small>Template Coverage</small><strong>${cat.simulated_templates ?? 12} / ${cat.total_categories ?? 115}</strong><span class="sub">${cat.verified_templates ?? 0} verified · ${cat.business_models_supported ?? 10} models</span></div>
        <div class="v66-kpi"><small>Profitability Prediction</small><strong>Disabled</strong><span class="sub">Geographic transfer failed</span></div>
      </div>
      <section class="v66-card">
        <h2>Component Status Matrix</h2>
        <div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Component</th><th>Status</th><th>Details</th></tr></thead><tbody>
          ${st.components.map(c => `<tr><td><strong>${e(c.component)}</strong></td><td>${statusBadge(c.status)}</td><td>${e(c.detail)}</td></tr>`).join('')}
        </tbody></table></div>
      </section>
      <section class="v66-card">
        <h2>Protected Diagnostics</h2>
        ${st.runtime_sensitive ? `<div class="v66-kpis">
          <div class="v66-kpi"><small>Process Memory (RSS)</small><strong>${st.runtime_sensitive.memory_rss_mb ?? '—'} MB</strong></div>
          <div class="v66-kpi"><small>Process PID</small><strong>${st.runtime_sensitive.pid}</strong></div>
          <div class="v66-kpi"><small>Research Token Active</small><strong>${st.runtime_sensitive.research_token_configured ? 'Yes' : 'No'}</strong></div>
        </div>` : `<p style="font-size:13px;color:#526071;margin-bottom:10px">Sensitive runtime metrics (PID, RSS memory, host endpoints) are hidden from ordinary users.</p>
        <div class="v66-row"><input type="password" id="v66-rtoken" placeholder="Enter researcher token"><button type="button" class="v66-btn sm primary" data-v66="set-token">Unlock Diagnostics</button></div>`}
      </section>
    </div>`
  }

  function renderSettings() {
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header"><div><h1>${t('Settings', 'ការកំណត់')}</h1><p>${t('Manage language, profile consent, and researcher authorization.', 'គ្រប់គ្រងភាសា ការយល់ព្រម និងសិទ្ធិអ្នកស្រាវជ្រាវ។')}</p></div></div>
      <div class="v66-grid-2">
        <section class="v66-card">
          <h2>${t('Profile & Privacy', 'ព័ត៌មានផ្ទាល់ខ្លួន និងឯកជនភាព')}</h2>
          <p style="font-size:13px;color:#526071;margin-bottom:12px">Manage your saved profile fields, currency preferences, and opt-in local session memory.</p>
          <a class="v66-btn primary" href="#profile6">${t('Open Profile & Memory Settings', 'បើកការកំណត់ព័ត៌មាន')} →</a>
        </section>
        <section class="v66-card">
          <h2>${t('Researcher Access Token', 'កូដអ្នកស្រាវជ្រាវ')}</h2>
          <p style="font-size:13px;color:#526071;margin-bottom:10px">Stored in memory for this tab only. Required for category mapping approvals, survey review, and sensitive diagnostics.</p>
          <div class="v66-row">
            <input type="password" id="v66-rtoken" placeholder="SMARTROBOR_RESEARCH_TOKEN">
            <button type="button" class="v66-btn primary sm" data-v66="set-token">Save in Tab</button>
            <button type="button" class="v66-btn sm" data-v66="clear-token">Lock</button>
          </div>
        </section>
      </div>
    </div>`
  }

  function renderPrevious() {
    const groups = [
      ['V6.5 Data Intelligence & Survey Lab', [
        ['overview65', 'Dataset Overview'], ['inventory65', 'Dataset Inventory'], ['quality65', 'Data Quality'],
        ['taxonomy65', 'Business Taxonomy'], ['finance65', 'Financial Data (ISBS)'], ['collect65', 'Business Survey'],
        ['responses65', 'Survey Responses'], ['import65', 'Import Dataset'], ['mapping65', 'V6.5 Category Mapping'],
        ['sources65', 'Data Sources'], ['models65', 'V6.5 Model Lab'], ['search65', 'V6.5 Evidence Search'], ['season65', 'Seasonal Cash Flow'],
      ]],
      ['V6 Personalized Advisor & Screening', [
        ['advisor', 'V6 Advisor'], ['fit', 'V6 Personalized Fit'], ['simulation', 'V6 Simulator'], ['explore', 'V6 Categories'],
      ]],
      ['V5 / V5.1 Local Assistant & Reports', [
        ['assistant', 'V5.1 Assistant'], ['knowledge', 'V5 Knowledge Base'], ['reports', 'V5 17-Section Reports'],
      ]],
      ['V2 / V3 / V4 Core Research Engines', [
        ['home', 'V2/V3 Home'], ['recommend', 'V2–V4 Recommendation'], ['financial-analysis', 'V2 Financial Analysis'],
        ['business-cluster', 'Business Clustering'], ['datasets', 'V3 Dataset Intelligence'], ['location-intelligence', 'V3 Location Intelligence'],
        ['model-info', 'V2 Model Info'], ['history', 'Test History'],
      ]],
    ]
    node.innerHTML = `<div class="v66-wrap">
      <div class="v66-header"><div><h1>${t('Previous Versions (V2 – V6.5)', 'កំណែមុនៗ (V2 – V6.5)')}</h1><p>${t('All legacy engines, tools, and research screens remain preserved and accessible here.', 'មុខងារកំណែមុនៗទាំងអស់ត្រូវបានរក្សាទុក និងអាចប្រើប្រាស់បាននៅទីនេះ។')}</p></div></div>
      <div class="v66-grid-2">${groups.map(([g, links]) => `<section class="v66-card">
        <h2>${e(g)}</h2>
        <div class="v66-row">${links.map(([h, lbl]) => `<a class="v66-btn sm" href="#${h}">${e(lbl)}</a>`).join('')}</div>
      </section>`).join('')}</div>
    </div>`
  }

  async function render() {
    destroyCharts()
    node.innerHTML = '<p>Loading…</p>'
    if (page === 'dashboard66') return renderDashboard()
    if (page === 'assistant66') return renderAssistant()
    if (page === 'recommend66') return renderRecommendations()
    if (page === 'finance66') return renderFinanceCoverage()
    if (page === 'simulator66') return renderSimulator()
    if (page === 'categories66') return renderCategories()
    if (page === 'models66') return renderModels()
    if (page === 'evidence66') return renderEvidence()
    if (page === 'status66') return renderSystemStatus()
    if (page === 'settings66') return renderSettings()
    if (page === 'previous66') return renderPrevious()
  }

  node.onclick = async ev => {
    const btn = ev.target.closest('[data-v66]')
    if (!btn) return
    const [act, a, b, c] = btn.dataset.v66.split('|')
    try {
      if (act === 'toggle-hist') { historyCollapsed = !historyCollapsed; $('.v66-chat-shell')?.classList.toggle('history-collapsed', historyCollapsed); return }
      if (act === 'chip') { const ta = $('#v66-input'); if (ta) { ta.value = a; ta.focus() } return }
      if (act === 'stop-chat') { ctrl?.abort(); return }
      if (act === 'new-chat') { await api('chat', { message: 'Start a new conversation' }, 'POST', false, '/api/v7_3/'); lastChatResult = null; await renderAssistant(); return }
      if (act === 'forget-fin') { await api('chat', { message: 'Forget my financial information' }, 'POST', false, '/api/v7_3/'); lastChatResult = null; await renderAssistant(); return }
      if (act === 'edit-last') {
        const conv = await api('conversations/active', null, 'GET', false, '/api/v6/')
        const lastQ = (conv.history || []).at(-1)?.question || ''
        const ta = $('#v66-input')
        if (ta && lastQ) { ta.value = lastQ; ta.focus() }
        return
      }
      if (act === 'warmup-llm') {
        btn.disabled = true
        btn.textContent = t('Warming up…', 'កំពុងបើក…')
        await api('llm/warmup', {}, 'POST', false, '/api/v7_3/')
        await renderSystemStatus()
        return
      }
      if (act === 'copy-last') {
        const conv = await api('conversations/active', null, 'GET', false, '/api/v6/')
        const last = (conv.history || []).at(-1)?.answer || ''
        if (last && navigator.clipboard) await navigator.clipboard.writeText(last)
        return
      }
      if (act === 'regen') {
        const conv = await api('conversations/active', null, 'GET', false, '/api/v6/')
        const lastQ = (conv.history || []).at(-1)?.question
        if (!lastQ) return
        ctrl = new AbortController()
        lastChatResult = await api('chat/stream', { message: lastQ, use_llm: $('#v66-use-llm')?.checked || false }, 'POST', true, '/api/v7_3/')
        await renderAssistant()
        return
      }
      if (act === 'create-plan') {
        const { seedV7WizardFromRecommendation } = await import('./v7.js')
        const prof = await api('profile', null, 'GET', false, '/api/v6/').catch(() => ({ profile: {} }))
        seedV7WizardFromRecommendation({ business_id: a, business_name: b }, prof.profile || {})
        location.hash = 'wizard7'
        return
      }
      if (act === 'fb') {
        await api('feedback', { business_id: b, action: a, research_consent: false }, 'POST', false, '/api/v6/')
        btn.textContent = '✓'
        return
      }
      if (act === 'set-token') {
        researchToken = $('#v66-rtoken')?.value || ''
        await render()
        return
      }
      if (act === 'clear-token') { researchToken = ''; await render(); return }
      if (act === 'cls-page') {
        clsPage = Number(a)
        const list = await api(`categories/classification?page=${clsPage}&size=15`)
        $('#v66-cls-table').innerHTML = clsTableHtml(list)
        return
      }
      if (act === 'inspect-code') {
        const info = await api('categories/classification/' + encodeURIComponent(a))
        const dlg = document.querySelector('#dialog')
        if (dlg) {
          dlg.innerHTML = `<div class="row"><h2>Code ${e(info.code)} (${info.total_records} records)</h2><button type="button" data-do="close">✕</button></div>
            <p style="font-size:13px;color:#526071">${e(info.mapping?.reason || '')}</p>
            <div class="v66-table-wrap"><table class="v66-table"><thead><tr><th>Original MoC Description</th><th>Records</th></tr></thead><tbody>
              ${info.descriptions.map(d => `<tr><td>${e(d.description)}</td><td>${d.records}</td></tr>`).join('')}
            </tbody></table></div>`
          if (!dlg.open) dlg.showModal()
        }
        return
      }
      if (act === 'rev-code') {
        await api('categories/classification/review', { code: a, decision: b, category: c || null })
        const list = await api(`categories/classification?page=${clsPage}&size=15`)
        $('#v66-cls-table').innerHTML = clsTableHtml(list)
        return
      }
    } catch (err) {
      const box = $('#v66-chat-err') || $('#v66-rec-out') || $('#v66-sim-out')
      if (box) box.innerHTML = `<div class="v66-error">${e(err.message)}</div>`
      else alert(err.message)
    }
  }

  node.onsubmit = async ev => {
    ev.preventDefault()
    const id = ev.target.id
    if (id === 'v66-chat-form') {
      const msg = $('#v66-input')?.value.trim()
      if (!msg) return
      $('#v66-chat-err').innerHTML = ''
      $('#v66-typing').textContent = t('Thinking…', 'កំពុងវិភាគ…')
      ctrl = new AbortController()
      try {
        lastChatResult = await api('chat/stream', {
          message: msg,
          language: document.documentElement.lang === 'km' ? 'km' : null,
          use_llm: $('#v66-use-llm')?.checked || false,
        }, 'POST', true, '/api/v7_3/')
        await renderAssistant()
      } catch (err) {
        $('#v66-typing').textContent = ''
        $('#v66-chat-err').innerHTML = `<div class="v66-error">${e(err.name === 'AbortError' ? 'Generation stopped.' : err.message)}</div>`
      }
      return
    }
    if (id === 'v66-rec-form') return runRecForm(ev.target)
    if (id === 'v66-sim-form') {
      const fd = Object.fromEntries(new FormData(ev.target))
      const out = $('#v66-sim-out')
      try {
        const res = await api('financial/simulate', {
          business_name: fd.business_name,
          currency: fd.currency,
          premises: fd.premises,
          investment_budget: fd.investment_budget,
          emergency_reserve: fd.emergency_reserve,
          equipment: fd.equipment,
          inventory: fd.inventory,
          setup: fd.setup,
          rent: fd.rent,
          salary: fd.salary,
          electricity: fd.electricity,
          marketing: fd.marketing,
          selling_price: fd.selling_price,
          variable_cost_per_sale: fd.variable_cost_per_sale,
          daily_customers: Number(fd.daily_customers),
          operating_days: Number(fd.operating_days),
          working_capital_months: Number(fd.working_capital_months),
        })
        const b = res.scenarios.base
        out.innerHTML = `<div class="v66-notice" style="margin-bottom:12px">${e(t(res.evidence_notice, res.evidence_notice_km))}</div>
          <div class="v66-kpis" style="margin-bottom:14px">
            <div class="v66-kpi"><small>Total Required</small><strong>${money(res.summary.total_required, res.currency)}</strong></div>
            <div class="v66-kpi"><small>Funding Gap</small><strong>${money(b.funding_gap, res.currency)}</strong></div>
            <div class="v66-kpi"><small>Base Operating Profit/mo</small><strong>${money(b.operating_profit, res.currency)}</strong></div>
            <div class="v66-kpi"><small>Break-Even Units/mo</small><strong>${b.break_even_units ?? '—'}</strong><span class="sub">${b.required_daily_customers ?? '—'} customers/day</span></div>
          </div>
          <section class="v66-card">
            <h3>12-Month Closing Cash Flow (${e(res.currency)})</h3>
            <div class="v66-chart-box"><canvas id="v66-sim-chart"></canvas></div>
          </section>`
        destroyCharts()
        charts.push(new Chart($('#v66-sim-chart'), {
          type: 'line',
          data: {
            labels: Array.from({ length: 12 }, (_, i) => `M${i + 1}`),
            datasets: [
              { label: 'Conservative', data: res.scenarios.conservative.cash_flow_12m, borderColor: '#d97706', tension: 0.2 },
              { label: 'Base', data: res.scenarios.base.cash_flow_12m, borderColor: '#0f766e', tension: 0.2 },
              { label: 'Optimistic', data: res.scenarios.optimistic.cash_flow_12m, borderColor: '#2563eb', tension: 0.2 },
            ],
          },
          options: { maintainAspectRatio: false },
        }))
      } catch (err) {
        out.innerHTML = `<div class="v66-error">${e(err.message)}</div>`
      }
      return
    }
    if (id === 'v66-cls-filter') {
      const fd = Object.fromEntries(new FormData(ev.target))
      clsPage = 1
      const params = new URLSearchParams({ page: '1', size: '15' })
      if (fd.q) params.set('q', fd.q)
      if (fd.status) params.set('status', fd.status)
      const list = await api('categories/classification?' + params.toString())
      $('#v66-cls-table').innerHTML = clsTableHtml(list)
      return
    }
    if (id === 'v66-ev-form') {
      const fd = Object.fromEntries(new FormData(ev.target))
      const out = $('#v66-ev-out')
      try {
        const body = { query: fd.query, mode: fd.mode, k: 8 }
        if (fd.dir_mode) { body.company_name = fd.query; body.directory_source = fd.dir_mode }
        const res = await api('evidence/search', body)
        out.innerHTML = `<section class="v66-card">
          <div class="v66-row" style="justify-content:space-between;margin-bottom:10px">
            <strong>${e(res.provider)} · ${res.returned} hit(s) (${res.latency_ms} ms)</strong>
            <span class="v66-badge teal">MoC & OSM strictly separated</span>
          </div>
          ${res.insufficient_evidence ? `<div class="v66-notice">${e(res.message)}</div>` :
            res.items.map(it => `<article style="padding:10px;border:1px solid #e2e8f0;border-radius:9px;margin-bottom:8px">
              <div style="font-weight:600">${e(it.text || it.name_en || it.name_km || it.id)}</div>
              <small style="color:#526071">${e(it.source_label || it.source)} · ${e(it.evidence_status || '')}${it.province ? ` · ${e(it.province)}` : ''}${it.score != null ? ` · score ${it.score}` : ''}</small>
              ${it.limitation || it.limitations ? `<div style="font-size:12px;color:#64748b;margin-top:3px">${e(it.limitation || it.limitations)}</div>` : ''}
            </article>`).join('')}
        </section>`
      } catch (err) {
        out.innerHTML = `<div class="v66-error">${e(err.message)}</div>`
      }
    }
  }

  await render()
}
