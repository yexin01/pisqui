import './Section.css'

export function Section({
  sectionKey,
  sectionNumber,
  label,
  tag,
  accent,
  icon: Icon,
  highlight = false,
  children,
}) {
  return (
    <section
      id={`section-${sectionKey}`}
      className={`rpt-section ${highlight ? 'rpt-section--highlight' : ''}`}
      style={{ '--section-accent': accent }}
    >
      <div className="rpt-section-header">
        <h2 className="rpt-section-title">
          <span className="rpt-section-number">{sectionNumber}</span>
          <span className="rpt-section-label">{label}</span>
        </h2>
        <div className="rpt-section-rule" />
      </div>
      <div className="rpt-section-body">
        {children}
      </div>
    </section>
  )
}
