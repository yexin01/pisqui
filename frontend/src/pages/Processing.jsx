import { useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import '../styles/AnalysisForm.css'

/**
 * Processing page - Apple-inspired loading state
 */
function Processing() {
  const { analysisId } = useParams()
  const navigate = useNavigate()

  useEffect(() => {
    if (analysisId) {
      navigate(`/report/${analysisId}`, { replace: true })
    }
  }, [analysisId, navigate])

  return (
    <div className="analysis-form-page">
      <div className="processing-state">
        <div className="processing-spinner-container">
          <div className="processing-circle"></div>
          <div className="processing-circle"></div>
          <div className="processing-circle"></div>
        </div>
        <p className="processing-text">Generating Report</p>
        <p className="processing-subtext">
          The analysis team is synthesizing findings into a comprehensive report.
          You will be redirected automatically.
        </p>
      </div>
    </div>
  )
}

export default Processing
