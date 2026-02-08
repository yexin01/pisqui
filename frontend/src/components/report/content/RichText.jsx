import './RichText.css'

/**
 * Smart text renderer — detects structure in plain text.
 * Supports:
 * - # / ## / ### headings
 * - Numbered lists (1. or 1))
 * - Bullet lists (- * •)
 * - **bold** and sub-section labels (CAPITALIZED:)
 * - Paragraphs with proper spacing
 */
export function RichText({ text, accent, variant = 'body' }) {
  if (!text) return <p className="rpt-rt-empty">No data available for this section.</p>

  // Split on double newlines first; for long blocks without any double-newlines,
  // also split on single newlines to avoid wall-of-text.
  let blocks = text.split(/\n{2,}/)
  if (blocks.length === 1 && text.length > 400) {
    blocks = text.split(/\n/)
  }
  // If still a single giant block (no newlines at all), split on sentence
  // boundaries to create readable paragraphs (~3-4 sentences each).
  blocks = blocks.flatMap(block => {
    if (block.length < 600) return [block]
    // Split on ". " followed by uppercase letter (sentence boundary)
    const sentences = block.split(/(?<=\.)\s+(?=[A-Z])/)
    if (sentences.length <= 1) return [block]
    // Group sentences into chunks of ~3
    const chunks = []
    let current = ''
    for (const s of sentences) {
      if (current.length > 0 && current.length + s.length > 500) {
        chunks.push(current)
        current = s
      } else {
        current = current ? current + ' ' + s : s
      }
    }
    if (current) chunks.push(current)
    return chunks
  })

  return (
    <div className={`rpt-rt-container rpt-rt--${variant}`}>
      {blocks.map((block, bi) => {
        const trimmed = block.trim()
        if (!trimmed) return null

        // Detect markdown-style headings
        const h3Match = trimmed.match(/^###\s+(.+)/)
        if (h3Match) {
          return <h5 key={bi} className="rpt-rt-subheading rpt-rt-subheading--h5">{h3Match[1]}</h5>
        }
        const h2Match = trimmed.match(/^##\s+(.+)/)
        if (h2Match) {
          return <h4 key={bi} className="rpt-rt-subheading rpt-rt-subheading--h4">{h2Match[1]}</h4>
        }
        const h1Match = trimmed.match(/^#\s+(.+)/)
        if (h1Match) {
          return <h4 key={bi} className="rpt-rt-subheading rpt-rt-subheading--h3">{h1Match[1]}</h4>
        }

        // Detect sub-section label (ALL CAPS followed by colon, or **Label:** pattern)
        const subSectionMatch = trimmed.match(/^\*\*([^*]+)\*\*[:\s]*(.*)/)
        if (subSectionMatch && !trimmed.includes('\n')) {
          return (
            <div key={bi} className="rpt-rt-subsection" style={{ '--item-accent': accent }}>
              <span className="rpt-rt-subsection-label">{subSectionMatch[1]}</span>
              {subSectionMatch[2] && <span className="rpt-rt-subsection-text">{subSectionMatch[2]}</span>}
            </div>
          )
        }

        // Detect UPPERCASE LABEL: pattern on single line
        const capsLabelMatch = trimmed.match(/^([A-Z][A-Z\s&]{2,}):(.+)/)
        if (capsLabelMatch && !trimmed.includes('\n')) {
          return (
            <div key={bi} className="rpt-rt-subsection" style={{ '--item-accent': accent }}>
              <span className="rpt-rt-subsection-label">{capsLabelMatch[1]}</span>
              <span className="rpt-rt-subsection-text">{capsLabelMatch[2].trim()}</span>
            </div>
          )
        }

        // Detect numbered list block
        const numberedLines = trimmed.split('\n').filter(l => /^\d+[\.\)]\s/.test(l.trim()))
        if (numberedLines.length >= 2) {
          return (
            <div key={bi} className="rpt-rt-list-block">
              {trimmed.split('\n').map((line, li) => {
                const match = line.trim().match(/^(\d+)[\.\)]\s*(.+)/)
                if (match) {
                  const parts = match[2].split(' | ')
                  if (parts.length > 1) {
                    return (
                      <div key={li} className="rpt-rt-list-item-rich" style={{ '--item-accent': accent }}>
                        <span className="rpt-rt-list-num">{match[1]}</span>
                        <div className="rpt-rt-list-content">
                          <div className="rpt-rt-list-title">{parts[0]}</div>
                          <div className="rpt-rt-list-details">
                            {parts.slice(1).map((p, pi) => (
                              <span key={pi} className="rpt-rt-detail-tag">{p.trim()}</span>
                            ))}
                          </div>
                        </div>
                      </div>
                    )
                  }
                  // Check for **bold title** within list item
                  const boldMatch = match[2].match(/^\*\*([^*]+)\*\*[:\s]*(.*)/)
                  if (boldMatch) {
                    return (
                      <div key={li} className="rpt-rt-list-item-rich" style={{ '--item-accent': accent }}>
                        <span className="rpt-rt-list-num">{match[1]}</span>
                        <div className="rpt-rt-list-content">
                          <div className="rpt-rt-list-title">{boldMatch[1]}</div>
                          {boldMatch[2] && <div className="rpt-rt-list-desc">{boldMatch[2]}</div>}
                        </div>
                      </div>
                    )
                  }
                  return (
                    <div key={li} className="rpt-rt-list-item" style={{ '--item-accent': accent }}>
                      <span className="rpt-rt-list-num">{match[1]}</span>
                      <span className="rpt-rt-list-text">{match[2]}</span>
                    </div>
                  )
                }
                if (line.trim()) {
                  return <p key={li} className="rpt-rt-paragraph">{line.trim()}</p>
                }
                return null
              })}
            </div>
          )
        }

        // Detect bullet list
        const bulletLines = trimmed.split('\n').filter(l => /^[-*•]\s/.test(l.trim()))
        if (bulletLines.length >= 2) {
          return (
            <div key={bi} className="rpt-rt-bullet-block">
              {trimmed.split('\n').map((line, li) => {
                const match = line.trim().match(/^[-*•]\s*(.+)/)
                if (match) {
                  // Check for **bold title** in bullet
                  const boldMatch = match[1].match(/^\*\*([^*]+)\*\*[:\s]*(.*)/)
                  if (boldMatch) {
                    return (
                      <div key={li} className="rpt-rt-bullet-item rpt-rt-bullet-item--rich" style={{ '--item-accent': accent }}>
                        <span className="rpt-rt-bullet-dot" />
                        <div className="rpt-rt-bullet-content">
                          <span className="rpt-rt-bullet-title">{boldMatch[1]}</span>
                          {boldMatch[2] && <span className="rpt-rt-bullet-desc">{boldMatch[2]}</span>}
                        </div>
                      </div>
                    )
                  }
                  return (
                    <div key={li} className="rpt-rt-bullet-item" style={{ '--item-accent': accent }}>
                      <span className="rpt-rt-bullet-dot" />
                      <span className="rpt-rt-bullet-text">{renderInlineFormatting(match[1])}</span>
                    </div>
                  )
                }
                if (line.trim()) {
                  return <p key={li} className="rpt-rt-paragraph">{line.trim()}</p>
                }
                return null
              })}
            </div>
          )
        }

        // Regular paragraph — render inline formatting
        return (
          <p key={bi} className="rpt-rt-paragraph">
            {trimmed.split('\n').map((line, j) => (
              <span key={j}>
                {renderInlineFormatting(line)}
                {j < trimmed.split('\n').length - 1 && <br />}
              </span>
            ))}
          </p>
        )
      })}
    </div>
  )
}

/** Render **bold** and [N] reference markers within text */
function renderInlineFormatting(text) {
  if (!text) return text
  // Split on **bold** and [N] patterns
  const parts = text.split(/(\*\*[^*]+\*\*|\[\d+\])/)
  return parts.map((part, i) => {
    if (/^\*\*([^*]+)\*\*$/.test(part)) {
      return <strong key={i}>{part.slice(2, -2)}</strong>
    }
    if (/^\[\d+\]$/.test(part)) {
      return <sup key={i} className="rpt-rt-ref-marker">{part}</sup>
    }
    return part
  })
}
