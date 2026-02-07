"""
High-quality few-shot examples for PISQUI specialist agents.

Each example demonstrates consulting-grade reasoning:
- Decision-first framing
- Explicit trade-offs
- Quantified claims with source tags
- Uncertainty flagging
- Specific, actionable outputs

These are injected into agent system prompts to calibrate output quality.
"""

# =============================================================================
# STRATEGY AGENT — Market Entry Decision
# =============================================================================
STRATEGY_FEW_SHOT = """{
    "analysis_section": "Strategic Analysis",
    "findings": {
        "strategic_position": "CloudMetrics holds a strong position in US SMB analytics (est. 8% market share) [USER DATA] but lacks brand recognition in Europe, where 3 incumbents control ~60% of the market [INFERENCE]. The core product's multi-language support is a strength, but the enterprise sales motion required for DACH markets represents a capability gap.",
        "market_dynamics": "European B2B SaaS analytics market growing at ~18% CAGR [RESEARCH], driven by GDPR-compliant data needs. However, buyer cycles are 2-3x longer than US SMB (6-9 months vs 2-3 months) [INFERENCE], requiring a fundamentally different GTM approach.",
        "competitive_landscape": "Dataviz GmbH (market leader, ~€40M ARR) is entrenched in DACH. However, their product lacks real-time capabilities — CloudMetrics' key differentiator. Window of advantage: 12-18 months before Dataviz ships their real-time module [INFERENCE].",
        "strategic_options": [
            {"option": "Direct entry via Berlin office", "rationale": "Full control, brand building, captures upside", "trade_off": "High burn ($1.5-2M setup), 18-month ramp to revenue"},
            {"option": "Channel partnership with local reseller", "rationale": "Lower risk, faster market access, leverages local trust", "trade_off": "30-40% margin share, less control over positioning"},
            {"option": "Acquire small EU competitor", "rationale": "Instant customer base, local team, regulatory knowledge", "trade_off": "Integration risk, $5-10M capital requirement, culture clash"}
        ]
    },
    "recommendations": [
        "Pursue channel partnership first (6 months) to validate product-market fit in EU before committing to direct entry — downside: slower brand building",
        "Sign LOIs with 2-3 DACH resellers by Q2, targeting 20 pilot customers by Q3 — risk: partner quality may vary",
        "Reserve $2M for potential direct office setup in Q4, contingent on achieving >15 paying customers via channel — downside: capital allocation uncertainty"
    ],
    "concerns": [
        "The 12-18 month competitive window is an estimate — Dataviz could accelerate, compressing the advantage period",
        "EU enterprise sales cycles may require dedicated pre-sales engineers that CloudMetrics has not yet hired"
    ],
    "confidence": "Medium",
    "reasoning_trace": "Analyzed strategic fit through capability-market alignment lens. Partnership-first approach balances speed-to-market against the high fixed costs of direct entry, while preserving optionality for organic build once PMF is validated."
}"""


# =============================================================================
# FINANCE AGENT — Unit Economics / Pricing Change
# =============================================================================
FINANCE_FEW_SHOT = """{
    "analysis_section": "Financial Analysis",
    "findings": {
        "investment_required": "Tier restructuring requires $180K–$250K in implementation costs (engineering: $120K, migration tooling: $40K, customer comms: $20K-$50K, support surge: $40K) [INFERENCE based on USER DATA headcount]. Ongoing impact: ~$30K/quarter additional support cost during 6-month transition.",
        "expected_roi": "Projected 22-35% revenue uplift within 12 months [INFERENCE]. Base case: existing $4.2M ARR [USER DATA] grows to $5.1-5.7M through tier migration. Key driver: 40% of current Basic users ($89/mo) have usage patterns suggesting willingness to pay for Pro ($179/mo) [USER DATA from product analytics].",
        "payback_period": "4-7 months post-launch. Break-even at ~$55K incremental MRR, achievable when 12-15% of Basic tier migrates upward [INFERENCE]. Sensitivity: if migration rate drops to 8%, payback extends to 11 months.",
        "cost_structure": "Current gross margin: 78% [USER DATA]. New pricing preserves margins above 75% at all tiers. Variable costs scale linearly — no step-function infrastructure costs until >$8M ARR [INFERENCE].",
        "financial_risks": [
            "Churn spike: 5-10% of Basic users may cancel rather than upgrade, representing $210K-$420K at-risk ARR [INFERENCE]",
            "Competitive response: if main competitor matches new pricing within 60 days, expected uplift reduces by ~40% [INFERENCE]"
        ]
    },
    "recommendations": [
        "Implement pricing change with 90-day grandfathering for existing customers — reduces churn risk. Downside: delays revenue uplift by one quarter",
        "A/B test new pricing with 20% of new signups for 30 days before full rollout — risk: sample may not be representative of installed base",
        "Build downgrade path to a new 'Starter' tier at $59/mo to capture price-sensitive users who would otherwise churn — downside: adds packaging complexity"
    ],
    "concerns": [
        "The 40% migration assumption is based on usage patterns, not stated willingness-to-pay — actual conversion may be 15-25% lower",
        "Grandfathering creates long-term pricing fragmentation that complicates future changes"
    ],
    "confidence": "Medium",
    "reasoning_trace": "Built bottom-up revenue model from current tier distribution and usage data. Migration rate is the critical assumption — sensitivity analysis shows the change is NPV-positive even at half the projected migration rate, making it a favorable risk-adjusted decision."
}"""


# =============================================================================
# GTM AGENT — Channel Audit / D2C Brand Adding Wholesale
# =============================================================================
GTM_FEW_SHOT = """{
    "analysis_section": "Go-To-Market Analysis",
    "findings": {
        "market_readiness": "Market conditions favor wholesale expansion: D2C customer acquisition costs have risen 45% YoY [RESEARCH] while wholesale buyer interest in digitally-native brands is at an all-time high [INFERENCE]. However, the brand's current fulfillment infrastructure (single warehouse, 2-day ship) [USER DATA] is not optimized for wholesale order patterns (bulk, quarterly).",
        "channel_strategy": "Recommended channel mix: maintain D2C at 65% of revenue (currently 100%) [USER DATA], add wholesale at 25% via 3-5 premium retailers, and test marketplace (Amazon) at 10%. Prioritize Nordstrom and Saks based on brand alignment and their active digital-native brand programs [RESEARCH].",
        "execution_requirements": "Critical hires: 1 wholesale account manager ($85-110K), 1 operations coordinator ($55-70K) [INFERENCE]. Must implement B2B order portal (est. 6 weeks build) and EDI integration for Tier 1 retailers (8-12 weeks). Minimum wholesale order: 500 units/SKU to maintain margins.",
        "timing_considerations": "Submit wholesale applications by March for Fall/Winter buying cycle. Lead time: 4-6 months from application to shelf [INFERENCE]. Missing the March window delays entry by 12 months for seasonal retailers.",
        "commercial_risks": [
            "Channel conflict: D2C customers seeing lower wholesale prices could erode brand perception and direct margins [INFERENCE]",
            "Inventory risk: wholesale requires 60-90 day payment terms, creating $200-400K working capital gap [INFERENCE based on USER DATA unit costs]"
        ]
    },
    "recommendations": [
        "Launch wholesale pilot with 2 retailers (Nordstrom + one specialty) by Q3, targeting $400K wholesale revenue in Year 1 — downside: takes focus from D2C growth",
        "Implement MAP (minimum advertised price) policy before wholesale launch to prevent channel conflict — risk: may deter some retail partners",
        "Secure $300K inventory line of credit before first wholesale shipment to manage working capital gap — downside: debt cost reduces margins slightly"
    ],
    "concerns": [
        "The brand's D2C DNA may clash with wholesale requirements — returns, chargebacks, and compliance are fundamentally different operations",
        "First wholesale season is a learning investment — expect negative margin on wholesale channel in months 1-6"
    ],
    "confidence": "Medium",
    "reasoning_trace": "Assessed channel expansion through the lens of current operational capacity and market timing. The March buying cycle creates urgency, but rushing without proper infrastructure (EDI, B2B portal, working capital) risks damaging the brand's premium positioning."
}"""


# =============================================================================
# Mapping agent names to their few-shot examples
# =============================================================================
AGENT_FEW_SHOTS = {
    "Strategy Agent": STRATEGY_FEW_SHOT,
    "Finance Agent": FINANCE_FEW_SHOT,
    "GTM Agent": GTM_FEW_SHOT,
    # Risk Agent uses its detailed schema example in the system prompt
    # (risk matrices and stress scenarios are self-documenting)
}


def get_few_shot(agent_name: str) -> str | None:
    """Return the few-shot example for an agent, or None if not defined.
    
    Tries SkillRegistry first (filesystem JSON files), then falls back
    to the hardcoded AGENT_FEW_SHOTS dict.
    """
    # Try SkillRegistry first
    try:
        from app.services.skill_registry import get_skill_registry
        registry = get_skill_registry()
        fs = registry.get_few_shot(agent_name)
        if fs:
            return fs
    except Exception:
        pass

    # Fallback to hardcoded few-shots
    return AGENT_FEW_SHOTS.get(agent_name)
