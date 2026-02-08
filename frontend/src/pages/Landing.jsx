import { useState, useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, ChevronRight, Shield, Scale, Compass, DollarSign, Megaphone, AlertTriangle, Search } from 'lucide-react'
import ScrollReveal from '../components/ScrollReveal'
import '../styles/Landing.css'
import '../styles/Landing-theme-overrides.css'
import '../styles/ScrollReveal.css'

const TEAM_MEMBERS = [
  { name: 'Nicolo Gandini', role: 'Co-Founder', photo: '/team/nico.jpeg' },
  { name: 'Xin Ye', role: 'Co-Founder', photo: '/team/giulia.jpeg' },
  { name: 'Stefano Romano', role: 'Co-Founder', photo: '/team/ste.jpeg' },
]

const ALL_AGENTS = [
  { id: 'moderator', label: 'Moderator', desc: 'Final decision authority. Synthesizes all specialist inputs into a single, decision-grade report.', tier: 'control', icon: Scale },
  { id: 'reviewer',  label: 'Reviewer',  desc: 'Quality gate. Validates every claim against evidence and downgrades confidence when data is weak.', tier: 'control', icon: Shield },
  { id: 'strategy',  label: 'Strategy',  desc: 'Market positioning, competitive dynamics and strategic trade-offs. Thinks like a senior partner.', tier: 'specialist', icon: Compass },
  { id: 'finance',   label: 'Finance',   desc: 'Unit economics, financial feasibility and budget analysis. Numbers-driven, assumption-explicit.', tier: 'specialist', icon: DollarSign },
  { id: 'gtm',       label: 'GTM',       desc: 'Go-to-market channels, pricing fit and distribution logic. Evaluates commercial viability.', tier: 'specialist', icon: Megaphone },
  { id: 'risk',      label: 'Risk',      desc: 'Hidden assumptions, failure modes, kill criteria. Contrarian by design — makes every analysis safer.', tier: 'specialist', icon: AlertTriangle },
  { id: 'research',  label: 'Research',  desc: 'External data, market intelligence, evidence collection. Feeds the team with facts, not opinions.', tier: 'specialist', icon: Search },
]


function TeamSection() {
  const sectionRef = useRef(null)
  const cardsRef = useRef([])
  const lineRef = useRef(null)
  const labelRefs = useRef([])

  useEffect(() => {
    let raf
    const lerp = (a, b, t) => a + (b - a) * t

    const animate = () => {
      if (!sectionRef.current) { raf = requestAnimationFrame(animate); return }

      const rect = sectionRef.current.getBoundingClientRect()
      const vh = window.innerHeight
      // Progress: 0 when section top = viewport bottom, 1 when section top = 20% from top
      const raw = 1 - (rect.top - vh * 0.2) / (vh * 0.8)
      const p = Math.max(0, Math.min(1, raw))

      // Animate each card with staggered timing
      cardsRef.current.forEach((el, i) => {
        if (!el) return
        const start = 0.05 + i * 0.07
        const t = Math.max(0, Math.min(1, (p - start) / 0.22))
        // ease out expo
        const e = t === 1 ? 1 : 1 - Math.pow(2, -10 * t)
        el.style.opacity = `${e}`
        el.style.transform = `translateY(${lerp(60, 0, e)}px) scale(${lerp(0.92, 1, e)})`
      })

      // Animate tier labels
      labelRefs.current.forEach((el, i) => {
        if (!el) return
        const start = i === 0 ? 0 : 0.35
        const t = Math.max(0, Math.min(1, (p - start) / 0.15))
        el.style.opacity = `${t}`
        el.style.transform = `translateY(${lerp(20, 0, t)}px)`
      })

      // Animate connector line
      if (lineRef.current) {
        const t = Math.max(0, Math.min(1, (p - 0.25) / 0.15))
        lineRef.current.style.opacity = `${t}`
        lineRef.current.style.transform = `scaleY(${t})`
      }

      raf = requestAnimationFrame(animate)
    }
    raf = requestAnimationFrame(animate)
    return () => cancelAnimationFrame(raf)
  }, [])

  const controlAgents = ALL_AGENTS.filter(a => a.tier === 'control')
  const specialistAgents = ALL_AGENTS.filter(a => a.tier === 'specialist')
  let cardIndex = 0

  return (
    <section className="team-section">
      <ScrollReveal animation="fade-up">
        <div className="team-label">The Team</div>
      </ScrollReveal>

      <ScrollReveal animation="zoom-in" delay={100}>
        <h2 className="team-title">
          Human vision.<br />
          Agent execution.
        </h2>
      </ScrollReveal>

      {/* Human team */}
      <div className="team-humans">
        {TEAM_MEMBERS.map((m, i) => (
          <ScrollReveal key={i} animation="fade-up" delay={i * 150}>
            <div className="team-card">
              <div className="team-photo-wrapper">
                <img
                  src={m.photo}
                  alt={m.name}
                  className="team-photo"
                  onError={(e) => { e.target.style.display = 'none'; e.target.parentElement.classList.add('team-photo-placeholder') }}
                />
              </div>
              <h4 className="team-name">{m.name}</h4>
              <p className="team-role">{m.role}</p>
            </div>
          </ScrollReveal>
        ))}
      </div>

      {/* Connector */}
      <ScrollReveal animation="fade-up" delay={400}>
        <div className="team-connector">
          <div className="connector-line" />
          <div className="connector-label">Powered by 7 specialized agents</div>
          <div className="connector-line" />
        </div>
      </ScrollReveal>

      {/* Agent cards — Apple style, scroll-driven */}
      <div className="agent-showcase" ref={sectionRef}>

        {/* Control layer label */}
        <div
          className="agent-showcase__label"
          ref={el => labelRefs.current[0] = el}
          style={{ opacity: 0 }}
        >
          Control Layer
        </div>

        <div className="agent-showcase__row agent-showcase__row--control">
          {controlAgents.map((a) => {
            const idx = cardIndex++
            const Icon = a.icon
            return (
              <div
                key={a.id}
                className="apple-agent-card apple-agent-card--control"
                ref={el => cardsRef.current[idx] = el}
                style={{ opacity: 0 }}
              >
                <div className="apple-agent-card__icon apple-agent-card__icon--control">
                  <Icon size={24} strokeWidth={1.5} />
                </div>
                <h3 className="apple-agent-card__name">{a.label}</h3>
                <p className="apple-agent-card__desc">{a.desc}</p>
              </div>
            )
          })}
        </div>

        {/* Connector line */}
        <div
          className="agent-showcase__line"
          ref={lineRef}
          style={{ opacity: 0, transformOrigin: 'top center' }}
        />

        {/* Specialist layer label */}
        <div
          className="agent-showcase__label"
          ref={el => labelRefs.current[1] = el}
          style={{ opacity: 0 }}
        >
          Specialist Agents
        </div>

        <div className="agent-showcase__row agent-showcase__row--specialists">
          {specialistAgents.map((a) => {
            const idx = cardIndex++
            const Icon = a.icon
            return (
              <div
                key={a.id}
                className="apple-agent-card"
                ref={el => cardsRef.current[idx] = el}
                style={{ opacity: 0 }}
              >
                <div className="apple-agent-card__icon">
                  <Icon size={20} strokeWidth={1.5} />
                </div>
                <h3 className="apple-agent-card__name">{a.label}</h3>
                <p className="apple-agent-card__desc">{a.desc}</p>
              </div>
            )
          })}
        </div>
      </div>
    </section>
  )
}


const Landing = () => {
  return (
    <div className="landing-page">
      {/* Navigation provided by shared Header component */}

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

      {/* Team Section */}
      <TeamSection />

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
            <div className="footer-title">
              <img src="/logo_pisqui_nobg.png" alt="Pisqui" className="footer-logo" />
            </div>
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
