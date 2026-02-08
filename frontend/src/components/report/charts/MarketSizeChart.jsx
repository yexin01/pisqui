import './MarketSizeChart.css'

/**
 * TAM/SAM/SOM nested visualization.
 * Gracefully returns null when structured data is unavailable.
 */
export function MarketSizeChart({ data }) {
  // Try to extract from specialist_outputs
  const spec = data?.specialist_outputs?.roles?.strategy?.raw_json
  const sizing = spec?.market_sizing_estimate
  if (!sizing) return null

  const { tam_range, sam_range, som_range } = sizing
  if (!tam_range && !sam_range && !som_range) return null

  const formatRange = (range) => {
    if (!range) return null
    if (typeof range === 'string') return range
    if (range.min && range.max) return `${range.min} \u2013 ${range.max}`
    if (range.value) return range.value
    return JSON.stringify(range)
  }

  const tiers = [
    { key: 'tam', label: 'Total Addressable Market', value: formatRange(tam_range), width: '100%' },
    { key: 'sam', label: 'Serviceable Addressable Market', value: formatRange(sam_range), width: '65%' },
    { key: 'som', label: 'Serviceable Obtainable Market', value: formatRange(som_range), width: '30%' },
  ].filter(t => t.value)

  if (tiers.length === 0) return null

  return (
    <div className="rpt-chart-card">
      <h4 className="rpt-chart-title">Market Sizing (TAM / SAM / SOM)</h4>
      <div className="rpt-market-size-bars">
        {tiers.map(t => (
          <div key={t.key} className="rpt-market-size-tier" style={{ '--tier-width': t.width }}>
            <div className="rpt-market-size-bar">
              <span className="rpt-market-size-label">{t.key.toUpperCase()}</span>
              <span className="rpt-market-size-value">{t.value}</span>
            </div>
            <span className="rpt-market-size-desc">{t.label}</span>
          </div>
        ))}
      </div>
      {sizing.confidence_level && (
        <p className="rpt-market-size-note">Data confidence: {sizing.confidence_level}</p>
      )}
    </div>
  )
}
