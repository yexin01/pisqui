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
        <div className="rpt-section-icon">
          <Icon size={22} strokeWidth={1.8} />
        </div>
        <div className="rpt-section-titles">
          <span className="rpt-section-tag">{tag}</span>
          <h3 className="rpt-section-title">
            <span className="rpt-section-number">{sectionNumber}.</span> {label}
          </h3>
        </div>
      </div>
      <div className="rpt-section-body">
        {children}
      </div>
    </section>
  )
}
