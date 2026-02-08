import { useState, useEffect } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { getAnalyses, clearAllAnalyses } from '../services/api'
import Header from '../components/Header'
import ScrollReveal from '../components/ScrollReveal'
import { FileText, Clock, CheckCircle, XCircle, Trash2 } from 'lucide-react'
import '../styles/History.css'
import '../styles/ScrollReveal.css'

/**
 * History page - Apple-inspired design showing analysis history
 */
function History() {
  const [analyses, setAnalyses] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [showClearModal, setShowClearModal] = useState(false)
  const [clearing, setClearing] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    async function fetchAnalyses() {
      try {
        const data = await getAnalyses()
        setAnalyses(data)
      } catch (err) {
        setError('Failed to load analysis history')
      } finally {
        setLoading(false)
      }
    }
    fetchAnalyses()
  }, [])

  const formatAnalysisType = (type) => {
    return type.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
  }

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const handleClearHistory = async () => {
    setClearing(true)
    try {
      await clearAllAnalyses()
      setAnalyses([])
      setShowClearModal(false)
    } catch (err) {
      setError('Failed to clear history')
    } finally {
      setClearing(false)
    }
  }

  if (loading) {
    return (
      <div className="history-page">
        <Header />
        <div className="history-loading">
          <div className="history-spinner">
            <div className="history-spinner-circle"></div>
            <div className="history-spinner-circle"></div>
          </div>
          <p className="history-loading-text">Loading history</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="history-page">
        <Header />
        <div className="history-error">
          <p>{error}</p>
          <button className="btn-retry" onClick={() => window.location.reload()}>
            Retry
          </button>
        </div>

        {/* Footer */}
        <footer className="landing-footer">
          <div className="footer-content">
            <div className="footer-section">
              <div className="footer-title">
                <img src="/logo_pisqui_nobg.png" alt="Pisqui" className="footer-logo" />
              </div>
              <p>Consulting. Reinvented.</p>
            </div>
            <div className="footer-section">
              <div className="footer-heading">Product</div>
              <Link to="/dashboard">New Analysis</Link>
              <a href="#agents">Agents</a>
              <Link to="/history">Examples</Link>
            </div>
            <div className="footer-section">
              <div className="footer-heading">Analysis</div>
              <span>Market Entry</span>
              <span>Product Launch</span>
              <span>Growth Strategy</span>
            </div>
          </div>
          <div className="footer-bottom">
            <p>Copyright © 2026 Pisqui Inc. All rights reserved.</p>
          </div>
        </footer>
      </div>
    )
  }

  return (
    <div className="history-page">
      <Header />
      <div className="history-container">
        <ScrollReveal animation="fade-up">
          <div className="history-header">
            <div className="history-header-content">
              <h1>Analysis History</h1>
              <p>View and access your previous analyses</p>
            </div>
            <div className="history-header-actions">
              {analyses.length > 0 && (
                <button
                  className="btn-clear-history"
                  onClick={() => setShowClearModal(true)}
                  title="Clear all cached reports"
                >
                  <Trash2 size={16} />
                  Clear History
                </button>
              )}
              <button className="btn-new-analysis" onClick={() => navigate('/dashboard')}>
                New Analysis
              </button>
            </div>
          </div>
        </ScrollReveal>

        {analyses.length === 0 ? (
          <ScrollReveal animation="zoom-in" delay={100}>
            <div className="history-empty">
              <div className="history-empty-icon">
                <FileText size={64} />
              </div>
              <h3>No analyses yet</h3>
              <p>Run your first analysis to see it here</p>
              <button className="btn-new-analysis" onClick={() => navigate('/dashboard')}>
                Start Analysis
              </button>
            </div>
          </ScrollReveal>
        ) : (
          <ScrollReveal animation="fade-up" delay={100}>
            <div className="history-list">
              {analyses.map((analysis, index) => (
                <ScrollReveal key={analysis.analysis_id} animation="fade-up" delay={index * 50}>
                  <div className="history-item">
                    <p className="history-item-company">
                      {analysis.company_name}
                    </p>
                    <p className="history-item-type">
                      {formatAnalysisType(analysis.analysis_type)}
                    </p>
                    <div className="history-item-date">
                      <Clock size={14} />
                      {formatDate(analysis.created_at)}
                    </div>
                    <div className={`history-item-status ${analysis.status === 'completed' ? 'completed' : 'failed'}`}>
                      {analysis.status === 'completed' ? (
                        <>
                          <CheckCircle size={14} />
                          Completed
                        </>
                      ) : (
                        <>
                          <XCircle size={14} />
                          Failed
                        </>
                      )}
                    </div>
                    <button
                      className="btn-view-report"
                      onClick={() => navigate(`/report/${analysis.analysis_id}`)}
                    >
                      View Report
                    </button>
                  </div>
                </ScrollReveal>
              ))}
            </div>
          </ScrollReveal>
        )}
      </div>

      {/* Clear History Confirmation Modal */}
      {showClearModal && (
        <div className="modal-overlay" onClick={() => !clearing && setShowClearModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <h2>Clear Analysis History?</h2>
            <p>
              This will permanently delete all completed and failed analyses from your history.
              This action cannot be undone.
            </p>
            <p><strong>In-progress analyses will not be affected.</strong></p>
            <div className="modal-actions">
              <button
                className="btn-cancel"
                onClick={() => setShowClearModal(false)}
                disabled={clearing}
              >
                Cancel
              </button>
              <button
                className="btn-confirm-delete"
                onClick={handleClearHistory}
                disabled={clearing}
              >
                {clearing ? 'Clearing...' : 'Clear History'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Footer */}
      <footer className="landing-footer">
        <div className="footer-content">
          <div className="footer-section">
            <div className="footer-title">Pisqui</div>
            <p>Consulting. Reinvented.</p>
          </div>
          <div className="footer-section">
            <div className="footer-heading">Product</div>
            <Link to="/dashboard">New Analysis</Link>
            <a href="#agents">Agents</a>
            <Link to="/history">Examples</Link>
          </div>
          <div className="footer-section">
            <div className="footer-heading">Analysis</div>
            <span>Market Entry</span>
            <span>Product Launch</span>
            <span>Growth Strategy</span>
          </div>
        </div>
        <div className="footer-bottom">
          <p>Copyright © 2026 Pisqui Inc. All rights reserved.</p>
        </div>
      </footer>
    </div>
  )
}

export default History
