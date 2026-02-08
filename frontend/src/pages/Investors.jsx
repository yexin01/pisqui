import { Link } from 'react-router-dom'
import { ArrowRight, TrendingUp, Users, Globe, Shield, Lightbulb, Target, BarChart3 } from 'lucide-react'
import ScrollReveal from '../components/ScrollReveal'
import '../styles/Investors.css'

/* ══════════════════════════════════════════════════════════════════
   DATA - all numbers traced to assumptions below each table
   ══════════════════════════════════════════════════════════════════ */

const SME_SEGMENTS = [
  {
    segment: 'Startups planning market entry',
    eu_count: '~1.2M',
    us_count: '~1.8M',
    need: 'Market entry feasibility, competitive analysis, go-to-market',
    frequency: '2–4× / year',
    willingness: '€30–50 / analysis',
  },
  {
    segment: 'Scale-ups (10–250 employees)',
    eu_count: '~350k',
    us_count: '~500k',
    need: 'Pricing strategy, unit economics, expansion decisions',
    frequency: '4–8× / year',
    willingness: '€50–150 / analysis',
  },
  {
    segment: 'SME export / internationalization',
    eu_count: '~600k',
    us_count: '~400k',
    need: 'New market assessment, regulatory, competitive landscape',
    frequency: '1–3× / year',
    willingness: '€50–100 / analysis',
  },
  {
    segment: 'Freelancers & micro-consultants',
    eu_count: '~4.5M',
    us_count: '~6.2M',
    need: 'Client deliverables, structured analysis, positioning',
    frequency: '6–12× / year',
    willingness: '€20–40 / analysis',
  },
  {
    segment: 'Incubators / accelerators',
    eu_count: '~3,000',
    us_count: '~5,000',
    need: 'Portfolio company due diligence, market validation',
    frequency: '10–50× / year',
    willingness: '€100–500 / month',
  },
]

const TAM_ASSUMPTIONS = [
  { label: 'Total addressable SMEs (EU + US)', value: '~15.5M', note: 'Sum of segments above with strategic decision needs' },
  { label: 'Average analyses per SME / year', value: '~3.5', note: 'Weighted by segment frequency' },
  { label: 'Average willingness to pay / analysis', value: '~€45', note: 'Weighted average across segments; directional, not yet formally validated' },
  { label: 'TAM (EU + US)', value: '€2.4B / year', note: '15.5M × 3.5 × €45', highlight: true },
  { label: 'Realistic digital adoption filter', value: '~18%', note: 'SMEs actively using SaaS tools for business decisions (Eurostat Digital Economy 2024)' },
  { label: 'SAM', value: '€430M / year', note: '€2.4B × 18%', highlight: true },
  { label: 'Year 3 penetration target', value: '~2.5%', note: 'Benchmarked against early vertical SaaS adoption curves (Notion, Canva, Jasper)' },
  { label: 'SOM (Year 3)', value: '€10.8M / year', note: '€430M × 2.5%', highlight: true },
]

const COMPETITIVE_LANDSCAPE = [
  {
    name: 'Traditional Consulting',
    examples: 'McKinsey, BCG, Bain, Deloitte',
    price: '€50k – €500k+',
    timeline: '6 – 16 weeks',
    sme_fit: 'Structurally inaccessible',
    quality: 'Gold standard',
  },
  {
    name: 'Market Intel Platforms',
    examples: 'CB Insights, AlphaSense, Gartner',
    price: '€15k – €80k/yr',
    timeline: 'Self-serve data',
    sme_fit: 'Above SME budgets',
    quality: 'Data, no synthesis',
  },
  {
    name: 'AI Assistants',
    examples: 'ChatGPT, Perplexity, Claude',
    price: '€20 – €200/mo',
    timeline: 'Instant',
    sme_fit: 'Broadly accessible',
    quality: 'Unstructured, no methodology',
  },
  {
    name: 'Pisqui',
    examples: 'AI multi-agent consulting',
    price: '< €50 / analysis',
    timeline: 'Minutes',
    sme_fit: 'Built for SMEs',
    quality: 'Consulting-grade, structured',
    highlight: true,
  },
]

const GROWTH_DRIVERS = [
  {
    icon: TrendingUp,
    title: 'AI Cost Deflation',
    text: 'LLM inference costs have fallen roughly 10x every 18 months (observed 2023 to 2025). If this continues, our ~€5/analysis cost could drop below €1 by 2028, expanding gross margins significantly.',
  },
  {
    icon: Globe,
    title: 'SME Digitalization',
    text: '67% of EU SMEs report increased digital tool adoption since 2020 (European Commission DESI 2024). The target buyer already uses cloud-based business tools and is increasingly open to AI-assisted workflows.',
  },
  {
    icon: Users,
    title: 'Freelancer Economy Growth',
    text: 'EU freelance workforce grew ~45% from 2020 to 2024 (Eurostat Labour Force Survey). Independent consultants need tooling to deliver structured analysis without a team.',
  },
  {
    icon: Shield,
    title: 'Regulatory Pressure on SMEs',
    text: 'ESG reporting, GDPR enforcement, and the EU AI Act are raising the compliance bar. Structured due diligence and risk assessment are shifting from optional to expected, even for small firms.',
  },
]

const FINANCIAL_PROJECTIONS = [
  { year: 'Year 1', users: '2,500', paying: '500', arpu: '€35', mrr: '€17.5k', arr: '€210k', cogs: '€10.5k', margin: '~40%' },
  { year: 'Year 2', users: '12,000', paying: '2,400', arpu: '€42', mrr: '€101k', arr: '€1.2M', cogs: '€40k', margin: '~60%' },
  { year: 'Year 3', users: '45,000', paying: '9,000', arpu: '€48', mrr: '€432k', arr: '€5.2M', cogs: '€108k', margin: '~75%' },
  { year: 'Year 5', users: '180,000', paying: '36,000', arpu: '€52', mrr: '€1.87M', arr: '€22.4M', cogs: '€187k', margin: '~90%' },
]

const PROJECTION_ASSUMPTIONS = [
  'Free-to-paid conversion: 20% (industry range 15 to 25%; pre-PMF reality may be lower)',
  'Monthly organic growth: 8% Y1, 12% Y2 (assumes PLG working), 6% Y3+ (maturing)',
  'Blended ARPU rises from €35 to €52 as Business tier adoption grows',
  'Monthly churn: 6% Y1 (pre-PMF), 4% Y2, 2.5% Y3+ (vertical SaaS benchmark)',
  'COGS = LLM API only. Infra adds ~€2k/mo fixed, excluded from per-unit margin',
  'No paid acquisition until Y2. Y1 growth via product, content, community',
  'API cost: €5 (2026), €2 (2027), €0.50 (2028); extrapolated from 2023 to 2025 pricing trends; may slow',
]


function Investors() {
  return (
    <div className="inv-page">

      {/* ── Hero ── */}
      <section className="inv-hero">
        <ScrollReveal animation="fade-up">
          <div className="inv-hero__label">Market Analysis</div>
        </ScrollReveal>
        <ScrollReveal animation="zoom-in" delay={100}>
          <h1 className="inv-hero__title">
            15M+ SMEs make strategic<br />
            decisions without support.
          </h1>
        </ScrollReveal>
        <ScrollReveal animation="fade-up" delay={200}>
          <p className="inv-hero__subtitle">
            Startups, scale-ups, and freelancers face the same strategic questions as enterprises.<br />
            No widely adopted tool exists to support them with structured, methodology-driven analysis.
          </p>
        </ScrollReveal>
      </section>

      {/* ── The Problem ── */}
      <section className="inv-section">
        <ScrollReveal animation="fade-up">
          <div className="inv-section__label">The Problem</div>
          <h2 className="inv-section__title">The analysis gap.</h2>
          <p className="inv-section__desc">
            SMEs face the same strategic decisions as enterprises (market entry, pricing, competitive positioning) but with limited analytical infrastructure. Most decisions are made with incomplete information.
          </p>
        </ScrollReveal>

        <div className="inv-problem-grid">
          <ScrollReveal animation="slide-left" delay={0}>
            <div className="inv-stat-card">
              <div className="inv-stat-card__number">24.3M</div>
              <div className="inv-stat-card__label">SMEs in Europe (Eurostat 2024)</div>
              <p className="inv-stat-card__text">
                99.8% of EU enterprises are SMEs, employing 83M people and generating €3.9T in value added. Fewer than 5% regularly engage consulting firms. The rest are structurally underserved.
              </p>
            </div>
          </ScrollReveal>
          <ScrollReveal animation="slide-left" delay={100}>
            <div className="inv-stat-card">
              <div className="inv-stat-card__number">€50k+</div>
              <div className="inv-stat-card__label">Minimum consulting engagement</div>
              <p className="inv-stat-card__text">
                A single market entry study at a top-tier firm starts at €50k and takes 8+ weeks. Even boutique firms charge €15k+. For a startup with €200k runway, this cost is structurally prohibitive.
              </p>
            </div>
          </ScrollReveal>
          <ScrollReveal animation="slide-left" delay={200}>
            <div className="inv-stat-card">
              <div className="inv-stat-card__number">3.5×</div>
              <div className="inv-stat-card__label">Strategic decisions per year per SME</div>
              <p className="inv-stat-card__text">
                An active SME faces 3 to 4 significant strategic decisions per year: market entry, pricing, repositioning, partnerships. Most are made without formal analytical support.
              </p>
            </div>
          </ScrollReveal>
        </div>
      </section>

      {/* ── Target SME Segments ── */}
      <section className="inv-section">
        <ScrollReveal animation="fade-up">
          <div className="inv-section__label">Target Market</div>
          <h2 className="inv-section__title">Who needs this, and how often.</h2>
          <p className="inv-section__desc">
            Five SME segments with recurring analysis needs. Each has a defined pain point, estimated frequency, and willingness to pay based on comparable SaaS pricing.
          </p>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={100}>
          <div className="inv-table-wrap">
            <table className="inv-table">
              <thead>
                <tr>
                  <th>Segment</th>
                  <th>EU count</th>
                  <th>US count</th>
                  <th>Primary need</th>
                  <th>Frequency</th>
                  <th>WTP</th>
                </tr>
              </thead>
              <tbody>
                {SME_SEGMENTS.map((s, i) => (
                  <tr key={i}>
                    <td className="inv-table__region">{s.segment}</td>
                    <td>{s.eu_count}</td>
                    <td>{s.us_count}</td>
                    <td className="inv-table__need">{s.need}</td>
                    <td>{s.frequency}</td>
                    <td className="inv-table__highlight">{s.willingness}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={200}>
          <p className="inv-disclaimer">
            EU SME counts: Eurostat Structural Business Statistics 2024. US counts: SBA Office of Advocacy 2024. 
            WTP ranges are directional estimates based on comparable vertical SaaS pricing (Canva Pro, Notion Business, Jasper AI) and early founder interviews. Not yet validated through formal willingness-to-pay studies.
          </p>
        </ScrollReveal>
      </section>

      {/* ── Market Sizing ── */}
      <section className="inv-section">
        <ScrollReveal animation="fade-up">
          <div className="inv-section__label">Market Sizing</div>
          <h2 className="inv-section__title">Bottom-up, assumption by assumption.</h2>
          <p className="inv-section__desc">
            Bottom-up from actual SME populations, not top-down "$700B consulting market" framing. Each step is an explicit assumption, open to challenge.
          </p>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={100}>
          <div className="inv-block">
            <h3 className="inv-block__title">TAM → SAM → SOM derivation</h3>
            <div className="inv-econ">
              {TAM_ASSUMPTIONS.map((a, i) => (
                <div key={i} className={`inv-econ__row ${a.highlight ? 'inv-econ__row--accent' : ''}`}>
                  <div className="inv-econ__left">
                    <span className="inv-econ__label">{a.label}</span>
                    <span className="inv-econ__note">{a.note}</span>
                  </div>
                  <span className={`inv-econ__value ${a.highlight ? 'inv-econ__value--positive' : ''}`}>{a.value}</span>
                </div>
              ))}
            </div>
          </div>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={200}>
          <div className="inv-block inv-block--muted">
            <h3 className="inv-block__title">Key assumption: 18% digital adoption filter</h3>
            <p className="inv-block__desc" style={{ marginBottom: 0, maxWidth: '100%' }}>
              Not all SMEs are reachable. We apply an 18% filter based on "SMEs with high digital intensity" (DESI 2024): SMEs that already use cloud tools, make data-informed decisions, and can adopt new SaaS. 
              Intentionally strict. DESI data shows the rate trending up ~2 to 3 points/year, widening the SAM over time.
            </p>
          </div>
        </ScrollReveal>
      </section>

      {/* ── Competitive Landscape ── */}
      <section className="inv-section">
        <ScrollReveal animation="fade-up">
          <div className="inv-section__label">Competitive Landscape</div>
          <h2 className="inv-section__title">An underserved position.</h2>
          <p className="inv-section__desc">
            The landscape is fragmented across four categories. None currently serves SMEs with structured, methodology-driven analysis at an accessible price point.
          </p>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={100}>
          <div className="inv-table-wrap">
            <table className="inv-table inv-table--landscape">
              <thead>
                <tr>
                  <th>Category</th>
                  <th>Price</th>
                  <th>Timeline</th>
                  <th>SME fit</th>
                  <th>Output quality</th>
                </tr>
              </thead>
              <tbody>
                {COMPETITIVE_LANDSCAPE.map((c, i) => (
                  <tr key={i} className={c.highlight ? 'inv-table__row--highlight' : ''}>
                    <td>
                      <div className="inv-table__player">{c.name}</div>
                      <div className="inv-table__examples">{c.examples}</div>
                    </td>
                    <td>{c.price}</td>
                    <td>{c.timeline}</td>
                    <td className={c.highlight ? 'inv-table__highlight' : ''}>{c.sme_fit}</td>
                    <td>{c.quality}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={200}>
          <p className="inv-disclaimer">
            Pisqui targets businesses that need consulting-grade analysis but fall below the cost floor of existing providers. Incumbents either don't serve this segment or don't deliver structured outputs.
          </p>
        </ScrollReveal>
      </section>

      {/* ── Growth Drivers ── */}
      <section className="inv-section">
        <ScrollReveal animation="fade-up">
          <div className="inv-section__label">Tailwinds</div>
          <h2 className="inv-section__title">Four structural tailwinds.</h2>
        </ScrollReveal>

        <div className="inv-drivers-grid">
          {GROWTH_DRIVERS.map((d, i) => {
            const Icon = d.icon
            return (
              <ScrollReveal key={i} animation="slide-left" delay={i * 100}>
                <div className="inv-driver-card">
                  <div className="inv-driver-card__icon">
                    <Icon size={24} strokeWidth={1.5} />
                  </div>
                  <h4 className="inv-driver-card__title">{d.title}</h4>
                  <p className="inv-driver-card__text">{d.text}</p>
                </div>
              </ScrollReveal>
            )
          })}
        </div>
      </section>

      {/* ── Business Model ── */}
      <section className="inv-section">
        <ScrollReveal animation="fade-up">
          <div className="inv-section__label">Business Model</div>
          <h2 className="inv-section__title">Freemium SaaS with structurally improving margins.</h2>
          <p className="inv-section__desc">
            Marginal cost per analysis: ~€5 (LLM API). As inference costs decline, gross margin expands without pricing changes. Freemium drives acquisition; subscriptions drive retention.
          </p>
        </ScrollReveal>

        {/* Pricing tiers */}
        <ScrollReveal animation="fade-up" delay={100}>
          <div className="inv-tiers">
            <div className="inv-tier">
              <div className="inv-tier__name">Starter</div>
              <div className="inv-tier__price">Free</div>
              <div className="inv-tier__detail">1 analysis / month<br />Basic report</div>
              <div className="inv-tier__purpose">Acquisition & activation</div>
            </div>
            <div className="inv-tier inv-tier--highlight">
              <div className="inv-tier__badge">Core revenue</div>
              <div className="inv-tier__name">Pro</div>
              <div className="inv-tier__price">€39<span>/mo</span></div>
              <div className="inv-tier__detail">Unlimited analyses<br />PDF export, full reports</div>
              <div className="inv-tier__purpose">Founders, freelancers, solo strategists</div>
            </div>
            <div className="inv-tier">
              <div className="inv-tier__name">Business</div>
              <div className="inv-tier__price">€149<span>/mo</span></div>
              <div className="inv-tier__detail">5 seats, API access<br />Custom knowledge base</div>
              <div className="inv-tier__purpose">SME teams, boutique agencies</div>
            </div>
            <div className="inv-tier">
              <div className="inv-tier__name">Enterprise</div>
              <div className="inv-tier__price">Custom</div>
              <div className="inv-tier__detail">White-label, SLA<br />Dedicated infrastructure</div>
              <div className="inv-tier__purpose">Accelerators, consulting firms</div>
            </div>
          </div>
        </ScrollReveal>

        {/* Unit economics */}
        <ScrollReveal animation="fade-up" delay={200}>
          <div className="inv-block">
            <h3 className="inv-block__title">Unit Economics (Pro tier)</h3>
            <div className="inv-econ">
              <div className="inv-econ__row">
                <div className="inv-econ__left">
                  <span className="inv-econ__label">Revenue per user / month</span>
                </div>
                <span className="inv-econ__value">€39</span>
              </div>
              <div className="inv-econ__row">
                <div className="inv-econ__left">
                  <span className="inv-econ__label">Avg. analyses per user / month</span>
                  <span className="inv-econ__note">Assumption: power users do 6–8, casual users 2–3</span>
                </div>
                <span className="inv-econ__value">~4</span>
              </div>
              <div className="inv-econ__row">
                <div className="inv-econ__left">
                  <span className="inv-econ__label">API cost per analysis (2026)</span>
                  <span className="inv-econ__note">Based on GPT-4o / Claude 3.5 pricing at ~100k tokens/analysis</span>
                </div>
                <span className="inv-econ__value">~€5</span>
              </div>
              <div className="inv-econ__row">
                <div className="inv-econ__left">
                  <span className="inv-econ__label">COGS per user / month (2026)</span>
                </div>
                <span className="inv-econ__value">~€20</span>
              </div>
              <div className="inv-econ__row inv-econ__row--accent">
                <div className="inv-econ__left">
                  <span className="inv-econ__label">Gross margin (2026)</span>
                </div>
                <span className="inv-econ__value inv-econ__value--positive">~49%</span>
              </div>
              <div className="inv-econ__row">
                <div className="inv-econ__left">
                  <span className="inv-econ__label">API cost per analysis (2028 projected)</span>
                  <span className="inv-econ__note">Based on historical 10× cost reduction every 18 months</span>
                </div>
                <span className="inv-econ__value">~€0.50</span>
              </div>
              <div className="inv-econ__row inv-econ__row--accent">
                <div className="inv-econ__left">
                  <span className="inv-econ__label">Gross margin (2028 projected)</span>
                </div>
                <span className="inv-econ__value inv-econ__value--positive">~95%</span>
              </div>
            </div>
          </div>
        </ScrollReveal>
      </section>

      {/* ── Financial Projections ── */}
      <section className="inv-section">
        <ScrollReveal animation="fade-up">
          <div className="inv-section__label">Projections</div>
          <h2 className="inv-section__title">Illustrative growth scenario.</h2>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={100}>
          <div className="inv-table-wrap">
            <table className="inv-table inv-table--projections">
              <thead>
                <tr>
                  <th></th>
                  <th>Total users</th>
                  <th>Paying</th>
                  <th>ARPU</th>
                  <th>MRR</th>
                  <th>ARR</th>
                  <th>COGS / mo</th>
                  <th>Gross margin</th>
                </tr>
              </thead>
              <tbody>
                {FINANCIAL_PROJECTIONS.map((p, i) => (
                  <tr key={i}>
                    <td className="inv-table__year">{p.year}</td>
                    <td>{p.users}</td>
                    <td>{p.paying}</td>
                    <td>{p.arpu}</td>
                    <td>{p.mrr}</td>
                    <td className="inv-table__highlight">{p.arr}</td>
                    <td>{p.cogs}</td>
                    <td className="inv-table__positive">{p.margin}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={200}>
          <div className="inv-block inv-block--muted">
            <h3 className="inv-block__title">Assumptions behind these projections</h3>
            <ul className="inv-assumptions-list">
              {PROJECTION_ASSUMPTIONS.map((a, i) => (
                <li key={i}>{a}</li>
              ))}
            </ul>
          </div>
        </ScrollReveal>

        <ScrollReveal animation="fade-up" delay={300}>
          <p className="inv-disclaimer">
            Illustrative only, not forecasts. Outcomes depend on PMF validation, GTM execution, competitive dynamics, and funding timeline. 
            Reference points: Notion (~4M users in 3 years), Jasper AI (~$80M ARR in 2 years), Canva (~$500M ARR in 5 years). Different scales, similar freemium model.
          </p>
        </ScrollReveal>
      </section>

      {/* ── CTA ── */}
      <section className="inv-section inv-section--cta">
        <ScrollReveal animation="zoom-in">
          <h2 className="inv-cta__title">
            Structured analysis,<br />
            broadly accessible.
          </h2>
          <p className="inv-cta__text">
            Consulting-grade strategic analysis, available to businesses that existing options have always left behind.
          </p>
          <div className="inv-cta__actions">
            <Link to="/dashboard" className="inv-cta__btn inv-cta__btn--primary">
              Try a live analysis
              <ArrowRight size={20} strokeWidth={2} />
            </Link>
            <Link to="/comparison" className="inv-cta__btn inv-cta__btn--secondary">
              See the comparison
            </Link>
          </div>
        </ScrollReveal>
      </section>

      {/* ── Footer ── */}
      <footer className="inv-footer">
        <div className="inv-footer__content">
          <div className="inv-footer__brand">
            <img src="/logo_pisqui_nobg.png" alt="Pisqui" className="inv-footer__logo" />
            <span>Consulting. Reinvented.</span>
          </div>
          <p className="inv-footer__legal">© {new Date().getFullYear()} Pisqui Inc. All rights reserved. This page is for informational purposes only and does not constitute a securities offering.</p>
        </div>
      </footer>
    </div>
  )
}

export default Investors
