import './Appendix.css'

export function Appendix({ reportData, methodology = false }) {
  const appendix = reportData?.appendix

  // Build content regardless of appendix presence
  const frameworks = appendix?.frameworks_applied || []
  const notConducted = appendix?.analyses_not_conducted || []
  const sources = appendix?.data_sources || []
  const limitations = appendix?.key_limitations || []
  const coverage = reportData?.analytical_coverage || ''

  const pipelineTrace = reportData?.pipeline_trace || {}
  const reviewerOutput = reportData?.reviewer_output || {}

  return (
    <div className="rpt-appendix">
      <h3 className="rpt-appendix-title">Appendix &mdash; Analytical Coverage &amp; Limitations</h3>

      {/* Methodology notes */}
      {methodology && (
        <div className="rpt-appendix-subsection">
          <h4 className="rpt-appendix-subtitle">Methodology</h4>
          <div className="rpt-appendix-methodology">
            <p className="rpt-appendix-text">
              This report was produced by a multi-agent AI pipeline consisting of specialized
              analysts (Strategy, GTM, Risk, Finance), a cross-validation Reviewer, and a
              Moderator responsible for final synthesis. All claims were independently verified
              against source materials through an automated grounding process.
            </p>
            {coverage && (
              <p className="rpt-appendix-text">{coverage}</p>
            )}
          </div>
        </div>
      )}

      {/* Pipeline metadata */}
      {pipelineTrace && Object.keys(pipelineTrace).length > 0 && (
        <div className="rpt-appendix-subsection">
          <h4 className="rpt-appendix-subtitle">Analysis Pipeline</h4>
          <div className="rpt-appendix-meta-grid">
            {pipelineTrace.total_duration_seconds && (
              <div className="rpt-appendix-meta-item">
                <span className="rpt-appendix-meta-label">Processing Time</span>
                <span className="rpt-appendix-meta-value">
                  {Math.round(pipelineTrace.total_duration_seconds)}s
                </span>
              </div>
            )}
            {pipelineTrace.model && (
              <div className="rpt-appendix-meta-item">
                <span className="rpt-appendix-meta-label">Model</span>
                <span className="rpt-appendix-meta-value">{pipelineTrace.model}</span>
              </div>
            )}
            {pipelineTrace.total_tokens && (
              <div className="rpt-appendix-meta-item">
                <span className="rpt-appendix-meta-label">Tokens Used</span>
                <span className="rpt-appendix-meta-value">
                  {pipelineTrace.total_tokens.toLocaleString()}
                </span>
              </div>
            )}
          </div>
        </div>
      )}

      {frameworks.length > 0 && (
        <div className="rpt-appendix-subsection">
          <h4 className="rpt-appendix-subtitle">Frameworks Applied</h4>
          <div className="rpt-appendix-badges">
            {frameworks.map((f, i) => (
              <span key={i} className="rpt-appendix-badge">
                {typeof f === 'string' ? f : f.name || JSON.stringify(f)}
              </span>
            ))}
          </div>
        </div>
      )}

      {notConducted.length > 0 && (
        <div className="rpt-appendix-subsection">
          <h4 className="rpt-appendix-subtitle">Analyses Not Conducted</h4>
          <ul className="rpt-appendix-list">
            {notConducted.map((a, i) => (
              <li key={i}>
                <strong>{typeof a === 'string' ? a : a.name || ''}</strong>
                {a.reason ? `: ${a.reason}` : ''}
              </li>
            ))}
          </ul>
        </div>
      )}

      {sources.length > 0 && (
        <div className="rpt-appendix-subsection">
          <h4 className="rpt-appendix-subtitle">Data Sources</h4>
          <ul className="rpt-appendix-list">
            {sources.map((s, i) => {
              if (typeof s === 'string') return <li key={i}>{s}</li>
              const title = s.title || s.name || 'Source'
              const desc = s.description || ''
              const type = s.source_type || s.type || ''
              return (
                <li key={i}>
                  <strong>{title}</strong>
                  {type && <span style={{ fontStyle: 'italic', marginLeft: '8px', opacity: 0.7 }}>({type})</span>}
                  {desc && <span> — {desc}</span>}
                </li>
              )
            })}
          </ul>
        </div>
      )}

      {limitations.length > 0 && (
        <div className="rpt-appendix-subsection">
          <h4 className="rpt-appendix-subtitle">Key Limitations</h4>
          <ul className="rpt-appendix-list">
            {limitations.map((l, i) => (
              <li key={i}>{typeof l === 'string' ? l : JSON.stringify(l)}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Assumptions summary from reviewer if available */}
      {reviewerOutput?.section_confidence && Array.isArray(reviewerOutput.section_confidence) && (
        <div className="rpt-appendix-subsection">
          <h4 className="rpt-appendix-subtitle">Section Confidence Assessment</h4>
          <div className="rpt-appendix-confidence-grid">
            {reviewerOutput.section_confidence.map((sc, i) => (
              <div key={i} className="rpt-appendix-confidence-item">
                <span className="rpt-appendix-confidence-section">{sc.section || sc.section_name}</span>
                <span className={`rpt-appendix-confidence-level rpt-appendix-confidence-level--${(sc.confidence || sc.level || '').toLowerCase()}`}>
                  {sc.confidence || sc.level || 'N/A'}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="rpt-appendix-disclaimer">
        <p>
          This analysis is produced by automated AI agents and should not be treated as definitive
          consulting advice. All strategic decisions should be validated with domain experts and
          primary data sources. The confidence levels indicated reflect the AI system&apos;s
          self-assessment of evidence quality and do not constitute a guarantee of accuracy.
        </p>
      </div>
    </div>
  )
}
