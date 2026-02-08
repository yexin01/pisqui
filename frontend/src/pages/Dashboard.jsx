import { useState, useEffect } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { getAnalysisTypes } from '../services/api'
import AnalysisIcon from '../components/AnalysisIcon'
import { ArrowRight, DollarSign, Target, TrendingUp, Users, Shield, CheckCircle, Globe } from 'lucide-react'
import ScrollReveal from '../components/ScrollReveal'
import '../styles/Dashboard.css'
import '../styles/Dashboard-theme-overrides.css'
import '../styles/ScrollReveal.css'

/**
 * Dashboard - Apple-inspired design showcasing AI consulting team
 */
function Dashboard() {
  const [analysisTypes, setAnalysisTypes] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const navigate = useNavigate()

  // Agent team profiles
  const agents = [
    {
      name: 'Moderator',
      role: 'Lead Partner & Strategic Orchestrator',
      icon: Users,
      color: '#8b5cf6',
      capabilities: [
        'Frames the business question and defines analysis scope',
        'Synthesizes all agent outputs into unified, decision-ready recommendations',
        'Ensures report quality meets consulting-grade standards'
      ]
    },
    {
      name: 'Strategy Consultant',
      role: 'Corporate Strategy & Transformation',
      icon: Target,
      color: '#6366f1',
      capabilities: [
        'Evaluates competitive positioning and market opportunity assessment',
        'Develops strategic options with explicit trade-offs and implementation paths',
        'Quantifies business model implications and transformation roadmaps'
      ]
    },
    {
      name: 'Finance Advisor',
      role: 'Financial Strategy & Modeling',
      icon: DollarSign,
      color: '#10b981',
      capabilities: [
        'Builds detailed financial models with ROI projections and scenario analysis',
        'Conducts sensitivity testing on key assumptions and investment decisions',
        'Surfaces financial risks and provides evidence-based valuations'
      ]
    },
    {
      name: 'GTM Specialist',
      role: 'Go-to-Market & Growth Strategy',
      icon: TrendingUp,
      color: '#f59e0b',
      capabilities: [
        'Designs market entry strategies and channel optimization frameworks',
        'Develops customer acquisition models with unit economics analysis',
        'Creates milestone-based growth plans with measurable KPIs'
      ]
    },
    {
      name: 'Risk Analyst',
      role: 'Risk Assessment & Contrarian Validation',
      icon: Shield,
      color: '#ef4444',
      capabilities: [
        'Identifies hidden risks and challenges other agents may overlook',
        'Quantifies likelihood and impact of key risk scenarios',
        'Recommends specific mitigations and contingency plans'
      ]
    },
    {
      name: 'Reviewer',
      role: 'Quality Assurance & Validation',
      icon: CheckCircle,
      color: '#06b6d4',
      capabilities: [
        'Validates all claims for evidence quality and logical consistency',
        'Flags unsupported assertions and weak reasoning for correction',
        'Ensures recommendations meet rigor and credibility standards'
      ]
    },
    {
      name: 'Research Analyst',
      role: 'Data Intelligence & Context Enrichment',
      icon: Globe,
      color: '#8b5cf6',
      capabilities: [
        'Fills critical data gaps with external research and benchmarks',
        'Sources market intelligence to support agent analysis',
        'Provides contextual evidence when internal data is insufficient'
      ]
    }
  ]

  useEffect(() => {
    async function fetchAnalysisTypes() {
      try {
        const types = await getAnalysisTypes()
        setAnalysisTypes(types)
      } catch (err) {
        setError('Failed to load analysis types. Please check your connection.')
      } finally {
        setLoading(false)
      }
    }
    fetchAnalysisTypes()
  }, [])

  if (loading) {
    return (
      <div className="dashboard-page">
        <div className="dashboard-loading">
          <div className="dashboard-spinner">
            <div className="dashboard-spinner-circle"></div>
            <div className="dashboard-spinner-circle"></div>
          </div>
          <p className="dashboard-loading-text">Loading Platform</p>
          <p className="dashboard-loading-subtext">Initializing analysis suite</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="dashboard-page">
        <div className="dashboard-error">
          <h2 className="dashboard-error-title">Connection Error</h2>
          <p className="dashboard-error-message">{error}</p>
          <button
            className="dashboard-error-button"
            onClick={() => window.location.reload()}
          >
            Retry
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="dashboard-page">
      <div className="dashboard-container">
        {/* Header */}
        <div className="dashboard-header">
          <ScrollReveal animation="fade-up">
            <div className="dashboard-label">Available Analyses</div>
          </ScrollReveal>
          <ScrollReveal animation="zoom-in" delay={100}>
            <h1 className="dashboard-title">
              Strategic engagements.<br />
              Deploy on demand.
            </h1>
          </ScrollReveal>
          <ScrollReveal animation="fade-up" delay={300}>
            <p className="dashboard-description">
              Select an analysis type. Your consulting team will engage immediately,<br />
              delivering structured insights and actionable recommendations.
            </p>
          </ScrollReveal>
        </div>

        {/* Analysis Grid */}
        <div className="dashboard-analysis-grid">
          {analysisTypes.map((type, index) => (
            <ScrollReveal key={type.id} animation="fade-up" delay={index * 80}>
              <div
                className="dashboard-analysis-card"
                onClick={() => navigate(`/analysis/${type.id}`)}
              >
                <div className="dashboard-card-header">
                  <div className="dashboard-card-icon">
                    <AnalysisIcon icon={type.icon} size={32} />
                  </div>
                  <div className="dashboard-card-content">
                    <h3 className="dashboard-card-title">{type.name}</h3>
                    <p className="dashboard-card-description">{type.description}</p>
                  </div>
                </div>
                <div className="dashboard-card-footer">
                  <span>Start analysis</span>
                  <ArrowRight size={20} strokeWidth={2} />
                </div>
              </div>
            </ScrollReveal>
          ))}
        </div>

        {/* Platform Info */}
        <div className="dashboard-info">
          <ScrollReveal animation="fade-up">
            <p className="dashboard-info-text">
              Powered by GPT-4o. Each analysis follows a deterministic multi-agent pipeline,
              ensuring <span className="dashboard-info-highlight">consistent, structured, and traceable</span> outputs
              that meet consulting-grade standards.
            </p>
          </ScrollReveal>
        </div>

        {/* Divider */}
        <div className="dashboard-divider">
          <ScrollReveal animation="fade-up">
            <div className="divider-line"></div>
          </ScrollReveal>
        </div>

        {/* Agent Profiles Header */}
        <div className="services-header">
          <ScrollReveal animation="fade-up">
            <div className="dashboard-label">Your Consulting Team</div>
          </ScrollReveal>
          <ScrollReveal animation="zoom-in" delay={100}>
            <h2 className="services-title">
              Meet your AI experts.<br />
              Always available.
            </h2>
          </ScrollReveal>
          <ScrollReveal animation="fade-up" delay={300}>
            <p className="services-description">
              Seven specialized consultants with decades of combined expertise.<br />
              Working in parallel to deliver strategic intelligence in minutes.
            </p>
          </ScrollReveal>
        </div>

        {/* Agent Profiles */}
        <div className="agent-profiles-grid">
          {agents.map((agent, index) => (
            <ScrollReveal key={agent.name} animation="fade-up" delay={index * 100}>
              <div className="agent-profile-card" style={{ '--agent-color': agent.color }}>
                <div className="agent-profile-header">
                  <div className="agent-profile-icon">
                    <agent.icon size={32} strokeWidth={1.5} />
                  </div>
                  <h3 className="agent-profile-name">{agent.name}</h3>
                  <p className="agent-profile-role">{agent.role}</p>
                </div>
                <ul className="agent-capabilities">
                  {agent.capabilities.map((capability, idx) => (
                    <li key={idx}>{capability}</li>
                  ))}
                </ul>
              </div>
            </ScrollReveal>
          ))}
        </div>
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

export default Dashboard
