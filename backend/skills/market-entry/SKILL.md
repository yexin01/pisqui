# Market Entry Analysis Skill

## Metadata
- **Name:** Market Entry Analysis
- **Version:** 2.0
- **Applicable Analysis Types:** market_entry
- **Applicable Agents:** Strategy Agent, GTM Agent, Risk Agent, Finance Agent
- **Tags:** market-entry, go-no-go, expansion, new-market, geography, segment

## Overview

This skill governs the **Market Entry** analysis within the PISQUI multi-agent pipeline.

A Market Entry analysis answers a binary strategic decision:
**Should the company enter a specified market — and if so, under what conditions?**

It is not a market overview, business plan, or exploratory research exercise.
It produces a decision-grade recommendation backed by structured truth objects,
validated claims, and explicit assumptions.

### Role in the Pipeline

The orchestrator discovers this analysis type via `backend/analyses/market_entry/`
(spec files) and `backend/app/agents/prompts/market_entry/` (overlay prompts).
This SKILL.md adds:
- skill-level metadata for registry discovery
- per-agent focus overlays that supplement overlay prompts
- validation criteria for the Reviewer
- analytical frameworks for the Moderator
- activation triggers for future intent routing

### Outputs Enabled
- **Truth Objects:** MarketScopeSpec, MarketSizingEstimate, CompetitorLandscape,
  BarrierRegister, EntryOptions, EntryRecommendation
- **Final Report:** 11-section decision-grade report with SWOT, PESTEL,
  Porter's Five Forces, and Market Attractiveness scoring
- **Confidence Assessment:** Evidence-grounded, traceable to source categories

---

## When to Invoke This Skill

### SHOULD Trigger (any of these intents)
- "Should we enter [market/geography/segment]?"
- "Is [country/region] a good market for our product?"
- "We're considering expanding into [vertical/geography] — what should we know?"
- "Evaluate market entry feasibility for [product] in [market]"
- "Go/no-go assessment for [geography]"
- "Market entry scan for [segment]"
- User selects "Market Entry" analysis type in the UI

### SHOULD NOT Trigger
- "Write a business plan for [market]" → out of scope (execution planning)
- "Give me a market overview of [industry]" → exploratory research, not decision-grade
- "Should we acquire [company]?" → M&A analysis, not market entry
- "How should we price our product?" → pricing-packaging skill
- "What's our competitive position?" → strategic-assessment skill
- "How do we extend our runway?" → cash-runway skill

### Activation Logic
The orchestrator routes to `market_entry` when `analysis_type == "market_entry"`.
The registry validates spec files exist under `analyses/market_entry/`
and overlay prompts exist under `agents/prompts/market_entry/`.
This skill provides supplementary overlays that the SkillRegistry
can inject into the specialist system prompts.

---

## Core Instructions

### Phase 1 — Enrichment (Orchestrator-Managed)

The orchestrator handles:
1. **Input gating** — mandatory fields: product_description, target_customer_type,
   target_geography, entry_objective, at least one constraint.
   Missing fields → proceed with degraded confidence + explicit annotations.
2. **Problem framing** — auto-generates decision question:
   "Should [company] enter [market] with [product]?"
3. **KB retrieval** — queries CKB + CoKB for relevant methodology and company docs.
4. **Research** — web research if data sufficiency < 60% or no RAG chunks.

Agents receive the enriched context, not raw user inputs.

### Phase 2 — Specialist Analysis (Parallel, 4 Agents)

Each specialist receives its overlay prompt + enriched context.
Specialists do NOT see each other's outputs.

#### Strategy Agent — Responsibilities
1. Define **MarketScopeSpec**: one-sentence market definition, ICP, use case, geography,
   inclusion/exclusion criteria.
2. Produce **MarketSizingEstimate**: TAM/SAM/SOM as ranges, sizing methods,
   key assumptions, confidence level.
3. Populate **CompetitorLandscape**: direct/indirect/substitutes with
   customer-choice rationale, not feature matrices.
4. Assess **PMF Transfer**: home vs. target market comparison across
   problem intensity, alternatives, buying behavior, regulatory drivers.
5. Contribute **EntryOptions** ideas with prerequisites and trade-offs.

Quality rules:
- Market definition must be a single sentence.
- Sizing must use ranges — point estimates are invalid.
- Every competitor needs an inclusion rationale.
- PMF transfer must compare ≥4 dimensions explicitly.

#### GTM Agent — Responsibilities
1. Propose **phased GTM plan** with beachhead segment, initial channels, timing.
2. Estimate **time-to-traction benchmarks** (pipeline, first customer, revenue).
3. Assess **channel viability** — direct vs. partners vs. marketplace.
4. Identify **localization requirements** — language, compliance, support expectations.
5. Produce **resource requirements** — headcount, budget, partnership needs.

Quality rules:
- GTM plan must have at least 3 phases with milestones.
- Channel mix recommendation must include trade-offs.
- Localization gaps must reference specific market requirements.

#### Risk Agent — Responsibilities
1. Populate **BarrierRegister**: regulatory, distribution, switching costs,
   incumbent advantage barriers with impact and mitigation.
2. Assess **regulatory and compliance risks** specific to target market.
3. Evaluate **competitive retaliation** likelihood and impact.
4. Identify **cultural/localization risks** that could undermine GTM.
5. Define **kill criteria**: specific, measurable stop conditions.

Quality rules:
- Each barrier must have an impact level (High/Medium/Low) with justification.
- Kill criteria must be testable and time-bound.
- At least 2 stress scenarios required.

#### Finance Agent — Responsibilities
1. Estimate **entry investment** requirement (range, not point estimate).
2. Project **time to breakeven** under base/optimistic/pessimistic scenarios.
3. Assess **ROI/payback** relative to alternative uses of capital.
4. Evaluate **financial sustainability** of the entry over 12-36 months.
5. Flag **financial risks**: FX exposure, pricing pressure, unit economics gaps.

Quality rules:
- All financial estimates must be ranges with explicit assumptions.
- Scenario analysis required: base + at least one downside.
- Opportunity cost must be addressed.

### Phase 3 — Validation & Synthesis (Sequential)

#### Reviewer
- Validates claims across all specialist outputs against truth objects.
- Tags source categories: [USER DATA], [DOCUMENT:CKB], [DOCUMENT:CoKB],
  [RESEARCH], [INFERENCE].
- Flags unsupported claims, conflicting evidence, excessive inference.
- Produces overall confidence recommendation.

#### Moderator (2-Pass Parallel)
- **Pass A** (sections 1-6): executive_summary, market_definition,
  market_size_and_attractiveness, competitive_landscape, entry_barriers,
  entry_options. Each section ≥1,500 words.
- **Pass B** (sections 7-11 + frameworks): recommendation, key_assumptions,
  key_risks, kill_criteria, confidence_assessment, plus SWOT, PESTEL,
  Porter's Five Forces, Market Attractiveness Score, appendix.
- **Grounding check**: post-synthesis verification against specialist outputs.

---

## Decision Framework

The final recommendation must be one of:

| Decision | Criteria |
|----------|----------|
| **Go** | Market attractive, barriers manageable, PMF transfer plausible, financial case positive, no kill criteria triggered |
| **Conditional Go** | Attractive but with conditions that must be met before commitment (e.g., regulatory approval, partner secured, pilot validation) |
| **No-Go** | Barriers too high, PMF transfer weak, financial case negative, or kill criteria already triggered |

The decision must:
- Be binary at the top level (Enter / Do Not Enter).
- Include conditions when applicable.
- Reference which truth objects support the conclusion.
- State what would change the recommendation.

---

## Missing Data Handling

| Situation | Action |
|-----------|--------|
| Mandatory input missing (product, ICP, geography, objective) | Execute with explicit annotations + confidence = Low |
| Optional input missing (pricing, pipeline data, customer data) | Proceed normally + note in assumptions |
| Market scope ambiguous | Strategy Agent returns best-effort scope with limitations |
| No competitors found | State "insufficient data" — do not fabricate |
| Financial data unavailable | Use conservative ranges + label as [INFERENCE] |

**Never fabricate** data, competitors, statistics, or market sizes.
Use conservative ranges or state "insufficient data to assess [topic]."

---

## Examples

### Example Request
> "We're a Nordic SaaS scale-up with 250+ B2C e-commerce customers and €25M ARR.
> We're considering entering the German mid-market B2C e-commerce segment
> with our AI-native customer support platform. Timeline is 12-18 months.
> Budget constraint: €2-3M initial investment. Key concern: GDPR compliance."

### Expected Output Structure (abbreviated)

```
Decision: Conditional Go
Confidence: Medium

Market Definition: "AI-native, cloud-based omnichannel customer support
software sold as SaaS to German mid-market B2C e-commerce businesses
(50-500 FTE, ≥20k online orders/year)."

TAM: €800M–€1.2B (German customer support software, all segments)
SAM: €120M–€180M (mid-market B2C e-commerce slice)
SOM: €8M–€15M (realistic 12-month capture at 5-8% penetration)

Key Competitors: Zendesk (dominant), Freshdesk (price-aggressive),
local players (German-hosted advantage)

Entry Mode: Direct sales + partnership with German system integrator
Conditions: EU-hosted infrastructure, German-language support team,
GDPR certification before launch
Kill Criteria: <€500K pipeline after 6 months, regulatory block,
customer acquisition cost >3x home market
```

See `skills/few-shots/market_entry.json` for a complete, chapter-by-chapter
reference example at consulting-grade depth.

---

## Agent Focus Overlays

### Strategy Agent
ADDITIONAL FOCUS FOR MARKET ENTRY:
- Apply the one-sentence market definition rule before any analysis.
- Size the market using at least two methods (top-down + bottom-up or triangulation).
- Assess competitive landscape from the customer's perspective — who else solves this problem?
- Evaluate PMF transferability across 4 dimensions: problem intensity, existing alternatives,
  buying behavior, regulatory drivers.
- Recommend entry mode (organic, JV, acquisition, licensing) with trade-offs for each.
- Identify first-mover vs. fast-follower dynamics.

### GTM Agent
ADDITIONAL FOCUS FOR MARKET ENTRY:
- Propose a phased GTM plan with explicit beachhead segment.
- Define initial channel strategy: direct, partner, marketplace, or hybrid.
- Estimate time-to-traction benchmarks: pipeline (months), first customer (months), revenue target (months).
- Identify localization requirements that are non-negotiable for the target market.
- Assess whether existing GTM motions transfer or require rebuilding.

### Risk Agent
ADDITIONAL FOCUS FOR MARKET ENTRY:
- Assess regulatory and compliance risks specific to the target geography.
- Evaluate competitive retaliation likelihood and severity.
- Identify cultural and localization risks that could undermine GTM execution.
- Define testable kill criteria with specific thresholds and review cadences.
- Stress-test assumptions under downside scenarios.

### Finance Agent
ADDITIONAL FOCUS FOR MARKET ENTRY:
- Estimate total entry investment as a range, not a point estimate.
- Project time-to-breakeven under base and downside scenarios.
- Assess ROI vs. alternative capital deployment (opportunity cost).
- Flag FX exposure, pricing pressure, or unit economics gaps.
- Evaluate whether the entry is financially sustainable over 12-36 months.

---

## Key Frameworks

- Market Attractiveness Matrix (TAM × growth rate × competitive intensity × regulatory ease)
- Entry Mode Decision Tree (organic → partnership → JV → acquisition → licensing)
- Beachhead Market Strategy (Geoffrey Moore — Crossing the Chasm)
- PMF Transfer Assessment (home vs. target market dimensional comparison)
- Porter's Five Forces (competitive structure of target market)
- PESTEL Analysis (macro-environment of target geography)
- SWOT Analysis (company-specific strengths/weaknesses vs. market opportunities/threats)

---

## Validation Criteria

- Market definition must be a single sentence with explicit boundaries.
- TAM/SAM/SOM must be estimated as ranges with source citations or [INFERENCE] tags.
- Entry barriers must be explicitly enumerated with impact levels.
- At least two entry options must be evaluated with trade-offs.
- Entry mode recommendation must include downsides.
- Kill criteria must be specific, measurable, and time-bound.
- Phased timeline with milestones is required.
- All material claims must be tagged with source category.
- Confidence level must reflect evidence quality, not aspirational assessment.

---

## References

### Consulting Knowledge Base (CKB)
- `knowledge/consulting/market_entry/CKB_Market_Entry.md`
- `knowledge/consulting/market_entry/ME_01_Market_Scoping.md`
- `knowledge/consulting/market_entry/ME_02_Market_Sizing.md`
- `knowledge/consulting/market_entry/ME_03_Competitive_Landscape.md`
- `knowledge/consulting/market_entry/ME_07_Evidence_Standards.md`

### Analysis Specification (Product Truth)
- `analyses/market_entry/analysis_contract.md` — decision scope and success criteria
- `analyses/market_entry/truth_objects.md` — canonical output structures
- `analyses/market_entry/input_schema.md` — mandatory/optional input fields
- `analyses/market_entry/evidence_map.md` — source-to-claim traceability rules

### Prompt Overlays (Agent Behavior)
- `app/agents/prompts/market_entry/strategy_overlay.md`
- `app/agents/prompts/market_entry/gtm_overlay.md`
- `app/agents/prompts/market_entry/risk_overlay.md`
- `app/agents/prompts/market_entry/finance_overlay.md`
- `app/agents/prompts/market_entry/reviewer_rules.md`
- `app/agents/prompts/market_entry/moderator_synthesis.md`

### Few-Shot Examples
- `skills/few-shots/market_entry.json` — complete reference analysis at consulting-grade depth

### Skill Configuration
- `config/agents.yaml` — agent-to-skill mapping and model parameters
