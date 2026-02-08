import { useState, useEffect, useRef } from 'react'
import './SectionNav.css'

export function SectionNav({ sections }) {
  const [activeSection, setActiveSection] = useState(sections[0]?.key || '')
  const observerRef = useRef(null)

  useEffect(() => {
    const targets = sections
      .map(s => document.getElementById(`section-${s.key}`))
      .filter(Boolean)

    if (targets.length === 0) return

    observerRef.current = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter(e => e.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)
        if (visible.length > 0) {
          const id = visible[0].target.id.replace('section-', '')
          setActiveSection(id)
        }
      },
      { rootMargin: '-80px 0px -60% 0px', threshold: 0.1 }
    )

    targets.forEach(t => observerRef.current.observe(t))
    return () => observerRef.current?.disconnect()
  }, [sections])

  const handleClick = (key) => {
    const el = document.getElementById(`section-${key}`)
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }

  return (
    <nav className="rpt-section-nav" aria-label="Report sections">
      <div className="rpt-section-nav-label">Contents</div>
      <ul className="rpt-section-nav-list">
        {sections.map((s, i) => (
          <li key={s.key}>
            <button
              className={`rpt-section-nav-item ${activeSection === s.key ? 'rpt-section-nav-item--active' : ''}`}
              onClick={() => handleClick(s.key)}
              style={{ '--nav-accent': s.accent }}
            >
              <span className="rpt-section-nav-num">{i + 1}</span>
              <span className="rpt-section-nav-text">{s.label}</span>
            </button>
          </li>
        ))}
      </ul>
    </nav>
  )
}
