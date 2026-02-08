import './EntryModeComparison.css'

/**
 * Entry mode comparison — grouped display.
 * Returns null when no structured entry options data is available.
 */
export function EntryModeComparison({ data }) {
  const spec = data?.specialist_outputs?.roles?.gtm?.raw_json
  const options = spec?.entry_options || spec?.entry_modes
  if (!options || !Array.isArray(options) || options.length === 0) return null

  return (
    <div className="rpt-chart-card">
      <h4 className="rpt-chart-title">Entry Mode Comparison</h4>
      <div className="rpt-entry-modes">
        {options.map((opt, i) => (
          <div key={i} className="rpt-entry-mode-card">
            <div className="rpt-entry-mode-rank">{i + 1}</div>
            <div className="rpt-entry-mode-content">
              <div className="rpt-entry-mode-name">{opt.name || opt.mode || `Option ${i + 1}`}</div>
              {opt.description && <p className="rpt-entry-mode-desc">{opt.description}</p>}
              {opt.pros && (
                <div className="rpt-entry-mode-pros">
                  <span className="rpt-entry-mode-tag rpt-entry-mode-tag--pro">Pros:</span>
                  {Array.isArray(opt.pros) ? opt.pros.join(', ') : opt.pros}
                </div>
              )}
              {opt.cons && (
                <div className="rpt-entry-mode-cons">
                  <span className="rpt-entry-mode-tag rpt-entry-mode-tag--con">Cons:</span>
                  {Array.isArray(opt.cons) ? opt.cons.join(', ') : opt.cons}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
