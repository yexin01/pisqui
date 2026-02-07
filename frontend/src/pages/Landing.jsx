import { Link } from 'react-router-dom'
import { ArrowRight, Brain, DollarSign, Target, TrendingUp, Users, Shield, CheckCircle, Globe } from 'lucide-react'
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
          <a href="#technology">Technology</a>
          <a href="#agents">Agents</a>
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
            10x faster.<br />
            95% cheaper.<br />
            Always consistent.
          </h2>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={300}>
          <p className="value-description">
            Traditional consulting: $50,000. 6 weeks. Unpredictable.<br />
            Pisqui: Minutes. Affordable. Guaranteed quality.
          </p>
        </ScrollReveal>

        <div className="value-stats">
          <ScrollReveal animation="scale-up" delay={0}>
            <div className="stat-item">
              <div className="stat-value">10x</div>
              <div className="stat-label">Faster</div>
            </div>
          </ScrollReveal>
          <ScrollReveal animation="scale-up" delay={100}>
            <div className="stat-item">
              <div className="stat-value">95%</div>
              <div className="stat-label">Less cost</div>
            </div>
          </ScrollReveal>
          <ScrollReveal animation="scale-up" delay={200}>
            <div className="stat-item">
              <div className="stat-value">24/7</div>
              <div className="stat-label">Available</div>
            </div>
          </ScrollReveal>
          <ScrollReveal animation="scale-up" delay={300}>
            <div className="stat-item">
              <div className="stat-value">100%</div>
              <div className="stat-label">Consistent</div>
            </div>
          </ScrollReveal>
        </div>
      </section>

      {/* Technology Section */}
      <section id="technology" className="tech-section">
        <ScrollReveal animation="fade-up">
          <div className="tech-label">Technology</div>
        </ScrollReveal>

        <ScrollReveal animation="zoom-in" delay={100}>
          <h2 className="tech-title">
            Seven specialized agents.<br />
            One powerful system.
          </h2>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={300}>
          <p className="tech-description">
            Each agent masters its domain.<br />
            Together, they deliver consulting-grade insights.
          </p>
        </ScrollReveal>
      </section>

      {/* Agents Grid */}
      <section id="agents" className="agents-section">
        <div className="agents-grid">
          <ScrollReveal animation="fade-up" delay={0}>
            <div className="agent-card">
              <div className="agent-icon">
                <Users size={48} strokeWidth={1.5} />
              </div>
              <h3 className="agent-title">Moderator</h3>
              <p className="agent-description">
                Frames the business question.<br />Synthesizes all agent outputs.<br />Delivers a unified, decision-ready report.
              </p>
            </div>
          </ScrollReveal>

          <ScrollReveal animation="fade-up" delay={100}>
            <div className="agent-card">
              <div className="agent-icon">
                <Target size={48} strokeWidth={1.5} />
              </div>
              <h3 className="agent-title">Strategy Consultant</h3>
              <p className="agent-description">
                Assesses market positioning.<br />Identifies growth levers.<br />Quantifies strategic trade-offs.
              </p>
            </div>
          </ScrollReveal>

          <ScrollReveal animation="fade-up" delay={200}>
            <div className="agent-card">
              <div className="agent-icon">
                <DollarSign size={48} strokeWidth={1.5} />
              </div>
              <h3 className="agent-title">Finance Advisor</h3>
              <p className="agent-description">
                Builds financial models.<br />Evaluates ROI and payback.<br />Surfaces financial risks.
              </p>
            </div>
          </ScrollReveal>

          <ScrollReveal animation="fade-up" delay={300}>
            <div className="agent-card">
              <div className="agent-icon">
                <TrendingUp size={48} strokeWidth={1.5} />
              </div>
              <h3 className="agent-title">GTM Specialist</h3>
              <p className="agent-description">
                Designs market entry strategies.<br />Develops growth plans.<br />Defines milestones and KPIs.
              </p>
            </div>
          </ScrollReveal>

          <ScrollReveal animation="fade-up" delay={400}>
            <div className="agent-card">
              <div className="agent-icon">
                <Shield size={48} strokeWidth={1.5} />
              </div>
              <h3 className="agent-title">Risk Analyst</h3>
              <p className="agent-description">
                Identifies hidden risks.<br />Quantifies likelihood and impact.<br />Recommends mitigations.
              </p>
            </div>
          </ScrollReveal>

          <ScrollReveal animation="fade-up" delay={500}>
            <div className="agent-card">
              <div className="agent-icon">
                <CheckCircle size={48} strokeWidth={1.5} />
              </div>
              <h3 className="agent-title">Reviewer</h3>
              <p className="agent-description">
                Validates all claims.<br />Ensures evidence-based recommendations.<br />Flags inconsistencies for correction.
              </p>
            </div>
          </ScrollReveal>

          <ScrollReveal animation="fade-up" delay={600}>
            <div className="agent-card">
              <div className="agent-icon">
                <Globe size={48} strokeWidth={1.5} />
              </div>
              <h3 className="agent-title">Research Analyst</h3>
              <p className="agent-description">
                Fills data gaps with research.<br />Sources external benchmarks.<br />Supports agents with evidence.
              </p>
            </div>
          </ScrollReveal>
        </div>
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
