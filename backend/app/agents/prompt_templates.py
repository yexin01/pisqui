"""
Per-analysis-type prompt overlays for specialist agents.

PRIMARY SOURCE: Filesystem-based SKILL.md files via SkillRegistry.
FALLBACK: Hardcoded _FOCUS_OVERLAYS dict (kept for backward compatibility).

Each analysis type can specify additional focus areas that get injected into
the agent's user prompt. This steers the generic Strategy / Finance / GTM
agents toward the most relevant concerns for the given analysis.

If an analysis type has no entry for a particular agent, the agent uses its
default prompt only (no extra focus).
"""
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Focus overlays keyed by (analysis_type, agent_name)
# ---------------------------------------------------------------------------

_FOCUS_OVERLAYS: Dict[str, Dict[str, str]] = {
    # ----- Strategic Assessment -----
    "strategic_assessment": {
        "Strategy Agent": (
            "ADDITIONAL FOCUS FOR STRATEGIC ASSESSMENT:\n"
            "- Evaluate long‑term defensibility and moat strength\n"
            "- Map key strategic trade‑offs (grow vs. profit, build vs. buy)\n"
            "- Assess alignment between stated strategy and resource allocation\n"
            "- Identify the single most critical strategic risk\n"
        ),
        "Finance Agent": (
            "ADDITIONAL FOCUS FOR STRATEGIC ASSESSMENT:\n"
            "- Link financial metrics to strategic priorities (R&D spend vs. growth, margins vs. market share)\n"
            "- Highlight financial sustainability of the current strategy\n"
            "- Flag any disconnect between financial reality and strategic ambition\n"
        ),
        "GTM Agent": (
            "ADDITIONAL FOCUS FOR STRATEGIC ASSESSMENT:\n"
            "- Assess whether go‑to‑market motions support the strategic vision\n"
            "- Identify channel gaps that could undermine strategic goals\n"
        ),
    },

    # ----- Go-To-Market / Channel Audit -----
    "gtm_channel_audit": {
        "Strategy Agent": (
            "ADDITIONAL FOCUS FOR GTM CHANNEL AUDIT:\n"
            "- Evaluate channel‑market fit and coverage gaps\n"
            "- Assess strategic implications of channel dependency\n"
            "- Recommend channel diversification or consolidation strategies\n"
        ),
        "GTM Agent": (
            "ADDITIONAL FOCUS FOR GTM CHANNEL AUDIT:\n"
            "- Deep‑dive into CAC by channel and conversion funnel efficiency\n"
            "- Benchmark channel mix against industry best practices\n"
            "- Propose specific channel experiments with expected ROI\n"
            "- Evaluate partner/reseller channel viability\n"
        ),
    },

    # ----- Pricing & Packaging Review -----
    "pricing_packaging_review": {
        "Strategy Agent": (
            "ADDITIONAL FOCUS FOR PRICING & PACKAGING:\n"
            "- Assess pricing power and willingness‑to‑pay signals\n"
            "- Evaluate competitive pricing positioning\n"
            "- Recommend value‑metric alignment strategies\n"
        ),
        "Finance Agent": (
            "ADDITIONAL FOCUS FOR PRICING & PACKAGING:\n"
            "- Model revenue impact of proposed price changes (±10%, ±20%)\n"
            "- Analyse price‑volume elasticity based on available data\n"
            "- Calculate contribution margin across tiers/packages\n"
            "- Identify cross‑sell / upsell revenue levers\n"
        ),
    },

    # ----- 30-90 Day Cash / Runway Plan -----
    "cash_runway_plan": {
        "Finance Agent": (
            "ADDITIONAL FOCUS FOR CASH RUNWAY PLAN — TREAT AS URGENT:\n"
            "- Build a week‑by‑week cash flow projection for 90 days\n"
            "- Identify the top 5 immediate cash‑conservation levers\n"
            "- Prioritise expenses into must‑have / nice‑to‑have / cut‑now\n"
            "- Evaluate receivables acceleration and payables extension options\n"
            "- Estimate fundraising runway and bridge financing needs\n"
            "- Flag the cash‑out date under current burn rate\n"
        ),
        "Risk Agent": (
            "ADDITIONAL FOCUS FOR CASH RUNWAY PLAN:\n"
            "- Stress‑test the runway under 20% and 40% revenue shortfall scenarios\n"
            "- Identify single points of failure in the cash flow (key customer, key contract)\n"
            "- Assess covenant / debt trigger risks\n"
        ),
    },

    # ----- Acquisition & Retention Diagnostic -----
    "acquisition_retention_diagnostic": {
        "Strategy Agent": (
            "ADDITIONAL FOCUS FOR ACQUISITION & RETENTION:\n"
            "- Assess product‑market fit signals from retention data\n"
            "- Evaluate whether growth is healthy (organic) or bought (paid‑only)\n"
            "- Recommend strategic shifts if LTV/CAC is below 3:1\n"
        ),
        "Finance Agent": (
            "ADDITIONAL FOCUS FOR ACQUISITION & RETENTION:\n"
            "- Calculate and benchmark CAC, LTV, payback period, net revenue retention\n"
            "- Segment unit economics by cohort, channel, or plan tier\n"
            "- Quantify the revenue impact of a 5‑point churn reduction\n"
        ),
        "GTM Agent": (
            "ADDITIONAL FOCUS FOR ACQUISITION & RETENTION:\n"
            "- Map the full acquisition funnel with drop‑off rates per stage\n"
            "- Identify the highest‑ROI retention tactics (onboarding, engagement hooks)\n"
            "- Propose lifecycle marketing improvements\n"
        ),
        "Risk Agent": (
            "ADDITIONAL FOCUS FOR ACQUISITION & RETENTION:\n"
            "- Identify churn concentration risks (top‑customer dependency)\n"
            "- Assess risks of CAC inflation from channel saturation\n"
            "- Stress‑test growth model under rising acquisition costs\n"
        ),
    },
    "market_entry_scan": {
        "Strategy Agent": (
            "ADDITIONAL FOCUS FOR MARKET ENTRY:\n"
            "- Assess market attractiveness (TAM, growth rate, concentration)\n"
            "- Evaluate entry barriers and regulatory landscape\n"
            "- Recommend entry mode (organic, acquisition, partnership, licensing)\n"
            "- Identify first‑mover vs. fast‑follower trade‑offs\n"
        ),
        "GTM Agent": (
            "ADDITIONAL FOCUS FOR MARKET ENTRY:\n"
            "- Propose a phased go‑to‑market plan for market entry\n"
            "- Identify beachhead segment and initial channel strategy\n"
            "- Estimate time‑to‑traction benchmarks\n"
        ),
        "Risk Agent": (
            "ADDITIONAL FOCUS FOR MARKET ENTRY:\n"
            "- Assess regulatory and compliance risks in the target market\n"
            "- Identify cultural / localisation risks\n"
            "- Evaluate competitive retaliation likelihood\n"
        ),
    },
}


def get_focus_overlay(analysis_type: str, agent_name: str) -> Optional[str]:
    """Return the focus overlay for an agent + analysis type, or None.
    
    Tries SkillRegistry first (filesystem SKILL.md files), then falls back
    to the hardcoded _FOCUS_OVERLAYS dict.
    """
    # Try SkillRegistry first
    try:
        from app.services.skill_registry import get_skill_registry
        registry = get_skill_registry()
        overlay = registry.get_focus_overlay(analysis_type, agent_name)
        if overlay:
            return overlay
    except Exception as e:
        logger.debug(f"SkillRegistry lookup failed, using fallback: {e}")

    # Fallback to hardcoded overlays
    type_overlays = _FOCUS_OVERLAYS.get(analysis_type, {})
    return type_overlays.get(agent_name)
