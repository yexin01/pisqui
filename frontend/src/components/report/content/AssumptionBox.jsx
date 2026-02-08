import { RichText } from './RichText'
import './AssumptionBox.css'

export function AssumptionBox({ assumptions, accent }) {
  if (!assumptions) return <p className="rpt-rt-empty">No assumptions documented.</p>

  return (
    <div className="rpt-assumption-box">
      <div className="rpt-assumption-header">
        <span className="rpt-assumption-icon">!</span>
        <span className="rpt-assumption-label">Key Assumptions</span>
      </div>
      <RichText text={assumptions} accent={accent} />
    </div>
  )
}
