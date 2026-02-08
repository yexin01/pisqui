import './SWOTChart.css'

const QUADRANTS = [
  { key: 'strengths', label: 'Strengths', variant: 'success' },
  { key: 'weaknesses', label: 'Weaknesses', variant: 'danger' },
  { key: 'opportunities', label: 'Opportunities', variant: 'info' },
  { key: 'threats', label: 'Threats', variant: 'warning' },
]

export function SWOTChart({ data }) {
  if (!data || (!data.strengths?.length && !data.weaknesses?.length &&
      !data.opportunities?.length && !data.threats?.length)) return null

  return (
    <div className="rpt-chart-card">
      <h4 className="rpt-chart-title">SWOT Analysis</h4>
      <div className="rpt-swot-grid">
        {QUADRANTS.map(q => {
          const items = data[q.key] || []
          return (
            <div key={q.key} className={`rpt-swot-quadrant rpt-swot-quadrant--${q.variant}`}>
              <div className="rpt-swot-header">{q.label}</div>
              <ul className="rpt-swot-items">
                {items.map((item, i) => (
                  <li key={i} className="rpt-swot-item">
                    <span className="rpt-swot-dot" />
                    <span className="rpt-swot-text">
                      {typeof item === 'string' ? item : item.point || item.description || JSON.stringify(item)}
                    </span>
                    {item.impact && (
                      <span className={`rpt-swot-impact rpt-swot-impact--${(item.impact || '').toLowerCase()}`}>
                        {item.impact}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )
        })}
      </div>
    </div>
  )
}
