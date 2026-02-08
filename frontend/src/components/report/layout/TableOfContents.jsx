import './TableOfContents.css'

export function TableOfContents({ sections, hasCharts = true, hasReferences = false }) {
  return (
    <div className="rpt-toc">
      <h2 className="rpt-toc-title">Table of Contents</h2>
      <ol className="rpt-toc-list">
        {sections.map((s, i) => (
          <li key={s.key} className="rpt-toc-item" style={{ '--toc-accent': s.accent }}>
            <span className="rpt-toc-number">{i + 1}</span>
            <span className="rpt-toc-label">{s.label}</span>
            <span className="rpt-toc-dots" />
            <span className="rpt-toc-page">{i + 3}</span>
          </li>
        ))}
        {hasCharts && (
          <li className="rpt-toc-item">
            <span className="rpt-toc-number">{sections.length + 1}</span>
            <span className="rpt-toc-label">Analytical Frameworks</span>
            <span className="rpt-toc-dots" />
            <span className="rpt-toc-page">{sections.length + 3}</span>
          </li>
        )}
        {hasReferences && (
          <li className="rpt-toc-item">
            <span className="rpt-toc-number">{sections.length + 2}</span>
            <span className="rpt-toc-label">References &amp; Sources</span>
            <span className="rpt-toc-dots" />
            <span className="rpt-toc-page">{sections.length + 4}</span>
          </li>
        )}
        <li className="rpt-toc-item">
          <span className="rpt-toc-number" />
          <span className="rpt-toc-label">Appendix</span>
          <span className="rpt-toc-dots" />
          <span className="rpt-toc-page">{sections.length + (hasReferences ? 5 : 4)}</span>
        </li>
      </ol>
    </div>
  )
}
