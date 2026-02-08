/**
 * Analytics Charts — SVG-based chart components for Market Entry reports.
 *
 * Components:
 *   - SWOTMatrix       4-quadrant grid with items
 *   - PESTELRadar      Hexagonal radar chart for 6 PESTEL dimensions
 *   - FiveForces       Radar chart for Porter's Five Forces
 *   - AttractivenessBar Horizontal bar chart for market attractiveness
 */

import '../styles/AnalyticsCharts.css'

// =========================================================================
// SWOT Matrix (2x2 grid)
// =========================================================================

export function SWOTMatrix({ data }) {
  if (!data || (!data.strengths?.length && !data.weaknesses?.length &&
      !data.opportunities?.length && !data.threats?.length)) return null

  const quadrants = [
    { key: 'strengths', label: 'Strengths', color: '#10b981', bg: 'rgba(16,185,129,0.08)', items: data.strengths || [] },
    { key: 'weaknesses', label: 'Weaknesses', color: '#ef4444', bg: 'rgba(239,68,68,0.08)', items: data.weaknesses || [] },
    { key: 'opportunities', label: 'Opportunities', color: '#3b82f6', bg: 'rgba(59,130,246,0.08)', items: data.opportunities || [] },
    { key: 'threats', label: 'Threats', color: '#f59e0b', bg: 'rgba(245,158,11,0.08)', items: data.threats || [] },
  ]

  return (
    <div className="chart-card">
      <h4 className="chart-title">SWOT Analysis</h4>
      <div className="swot-grid">
        {quadrants.map(q => (
          <div key={q.key} className="swot-quadrant" style={{ '--q-color': q.color, '--q-bg': q.bg }}>
            <div className="swot-quadrant-header">{q.label}</div>
            <ul className="swot-items">
              {q.items.map((item, i) => (
                <li key={i} className="swot-item">
                  <span className="swot-dot" />
                  <span className="swot-text">{typeof item === 'string' ? item : item.point || item.description || JSON.stringify(item)}</span>
                  {item.impact && <span className={`swot-impact swot-impact--${(item.impact || '').toLowerCase()}`}>{item.impact}</span>}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  )
}

// =========================================================================
// PESTEL Radar Chart (hexagonal)
// =========================================================================

export function PESTELRadar({ data }) {
  if (!data) return null
  const dimensions = ['political', 'economic', 'social', 'technological', 'environmental', 'legal']
  const labels = ['Political', 'Economic', 'Social', 'Technological', 'Environmental', 'Legal']
  const values = dimensions.map(d => {
    const val = data[d]
    if (typeof val === 'number') return val
    if (val && typeof val === 'object') return val.score || 0
    return 0
  })
  if (values.every(v => v === 0)) return null

  const cx = 160, cy = 140, maxR = 100
  const n = 6
  const angleStep = (2 * Math.PI) / n

  const getPoint = (index, value) => {
    const angle = (index * angleStep) - Math.PI / 2
    const r = (value / 5) * maxR
    return { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) }
  }

  const gridLevels = [1, 2, 3, 4, 5]
  const dataPoints = values.map((v, i) => getPoint(i, v))
  const polygon = dataPoints.map(p => `${p.x},${p.y}`).join(' ')

  const factors = dimensions.map(d => {
    const val = data[d]
    if (val && typeof val === 'object' && val.factors) return val.factors
    return []
  })

  return (
    <div className="chart-card">
      <h4 className="chart-title">PESTEL Analysis</h4>
      <div className="radar-container">
        <svg width="320" height="300" viewBox="0 0 320 300">
          {/* Grid circles */}
          {gridLevels.map(level => {
            const pts = Array.from({ length: n }, (_, i) => getPoint(i, level))
            return (
              <polygon key={level} points={pts.map(p => `${p.x},${p.y}`).join(' ')}
                fill="none" stroke="var(--svg-line-subtle)" strokeWidth="1" />
            )
          })}
          {/* Axis lines */}
          {Array.from({ length: n }, (_, i) => {
            const end = getPoint(i, 5)
            return <line key={i} x1={cx} y1={cy} x2={end.x} y2={end.y} stroke="var(--svg-line-subtle)" strokeWidth="1" />
          })}
          {/* Data polygon */}
          <polygon points={polygon} fill="rgba(99,102,241,0.15)" stroke="#6366f1" strokeWidth="2" />
          {/* Data points */}
          {dataPoints.map((p, i) => (
            <circle key={i} cx={p.x} cy={p.y} r="5" fill="#6366f1" stroke="var(--color-bg-card)" strokeWidth="2" />
          ))}
          {/* Labels */}
          {labels.map((label, i) => {
            const p = getPoint(i, 6.2)
            return (
              <text key={i} x={p.x} y={p.y} textAnchor="middle" dominantBaseline="middle"
                fill="var(--color-text-secondary)" fontSize="11" fontWeight="600">{label}</text>
            )
          })}
          {/* Score labels */}
          {values.map((v, i) => {
            const p = getPoint(i, v + 0.7)
            return v > 0 ? (
              <text key={`s${i}`} x={p.x} y={p.y} textAnchor="middle" dominantBaseline="middle"
                fill="#6366f1" fontSize="12" fontWeight="700">{v}</text>
            ) : null
          })}
        </svg>
        {/* Factor details below */}
        <div className="pestel-factors">
          {dimensions.map((d, i) => (
            factors[i].length > 0 && (
              <div key={d} className="pestel-factor-group">
                <span className="pestel-factor-label" style={{ color: '#6366f1' }}>{labels[i]} ({values[i]}/5)</span>
                <ul className="pestel-factor-list">
                  {factors[i].slice(0, 3).map((f, j) => <li key={j}>{f}</li>)}
                </ul>
              </div>
            )
          ))}
        </div>
      </div>
    </div>
  )
}

// =========================================================================
// Porter's Five Forces Radar
// =========================================================================

export function FiveForces({ data }) {
  if (!data) return null
  const dimensions = ['competitive_rivalry', 'supplier_power', 'buyer_power', 'threat_of_substitution', 'threat_of_new_entry']
  const labels = ['Rivalry', 'Supplier\nPower', 'Buyer\nPower', 'Substitutes', 'New\nEntrants']
  const values = dimensions.map(d => {
    const val = data[d]
    if (typeof val === 'number') return val
    if (val && typeof val === 'object') return val.score || 0
    return 0
  })
  if (values.every(v => v === 0)) return null

  const cx = 160, cy = 140, maxR = 100
  const n = 5
  const angleStep = (2 * Math.PI) / n

  const getPoint = (index, value) => {
    const angle = (index * angleStep) - Math.PI / 2
    const r = (value / 5) * maxR
    return { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) }
  }

  const gridLevels = [1, 2, 3, 4, 5]
  const dataPoints = values.map((v, i) => getPoint(i, v))
  const polygon = dataPoints.map(p => `${p.x},${p.y}`).join(' ')

  const rationales = dimensions.map(d => {
    const val = data[d]
    return val && typeof val === 'object' ? val.rationale || '' : ''
  })

  return (
    <div className="chart-card">
      <h4 className="chart-title">Porter's Five Forces</h4>
      <div className="radar-container">
        <svg width="320" height="300" viewBox="0 0 320 300">
          {gridLevels.map(level => {
            const pts = Array.from({ length: n }, (_, i) => getPoint(i, level))
            return (
              <polygon key={level} points={pts.map(p => `${p.x},${p.y}`).join(' ')}
                fill="none" stroke="var(--svg-line-subtle)" strokeWidth="1" />
            )
          })}
          {Array.from({ length: n }, (_, i) => {
            const end = getPoint(i, 5)
            return <line key={i} x1={cx} y1={cy} x2={end.x} y2={end.y} stroke="var(--svg-line-subtle)" strokeWidth="1" />
          })}
          <polygon points={polygon} fill="rgba(245,158,11,0.15)" stroke="#f59e0b" strokeWidth="2" />
          {dataPoints.map((p, i) => (
            <circle key={i} cx={p.x} cy={p.y} r="5" fill="#f59e0b" stroke="var(--color-bg-card)" strokeWidth="2" />
          ))}
          {labels.map((label, i) => {
            const p = getPoint(i, 6.2)
            return (
              <text key={i} x={p.x} y={p.y} textAnchor="middle" dominantBaseline="middle"
                fill="var(--color-text-secondary)" fontSize="11" fontWeight="600">
                {label.split('\n').map((line, li) => (
                  <tspan key={li} x={p.x} dy={li === 0 ? 0 : 13}>{line}</tspan>
                ))}
              </text>
            )
          })}
          {values.map((v, i) => {
            const p = getPoint(i, v + 0.7)
            return v > 0 ? (
              <text key={`s${i}`} x={p.x} y={p.y} textAnchor="middle" dominantBaseline="middle"
                fill="#f59e0b" fontSize="12" fontWeight="700">{v}</text>
            ) : null
          })}
        </svg>
        <div className="forces-rationales">
          {dimensions.map((d, i) => (
            rationales[i] && (
              <div key={d} className="force-rationale">
                <span className="force-label">{labels[i].replace('\n', ' ')}</span>
                <span className="force-score">{values[i]}/5</span>
                <p className="force-text">{rationales[i]}</p>
              </div>
            )
          ))}
        </div>
      </div>
    </div>
  )
}

// =========================================================================
// Market Attractiveness Bar Chart
// =========================================================================

export function AttractivenessBar({ data }) {
  if (!data) return null
  const dims = [
    { key: 'market_size', label: 'Market Size', color: '#6366f1' },
    { key: 'growth_rate', label: 'Growth Rate', color: '#10b981' },
    { key: 'profitability', label: 'Profitability', color: '#3b82f6' },
    { key: 'competitive_intensity', label: 'Competitive Intensity', color: '#f59e0b' },
    { key: 'regulatory_ease', label: 'Regulatory Ease', color: '#8b5cf6' },
  ]
  const overall = data.overall || 0
  const hasData = dims.some(d => data[d.key] > 0)
  if (!hasData && !overall) return null

  return (
    <div className="chart-card">
      <h4 className="chart-title">Market Attractiveness</h4>
      {overall > 0 && (
        <div className="attractiveness-overall">
          <span className="attractiveness-overall-score">{overall}</span>
          <span className="attractiveness-overall-label">/ 5 Overall</span>
        </div>
      )}
      <div className="bar-chart">
        {dims.map(d => {
          const val = data[d.key] || 0
          return (
            <div key={d.key} className="bar-row">
              <span className="bar-label">{d.label}</span>
              <div className="bar-track">
                <div className="bar-fill" style={{ width: `${(val / 5) * 100}%`, background: d.color }} />
              </div>
              <span className="bar-value" style={{ color: d.color }}>{val}/5</span>
            </div>
          )
        })}
      </div>
    </div>
  )
}
