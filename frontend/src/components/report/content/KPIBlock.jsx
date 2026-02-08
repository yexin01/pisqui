import './KPIBlock.css'

export function KPIBlock({ label, value, sublabel, delta, deltaType = 'neutral' }) {
  return (
    <div className="rpt-kpi">
      <div className="rpt-kpi-label">{label}</div>
      <div className="rpt-kpi-value">{value}</div>
      {sublabel && <div className="rpt-kpi-sublabel">{sublabel}</div>}
      {delta && (
        <div className={`rpt-kpi-delta rpt-kpi-delta--${deltaType}`}>
          {delta}
        </div>
      )}
    </div>
  )
}
