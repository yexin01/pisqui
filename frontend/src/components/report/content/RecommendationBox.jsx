import { RichText } from './RichText'
import './RecommendationBox.css'

export function RecommendationBox({ text, accent }) {
  if (!text) return <p className="rpt-rt-empty">No recommendation available.</p>

  return (
    <div className="rpt-recommendation">
      <RichText text={text} accent={accent} variant="large" />
    </div>
  )
}
