import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getReport, sendAssistantMessage, getAnalysisStatus } from '../services/api'
import { ArrowLeft, MessageCircle, X, Send } from 'lucide-react'
import { ReportShell } from '../components/report'
import '../styles/ReportView.css'

/**
 * Report view — thin data-fetching shell.
 * Delegates all report rendering to the ReportShell component system.
 * Keeps: data fetching, polling, loading/error states, assistant panel.
 */

function ReportView() {
  const { analysisId } = useParams()
  const navigate = useNavigate()

  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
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
        { at: 60, text: 'Moderator synthesizing report (2-pass deep analysis)...' },
        { at: 100, text: 'Verifying factual grounding of all claims...' },
        { at: 120, text: 'Finalizing — almost there...' },
      ]
      setProcessingPhase(phases[0].text)

      pollRef.current = setInterval(async () => {
        elapsed += 3
        for (let i = phases.length - 1; i >= 0; i--) {
          if (elapsed >= phases[i].at) { setProcessingPhase(phases[i].text); break }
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
        } catch { /* continue polling */ }
        if (elapsed > 600) {
          clearInterval(pollRef.current)
          setProcessing(false)
          setError('Analysis is taking longer than expected. Please check back later.')
        }
      }, 3000)
    }

    fetchReport()
    return () => { if (pollRef.current) clearInterval(pollRef.current) }
  }, [analysisId])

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
    } catch {
      setAssistantMessages(prev => [...prev, { role: 'assistant', content: 'Unable to process your question. Please try again.' }])
    } finally { setAssistantLoading(false) }
  }

  // ── Render states ──

  if (processing) {
    return (
      <div className="report-page">
        <div className="report-loading">
          <div className="report-spinner">
            <div className="report-spinner-circle" />
            <div className="report-spinner-circle" />
          </div>
          <p className="report-loading-text">Analysis in Progress</p>
          <p style={{ color: '#86868b', fontSize: '15px', marginTop: '12px', maxWidth: '400px', textAlign: 'center' }}>
            {processingPhase}
          </p>
          <p style={{ color: '#48484a', fontSize: '13px', marginTop: '8px' }}>
            This typically takes 60–180 seconds
          </p>
        </div>
      </div>
    )
  }

  if (loading) {
    return (
      <div className="report-page">
        <div className="report-loading">
          <div className="report-spinner">
            <div className="report-spinner-circle" />
            <div className="report-spinner-circle" />
          </div>
          <p className="report-loading-text">Loading report...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="report-page">
        <div className="report-error">
          <p>{error}</p>
          <button className="btn-back-dashboard" onClick={() => navigate('/dashboard')}>
            Return to Dashboard
          </button>
        </div>
      </div>
    )
  }

  // ── Main render ──

  const reportData = report.report
  const analysisType = reportData?.analysis_type || report.analysis_type || ''
  const displayName = report.analysis_type_name || analysisType.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())

  const metadata = {
    companyName: reportData?.company_name || '',
    analysisTypeName: displayName,
    generatedAt: reportData?.generated_at || '',
    completedAt: report.completed_at || '',
    confidenceLevel: reportData?.confidence_level || 'Medium',
  }

  return (
    <div className="report-page">
      {/* Navigation bar */}
      <div className="report-nav-bar">
        <button className="btn-back-dashboard" onClick={() => navigate('/dashboard')}>
          <ArrowLeft size={16} /> Dashboard
        </button>
        <button className="btn-assistant" onClick={() => setAssistantOpen(true)}>
          <MessageCircle size={16} /> Assistant
        </button>
      </div>

      {/* Report content via new component system */}
      <ReportShell
        reportData={reportData}
        analysisType={analysisType}
        analysisId={analysisId}
        inputs={report.inputs}
        metadata={metadata}
      />

      {/* Assistant Panel */}
      <div className={`assistant-panel ${assistantOpen ? 'open' : ''}`}>
        <div className="assistant-header">
          <div>
            <strong>Report Assistant</strong>
            <p>Ask questions about the report</p>
          </div>
          <button className="btn-assistant" onClick={() => setAssistantOpen(false)} style={{ padding: '6px' }}>
            <X size={18} />
          </button>
        </div>
        <div className="assistant-content">
          {assistantMessages.length === 0 && (
            <div className="assistant-empty">
              <MessageCircle size={40} />
              <p>Ask me to explain any part of the report, clarify assumptions, or interpret the recommendations.</p>
              <p>Note: I can only explain this report.</p>
            </div>
          )}
          {assistantMessages.map((msg, i) => (
            <div key={i} className={`assistant-message ${msg.role}`}>
              <p style={{ margin: 0 }}>{msg.content}</p>
            </div>
          ))}
          {assistantLoading && (
            <div style={{ padding: '12px' }}>
              <div className="report-spinner" style={{ width: 24, height: 24 }}>
                <div className="report-spinner-circle" />
              </div>
            </div>
          )}
        </div>
        <form className="assistant-input" onSubmit={handleAssistantSubmit}>
          <input
            type="text" placeholder="Ask a question..."
            value={assistantInput} onChange={(e) => setAssistantInput(e.target.value)}
            disabled={assistantLoading}
          />
          <button type="submit" disabled={!assistantInput.trim() || assistantLoading}>
            <Send size={16} />
          </button>
        </form>
      </div>
    </div>
  )
}

export default ReportView
