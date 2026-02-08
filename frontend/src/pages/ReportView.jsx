import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getReport, sendAssistantMessage, getAnalysisStatus } from '../services/api'
import { ArrowLeft, MessageCircle, X, Send, CheckCircle, Loader, ChevronDown, ChevronUp } from 'lucide-react'
import { ReportShell } from '../components/report'
import '../styles/ReportView.css'
import '../styles/ReportView-theme-overrides.css'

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
  const [stageDetail, setStageDetail] = useState([])
  const [currentStage, setCurrentStage] = useState('')
  const [elapsed, setElapsed] = useState(0)
  const [expandedStages, setExpandedStages] = useState({})
  const pollRef = useRef(null)
  const elapsedRef = useRef(null)

  // Assistant state
  const [assistantOpen, setAssistantOpen] = useState(false)
  const [assistantMessages, setAssistantMessages] = useState([])
  const [assistantInput, setAssistantInput] = useState('')
  const [assistantLoading, setAssistantLoading] = useState(false)

  const toggleStage = (key) => {
    setExpandedStages(prev => ({ ...prev, [key]: !prev[key] }))
  }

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
      // Clear any existing timers to avoid duplicates
      if (elapsedRef.current) clearInterval(elapsedRef.current)
      if (pollRef.current) clearInterval(pollRef.current)

      // Elapsed timer
      elapsedRef.current = setInterval(() => {
        setElapsed(prev => prev + 1)
      }, 1000)

      // Poll for status + stages every 2 seconds
      pollRef.current = setInterval(async () => {
        try {
          const status = await getAnalysisStatus(analysisId)
          if (status.stage_detail && status.stage_detail.length > 0) {
            setStageDetail(status.stage_detail)
          }
          if (status.current_stage) {
            setCurrentStage(status.current_stage)
          }
          if (status.status === 'completed') {
            clearInterval(pollRef.current)
            clearInterval(elapsedRef.current)
            const data = await getReport(analysisId)
            setReport(data)
            setProcessing(false)
          } else if (status.status === 'failed') {
            clearInterval(pollRef.current)
            clearInterval(elapsedRef.current)
            setProcessing(false)
            setError('Analysis failed. Please try again.')
          }
        } catch { /* continue polling */ }
      }, 2000)
    }

    fetchReport()
    return () => {
      if (pollRef.current) clearInterval(pollRef.current)
      if (elapsedRef.current) clearInterval(elapsedRef.current)
    }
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
    // Pipeline stages with fallback labels
    const PIPELINE_STAGES = [
      { key: 'problem_framing',   label: 'Problem Framing',      icon: '🎯', desc: 'Defining the decision question and analytical scope' },
      { key: 'kb_retrieval',      label: 'Knowledge Retrieval',   icon: '📚', desc: 'Querying consulting and company knowledge bases' },
      { key: 'rag_retrieval',     label: 'Document Retrieval',    icon: '📄', desc: 'Searching uploaded documents for relevant context' },
      { key: 'research',          label: 'Web Research',          icon: '🔍', desc: 'Desk research to enrich with market data' },
      { key: 'context_assembly',  label: 'Context Assembly',      icon: '🧩', desc: 'Combining all sources into unified context' },
      { key: 'specialists',       label: 'Specialist Analysis',   icon: '🤖', desc: 'Parallel analysis by Strategy, Finance, GTM, Risk agents' },
      { key: 'reviewer',          label: 'Cross-Validation',      icon: '✓',  desc: 'Checking consistency and evidence quality' },
      { key: 'moderator',         label: 'Report Synthesis',      icon: '📊', desc: '2-pass deep analysis with analytical frameworks' },
    ]

    // Build stage map from backend data
    const stageMap = {}
    stageDetail.forEach(s => { stageMap[s.key] = s })

    // Determine which stages to show (only those that appeared or are expected)
    const activeStageKeys = stageDetail.map(s => s.key)
    const visibleStages = PIPELINE_STAGES.filter(ps =>
      activeStageKeys.includes(ps.key) || ps.key === currentStage
    )
    // If no stages from backend yet, show first 3 as pending
    const displayStages = visibleStages.length > 0 ? visibleStages : PIPELINE_STAGES.slice(0, 3)

    // Progress percentage (rough)
    const completedCount = stageDetail.filter(s => s.status === 'completed').length
    const totalExpected = 7  // typical pipeline stages
    const progressPct = Math.min(95, Math.round((completedCount / totalExpected) * 100))

    const formatElapsed = (s) => {
      const m = Math.floor(s / 60)
      const sec = s % 60
      return m > 0 ? `${m}m ${sec}s` : `${sec}s`
    }

    return (
      <div className="report-page">
        <div className="progress-container">
          <div className="progress-header">
            <h1 className="progress-title">Analysis in Progress</h1>
            <p className="progress-subtitle">
              Our multi-agent system is analyzing your data
            </p>
            <div className="progress-timer">{formatElapsed(elapsed)}</div>
          </div>

          {/* Progress bar */}
          <div className="progress-bar-track">
            <div className="progress-bar-fill" style={{ width: `${progressPct}%` }} />
          </div>

          {/* Stage timeline */}
          <div className="progress-timeline">
            {displayStages.map((ps, idx) => {
              const stage = stageMap[ps.key]
              const status = stage?.status || 'pending'
              const detail = stage?.detail || ps.desc
              const isExpanded = expandedStages[ps.key]
              const isLast = idx === displayStages.length - 1

              return (
                <div key={ps.key} className={`progress-stage progress-stage--${status}`}>
                  <div className="progress-stage-line">
                    <div className={`progress-stage-dot progress-stage-dot--${status}`}>
                      {status === 'completed' ? (
                        <CheckCircle size={18} />
                      ) : status === 'running' ? (
                        <Loader size={18} className="stage-spinner" />
                      ) : (
                        <span className="stage-dot-empty" />
                      )}
                    </div>
                    {!isLast && <div className={`progress-stage-connector progress-stage-connector--${status}`} />}
                  </div>
                  <div className="progress-stage-content">
                    <button
                      className="progress-stage-header"
                      onClick={() => stage?.detail && toggleStage(ps.key)}
                    >
                      <div className="progress-stage-info">
                        <span className="progress-stage-label">{ps.label}</span>
                        {status === 'running' && (
                          <span className="progress-stage-badge">Running</span>
                        )}
                        {status === 'completed' && (
                          <span className="progress-stage-badge progress-stage-badge--done">Done</span>
                        )}
                      </div>
                      {stage?.detail && (
                        <span className="progress-stage-chevron">
                          {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                        </span>
                      )}
                    </button>
                    <p className="progress-stage-desc">{ps.desc}</p>
                    {isExpanded && stage?.detail && (
                      <div className="progress-stage-detail">
                        <p>{stage.detail}</p>
                      </div>
                    )}
                  </div>
                </div>
              )
            })}
          </div>

          <p className="progress-hint">
            This typically takes 60–180 seconds depending on complexity and research depth.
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
