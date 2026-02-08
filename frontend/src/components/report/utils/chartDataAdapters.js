/**
 * Chart data adapters — transform backend report data into Recharts-compatible formats.
 */

/**
 * Transform backend PESTEL data into Recharts RadarChart format.
 */
export function toPESTELRadarData(data) {
  if (!data) return null
  const dims = [
    { key: 'political',      label: 'Political' },
    { key: 'economic',       label: 'Economic' },
    { key: 'social',         label: 'Social' },
    { key: 'technological',  label: 'Technological' },
    { key: 'environmental',  label: 'Environmental' },
    { key: 'legal',          label: 'Legal' },
  ]
  const result = dims.map(d => ({
    dimension: d.label,
    score: typeof data[d.key] === 'number' ? data[d.key] : data[d.key]?.score || 0,
    fullMark: 5,
    factors: typeof data[d.key] === 'object' ? data[d.key]?.factors || [] : [],
  }))
  if (result.every(r => r.score === 0)) return null
  return result
}

/**
 * Transform backend Five Forces data into Recharts RadarChart format.
 */
export function toFiveForcesRadarData(data) {
  if (!data) return null
  const dims = [
    { key: 'competitive_rivalry',    label: 'Competitive Rivalry' },
    { key: 'supplier_power',         label: 'Supplier Power' },
    { key: 'buyer_power',            label: 'Buyer Power' },
    { key: 'threat_of_substitution', label: 'Substitutes' },
    { key: 'threat_of_new_entry',    label: 'New Entrants' },
  ]
  const result = dims.map(d => ({
    dimension: d.label,
    score: typeof data[d.key] === 'number' ? data[d.key] : data[d.key]?.score || 0,
    fullMark: 5,
    rationale: typeof data[d.key] === 'object' ? data[d.key]?.rationale || '' : '',
  }))
  if (result.every(r => r.score === 0)) return null
  return result
}

/**
 * Transform backend attractiveness data into Recharts BarChart format.
 */
export function toAttractivenessBarData(data) {
  if (!data) return null
  const dims = [
    { key: 'market_size',           label: 'Market Size' },
    { key: 'growth_rate',           label: 'Growth Rate' },
    { key: 'profitability',         label: 'Profitability' },
    { key: 'competitive_intensity', label: 'Competitive Intensity' },
    { key: 'regulatory_ease',       label: 'Regulatory Ease' },
  ]
  const bars = dims.map((d, i) => ({
    label: d.label,
    value: data[d.key] || 0,
    colorIndex: i,
    max: 5,
  }))
  if (bars.every(b => b.value === 0) && !data.overall) return null
  return { overall: data.overall || 0, bars }
}
