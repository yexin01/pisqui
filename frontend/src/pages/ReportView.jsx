import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getReport, downloadPdf, sendAssistantMessage, getAnalysisStatus } from '../services/api'
import { Download, MessageCircle, X, Send, Loader } from 'lucide-react'

/**
 * Report view page - displays the completed analysis report.
 * 
 * Features:
 * - Polls for completion when analysis is still processing
 * - Read-only report display
 * - PDF download
 * - Optional assistant for clarification
 */
function ReportView() {
  const { analysisId } = useParams()
  const navigate = useNavigate()
  
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [downloading, setDownloading] = useState(false)
  const [processing, setProcessing] = useState(false)
  const [processingPhase, setProcessingPhase] = useState('')
  const pollRef = useRef(null)
  
  // Assistant state
  const [assistantOpen, setAssistantOpen] = useState(false)
  const [assistantMessages, setAssistantMessages] = useState([])
  const [assistantInput, setAssistantInput] = useState('')
  const [assistantLoading, setAssistantLoading] = useState(false)

  useEffect(() => {
    async function fetchReport() {
      try {
        const data = await getReport(analysisId)
        if (data.status === 'processing') {
          setProcessing(true)
          setLoading(false)
          startPolling()
        } else if (data.status === 'failed') {
          setError(data.report?.message || data.report?.error || 'Analysis failed')
          setLoading(false)
        } else {
          setReport(data)
          setLoading(false)
        }
      } catch (err) {
        // If report not ready yet, try status endpoint
        try {
          const status = await getAnalysisStatus(analysisId)
          if (status.status === 'processing') {
            setProcessing(true)
            setLoading(false)
            startPolling()
          } else if (status.status === 'failed') {
            setError('Analysis failed. Please try again.')
            setLoading(false)
          } else {
            setError(err.message || 'Failed to load report')
            setLoading(false)
          }
        } catch {
          setError(err.message || 'Failed to load report')
          setLoading(false)
        }
      }
    }

    function startPolling() {
      let elapsed = 0
      const phases = [
        { at: 0, text: 'Framing the problem and assembling context...' },
        { at: 8, text: 'Conducting research and enriching data...' },
        { at: 20, text: 'Specialist agents analyzing in parallel...' },
        { at: 45, text: 'Reviewer validating claims and evidence...' },
        { at: 60, text: 'Moderator synthesizing final recommendations...' },
        { at: 80, text: 'Finalizing report — almost there...' },
      ]
      setProcessingPhase(phases[0].text)

      pollRef.current = setInterval(async () => {
        elapsed += 3
        // Update phase text
        for (let i = phases.length - 1; i >= 0; i--) {
          if (elapsed >= phases[i].at) {
            setProcessingPhase(phases[i].text)
            break
          }
        }

        try {
          const status = await getAnalysisStatus(analysisId)
          if (status.status === 'completed') {
            clearInterval(pollRef.current)
            const data = await getReport(analysisId)
            setReport(data)
            setProcessing(false)
          } else if (status.status === 'failed') {
            clearInterval(pollRef.current)
            setProcessing(false)
            setError('Analysis failed. Please try again.')
          }
        } catch {
          // Continue polling on transient errors
        }

        // Timeout after 3 minutes
        if (elapsed > 180) {
          clearInterval(pollRef.current)
          setProcessing(false)
          setError('Analysis is taking longer than expected. Please check back later.')
        }
      }, 3000)
    }

    fetchReport()

    return () => {
      if (pollRef.current) clearInterval(pollRef.current)
    }
  }, [analysisId])

  const handleDownloadPdf = async () => {
    setDownloading(true)
    try {
      await downloadPdf(analysisId)
    } catch (err) {
      alert('Failed to download PDF. Please try again.')
    } finally {
      setDownloading(false)
    }
  }

  const handleAssistantSubmit = async (e) => {
    e.preventDefault()
    if (!assistantInput.trim() || assistantLoading) return

    const question = assistantInput
    setAssistantInput('')
    setAssistantMessages(prev => [...prev, { role: 'user', content: question }])
    setAssistantLoading(true)

    try {
      const response = await sendAssistantMessage(analysisId, question)
      setAssistantMessages(prev => [...prev, { role: 'assistant', content: response.answer }])
    } catch (err) {
      setAssistantMessages(prev => [...prev, { 
        role: 'assistant', 
        content: 'I apologize, but I was unable to process your question. Please try again.' 
      }])
    } finally {
      setAssistantLoading(false)
    }
  }

  if (processing) {
    return (
      <div className="processing-container">
        <div className="processing-spinner"></div>
        <h2 style={{ marginTop: '1.5rem', color: 'var(--color-gray-800)' }}>Analysis in Progress</h2>
        <p className="processing-text" style={{ maxWidth: '400px', textAlign: 'center' }}>
          {processingPhase}
        </p>
        <p className="text-muted" style={{ fontSize: '0.8rem', marginTop: '0.5rem' }}>
          This typically takes 30–90 seconds
        </p>
      </div>
    )
  }

  if (loading) {
    return (
      <div className="processing-container">
        <div className="processing-spinner"></div>
        <p className="processing-text">Loading report...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="text-center mt-lg">
        <p className="text-danger">{error}</p>
        <button className="btn btn-primary mt-md" onClick={() => navigate('/dashboard')}>
          Return to Dashboard
        </button>
      </div>
    )
  }

  const reportData = report.report
  const inputs = report.inputs

  const formatAnalysisType = (type) => {
    return type.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
  }

  const getConfidenceClass = (level) => {
    switch (level?.toLowerCase()) {
      case 'high': return 'confidence-high'
      case 'medium': return 'confidence-medium'
      case 'low': return 'confidence-low'
      default: return 'confidence-medium'
    }
  }

  return (
    <>
      <div className="mb-lg flex flex-between flex-center">
        <button className="btn btn-secondary" onClick={() => navigate('/')}>
          ← Back to Dashboard
        </button>
        <div className="flex gap-md">
          <button 
            className="btn btn-secondary"
            onClick={() => setAssistantOpen(true)}
          >
            <MessageCircle size={18} />
            Ask Assistant
          </button>
          <button 
            className="btn btn-primary"
            onClick={handleDownloadPdf}
            disabled={downloading}
          >
            <Download size={18} />
            {downloading ? 'Generating...' : 'Download PDF'}
          </button>
        </div>
      </div>

      <div className="report-container">
        {/* Report Header */}
        <div className="report-header">
          <h1>{formatAnalysisType(reportData.analysis_type)}</h1>
          <div className="report-header-meta">
            <span>Company: {reportData.company_name || inputs.company_name}</span>
            <span>Generated: {new Date(reportData.generated_at).toLocaleDateString()}</span>
            <span className={`confidence-badge ${getConfidenceClass(reportData.confidence_level)}`}>
              {reportData.confidence_level} Confidence
            </span>
          </div>
          <div className="report-agent-attribution" style={{ 
            marginTop: '1rem', 
            padding: '1rem', 
            background: 'var(--color-gray-50)', 
            borderRadius: '8px',
            fontSize: '0.875rem',
            color: 'var(--color-gray-600)'
          }}>
            <strong>Multi-Agent Analysis:</strong> This report was produced through a deterministic 3-phase pipeline involving the Moderator (framing & synthesis), specialized analysts (Strategy, Finance, GTM, Risk), the Reviewer (validation), and Research (context enrichment).
          </div>
        </div>

        <div className="report-content">
          {/* Section 1: Executive Decision Summary */}
          <section className="report-section">
            <h3 className="report-section-title">
              <span>1.</span> Executive Decision Summary
            </h3>
            <p>{reportData.executive_decision_summary}</p>
          </section>

          {/* Section 2: Recommended Option */}
          <section className="report-section">
            <h3 className="report-section-title">
              <span>2.</span> Recommended Option
            </h3>
            <div className="recommendation-box">
              <p>{reportData.recommended_option}</p>
            </div>
            {reportData.recommendation_rationale && (
              <div className="mt-md">
                <strong>Rationale:</strong>
                <p className="text-muted">{reportData.recommendation_rationale}</p>
              </div>
            )}
          </section>

          {/* Section 3: Alternatives Considered */}
          <section className="report-section">
            <h3 className="report-section-title">
              <span>3.</span> Alternatives Considered
            </h3>
            {reportData.alternatives_considered?.map((alt, index) => (
              <div key={index} className="alternative-card">
                <h4>Alternative {index + 1}: {alt.option}</h4>
                {alt.description && (
                  <p className="text-muted mb-sm">{alt.description}</p>
                )}
                <div className="alternative-pros-cons">
                  <div>
                    <strong style={{ color: 'var(--color-success)' }}>Pros</strong>
                    <ul className="pros-list">
                      {alt.pros?.map((pro, i) => (
                        <li key={i}>{pro}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <strong style={{ color: 'var(--color-danger)' }}>Cons</strong>
                    <ul className="cons-list">
                      {alt.cons?.map((con, i) => (
                        <li key={i}>{con}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            ))}
          </section>

          {/* Section 4: Key Assumptions */}
          <section className="report-section">
            <h3 className="report-section-title">
              <span>4.</span> Key Assumptions
            </h3>
            <p className="text-muted mb-md">
              This analysis is based on the following assumptions. Changes to these 
              assumptions may materially affect the recommendations.
            </p>
            <ul className="assumptions-list">
              {reportData.key_assumptions?.map((assumption, index) => (
                <li key={index}>{assumption}</li>
              ))}
            </ul>
          </section>

          {/* Section 5: Top 3 Actions */}
          <section className="report-section">
            <h3 className="report-section-title">
              <span>5.</span> Top 3 Actions
            </h3>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Action</th>
                    <th>Owner</th>
                    <th>Timeline</th>
                    <th>KPI</th>
                  </tr>
                </thead>
                <tbody>
                  {reportData.top_actions?.map((action, index) => (
                    <tr key={index}>
                      <td>{index + 1}</td>
                      <td>{action.action}</td>
                      <td>{action.owner}</td>
                      <td>{action.timeline}</td>
                      <td>{action.kpi}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {/* Section 6: Risks & Mitigations */}
          <section className="report-section">
            <h3 className="report-section-title">
              <span>6.</span> Risks &amp; Mitigations
            </h3>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Risk</th>
                    <th>Likelihood</th>
                    <th>Impact</th>
                    <th>Mitigation</th>
                  </tr>
                </thead>
                <tbody>
                  {reportData.risks_mitigations?.map((risk, index) => (
                    <tr key={index}>
                      <td>{risk.risk}</td>
                      <td>
                        <span className={`confidence-badge ${getConfidenceClass(risk.likelihood === 'Low' ? 'High' : risk.likelihood === 'High' ? 'Low' : 'Medium')}`}>
                          {risk.likelihood}
                        </span>
                      </td>
                      <td>
                        <span className={`confidence-badge ${getConfidenceClass(risk.impact === 'Low' ? 'High' : risk.impact === 'High' ? 'Low' : 'Medium')}`}>
                          {risk.impact}
                        </span>
                      </td>
                      <td>{risk.mitigation}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      </div>

      {/* Assistant Panel */}
      <div className={`assistant-panel ${assistantOpen ? 'open' : ''}`}>
        <div className="assistant-header">
          <div>
            <strong>Report Assistant</strong>
            <p className="text-muted" style={{ margin: 0, fontSize: '0.75rem' }}>
              Ask questions about the report
            </p>
          </div>
          <button 
            className="btn btn-secondary"
            onClick={() => setAssistantOpen(false)}
            style={{ padding: '0.25rem' }}
          >
            <X size={20} />
          </button>
        </div>
        
        <div className="assistant-content">
          {assistantMessages.length === 0 && (
            <div className="text-center text-muted" style={{ marginTop: '2rem' }}>
              <MessageCircle size={48} style={{ opacity: 0.3 }} />
              <p>Ask me to explain any part of the report, clarify assumptions, or help interpret the action items.</p>
              <p style={{ fontSize: '0.75rem', fontStyle: 'italic' }}>
                Note: I can only explain this report. I cannot provide new recommendations.
              </p>
            </div>
          )}
          
          {assistantMessages.map((msg, index) => (
            <div 
              key={index} 
              style={{
                marginBottom: '1rem',
                padding: '0.75rem',
                borderRadius: '0.5rem',
                background: msg.role === 'user' ? 'var(--color-gray-100)' : 'var(--color-white)',
                border: msg.role === 'assistant' ? '1px solid var(--color-gray-200)' : 'none'
              }}
            >
              <p style={{ margin: 0, fontSize: '0.875rem' }}>{msg.content}</p>
            </div>
          ))}
          
          {assistantLoading && (
            <div style={{ padding: '0.75rem' }}>
              <div className="processing-spinner" style={{ width: 24, height: 24, borderWidth: 2 }}></div>
            </div>
          )}
        </div>
        
        <form className="assistant-input" onSubmit={handleAssistantSubmit}>
          <input
            type="text"
            className="form-input"
            placeholder="Ask a question..."
            value={assistantInput}
            onChange={(e) => setAssistantInput(e.target.value)}
            disabled={assistantLoading}
          />
          <button 
            type="submit" 
            className="btn btn-primary"
            disabled={!assistantInput.trim() || assistantLoading}
          >
            <Send size={18} />
          </button>
        </form>
      </div>
    </>
  )
}

export default ReportView
