/**
 * Architecture Diagrams — SVG-based visual components for the How It Works page.
 *
 * Four diagrams:
 *   1. PipelineFlow      — 3-phase horizontal pipeline
 *   2. AgentSystem       — Radial hub-and-spoke agent layout
 *   3. KnowledgeArch     — Three-pillar knowledge architecture
 *   4. QualityPipeline   — Vertical quality assurance funnel + comparison
 */
import '../styles/HowItWorks.css'

/* ------------------------------------------------------------------ */
/*  1. Pipeline Flow                                                   */
/* ------------------------------------------------------------------ */
export function PipelineFlow() {
  const phases = [
    {
      id: 'enrich',
      label: 'Enrichment',
      color: '#3b82f6',
      steps: ['Frame Problem', 'Retrieve Knowledge', 'Research Gaps'],
    },
    {
      id: 'analyze',
      label: 'Parallel Analysis',
      color: '#bf4800',
      steps: ['Strategy', 'GTM', 'Risk', 'Finance'],
    },
    {
      id: 'synth',
      label: 'Validation & Synthesis',
      color: '#10b981',
      steps: ['Review Claims', 'Synthesize Report', 'Ground Check'],
    },
  ]

  return (
    <div className="diagram-pipeline">
      {phases.map((phase, pi) => (
        <div key={phase.id} className="pipeline-phase" style={{ '--phase-delay': `${pi * 0.2}s`, '--phase-color': phase.color }}>
          <div className="phase-badge">{`Phase ${pi + 1}`}</div>
          <h4 className="phase-label">{phase.label}</h4>
          <div className="phase-steps">
            {phase.steps.map((step, si) => (
              <div key={si} className="phase-step-chip" style={{ animationDelay: `${pi * 0.2 + si * 0.08}s` }}>
                <span className="chip-dot" style={{ background: phase.color }} />
                {step}
              </div>
            ))}
          </div>
          {pi < phases.length - 1 && (
            <div className="phase-connector">
              <svg width="48" height="24" viewBox="0 0 48 24">
                <path d="M0 12 L40 12" stroke="var(--svg-line-subtle)" strokeWidth="2" fill="none" />
                <path d="M32 4 L44 12 L32 20" stroke="var(--svg-line-medium)" strokeWidth="2" fill="none" />
                <circle cx="6" cy="12" r="3" fill={phase.color} className="pulse-dot" />
              </svg>
            </div>
          )}
        </div>
      ))}
    </div>
  )
}

/* ------------------------------------------------------------------ */
/*  2. Agent System (radial) — with Knowledge Bases                    */
/* ------------------------------------------------------------------ */
export function AgentSystem() {
  const cx = 380, cy = 340, rInner = 130, rOuter = 250

  const controlAgents = [
    { label: 'Reviewer', angle: 220, desc: 'Validates claims' },
    { label: 'Moderator', angle: 340, desc: 'Synthesizes report' },
  ]

  const specialists = [
    { label: 'Strategy', angle: 20 },
    { label: 'Research', angle: 92 },
    { label: 'GTM', angle: 164 },
    { label: 'Risk', angle: 236 },
    { label: 'Finance', angle: 308 },
  ]

  /* Knowledge bases — positioned on the left side, feeding into the system */
  const knowledgeBases = [
    { label: 'CKB', desc: 'Consulting Knowledge', color: '#3b82f6', y: 140 },
    { label: 'CoKB', desc: 'Company Documents', color: '#a855f7', y: 280 },
    { label: 'WEB', desc: 'Live Research', color: '#10b981', y: 420 },
  ]

  const toXY = (angle, r) => ({
    x: cx + r * Math.cos((angle - 90) * Math.PI / 180),
    y: cy + r * Math.sin((angle - 90) * Math.PI / 180),
  })

  return (
    <div className="diagram-agents">
      <svg viewBox="0 0 760 680" className="agent-svg">
        <defs>
          {/* Glow filters */}
          <filter id="glow-green" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="4" result="blur" />
            <feComposite in="SourceGraphic" in2="blur" operator="over" />
          </filter>
          <filter id="glow-orange" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="4" result="blur" />
            <feComposite in="SourceGraphic" in2="blur" operator="over" />
          </filter>
          <filter id="glow-blue" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="3" result="blur" />
            <feComposite in="SourceGraphic" in2="blur" operator="over" />
          </filter>
          {/* Arrow marker */}
          <marker id="arrow-kb" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 0 L 10 5 L 0 10 z" fill="var(--svg-line-medium)" />
          </marker>
        </defs>

        {/* Outer orbit ring */}
        <circle cx={cx} cy={cy} r={rOuter} fill="none" stroke="var(--svg-line-subtle)" strokeWidth="1.5" strokeDasharray="8 5" />
        {/* Inner orbit ring */}
        <circle cx={cx} cy={cy} r={rInner} fill="none" stroke="var(--svg-line-medium)" strokeWidth="1.5" />

        {/* Knowledge base feed lines → Orchestrator */}
        {knowledgeBases.map((kb, i) => (
          <line key={`kb-line-${i}`} x1={90} y1={kb.y} x2={cx - 48} y2={cy}
            stroke={kb.color} strokeWidth="1.5" strokeOpacity="0.25"
            strokeDasharray="6 4" markerEnd="url(#arrow-kb)" />
        ))}

        {/* Lines from center to control agents */}
        {controlAgents.map((a, i) => {
          const p = toXY(a.angle, rInner)
          return <line key={`cl-${i}`} x1={cx} y1={cy} x2={p.x} y2={p.y} stroke="rgba(16,185,129,0.5)" strokeWidth="2" />
        })}

        {/* Lines from center to specialists */}
        {specialists.map((a, i) => {
          const p = toXY(a.angle, rOuter)
          return <line key={`sl-${i}`} x1={cx} y1={cy} x2={p.x} y2={p.y} stroke="rgba(191,72,0,0.35)" strokeWidth="1.5" strokeDasharray="6 4" />
        })}

        {/* Center node — Orchestrator */}
        <circle cx={cx} cy={cy} r="46" fill="var(--svg-orchestrator-fill)" stroke="var(--svg-line-medium)" strokeWidth="2" />
        <text x={cx} y={cy - 8} textAnchor="middle" fill="var(--color-text-primary)" fontSize="13" fontWeight="700">Orchestrator</text>
        <text x={cx} y={cy + 10} textAnchor="middle" fill="var(--svg-text-faint)" fontSize="10">Pipeline Engine</text>

        {/* Control agents */}
        {controlAgents.map((a, i) => {
          const p = toXY(a.angle, rInner)
          return (
            <g key={`ca-${i}`} className="agent-node" style={{ animationDelay: `${0.3 + i * 0.15}s` }}>
              <circle cx={p.x} cy={p.y} r="38" fill="var(--svg-control-fill)" stroke="#10b981" strokeWidth="2" filter="url(#glow-green)" />
              <text x={p.x} y={p.y - 6} textAnchor="middle" fill="#10b981" fontSize="12" fontWeight="700">{a.label}</text>
              <text x={p.x} y={p.y + 10} textAnchor="middle" fill="var(--svg-text-faint)" fontSize="9">{a.desc}</text>
            </g>
          )
        })}

        {/* Specialist agents */}
        {specialists.map((a, i) => {
          const p = toXY(a.angle, rOuter)
          return (
            <g key={`sa-${i}`} className="agent-node" style={{ animationDelay: `${0.6 + i * 0.12}s` }}>
              <circle cx={p.x} cy={p.y} r="40" fill="var(--svg-specialist-fill)" stroke="#bf4800" strokeWidth="2" filter="url(#glow-orange)" />
              <text x={p.x} y={p.y + 5} textAnchor="middle" fill="#bf4800" fontSize="13" fontWeight="700">{a.label}</text>
            </g>
          )
        })}

        {/* Knowledge base nodes — left column */}
        {knowledgeBases.map((kb, i) => (
          <g key={`kb-${i}`} className="agent-node" style={{ animationDelay: `${0.1 + i * 0.15}s` }}>
            <rect x="20" y={kb.y - 32} width="140" height="64" rx="14" fill="var(--svg-kb-fill)" stroke={kb.color} strokeWidth="1.5" strokeOpacity="0.5" />
            <rect x="30" y={kb.y - 18} width="36" height="20" rx="6" fill={kb.color} fillOpacity="0.15" />
            <text x="48" y={kb.y - 3} textAnchor="middle" fill={kb.color} fontSize="10" fontWeight="700">{kb.label}</text>
            <text x="100" y={kb.y + 16} textAnchor="middle" fill="var(--color-text-secondary)" fontSize="9.5">{kb.desc}</text>
          </g>
        ))}

        {/* Legend */}
        <g transform="translate(20, 620)">
          <circle cx="6" cy="0" r="5" fill="none" stroke="#10b981" strokeWidth="1.5" />
          <text x="18" y="4" fill="var(--svg-text-faint)" fontSize="10">Control Agents</text>
          <circle cx="140" cy="0" r="5" fill="none" stroke="#bf4800" strokeWidth="1.5" />
          <text x="152" y="4" fill="var(--svg-text-faint)" fontSize="10">Specialist Agents</text>
          <rect x="270" y="-5" width="10" height="10" rx="3" fill="none" stroke="#3b82f6" strokeWidth="1.5" />
          <text x="286" y="4" fill="var(--svg-text-faint)" fontSize="10">Knowledge Bases</text>
        </g>
      </svg>

      <div className="agent-callout">
        <div className="callout-icon">
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
            <path d="M10 2v16M2 10h16" stroke="#bf4800" strokeWidth="2" strokeLinecap="round" />
          </svg>
        </div>
        <p>Specialists work in <strong>complete isolation</strong> — they never see each other's output. This prevents groupthink and ensures independent analysis. Knowledge bases feed structured evidence into the orchestrator before analysis begins.</p>
      </div>
    </div>
  )
}

/* ------------------------------------------------------------------ */
/*  3. Knowledge Architecture                                          */
/* ------------------------------------------------------------------ */
export function KnowledgeArch() {
  const pillars = [
    {
      id: 'ckb',
      title: 'Consulting Knowledge',
      abbr: 'CKB',
      color: '#3b82f6',
      desc: 'Battle-tested methodologies',
      items: ['Analysis contracts & truth objects', 'Evidence mapping & traceability', 'Risk & kill-criteria frameworks', 'Confidence calibration models'],
    },
    {
      id: 'cokb',
      title: 'Company Documents',
      abbr: 'CoKB',
      color: '#bf4800',
      desc: 'Your proprietary data',
      items: ['Business Plans', 'Financial Reports', 'Market Research', 'Strategic Memos'],
    },
    {
      id: 'research',
      title: 'Live Research',
      abbr: 'WEB',
      color: '#10b981',
      desc: 'Real-time external evidence',
      items: ['Industry Reports', 'Market Data', 'Competitor Intel', 'Regulatory Updates'],
    },
  ]

  const tags = [
    { label: 'USER DATA', color: '#a1a1a6' },
    { label: 'CKB', color: '#3b82f6' },
    { label: 'CoKB', color: '#bf4800' },
    { label: 'RESEARCH', color: '#10b981' },
    { label: 'INFERENCE', color: '#86868b' },
  ]

  return (
    <div className="diagram-knowledge">
      <div className="knowledge-pillars">
        {pillars.map((p, i) => (
          <div key={p.id} className="knowledge-pillar" style={{ '--pillar-color': p.color, animationDelay: `${i * 0.15}s` }}>
            <div className="pillar-header">
              <span className="pillar-abbr" style={{ background: p.color }}>{p.abbr}</span>
              <h4>{p.title}</h4>
            </div>
            <p className="pillar-desc">{p.desc}</p>
            <ul className="pillar-items">
              {p.items.map((item, j) => (
                <li key={j}>{item}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      {/* Evidence tagging bar */}
      <div className="evidence-bar">
        <p className="evidence-bar-label">Every claim is tagged with its source</p>
        <div className="evidence-tags">
          {tags.map((t, i) => (
            <span key={i} className="evidence-tag" style={{ borderColor: t.color, color: t.color }}>
              [{t.label}]
            </span>
          ))}
        </div>
      </div>
    </div>
  )
}

/* ------------------------------------------------------------------ */
/*  4. Quality Pipeline + Comparison                                   */
/* ------------------------------------------------------------------ */
export function QualityPipeline() {
  const layers = [
    { label: 'Structured Schemas', desc: 'Every output validated against Pydantic models', icon: '{ }' },
    { label: 'Evidence Tagging', desc: 'Claims traced to sources — no unsourced assertions', icon: '#' },
    { label: 'Independent Review', desc: 'Reviewer agent validates all claims separately', icon: '\u2713' },
    { label: 'Grounding Check', desc: 'Post-synthesis hallucination detection and correction', icon: '\u26A0' },
  ]

  const comparison = [
    { label: 'Source traceability', us: true, them: false },
    { label: 'Multi-agent validation', us: true, them: false },
    { label: 'Structured truth objects', us: true, them: false },
    { label: 'Hallucination detection', us: true, them: false },
    { label: 'Methodology grounding', us: true, them: false },
    { label: 'Confidence calibration', us: true, them: false },
  ]

  return (
    <div className="diagram-quality">
      {/* Funnel layers */}
      <div className="quality-layers">
        {layers.map((l, i) => (
          <div key={i} className="quality-layer" style={{ animationDelay: `${i * 0.12}s` }}>
            <div className="layer-icon">{l.icon}</div>
            <div className="layer-text">
              <h5>{l.label}</h5>
              <p>{l.desc}</p>
            </div>
            {i < layers.length - 1 && (
              <div className="layer-arrow">
                <svg width="24" height="24" viewBox="0 0 24 24">
                  <path d="M12 4v12M6 12l6 6 6-6" stroke="var(--svg-line-medium)" strokeWidth="2" fill="none" strokeLinecap="round" />
                </svg>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Comparison table */}
      <div className="quality-comparison">
        <div className="comparison-header">
          <span />
          <span className="comp-label comp-us">Pisqui</span>
          <span className="comp-label comp-them">LLM Wrapper</span>
        </div>
        {comparison.map((row, i) => (
          <div key={i} className="comparison-row" style={{ animationDelay: `${0.4 + i * 0.06}s` }}>
            <span className="comp-feature">{row.label}</span>
            <span className="comp-check comp-yes">{'\u2713'}</span>
            <span className="comp-check comp-no">{'\u2717'}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
