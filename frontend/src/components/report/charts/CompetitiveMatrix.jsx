import './CompetitiveMatrix.css'

/**
 * Categorized competitor display.
 * Returns null when no structured competitor data is available.
 */
export function CompetitiveMatrix({ data }) {
  const spec = data?.specialist_outputs?.roles?.strategy?.raw_json
  const competitors = spec?.competitors || spec?.competitive_landscape?.competitors
  if (!competitors || !Array.isArray(competitors) || competitors.length === 0) return null

  const groups = {
    direct: competitors.filter(c => c.type === 'direct'),
    indirect: competitors.filter(c => c.type === 'indirect'),
    substitute: competitors.filter(c => c.type === 'substitute'),
  }

  // If no typed competitors, show all as one list
  const hasGroups = groups.direct.length > 0 || groups.indirect.length > 0 || groups.substitute.length > 0
  const allCompetitors = hasGroups
    ? [
        { label: 'Direct Competitors', items: groups.direct, variant: 'danger' },
        { label: 'Indirect Competitors', items: groups.indirect, variant: 'warning' },
        { label: 'Substitutes', items: groups.substitute, variant: 'info' },
      ].filter(g => g.items.length > 0)
    : [{ label: 'Competitors', items: competitors, variant: 'info' }]

  return (
    <div className="rpt-chart-card">
      <h4 className="rpt-chart-title">Competitive Landscape</h4>
      <div className="rpt-competitive-groups">
        {allCompetitors.map(group => (
          <div key={group.label} className={`rpt-competitive-group rpt-competitive-group--${group.variant}`}>
            <div className="rpt-competitive-group-header">{group.label}</div>
            <ul className="rpt-competitive-list">
              {group.items.map((c, i) => (
                <li key={i} className="rpt-competitive-item">
                  <span className="rpt-competitive-name">{c.name || c}</span>
                  {c.description && <span className="rpt-competitive-desc">{c.description}</span>}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  )
}
