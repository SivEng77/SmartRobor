// Only sample inputs are bundled. Results always come from same-origin FastAPI.
export const samples = {
  "recommend": {
    "province": "Phnom Penh",
    "latitude": 11.5564,
    "longitude": 104.9282,
    "investment_budget": 5000,
    "emergency_reserve": 1000,
    "max_monthly_rent": 300,
    "available_space": 40,
    "preferred_categories": [
      "cafe"
    ],
    "expected_monthly_income": 400
  },
  "financial-analysis": {
    "currency": "USD",
    "investment_budget": 5000,
    "emergency_reserve": 1000,
    "equipment_cost": 1500,
    "initial_inventory": 300,
    "setup_cost": 300,
    "monthly_rent": 250,
    "monthly_salary": 150,
    "monthly_utilities": 60,
    "other_monthly_cost": 100,
    "contribution_margin": 0.55,
    "monthly_revenue": 2000,
    "monthly_cogs": 600,
    "unit_price": 3,
    "tax_and_interest": 40,
    "expected_monthly_income": 400
  },
  "risk-assessment": {
    "currency": "USD",
    "investment_budget": 5000,
    "emergency_reserve": 1000,
    "equipment_cost": 1500,
    "initial_inventory": 300,
    "setup_cost": 300,
    "monthly_rent": 250,
    "monthly_salary": 150,
    "monthly_utilities": 60,
    "other_monthly_cost": 100,
    "contribution_margin": 0.55,
    "monthly_revenue": 2000,
    "monthly_cogs": 600,
    "unit_price": 3,
    "tax_and_interest": 40,
    "expected_monthly_income": 400
  },
  "competition-analysis": {
    "province": "Phnom Penh",
    "latitude": 11.5564,
    "longitude": 104.9282,
    "category": "cafe"
  },
  "location-analysis": {
    "province": "Phnom Penh",
    "latitude": 11.5564,
    "longitude": 104.9282
  },
  "compare-businesses": {
    "province": "Phnom Penh",
    "latitude": 11.5564,
    "longitude": 104.9282,
    "investment_budget": 5000,
    "emergency_reserve": 1000,
    "max_monthly_rent": 300,
    "available_space": 40,
    "preferred_categories": [
      "cafe"
    ],
    "expected_monthly_income": 400,
    "categories_to_compare": [
      "cafe",
      "hotel"
    ]
  },
  "business-cluster": {
    "province": "Phnom Penh",
    "latitude": 11.5564,
    "longitude": 104.9282
  },
  "profitability-prediction": {}
}
samples['locations/resolve'] = {latitude:12.4558, longitude:107.1881, radius_m:5000}
samples['location-intelligence'] = {...samples['competition-analysis']}
samples['v3/recommend']=samples.recommend
samples['v3/compare-businesses']=samples['compare-businesses']
export const endpoints = ['v3/datasets','locations/provinces','locations/provinces/11','health', 'model-info', 'categories', 'provinces', ...Object.keys(samples)]
let bearer = ''
export const directoryAuth=()=>bearer?{Authorization:'Bearer '+bearer}:{}
export function authorize(value) {
  bearer = value.trim()
}
export function method(key) {
  return Object.hasOwn(samples, key.replace(/^v[34]\//,'')) ? 'POST' : 'GET'
}

export async function request(key, body, signal) {
  const route = ['v4/recommend','v4/compare-businesses','v3/recommend','v3/compare-businesses','v3/datasets'].includes(key) ? '/api/'+key : key==='location-intelligence' ? '/api/v3/'+key : endpoints.includes(key) ? '/api/v2/' + key : ['research', 'map'].includes(key) ?
    '/ui-data/' + key : null
  if (!route) throw Error('Unknown endpoint')
  const timer = new AbortController()
  const timeout = setTimeout(() => timer.abort(), 15000)
  const abort = () => timer.abort()
  signal?.addEventListener('abort', abort, {
    once: true
  })
  const start = performance.now()
  const result = {
    key,
    body,
    id: null,
    status: 0,
    data: null
  }
  try {
    const headers = {
      Accept: 'application/json'
    }
    if (bearer) headers.Authorization = 'Bearer ' + bearer
    const options = {
      method: method(key),
      headers,
      signal: timer.signal,
      cache: 'no-store',
      redirect: 'error'
    }
    if (options.method === 'POST') {
      headers['Content-Type'] = 'application/json'
      options.body = JSON.stringify(body)
    }
    const response = await fetch(route, options)
    result.status = response.status
    result.id = response.headers.get('X-Request-ID')
    result.data = await response.json()
    result.ok = response.ok
  } catch {
    result.error = signal?.aborted ? 'cancel' : timer.signal.aborted ? 'timeout' : 'network'
  } finally {
    clearTimeout(timeout)
    signal?.removeEventListener('abort', abort)
  }
  result.ms = +(performance.now() - start).toFixed(1)
  result.date = Date.now()
  return result
}
