import { RichText } from './RichText'
import './ExecutiveSummary.css'

export function ExecutiveSummary({ text, confidenceLevel }) {
  if (!text) return <p className="rpt-rt-empty">No executive summary available.</p>

  // Split into lead paragraph and rest
  const blocks = text.split(/\n{2,}/)
  const lead = blocks[0] || ''
  const rest = blocks.slice(1).join('\n\n')

  return (
    <div className="rpt-exec-summary">
      <p className="rpt-exec-lead">{lead}</p>
      {rest && <RichText text={rest} />}
    </div>
  )
}
