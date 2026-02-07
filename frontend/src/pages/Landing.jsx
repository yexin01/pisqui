import { Link } from 'react-router-dom'
import { ArrowRight, ChevronRight } from 'lucide-react'
import ScrollReveal from '../components/ScrollReveal'
import '../styles/Landing.css'
import '../styles/ScrollReveal.css'

const Landing = () => {
  return (
    <div className="landing-page">
      {/* Navigation */}
      <nav className="landing-nav">
        <Link to="/" className="nav-logo">Pisqui</Link>
        <div className="nav-links">
          <Link to="/how-it-works">How it works</Link>
          <Link to="/comparison">Comparison</Link>
          <Link to="/dashboard" className="nav-cta">Get started</Link>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="hero-section">
        <div className="hero-label">Intelligence</div>
        <h1 className="hero-title">
          Consulting.<br />
          Reinvented.
        </h1>
        <p className="hero-description">
          Strategic intelligence in minutes.<br />
          Not months. Not millions.
        </p>
        <div className="hero-actions">
          <Link to="/dashboard" className="btn-primary">
            Start free analysis
          </Link>
        </div>
      </section>

      {/* Value Proposition */}
      <section className="value-section">
        <ScrollReveal animation="fade-up">
          <div className="value-label">Why Pisqui</div>
        </ScrollReveal>

        <ScrollReveal animation="zoom-in" delay={100}>
          <h2 className="value-title">
            Minutes, not months.<br />
            99% cheaper.<br />
            Always consistent.
          </h2>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={300}>
          <p className="value-description">
            Traditional consulting: €50k–€150k+. 6–12 weeks. Opaque process.<br />
            Pisqui: Under €50. Minutes. Full transparency.
          </p>
        </ScrollReveal>

        <div className="value-stats">
          <ScrollReveal animation="scale-up" delay={0}>
            <div className="stat-item">
              <div className="stat-value">7</div>
              <div className="stat-label">Specialized agents</div>
            </div>
          </ScrollReveal>
          <ScrollReveal animation="scale-up" delay={100}>
            <div className="stat-item">
              <div className="stat-value">99%</div>
              <div className="stat-label">Less cost</div>
            </div>
          </ScrollReveal>
          <ScrollReveal animation="scale-up" delay={200}>
            <div className="stat-item">
              <div className="stat-value">Minutes</div>
              <div className="stat-label">Not weeks</div>
            </div>
          </ScrollReveal>
          <ScrollReveal animation="scale-up" delay={300}>
            <div className="stat-item">
              <div className="stat-value">100%</div>
              <div className="stat-label">Traceable</div>
            </div>
          </ScrollReveal>
        </div>

        <ScrollReveal animation="fade-up" delay={500}>
          <div className="value-discover">
            <Link to="/comparison" className="btn-discover">
              See the full comparison
              <ChevronRight size={18} strokeWidth={2} />
            </Link>
          </div>
        </ScrollReveal>
      </section>


      {/* Process Section */}
      <section className="process-section">
        <ScrollReveal animation="fade-up">
          <div className="process-label">How it works</div>
        </ScrollReveal>

        <ScrollReveal animation="zoom-in" delay={100}>
          <h2 className="process-title">
            Question to insight.<br />
            Minutes, not months.
          </h2>
        </ScrollReveal>

        <div className="process-steps">
          <ScrollReveal animation="slide-left" delay={0}>
            <div className="process-step">
              <div className="step-number">1</div>
              <h4>Frame</h4>
              <p>Structure the problem</p>
            </div>
          </ScrollReveal>

          <ScrollReveal animation="slide-left" delay={100}>
            <div className="process-step">
              <div className="step-number">2</div>
              <h4>Analyze</h4>
              <p>Agents work in parallel</p>
            </div>
          </ScrollReveal>

          <ScrollReveal animation="slide-left" delay={200}>
            <div className="process-step">
              <div className="step-number">3</div>
              <h4>Synthesize</h4>
              <p>Integrate perspectives</p>
            </div>
          </ScrollReveal>

          <ScrollReveal animation="slide-left" delay={300}>
            <div className="process-step">
              <div className="step-number">4</div>
              <h4>Deliver</h4>
              <p>Decision-ready report</p>
            </div>
          </ScrollReveal>
        </div>

        <ScrollReveal animation="fade-up" delay={500}>
          <div className="process-discover">
            <Link to="/how-it-works" className="btn-discover">
              Discover the architecture
              <ChevronRight size={18} strokeWidth={2} />
            </Link>
          </div>
        </ScrollReveal>
      </section>

      {/* CTA Section */}
      <section className="cta-section">
        <ScrollReveal animation="zoom-in">
          <h2 className="cta-title">
            Think faster.<br />
            Decide smarter.
          </h2>
          <p className="cta-description">
            Start your first analysis now.
          </p>
          <Link to="/dashboard" className="btn-primary-large">
            Get started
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
            <a href="#agents">Agents</a>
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

export default Landing
