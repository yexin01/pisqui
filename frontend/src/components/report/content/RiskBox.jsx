import { RichText } from './RichText'
import './RiskBox.css'

export function RiskBox({ risks, accent }) {
  if (!risks) return <p className="rpt-rt-empty">No risks documented.</p>

  return (
    <div className="rpt-risk-box">
      <div className="rpt-risk-header">
        <span className="rpt-risk-icon">!</span>
        <span className="rpt-risk-label">Risk Assessment</span>
      </div>
      <RichText text={risks} accent={accent} />
    </div>
  )
}
