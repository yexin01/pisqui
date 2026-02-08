import './RiskHeatmap.css'

/**
 * 5x5 risk severity x likelihood grid.
 * Returns null when no structured risk data is available.
 */
export function RiskHeatmap({ data }) {
  const spec = data?.specialist_outputs?.roles?.risk?.raw_json
  const risks = spec?.risk_register || spec?.risks
  if (!risks || !Array.isArray(risks) || risks.length === 0) return null

  const severityLevels = ['Critical', 'High', 'Medium', 'Low']
  const likelihoodLevels = ['Very Likely', 'Likely', 'Possible', 'Unlikely']

  const getSeverityIdx = (s) => {
    const idx = severityLevels.findIndex(l => l.toLowerCase() === (s || '').toLowerCase())
    return idx >= 0 ? idx : 2
  }
  const getLikelihoodIdx = (l) => {
    const idx = likelihoodLevels.findIndex(lv => lv.toLowerCase() === (l || '').toLowerCase())
    return idx >= 0 ? idx : 2
  }

  // Only render if risks have severity/likelihood fields
  const structuredRisks = risks.filter(r => r.severity || r.likelihood)
  if (structuredRisks.length === 0) return null

  return (
    <div className="rpt-chart-card">
      <h4 className="rpt-chart-title">Risk Assessment Matrix</h4>
      <div className="rpt-heatmap-grid">
        {/* Header row */}
        <div className="rpt-heatmap-corner" />
        {likelihoodLevels.map(l => (
          <div key={l} className="rpt-heatmap-col-label">{l}</div>
        ))}
        {/* Grid rows */}
        {severityLevels.map((sev, si) => (
          <>
            <div key={`label-${sev}`} className="rpt-heatmap-row-label">{sev}</div>
            {likelihoodLevels.map((lik, li) => {
              const cellRisks = structuredRisks.filter(
                r => getSeverityIdx(r.severity) === si && getLikelihoodIdx(r.likelihood) === li
              )
              const heat = (severityLevels.length - si) + (likelihoodLevels.length - li)
              return (
                <div
                  key={`${si}-${li}`}
                  className={`rpt-heatmap-cell rpt-heatmap-cell--${heat > 5 ? 'high' : heat > 3 ? 'medium' : 'low'}`}
                >
                  {cellRisks.map((r, i) => (
                    <span key={i} className="rpt-heatmap-dot" title={r.name || r.risk}>
                      {(r.name || r.risk || '?').charAt(0)}
                    </span>
                  ))}
                </div>
              )
            })}
          </>
        ))}
      </div>
      {/* Legend */}
      <div className="rpt-heatmap-legend">
        {structuredRisks.slice(0, 8).map((r, i) => (
          <div key={i} className="rpt-heatmap-legend-item">
            <span className="rpt-heatmap-legend-key">{(r.name || r.risk || '?').charAt(0)}</span>
            <span className="rpt-heatmap-legend-text">{r.name || r.risk}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
