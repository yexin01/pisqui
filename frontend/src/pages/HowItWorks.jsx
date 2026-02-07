import { Link } from 'react-router-dom'
import { ArrowLeft, ArrowRight } from 'lucide-react'
import ScrollReveal from '../components/ScrollReveal'
import { PipelineFlow, AgentSystem, KnowledgeArch, QualityPipeline } from '../components/ArchitectureDiagrams'
import '../styles/HowItWorks.css'
import '../styles/ScrollReveal.css'

const HowItWorks = () => {
  return (
    <div className="hiw-page">
      {/* Navigation */}
      <nav className="landing-nav">
        <Link to="/" className="nav-logo">Pisqui</Link>
        <div className="nav-links">
          <Link to="/" className="nav-back"><ArrowLeft size={14} /> Home</Link>
          <Link to="/comparison">Comparison</Link>
          <Link to="/dashboard" className="nav-cta">Get started</Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="hiw-hero">
        <div className="hiw-hero-label">Architecture</div>
        <h1 className="hiw-hero-title">
          Not an LLM wrapper.<br />
          A consulting engine.
        </h1>
        <p className="hiw-hero-desc">
          Seven specialised agents, three layers of validation,<br />
          and decades of consulting methodology — working in concert.
        </p>
      </section>

      {/* Section 1 — Pipeline */}
      <section className="hiw-section">
        <ScrollReveal animation="fade-up">
          <div className="hiw-section-label">The Pipeline</div>
        </ScrollReveal>
        <ScrollReveal animation="zoom-in" delay={100}>
          <h2 className="hiw-section-title">
            Three phases.<br />
            One deterministic flow.
          </h2>
        </ScrollReveal>
        <ScrollReveal animation="fade-up" delay={200}>
          <p className="hiw-section-desc">
            Every analysis follows the same rigorous path — from problem framing through
            parallel deep-dives to independent validation and synthesis. No shortcuts, no randomness.
          </p>
        </ScrollReveal>
        <ScrollReveal animation="fade-up" delay={300}>
          <PipelineFlow />
        </ScrollReveal>
      </section>

      {/* Section 2 — Agent System */}
      <section className="hiw-section">
        <ScrollReveal animation="fade-up">
          <div className="hiw-section-label">Agent System</div>
        </ScrollReveal>
        <ScrollReveal animation="zoom-in" delay={100}>
          <h2 className="hiw-section-title">
            Independent minds.<br />
            Unified intelligence.
          </h2>
        </ScrollReveal>
        <ScrollReveal animation="fade-up" delay={200}>
          <p className="hiw-section-desc">
            Specialist agents analyse the same brief in isolation — like independent consultants
            on the same engagement. Control agents orchestrate, validate, and synthesise their work
            without introducing bias.
          </p>
        </ScrollReveal>
        <ScrollReveal animation="fade-up" delay={300}>
          <AgentSystem />
        </ScrollReveal>
      </section>

      {/* Section 3 — Knowledge */}
      <section className="hiw-section">
        <ScrollReveal animation="fade-up">
          <div className="hiw-section-label">Knowledge Architecture</div>
        </ScrollReveal>
        <ScrollReveal animation="zoom-in" delay={100}>
          <h2 className="hiw-section-title">
            Three sources of truth.<br />
            Every claim traceable.
          </h2>
        </ScrollReveal>
        <ScrollReveal animation="fade-up" delay={200}>
          <p className="hiw-section-desc">
            We combine battle-tested consulting frameworks, your proprietary documents,
            and real-time market research. Every assertion in the final report is tagged
            to its source — so you always know what's fact, what's data, and what's inference.
          </p>
        </ScrollReveal>
        <ScrollReveal animation="fade-up" delay={300}>
          <KnowledgeArch />
        </ScrollReveal>
      </section>

      {/* Section 4 — Quality */}
      <section className="hiw-section">
        <ScrollReveal animation="fade-up">
          <div className="hiw-section-label">Quality Assurance</div>
        </ScrollReveal>
        <ScrollReveal animation="zoom-in" delay={100}>
          <h2 className="hiw-section-title">
            Four layers of defence<br />
            against hallucination.
          </h2>
        </ScrollReveal>
        <ScrollReveal animation="fade-up" delay={200}>
          <p className="hiw-section-desc">
            The difference between an LLM wrapper and a consulting engine is rigour.
            Our multi-stage validation pipeline catches unsupported claims, contradictions,
            and logical gaps before they reach your report.
          </p>
        </ScrollReveal>
        <ScrollReveal animation="fade-up" delay={300}>
          <QualityPipeline />
        </ScrollReveal>
      </section>

      {/* CTA */}
      <section className="hiw-cta">
        <ScrollReveal animation="zoom-in">
          <h2 className="hiw-cta-title">
            See it in action.
          </h2>
          <p className="hiw-cta-desc">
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
            <Link to="/">Home</Link>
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
          <p>Copyright © 2026 Pisqui Inc. All rights reserved.</p>
        </div>
      </footer>
    </div>
  )
}

export default HowItWorks
