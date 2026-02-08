# Market Entry – Consulting Knowledge Base

## Purpose

This document defines the **consulting-grade methodology** for evaluating a Market Entry decision.

Its purpose is to encode *how a senior strategy consultant reasons* when assessing whether a company should enter a new market, and under which conditions.

The output of a Market Entry analysis is a **clear go / no-go recommendation**, supported by explicit evidence, assumptions, and trade-offs.

This document does NOT describe:
- product features
- agent behavior
- implementation details
- UI or workflow logic

It defines **methodological truth only**.

---

## Scope & Boundaries

### In Scope
- Entry into a new geography
- Entry into a new customer segment or vertical
- Expansion into an adjacent market
- First-time commercialization of an existing product in a new context

### Out of Scope
- Full business plans
- Detailed operational execution plans
- Zero-to-one product discovery
- M&A or investment-grade due diligence

A Market Entry analysis assumes:
- A defined product or service
- At least a hypothesized target customer
- A concrete decision to be supported

---

## Core Concepts & Definitions

### Market

A market is defined by the intersection of four dimensions:
1. Customer type (ICP)
2. Problem or use case
3. Willingness to pay
4. Geography

If one of these dimensions is missing or ambiguous, the market definition is incomplete.

Markets are not industries.  
Markets are not generic categories (e.g. “SMEs”, “Europe”, “B2B”).

---

### Market Entry Decision

A Market Entry decision is binary at the top level:
- Enter
- Do not enter (yet)

Intermediate outcomes (e.g. “further exploration required”) are acceptable **only** if tied to explicit missing evidence.

---

## Market Definition & Scoping

### Decision Rules
- A valid market definition must be expressible in **one sentence**.
- More than three orthogonal dimensions indicate scope creep.
- If the market cannot be differentiated from adjacent markets by buyer behavior, pricing, or channels, the scope is invalid.

### Acceptable Evidence
- Customer segmentation logic
- Use-case differentiation
- Comparable markets or analogs
- Existing customer or pipeline signals

### Common Failure Modes
- Conflating industry with market
- Inflating scope to increase apparent size
- Ignoring buying process differences across segments

---

## Market Sizing (TAM / SAM / SOM)

### Decision Rules
- Market size must be expressed as a **range**, not a point estimate.
- At least one top-down and one bottom-up approach should be used when feasible.
- All numerical assumptions must be explicitly listed.
- Precision must never exceed data quality.

### Acceptable Evidence
- Industry reports
- Institutional or government statistics
- Public disclosures from relevant companies
- Clearly stated proxy assumptions

### Unacceptable Practices
- Single-source sizing without triangulation
- Copying headline market numbers without scope alignment
- Presenting highly precise numbers from weak data

---

## Competitive Landscape

### Competitor Types
- Direct competitors: same ICP and same core use case
- Indirect competitors: same problem, different solution
- Substitutes: alternative ways customers achieve the outcome

### Decision Rules
- Each competitor must have an explicit inclusion rationale.
- Competitive relevance is defined by **customer choice**, not feature overlap.
- Not all competitors carry equal strategic weight.

### Common Failure Modes
- Feature-based comparison without context
- Missing non-obvious substitutes
- Treating the market as more competitive than it actually is

---

## Entry Barriers & Constraints

### Barrier Categories
- Regulatory and legal
- Distribution and channel access
- Switching costs
- Incumbent advantages
- Data, ecosystem, or network effects

### Decision Rules
- Each barrier must be linked to a concrete impact on entry feasibility.
- Barriers without credible mitigation paths materially reduce entry attractiveness.
- Barriers should be assessed relative to the company’s capabilities.

### Acceptable Evidence
- Regulatory sources
- Structural analysis of channels and buyers
- Case examples from similar markets

---

## Entry Options & Strategic Paths

### Typical Entry Options
- Niche beachhead
- Partner-led entry
- Channel-first entry
- Product-led entry
- Acquisition-led entry

### Decision Rules
- At least two viable options must be considered.
- Each option must state explicit prerequisites (“what must be true”).
- Trade-offs and downsides must be explicit.

---

## Risks, Assumptions & Kill Criteria

### Assumptions
Assumptions are statements that must hold true for the entry strategy to succeed.

Each assumption should include:
- Why it matters
- How it could be wrong
- How it could be tested or monitored

### Kill Criteria
Kill criteria define conditions under which the entry decision should be reversed or paused.

### Common Failure Modes
- Implicit assumptions
- Risks listed without impact
- No explicit criteria to stop investment

---

## Output Expectations

A valid Market Entry analysis must produce:
- A clearly scoped market definition
- Market size estimates with assumptions and ranges
- A structured competitive landscape
- Identified entry barriers and risks
- A clear go / no-go recommendation
- Alternative entry options with trade-offs
- Explicit assumptions and confidence level

If critical data is missing, the analysis must explicitly state:
“Insufficient data to reach a confident recommendation.”

---

## SME & European Addendum — Operational Rules and Considerations

### Purpose

This addendum captures constraints, mandatory rules, and practical guidance specific to European small and medium-sized enterprises (SMEs). It complements the core CKB by translating methodological rules into SME- and Europe-specific operational guardrails.

### Definition (for use in analysis)

- **European SME:** An enterprise operating in or targeting European markets with under 250 employees and annual turnover ≤ EUR 50M (European Commission baseline). This definition is used for tailoring feasibility, financing, and resource assumptions.

### Key Implications for Analysis

- Resource constraints (capital, headcount, management attention) materially change which entry options are viable.
- Time-to-revenue and payback horizons must be shorter and more conservative than for well-funded enterprises.
- Partner- and channel-led strategies frequently improve feasibility but add strategic dependency and margin compression.
- Pan-European conclusions require explicit justification; treat each national market as a distinct analysis unit unless cross-market homogeneity is demonstrated.

### Mandatory SME-Adaptation Rules (add to operational rule set)

- SME-R1: All recommended entry options must be evaluated for feasibility under limited capital and staffing; if the user has provided funding beyond typical SME constraints, that must be stated explicitly.
- SME-R2: Provide at least one low-capital alternative (partner-led, channel-first, phased beachhead) when recommending any capital-intensive approach.
- SME-R3: Time-to-payback assumptions must include a conservative scenario; payback >24 months requires explicit justification and funding source.
- SME-R4: Estimate CAC for the target market; if no local CAC data exists, scale home-market CAC by a conservative multiplier (minimum ×2) and label as [INFERENCE].
- SME-R5: Resource and management attention trade-offs must be stated: what activities or markets will receive less attention if this entry proceeds?

### European Specificity Rules (must be enforced)

- EU-R1: Do not generalize "Europe" as a single market. Any claim about "Europe" must list included countries and justify aggregation.
- EU-R2: Regulatory statements must separate EU-level instruments (e.g., GDPR) from member-state implementations and identify any country-specific compliance tasks.
- EU-R3: Cultural, language, and channel differences that affect GTM must be itemized per country or sub-region when they materially change the entry plan.

### Phased Execution Guidance for SMEs (strategic-level)

- Phase 0 — Preconditions: Validate legal/regulatory blockers, confirm minimum resource commitment, secure initial local contact or partner interest.
- Phase 1 — Validation (3–6 months): Small, low-cost pilot to validate willingness-to-pay and sales motion; success metric examples: qualified pipeline ≥ X, first paying customer, pilot NPS ≥ threshold.
- Phase 2 — Beachhead (6–12 months): Focused sales to a narrow segment with localized messaging/support; success: repeatable deal cadence and positive unit economics.
- Phase 3 — Expansion (12–24 months): Broaden segment or adjacent countries where evidence supports transferability; success: scalable GTM playbook and improving LTV:CAC.

Each phase must include explicit go/no-go gates with measurable thresholds (kill criteria).

### Kill Criteria and Monitoring (SME emphasis)

- Kill criteria must be specific, measurable, and time-bound (e.g., "Pipeline < EUR 250k after 6 months; CAC > 3x benchmark; unresolved regulatory barrier after 90 days").
- Monitoring cadence should be frequent during validation (monthly) and formalized before beachhead (quarterly reviews with clear escalation).

### Financial and Unit-Economics Rules (SME emphasis)

- Use ranges for investment, revenue, and payback estimates. Do not present point estimates without data provenance.
- Require scenario analysis (base, conservative, downside) for breakeven and payback. For SMEs, give particular attention to downside and cash-flow stress.

### Quality and Evidence Rules (addenda)

- SME-E1: Where local data is sparse, prioritize triangulation: at least two independent evidence streams (e.g., industry report + user-provided customer data + analog market) before presenting SAM/SOM with medium or higher confidence.
- SME-E2: Any inference used to replace missing local data must be explicitly labeled `[INFERENCE]` and include the assumed multiplier or adjustment and its rationale.

### Communication and Localization Requirements

- Identify required language support, contract/legal language needs, and any mandatory local representation for tax or compliance purposes.
- Specify localization scope: full product localization vs. minimum viable localization (e.g., local language for contracts and support vs. full UI localization).

### How to Use This Addendum

- The SME & European Addendum is authoritative for analyses that identify the target company as an SME or that target European markets. Analysts must apply its rules alongside the base CKB rules and the evidence standards. Any conflict between general CKB rules and SME addendum rules is resolved in favor of the addendum when SME-specific constraints materially affect recommendations.

