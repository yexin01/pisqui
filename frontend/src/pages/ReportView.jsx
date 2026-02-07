import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getReport, downloadPdf, sendAssistantMessage, getAnalysisStatus } from '../services/api'
import {
  Download, MessageCircle, X, Send, ArrowLeft,
  TrendingUp, Globe, Shield, Target, Zap, AlertTriangle,
  CheckCircle, BarChart3, Compass, Lock, Eye, Award,
  Building2, Users, DollarSign, Clock, MapPin
} from 'lucide-react'
import { SWOTMatrix, PESTELRadar, FiveForces, AttractivenessBar } from '../components/AnalyticsCharts'
import '../styles/ReportView.css'

/**
 * Report view — premium consulting-grade report display.
 *
 * Supports:
 * - market_entry → 11-section visual layout
 * - (legacy)     → old 6-section layout
 */

// =========================================================================
// Market Entry section config with icons and accent colors
// =========================================================================

const ME_SECTIONS = [
  { key: 'executive_summary',             label: 'Executive Summary',             icon: Award,        accent: '#6366f1', tag: 'OVERVIEW' },
  { key: 'market_definition',             label: 'Market Definition',             icon: MapPin,       accent: '#8b5cf6', tag: 'SCOPE' },
  { key: 'market_size_and_attractiveness', label: 'Market Size & Attractiveness', icon: BarChart3,    accent: '#10b981', tag: 'SIZING' },
  { key: 'competitive_landscape',         label: 'Competitive Landscape',         icon: Users,        accent: '#f59e0b', tag: 'COMPETITION' },
  { key: 'entry_barriers',               label: 'Entry Barriers',               icon: Lock,         accent: '#ef4444', tag: 'BARRIERS' },
  { key: 'entry_options',                label: 'Entry Options',                icon: Compass,      accent: '#3b82f6', tag: 'OPTIONS' },
  { key: 'recommendation',               label: 'Recommendation',               icon: Target,       accent: '#bf4800', tag: 'DECISION', highlight: true },
  { key: 'key_assumptions',              label: 'Key Assumptions',              icon: Eye,          accent: '#8b5cf6', tag: 'ASSUMPTIONS' },
  { key: 'key_risks',                    label: 'Key Risks',                    icon: AlertTriangle, accent: '#ef4444', tag: 'RISKS' },
  { key: 'kill_criteria',                label: 'Kill Criteria',                icon: Shield,       accent: '#dc2626', tag: 'STOP CONDITIONS' },
  { key: 'confidence_assessment',        label: 'Confidence Assessment',        icon: CheckCircle,  accent: '#10b981', tag: 'CONFIDENCE' },
]


// =========================================================================
// Smart text renderer — detects structure in plain text
// =========================================================================

function RichText({ text, accent }) {
  if (!text) return <p className="rt-empty">No data available for this section.</p>

  // Split into blocks by double newline
  const blocks = text.split(/\n{2,}/)

  return (
    <div className="rt-container">
      {blocks.map((block, bi) => {
        const trimmed = block.trim()
        if (!trimmed) return null

        // Detect numbered list block (lines starting with 1. 2. etc)
        const numberedLines = trimmed.split('\n').filter(l => /^\d+[\.\)]\s/.test(l.trim()))
        if (numberedLines.length >= 2) {
          return (
            <div key={bi} className="rt-list-block">
              {trimmed.split('\n').map((line, li) => {
                const match = line.trim().match(/^(\d+)[\.\)]\s*(.+)/)
                if (match) {
                  // Check if it has sub-parts separated by |
                  const parts = match[2].split(' | ')
                  if (parts.length > 1) {
                    return (
                      <div key={li} className="rt-list-item-rich" style={{ '--item-accent': accent }}>
                        <span className="rt-list-num">{match[1]}</span>
                        <div className="rt-list-content">
                          <div className="rt-list-title">{parts[0]}</div>
                          <div className="rt-list-details">
                            {parts.slice(1).map((p, pi) => (
                              <span key={pi} className="rt-detail-tag">{p.trim()}</span>
                            ))}
                          </div>
                        </div>
                      </div>
                    )
                  }
                  return (
                    <div key={li} className="rt-list-item" style={{ '--item-accent': accent }}>
                      <span className="rt-list-num">{match[1]}</span>
                      <span className="rt-list-text">{match[2]}</span>
                    </div>
                  )
                }
                // Non-numbered line in a numbered block — treat as paragraph
                if (line.trim()) {
                  return <p key={li} className="rt-paragraph">{line.trim()}</p>
                }
                return null
              })}
            </div>
          )
        }

        // Detect bullet list (lines starting with - or *)
        const bulletLines = trimmed.split('\n').filter(l => /^[-*•]\s/.test(l.trim()))
        if (bulletLines.length >= 2) {
          return (
            <div key={bi} className="rt-bullet-block">
              {trimmed.split('\n').map((line, li) => {
                const match = line.trim().match(/^[-*•]\s*(.+)/)
                if (match) {
                  return (
                    <div key={li} className="rt-bullet-item" style={{ '--item-accent': accent }}>
                      <span className="rt-bullet-dot" />
                      <span className="rt-bullet-text">{match[1]}</span>
                    </div>
                  )
                }
                if (line.trim()) {
                  return <p key={li} className="rt-paragraph">{line.trim()}</p>
                }
                return null
              })}
            </div>
          )
        }

        // Regular paragraph
        return (
          <p key={bi} className="rt-paragraph">
            {trimmed.split('\n').map((line, j) => (
              <span key={j}>
                {line}
                {j < trimmed.split('\n').length - 1 && <br />}
              </span>
            ))}
          </p>
        )
      })}
    </div>
  )
}


// =========================================================================
// Confidence meter visual
// =========================================================================

function ConfidenceMeter({ level }) {
  const normalized = (level || 'medium').toLowerCase()
  const config = {
    high:   { pct: 85, color: '#10b981', label: 'High Confidence' },
    medium: { pct: 55, color: '#f59e0b', label: 'Medium Confidence' },
    low:    { pct: 25, color: '#ef4444', label: 'Low Confidence' },
  }
  const c = config[normalized] || config.medium
  const radius = 54
  const circumference = 2 * Math.PI * radius
  const offset = circumference - (c.pct / 100) * circumference

  return (
    <div className="confidence-meter">
      <svg width="140" height="140" viewBox="0 0 140 140">
        <circle cx="70" cy="70" r={radius} fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="8" />
        <circle
          cx="70" cy="70" r={radius} fill="none"
          stroke={c.color} strokeWidth="8" strokeLinecap="round"
          strokeDasharray={circumference} strokeDashoffset={offset}
          transform="rotate(-90 70 70)"
          style={{ transition: 'stroke-dashoffset 1.2s ease' }}
        />
        <text x="70" y="66" textAnchor="middle" fill={c.color} fontSize="28" fontWeight="700">
          {c.pct}%
        </text>
        <text x="70" y="88" textAnchor="middle" fill="#86868b" fontSize="11" fontWeight="500">
          {c.label.toUpperCase()}
        </text>
      </svg>
    </div>
  )
}


// =========================================================================
// Pipeline info bar
// =========================================================================

function PipelineBar({ reportData }) {
  const items = [
    { icon: Building2, label: reportData?.company_name || '—', sub: 'Company' },
    { icon: Globe, label: 'Market Entry', sub: 'Analysis Type' },
    { icon: Clock, label: new Date(reportData?.generated_at || Date.now()).toLocaleDateString(), sub: 'Generated' },
  ]
  return (
    <div className="pipeline-bar">
      {items.map((item, i) => (
        <div key={i} className="pipeline-bar-item">
          <item.icon size={18} strokeWidth={1.5} />
          <div>
            <div className="pipeline-bar-value">{item.label}</div>
            <div className="pipeline-bar-label">{item.sub}</div>
          </div>
        </div>
      ))}
    </div>
  )
}


// =========================================================================
// Market Entry layout (11 sections — visual)
// =========================================================================

function AppendixSection({ reportData }) {
  const appendix = reportData?.appendix
  if (!appendix || typeof appendix !== 'object') return null

  const frameworks = appendix.frameworks_applied || []
  const notConducted = appendix.analyses_not_conducted || []
  const sources = appendix.data_sources || []
  const limitations = appendix.key_limitations || []

  const hasContent = frameworks.length > 0 || notConducted.length > 0 || sources.length > 0 || limitations.length > 0
  if (!hasContent) return null

  return (
    <div className="appendix-section">
      <h3 className="appendix-title">Appendix — Analytical Coverage & Limitations</h3>

      {frameworks.length > 0 && (
        <div className="appendix-subsection">
          <h4 className="appendix-subtitle">Frameworks Applied</h4>
          <div>{frameworks.map((f, i) => <span key={i} className="appendix-badge">{typeof f === 'string' ? f : f.name || JSON.stringify(f)}</span>)}</div>
        </div>
      )}

      {notConducted.length > 0 && (
        <div className="appendix-subsection">
          <h4 className="appendix-subtitle">Analyses Not Conducted</h4>
          <ul className="appendix-list">
            {notConducted.map((a, i) => (
              <li key={i}><strong>{typeof a === 'string' ? a : a.name || ''}</strong>{a.reason ? `: ${a.reason}` : ''}</li>
            ))}
          </ul>
        </div>
      )}

      {sources.length > 0 && (
        <div className="appendix-subsection">
          <h4 className="appendix-subtitle">Data Sources</h4>
          <ul className="appendix-list">
            {sources.map((s, i) => <li key={i}>{typeof s === 'string' ? s : JSON.stringify(s)}</li>)}
          </ul>
        </div>
      )}

      {limitations.length > 0 && (
        <div className="appendix-subsection">
          <h4 className="appendix-subtitle">Key Limitations</h4>
          <ul className="appendix-list">
            {limitations.map((l, i) => <li key={i}>{typeof l === 'string' ? l : JSON.stringify(l)}</li>)}
          </ul>
        </div>
      )}
    </div>
  )
}


function MarketEntryLayout({ reportData }) {
  const confidenceLevel = reportData?.confidence_level || 'Medium'

  // Check for structured analytics data
  const hasSwot = reportData?.swot_analysis && typeof reportData.swot_analysis === 'object' && Object.keys(reportData.swot_analysis).length > 0
  const hasPestel = reportData?.pestel_analysis && typeof reportData.pestel_analysis === 'object' && Object.keys(reportData.pestel_analysis).length > 0
  const hasFiveForces = reportData?.porters_five_forces && typeof reportData.porters_five_forces === 'object' && Object.keys(reportData.porters_five_forces).length > 0
  const hasAttractiveness = reportData?.market_attractiveness_score && typeof reportData.market_attractiveness_score === 'object' && Object.keys(reportData.market_attractiveness_score).length > 0
  const hasCharts = hasSwot || hasPestel || hasFiveForces || hasAttractiveness

  return (
    <div className="report-content">
      {/* Pipeline info */}
      <PipelineBar reportData={reportData} />

      {ME_SECTIONS.map(({ key, label, icon: Icon, accent, tag, highlight }, idx) => {
        const content = reportData[key]
        const isConfidence = key === 'confidence_assessment'

        return (
          <section className={`report-section ${highlight ? 'report-section--highlight' : ''}`} key={key}>
            {/* Section header */}
            <div className="report-section-header">
              <div className="report-section-icon" style={{ '--section-accent': accent }}>
                <Icon size={22} strokeWidth={1.8} />
              </div>
              <div className="report-section-titles">
                <span className="report-section-tag" style={{ color: accent }}>{tag}</span>
                <h3 className="report-section-title">
                  <span style={{ color: accent }}>{idx + 1}.</span> {label}
                </h3>
              </div>
            </div>

            {/* Confidence section gets special visual */}
            {isConfidence && (
              <div className="confidence-visual">
                <ConfidenceMeter level={confidenceLevel} />
              </div>
            )}

            {/* Recommendation gets highlight box */}
            {highlight && content ? (
              <div className="recommendation-box">
                <RichText text={content} accent={accent} />
              </div>
            ) : (
              <RichText text={content} accent={accent} />
            )}
          </section>
        )
      })}

      {/* ── Analytical Frameworks (Charts) ─── */}
      {hasCharts && (
        <section className="report-section" style={{ background: '#0d0d0e', border: '1px solid rgba(99,102,241,0.1)' }}>
          <div className="report-section-header">
            <div className="report-section-icon" style={{ '--section-accent': '#6366f1' }}>
              <BarChart3 size={22} strokeWidth={1.8} />
            </div>
            <div className="report-section-titles">
              <span className="report-section-tag" style={{ color: '#6366f1' }}>ANALYTICS</span>
              <h3 className="report-section-title">
                <span style={{ color: '#6366f1' }}>12.</span> Analytical Frameworks
              </h3>
            </div>
          </div>
          {hasAttractiveness && <AttractivenessBar data={reportData.market_attractiveness_score} />}
          {hasSwot && <SWOTMatrix data={reportData.swot_analysis} />}
          {hasPestel && <PESTELRadar data={reportData.pestel_analysis} />}
          {hasFiveForces && <FiveForces data={reportData.porters_five_forces} />}
        </section>
      )}

      {/* ── Appendix ─── */}
      <AppendixSection reportData={reportData} />
    </div>
  )
}


// =========================================================================
// Legacy layout (old 6 sections — kept minimal)
// =========================================================================

function LegacyLayout({ reportData }) {
  return (
    <div className="report-content">
      <section className="report-section">
        <h3 className="report-section-title"><span>1.</span> Executive Decision Summary</h3>
        <p>{reportData.executive_decision_summary}</p>
      </section>
      <section className="report-section">
        <h3 className="report-section-title"><span>2.</span> Recommended Option</h3>
        <div className="recommendation-box"><p>{reportData.recommended_option}</p></div>
      </section>
      <section className="report-section">
        <h3 className="report-section-title"><span>3.</span> Alternatives Considered</h3>
        {reportData.alternatives_considered?.map((alt, i) => (
          <div key={i} className="alternative-card">
            <h4>Alternative {i + 1}: {alt.option}</h4>
            {alt.description && <p className="text-muted">{alt.description}</p>}
          </div>
        ))}
      </section>
      <section className="report-section">
        <h3 className="report-section-title"><span>4.</span> Key Assumptions</h3>
        <ul className="assumptions-list">
          {reportData.key_assumptions?.map((a, i) => <li key={i}>{a}</li>)}
        </ul>
      </section>
      <section className="report-section">
        <h3 className="report-section-title"><span>5.</span> Top 3 Actions</h3>
        <p>{JSON.stringify(reportData.top_actions)}</p>
      </section>
      <section className="report-section">
        <h3 className="report-section-title"><span>6.</span> Risks &amp; Mitigations</h3>
        <p>{JSON.stringify(reportData.risks_mitigations)}</p>
      </section>
    </div>
  )
}


// =========================================================================
// Main component
// =========================================================================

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

  const handleDownloadPdf = async () => {
    setDownloading(true)
    try { await downloadPdf(analysisId) }
    catch { alert('Failed to download PDF.') }
    finally { setDownloading(false) }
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
  const isMarketEntry = analysisType === 'market_entry'
  const displayName = report.analysis_type_name || analysisType.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
  const confidenceLevel = reportData?.confidence_level || 'Medium'
  const getConfClass = (l) => ({ high: 'confidence-high', medium: 'confidence-medium', low: 'confidence-low' }[(l||'').toLowerCase()] || 'confidence-medium')

  return (
    <div className="report-page">
      <div className="report-container">
        {/* Actions bar */}
        <div className="report-header-actions">
          <button className="btn-back-dashboard" onClick={() => navigate('/dashboard')}>
            <ArrowLeft size={16} /> Dashboard
          </button>
          <div className="report-header-buttons">
            <button className="btn-assistant" onClick={() => setAssistantOpen(true)}>
              <MessageCircle size={16} /> Assistant
            </button>
            <button className="btn-download" onClick={handleDownloadPdf} disabled={downloading}>
              <Download size={16} />
              {downloading ? 'Generating...' : 'Download PDF'}
            </button>
          </div>
        </div>

        {/* Hero title */}
        <div className="report-title-section">
          <h1 className="report-title">{displayName}</h1>
          <div className="report-meta">
            <span className={`confidence-badge ${getConfClass(confidenceLevel)}`}>
              {confidenceLevel} Confidence
            </span>
          </div>
          <p style={{ color: '#48484a', fontSize: '14px', marginTop: '20px', maxWidth: '600px', marginLeft: 'auto', marginRight: 'auto', lineHeight: '1.6' }}>
            Produced by a deterministic 3-phase multi-agent pipeline: Research &amp; Enrichment, Specialist Analysis (Strategy, GTM, Risk, Finance), Reviewer Validation &amp; Moderator Synthesis.
          </p>
        </div>

        {/* Report body */}
        {isMarketEntry
          ? <MarketEntryLayout reportData={reportData} />
          : <LegacyLayout reportData={reportData} />
        }
      </div>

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
