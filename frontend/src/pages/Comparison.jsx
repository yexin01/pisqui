import { Link } from 'react-router-dom'
import { ArrowLeft, ArrowRight } from 'lucide-react'
import ScrollReveal from '../components/ScrollReveal'
import '../styles/Comparison.css'
import '../styles/ScrollReveal.css'

/* ── Data ──────────────────────────────────────────────────── */

const headToHead = [
  { metric: 'Typical cost', consulting: '€50k – €150k+', pisqui: '< €50', winner: 'pisqui' },
  { metric: 'Timeline', consulting: '6 – 12 weeks', pisqui: 'Minutes', winner: 'pisqui' },
  { metric: 'Accessibility', consulting: 'Enterprise only', pisqui: 'Self-serve', winner: 'pisqui' },
  { metric: 'Evidence traceability', consulting: '~70 – 80%', pisqui: '~95%', winner: 'pisqui' },
  { metric: 'Strategic nuance', consulting: '100%', pisqui: '~55%', winner: 'consulting' },
  { metric: 'Overall quality', consulting: '100%', pisqui: '~75 – 80%', winner: 'draw' },
]

const categories = [
  {
    name: 'Traditional Consulting',
    examples: 'McKinsey, BCG, Bain, Boutique firms',
    color: '#6366f1',
    strengths: ['Deep methodological rigor', 'Decision-grade outputs', 'Executive credibility'],
    gaps: ['€50k+ minimum', '6-12 weeks', 'Inaccessible to SMEs', 'Opaque process'],
  },
  {
    name: 'Market Intel Platforms',
    examples: 'CB Insights, AlphaSense, Crayon, Gartner',
    color: '#06b6d4',
    strengths: ['Large proprietary datasets', 'Automated trend detection', 'Signal discovery'],
    gaps: ['No full analysis', 'Fragmented insights', 'No risk/kill criteria', 'No synthesis'],
  },
  {
    name: 'AI Assistants',
    examples: 'Perplexity, Notion AI, Copilot for Business',
    color: '#8b5cf6',
    strengths: ['Fast & low cost', 'Good summarization', 'Easy to use'],
    gaps: ['Unstructured output', 'No methodology', 'No validation', 'Not decision-grade'],
  },
  {
    name: 'Agent Frameworks',
    examples: 'AutoGPT, LangChain Agents, MetaGPT',
    color: '#f59e0b',
    strengths: ['Modular architecture', 'Automation potential', 'Open-source tooling'],
    gaps: ['Generic by design', 'No consulting methodology', 'High variance', 'Low auditability'],
  },
]


/* ── Quadrant Matrix ────────────────────────────────────────── */

function QuadrantMatrix() {
  /*
   *  Y-axis: Analytical Rigor (Low → High)
   *  X-axis: Accessibility & Speed (Low → High)
   *
   *  Q1 (top-left):  High Rigor, Low Access  → Traditional Consulting
   *  Q2 (top-right): High Rigor, High Access  → Pisqui (the white space)
   *  Q3 (bot-left):  Low Rigor, Low Access    → (empty)
   *  Q4 (bot-right): Low Rigor, High Access   → AI Assistants / Agent Frameworks
   */

  const players = [
    { label: 'Traditional Consulting', x: 115, y: 100, color: '#6366f1', sub: 'McKinsey, BCG, Bain' },
    { label: 'Market Intel', x: 200, y: 200, color: '#06b6d4', sub: 'CB Insights, AlphaSense' },
    { label: 'AI Assistants', x: 400, y: 310, color: '#8b5cf6', sub: 'Perplexity, Copilot' },
    { label: 'Agent Frameworks', x: 330, y: 340, color: '#f59e0b', sub: 'AutoGPT, LangChain' },
    { label: 'Pisqui', x: 400, y: 105, color: '#bf4800', sub: '' },
  ]

  return (
    <div className="quadrant-container">
      <svg viewBox="0 0 540 480" className="quadrant-svg">
        <defs>
          <linearGradient id="qgrad-highlight" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="rgba(191,72,0,0.08)" />
            <stop offset="100%" stopColor="rgba(191,72,0,0.02)" />
          </linearGradient>
        </defs>

        {/* Background quadrants */}
        <rect x="40" y="40" width="230" height="190" rx="4" fill="rgba(255,255,255,0.02)" />
        <rect x="270" y="40" width="230" height="190" rx="4" fill="url(#qgrad-highlight)" />
        <rect x="40" y="230" width="230" height="190" rx="4" fill="rgba(255,255,255,0.01)" />
        <rect x="270" y="230" width="230" height="190" rx="4" fill="rgba(255,255,255,0.02)" />

        {/* Quadrant labels */}
        <text x="155" y="70" textAnchor="middle" fill="rgba(255,255,255,0.12)" fontSize="11" fontWeight="600">RIGOROUS BUT</text>
        <text x="155" y="84" textAnchor="middle" fill="rgba(255,255,255,0.12)" fontSize="11" fontWeight="600">INACCESSIBLE</text>

        <text x="385" y="70" textAnchor="middle" fill="rgba(191,72,0,0.35)" fontSize="11" fontWeight="700">RIGOROUS AND</text>
        <text x="385" y="84" textAnchor="middle" fill="rgba(191,72,0,0.35)" fontSize="11" fontWeight="700">ACCESSIBLE</text>

        <text x="155" y="406" textAnchor="middle" fill="rgba(255,255,255,0.07)" fontSize="11" fontWeight="600">NEITHER RIGOROUS</text>
        <text x="155" y="420" textAnchor="middle" fill="rgba(255,255,255,0.07)" fontSize="11" fontWeight="600">NOR ACCESSIBLE</text>

        <text x="385" y="406" textAnchor="middle" fill="rgba(255,255,255,0.1)" fontSize="11" fontWeight="600">ACCESSIBLE BUT</text>
        <text x="385" y="420" textAnchor="middle" fill="rgba(255,255,255,0.1)" fontSize="11" fontWeight="600">NOT RIGOROUS</text>

        {/* Axes */}
        <line x1="270" y1="40" x2="270" y2="420" stroke="rgba(255,255,255,0.1)" strokeWidth="1" />
        <line x1="40" y1="230" x2="500" y2="230" stroke="rgba(255,255,255,0.1)" strokeWidth="1" />

        {/* Axis labels */}
        <text x="270" y="456" textAnchor="middle" fill="#86868b" fontSize="12" fontWeight="600">
          {'Accessibility & Speed \u2192'}
        </text>
        <text x="16" y="230" textAnchor="middle" fill="#86868b" fontSize="12" fontWeight="600"
          transform="rotate(-90, 16, 230)">
          {'Analytical Rigor \u2191'}
        </text>

        {/* Players */}
        {players.map((p, i) => {
          const isPisqui = p.label === 'Pisqui'
          return (
            <g key={i} className="q-player" style={{ animationDelay: `${0.3 + i * 0.12}s` }}>
              {/* Glow for Pisqui */}
              {isPisqui && (
                <circle cx={p.x} cy={p.y} r="52" fill="rgba(191,72,0,0.08)" stroke="none" />
              )}
              <circle cx={p.x} cy={p.y} r={isPisqui ? 42 : 32}
                fill={isPisqui ? 'rgba(191,72,0,0.12)' : 'rgba(255,255,255,0.03)'}
                stroke={p.color} strokeWidth={isPisqui ? 2.5 : 1.5} />
              <text x={p.x} y={p.y + (isPisqui ? 5 : -2)} textAnchor="middle"
                fill={p.color} fontSize={isPisqui ? 14 : 11} fontWeight="700">
                {p.label}
              </text>
              {p.sub && (
                <text x={p.x} y={p.y + 14} textAnchor="middle" fill="#86868b" fontSize="8">
                  {p.sub}
                </text>
              )}
            </g>
          )
        })}
      </svg>

      <div className="quadrant-callout">
        The top-right quadrant — <strong>high analytical rigor at high accessibility</strong> — is where
        no existing solution operates. That is Pisqui's position.
      </div>
    </div>
  )
}

/* ── Main Page ─────────────────────────────────────────────── */

const Comparison = () => {
  return (
    <div className="comp-page">
      {/* Navigation */}
      <nav className="landing-nav">
        <Link to="/" className="nav-logo">Pisqui</Link>
        <div className="nav-links">
          <Link to="/" className="comp-nav-back"><ArrowLeft size={14} /> Home</Link>
          <Link to="/how-it-works">How it works</Link>
          <Link to="/dashboard" className="nav-cta">Get started</Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="comp-hero">
        <div className="comp-hero-label">Comparison</div>
        <h1 className="comp-hero-title">
          Not just faster.<br />
          Better where it matters.
        </h1>
        <p className="comp-hero-desc">
          We deliver ~75–80% of consulting-grade analytical quality — the structured,
          evidence-based part — in minutes instead of weeks, at a fraction of the cost.
        </p>
      </section>

      {/* Section 1 — Head to Head */}
      <section className="comp-section">
        <ScrollReveal animation="fade-up">
          <div className="comp-section-label">Head to Head</div>
        </ScrollReveal>
        <ScrollReveal animation="zoom-in" delay={100}>
          <h2 className="comp-section-title">
            The numbers speak.
          </h2>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={200}>
          <div className="h2h-table">
            <div className="h2h-header">
              <span className="h2h-metric-label">Metric</span>
              <span className="h2h-val-label h2h-consulting-label">Consulting</span>
              <span className="h2h-val-label h2h-pisqui-label">Pisqui</span>
            </div>
            {headToHead.map((row, i) => (
              <ScrollReveal key={i} animation="fade-up" delay={250 + i * 60}>
                <div className={`h2h-row ${row.winner === 'pisqui' ? 'h2h-win-pisqui' : row.winner === 'consulting' ? 'h2h-win-consulting' : ''}`}>
                  <span className="h2h-metric">{row.metric}</span>
                  <span className={`h2h-val ${row.winner === 'consulting' ? 'h2h-highlight' : ''}`}>{row.consulting}</span>
                  <span className={`h2h-val ${row.winner === 'pisqui' ? 'h2h-highlight' : ''}`}>{row.pisqui}</span>
                </div>
              </ScrollReveal>
            ))}
          </div>
        </ScrollReveal>
      </section>

      {/* Section 3 — Landscape */}
      <section className="comp-section">
        <ScrollReveal animation="fade-up">
          <div className="comp-section-label">Competitive Landscape</div>
        </ScrollReveal>
        <ScrollReveal animation="zoom-in" delay={100}>
          <h2 className="comp-section-title">
            Four categories.<br />
            One gap.
          </h2>
        </ScrollReveal>
        <ScrollReveal animation="fade-up" delay={200}>
          <p className="comp-section-desc">
            The market divides into traditional consulting, market intelligence platforms,
            AI assistants, and agent frameworks. None fully serves the SME that needs
            consulting-grade strategic reasoning at accessible cost and speed.
          </p>
        </ScrollReveal>

        <div className="category-grid">
          {categories.map((cat, i) => (
            <ScrollReveal key={i} animation="fade-up" delay={200 + i * 100}>
              <div className="category-card" style={{ '--cat-color': cat.color }}>
                <div className="cat-header">
                  <div className="cat-dot" style={{ background: cat.color }} />
                  <h4>{cat.name}</h4>
                </div>
                <p className="cat-examples">{cat.examples}</p>
                <div className="cat-lists">
                  <div className="cat-list">
                    <span className="cat-list-title cat-strengths-title">Strengths</span>
                    {cat.strengths.map((s, j) => (
                      <span key={j} className="cat-item cat-strength">{s}</span>
                    ))}
                  </div>
                  <div className="cat-list">
                    <span className="cat-list-title cat-gaps-title">Gaps</span>
                    {cat.gaps.map((g, j) => (
                      <span key={j} className="cat-item cat-gap">{g}</span>
                    ))}
                  </div>
                </div>
              </div>
            </ScrollReveal>
          ))}
        </div>
      </section>

      {/* Section 4 — White Space */}
      <section className="comp-section">
        <ScrollReveal animation="fade-up">
          <div className="comp-section-label">Our Position</div>
        </ScrollReveal>
        <ScrollReveal animation="zoom-in" delay={100}>
          <h2 className="comp-section-title">
            The white space.
          </h2>
        </ScrollReveal>
        <ScrollReveal animation="fade-up" delay={200}>
          <p className="comp-section-desc">
            Consulting-grade strategic reasoning, at SME-level cost and speed,
            with transparency comparable to senior consulting work.
            Neither traditional consultancies nor current AI tools fully address this need.
          </p>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={300}>
          <QuadrantMatrix />
        </ScrollReveal>
      </section>

      {/* CTA */}
      <section className="comp-cta">
        <ScrollReveal animation="zoom-in">
          <h2 className="comp-cta-title">
            Ready to see the difference?
          </h2>
          <p className="comp-cta-desc">
            Upload your documents. Get consulting-grade analysis in minutes.
          </p>
          <Link to="/dashboard" className="btn-primary-large">
            Start your analysis
            <ArrowRight size={20} strokeWidth={2} />
          </Link>
        </ScrollReveal>
      </section>

      {/* Footer */}
      <footer className="landing-footer">
        <div className="footer-content">
          <div className="footer-section">
            <div className="footer-title">Pisqui</div>
            <p>Consulting. Reinvented.</p>
          </div>
          <div className="footer-section">
            <div className="footer-heading">Product</div>
            <Link to="/dashboard">Dashboard</Link>
            <Link to="/how-it-works">How it works</Link>
            <Link to="/history">Examples</Link>
          </div>
          <div className="footer-section">
            <div className="footer-heading">Analysis</div>
            <span>Strategic Assessment</span>
            <span>Market Entry</span>
            <span>Pricing & Packaging</span>
          </div>
        </div>
        <div className="footer-bottom">
          <p>Copyright &copy; 2026 Pisqui Inc. All rights reserved.</p>
        </div>
      </footer>
    </div>
  )
}

export default Comparison
