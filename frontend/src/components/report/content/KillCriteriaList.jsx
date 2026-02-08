import { RichText } from './RichText'
import './KillCriteriaList.css'

export function KillCriteriaList({ criteria, accent }) {
  if (!criteria) return <p className="rpt-rt-empty">No kill criteria defined.</p>

  return (
    <div className="rpt-kill-criteria">
      <div className="rpt-kill-header">
        <span className="rpt-kill-icon">STOP</span>
        <span className="rpt-kill-label">Conditions that should halt execution</span>
      </div>
      <RichText text={criteria} accent={accent} />
    </div>
  )
}
