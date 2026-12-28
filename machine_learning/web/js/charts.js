import {
  t,
  esc as e,
  fmt,
  icon,
  na
} from './locale.js'
const teal = '#0f9285',
  gold = '#f6b54b',
  blue = '#5284de'
const palette = [teal, gold, blue, '#9771d9', '#55caba', '#e57472']
const plots = new Map()
export function plot(title, labels, values, type = 'bar', series = null) {
  const id = 'plot' + plots.size
  const datasets = series || [{
    data: values
  }]
  if (!datasets.some(s => s.data.some(Number.isFinite))) return '<section><h3>' + e(title) + '</h3>' +
  na() + '</section>'
  plots.set(id, {
    type,
    labels,
    datasets
  })
  return '<section><h3>' + e(title) + '</h3><div class="chart"><canvas id="' + id + '" aria-label="' + e(
    title) + '"></canvas></div></section>'
}
export function renderCharts() {
  for (const [id, {
      type,
      labels,
      datasets
    }] of plots) {
    const el = document.getElementById(id)
    if (!el || el.dataset.ready) continue
    el.dataset.ready = 1
    if (!window.Chart) {
      el.parentElement.innerHTML = labels.map((k, i) => e(k) + ' ' + datasets.map(s => fmt(s.data[i]))
        .join(' / ')).join('<br>')
      continue
    }
    const pie = type === 'doughnut'
    new Chart(el, {
      type,
      data: {
        labels,
        datasets: datasets.map((s, i) => ({
          ...s,
          backgroundColor: pie ? palette : palette[i],
          borderColor: pie ? 'white' : palette[i],
          borderRadius: 5,
          borderWidth: 2,
          tension: .25,
          maxBarThickness: 50
        }))
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: {
          legend: {
            display: pie || datasets.length > 1,
            position: 'bottom',
            labels: {
              usePointStyle: true,
              boxHeight: 7
            }
          }
        },
        scales: pie ? {} : {
          x: {
            grid: {
              display: false
            }
          },
          y: {
            beginAtZero: true,
            ticks: {
              maxTicksLimit: 6
            }
          }
        }
      }
    })
  }
}
export function dispose() {
  document.querySelectorAll('canvas').forEach(el => window.Chart?.getChart(el)?.destroy())
  plots.clear()
}
export function mapView(rows, loc, home = false) {
  if (!rows.length) return '<p>' + t('Map unavailable. Coordinates', 'មិនមានផែនទី') + ' ' + e(loc
    .latitude) + ', ' + e(loc.longitude) + '</p>'
  const x = a => (a - 102) * 59 + 52,
    y = a => (14.8 - a) * 60 + 12
  const shapes = rows.map(r => {
    const path = r.rings.map(ring => 'M' + ring.map(([a, b]) => x(a).toFixed(1) + ',' + y(b).toFixed(
      1)).join('L') + 'Z').join('')
    const color = r.count > 50000 ? '#1b998c' : r.count > 30000 ? '#54bdb0' : r.count > 15000 ?
      '#8ad5c8' : '#b8e8df'
    const caption = t(r.name, r.km) + ' · ' + fmt(r.count)
    return '<path tabindex="0" role="button" aria-label="' + e(caption) + '" data-region="' + e(
        caption) + '" d="' + e(path) + '" fill="' + color + '"><title>' + e(caption) +
      '</title></path>'
  }).join('')
  const a = x(loc.longitude),
    b = y(loc.latitude)
  return `<div class="map"><svg viewBox="0 0 460 305" class="country" aria-label="Cambodia">${shapes}
  <g transform="translate(${a},${b})" pointer-events="none"><circle r="14" fill="#0f766e40"/><circle r="6" fill="#074d48" stroke="white" stroke-width="3"/>
  ${home?'<rect x="12" y="-13" width="114" height="27" rx="7" fill="#103f43"/><text x="69" y="5" text-anchor="middle" fill="white" font-weight="600" font-size="14">'+t('Phnom Penh','ភ្នំពេញ')+'</text>':''}</g></svg>
  <div class="zoom"><button type="button" data-do="zoom-in" aria-label="Zoom in">${icon('plus')}</button><button type="button" data-do="zoom-out" aria-label="Zoom out">${icon('minus')}</button></div>
  <div class="map-hint" aria-live="polite"></div></div>
  <div class="map-foot"><span>${t('Establishments · 2022 census','អង្គភាពសេដ្ឋកិច្ច · ជំរឿន ២០២២')}</span><span class="scale">${t('Low','ទាប')} <i></i> ${t('High','ខ្ពស់')}</span></div>`
}
