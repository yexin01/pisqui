"""
Artifact Models — structured, JSON-serializable data objects passed between
pipeline phases.

Design principles:
  - Analysis-AGNOSTIC in core structures (RoleResult, SpecialistOutputs).
  - Analysis-SPECIFIC models (MarketEntryReport, specialist schemas) are
    separated so new analyses can add their own without touching core.
  - Every model is a Pydantic v2 BaseModel for validation + serialization.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# =========================================================================
# Phase 1 — Problem Framing
# =========================================================================

class ProblemFraming(BaseModel):
    """Structured framing artifact built at the start of the pipeline."""
    analysis_type: str = ""
    company_name: str = ""
    decision_question: str = ""
    scope_hypothesis: str = ""
    constraints: List[str] = Field(default_factory=list)
    unknowns: List[str] = Field(default_factory=list)
    raw_inputs: Dict[str, Any] = Field(default_factory=dict)


# =========================================================================
# Phase 1 — Research Brief  (evidence only, no recommendations)
# =========================================================================

class ResearchSource(BaseModel):
    title: str = ""
    url: str = ""
    date: Optional[str] = None
    publisher: Optional[str] = None
    source_type: str = ""
    credibility_notes: str = ""


class ResearchFindingItem(BaseModel):
    claim: str = ""
    snippet: str = ""
    summary_or_snippet: str = ""
    source_reference: str = ""
    source_ref: str = ""
    scope: str = ""
    scope_or_context: str = ""


class ResearchConflict(BaseModel):
    claim_a: str = ""
    claim_b: str = ""
    source_a: str = ""
    source_b: str = ""
    nature: str = ""


class ResearchBrief(BaseModel):
    """
    Structured output of the Research Agent.
    Produces *evidence only* — no recommendations.
    """
    sources: List[ResearchSource] = Field(default_factory=list)
    findings: List[ResearchFindingItem] = Field(default_factory=list)
    conflicts: List[ResearchConflict] = Field(default_factory=list)
    gaps: List[str] = Field(default_factory=list)
    queries_executed: List[str] = Field(default_factory=list)
    confidence: str = "Medium"


# =========================================================================
# Phase 1 — Enriched Context
# =========================================================================

class EnrichedContext(BaseModel):
    """Combined context assembled from all Phase-1 sources."""
    problem_framing: ProblemFraming = Field(default_factory=ProblemFraming)
    user_inputs: Dict[str, Any] = Field(default_factory=dict)
    ckb_content: str = ""
    rag_chunks: List[Dict[str, Any]] = Field(default_factory=list)
    research_brief: Optional[ResearchBrief] = None
    additional_context: str = ""

    def to_prompt_text(self) -> str:
        """Render the enriched context as a text block for LLM consumption."""
        parts: list[str] = []

        # Framing
        pf = self.problem_framing
        parts.append("## PROBLEM FRAMING")
        parts.append(f"Decision Question: {pf.decision_question}")
        parts.append(f"Scope: {pf.scope_hypothesis}")
        if pf.constraints:
            parts.append(f"Constraints: {'; '.join(pf.constraints)}")
        if pf.unknowns:
            parts.append(f"Unknowns: {'; '.join(pf.unknowns)}")

        # User inputs
        parts.append("\n## USER INPUTS")
        for k, v in self.user_inputs.items():
            if v and k not in ("additional_context",):
                parts.append(f"- {k.replace('_', ' ').title()}: {v}")

        # CKB content
        if self.ckb_content:
            parts.append("\n## CONSULTING KNOWLEDGE BASE (CKB)")
            parts.append(self.ckb_content[:4000])

        # RAG chunks
        if self.rag_chunks:
            parts.append("\n## DOCUMENT CONTEXT")
            for i, ch in enumerate(self.rag_chunks[:5], 1):
                fname = ch.get("source_filename", "Document")
                parts.append(f"\n[Doc-{i}] {fname}")
                parts.append(ch.get("text", "")[:500])

        # Research findings
        if self.research_brief and self.research_brief.findings:
            parts.append("\n## EXTERNAL RESEARCH FINDINGS")
            for i, f in enumerate(self.research_brief.findings[:10], 1):
                parts.append(f"[Research-{i}] {f.claim}")
                if f.source_reference:
                    parts.append(f"  Source: {f.source_reference}")

        # Extra context
        if self.additional_context:
            parts.append(f"\n## ADDITIONAL CONTEXT\n{self.additional_context}")

        return "\n".join(parts)


# =========================================================================
# Phase 2 — Generic role result (analysis-agnostic)
# =========================================================================

class RoleResult(BaseModel):
    """
    Generic wrapper for any role's output (specialist, reviewer, moderator).
    The orchestrator stores one RoleResult per role.
    """
    role: str = ""
    raw_json: Dict[str, Any] = Field(default_factory=dict)
    parsed: Optional[Any] = None  # typed Pydantic model if validation passed
    errors: List[str] = Field(default_factory=list)
    success: bool = True
    retried: bool = False


# =========================================================================
# Phase 2 — Strategy specialist output (Market Entry)
# =========================================================================

class SizingRange(BaseModel):
    min: float = 0
    max: float = 0
    currency: str = "USD"


class MarketScopeSpec(BaseModel):
    market_definition: str = ""
    customer_type: str = ""
    use_case: str = ""
    geography: str = ""
    inclusion_criteria: Optional[str] = None
    exclusion_criteria: Optional[str] = None
    limitations: Optional[str] = None


class MarketSizingEstimate(BaseModel):
    tam_range: Optional[SizingRange] = None
    sam_range: Optional[SizingRange] = None
    som_range: Optional[SizingRange] = None
    sizing_methods: List[str] = Field(default_factory=list)
    key_assumptions: List[str] = Field(default_factory=list)
    confidence_level: str = "Low"
    limitations: Optional[str] = None


class CompetitorEntry(BaseModel):
    name: str = ""
    competitor_type: str = ""
    rationale: str = ""
    positioning_notes: Optional[str] = None


class CompetitorLandscape(BaseModel):
    direct_competitors: List[CompetitorEntry] = Field(default_factory=list)
    indirect_competitors: List[CompetitorEntry] = Field(default_factory=list)
    substitutes: List[CompetitorEntry] = Field(default_factory=list)


class EntryOptionIdea(BaseModel):
    option_name: str = ""
    description: str = ""


class EntryOptionsContribution(BaseModel):
    option_ideas: List[EntryOptionIdea] = Field(default_factory=list)
    prerequisites: List[str] = Field(default_factory=list)
    key_tradeoffs: List[str] = Field(default_factory=list)


class StrategySpecialistOutput(BaseModel):
    """Validated output from the Strategy specialist."""
    market_scope_spec: MarketScopeSpec = Field(default_factory=MarketScopeSpec)
    market_sizing_estimate: MarketSizingEstimate = Field(default_factory=MarketSizingEstimate)
    competitor_landscape: CompetitorLandscape = Field(default_factory=CompetitorLandscape)
    entry_options_contribution: Optional[EntryOptionsContribution] = None


# =========================================================================
# Phase 2 — GTM specialist output (Market Entry)
# =========================================================================

class GTMFeasibilityAssessment(BaseModel):
    buying_process_summary: str = ""
    sales_motion_fit: str = ""
    primary_channels: List[str] = Field(default_factory=list)
    channel_constraints: List[str] = Field(default_factory=list)
    adoption_friction: str = ""
    time_to_first_signal: str = ""
    limitations: Optional[str] = None


class GTMEntryOptionContribution(BaseModel):
    option_name: str = ""
    gtm_approach: str = ""
    prerequisites: List[str] = Field(default_factory=list)
    key_tradeoffs: List[str] = Field(default_factory=list)
    relative_risk: str = ""
    sequencing_notes: Optional[str] = None


class BarrierSignal(BaseModel):
    barrier_signal_type: str = ""
    description: str = ""
    inferred_impact: str = ""
    evidence_note: str = ""
    limitations: Optional[str] = None


class GTMSpecialistOutput(BaseModel):
    """Validated output from the GTM specialist."""
    gtm_feasibility_assessment: GTMFeasibilityAssessment = Field(
        default_factory=GTMFeasibilityAssessment,
    )
    entry_options_gtm_contribution: List[GTMEntryOptionContribution] = Field(
        default_factory=list,
    )
    barrier_signals: List[BarrierSignal] = Field(default_factory=list)


# =========================================================================
# Phase 2 — Risk specialist output (Market Entry)
# =========================================================================

class RiskSpecialistOutput(BaseModel):
    """Validated output from the Risk specialist."""
    barrier_register: Dict[str, Any] = Field(default_factory=lambda: {"barriers": []})
    key_risks: Dict[str, Any] = Field(default_factory=lambda: {"risks": []})
    key_assumptions: Dict[str, Any] = Field(default_factory=lambda: {"assumptions": []})
    kill_criteria: Dict[str, Any] = Field(default_factory=lambda: {"kill_criteria": []})


# =========================================================================
# Phase 2 — combined specialist outputs (analysis-agnostic)
# =========================================================================

class SpecialistOutputs(BaseModel):
    """
    Analysis-agnostic container for specialist outputs.

    Uses a dict keyed by role name so any analysis type can store
    its specialist results without hardcoded fields.
    """
    roles: Dict[str, RoleResult] = Field(default_factory=dict)

    # --- backward compatibility helpers ---

    @property
    def strategy(self) -> Optional[Dict[str, Any]]:
        r = self.roles.get("strategy")
        return r.raw_json if r and r.success else None

    @property
    def gtm(self) -> Optional[Dict[str, Any]]:
        r = self.roles.get("gtm")
        return r.raw_json if r and r.success else None

    @property
    def risk(self) -> Optional[Dict[str, Any]]:
        r = self.roles.get("risk")
        return r.raw_json if r and r.success else None

    def get_raw(self, role: str) -> Optional[Dict[str, Any]]:
        """Get raw JSON for any role."""
        r = self.roles.get(role)
        return r.raw_json if r else None


# =========================================================================
# Phase 3 — Reviewer validation output
# =========================================================================

class ReviewedClaim(BaseModel):
    claim_text: str = ""
    source_type: str = ""
    affected_truth_object: str = ""
    validation_status: str = ""   # VERIFIED / WEAK / UNSUPPORTED / CONFLICTING
    notes: Optional[str] = None


class SectionConfidence(BaseModel):
    section: str = ""
    confidence: str = ""
    rationale: str = ""


class ReviewerValidationOutput(BaseModel):
    """Structured output from the Reviewer."""
    verified_claims: List[ReviewedClaim] = Field(default_factory=list)
    weak_claims: List[ReviewedClaim] = Field(default_factory=list)
    unsupported_claims: List[ReviewedClaim] = Field(default_factory=list)
    conflicting_claims: List[ReviewedClaim] = Field(default_factory=list)
    section_confidence: List[SectionConfidence] = Field(default_factory=list)
    overall_confidence_recommendation: str = "Medium"
    reviewer_notes: str = ""


# =========================================================================
# Phase 3 — Moderator final report  (Market Entry)
# =========================================================================

class MarketEntryReport(BaseModel):
    """
    Final Market Entry report.
    Matches the mandatory sections defined in moderator_synthesis.md,
    plus structured analytical frameworks (SWOT, PESTEL, Five Forces)
    and appendix.
    """
    # 11 core narrative sections (strings)
    executive_summary: str = ""
    market_definition: str = ""
    market_size_and_attractiveness: str = ""
    competitive_landscape: str = ""
    entry_barriers: str = ""
    entry_options: str = ""
    recommendation: str = ""
    key_assumptions: str = ""
    key_risks: str = ""
    kill_criteria: str = ""
    confidence_assessment: str = ""

    # Structured analytical frameworks (chart-ready JSON)
    swot_analysis: Dict[str, Any] = Field(default_factory=dict)
    pestel_analysis: Dict[str, Any] = Field(default_factory=dict)
    porters_five_forces: Dict[str, Any] = Field(default_factory=dict)
    market_attractiveness_score: Dict[str, Any] = Field(default_factory=dict)

    # Appendix
    analytical_coverage: str = ""
    appendix: Dict[str, Any] = Field(default_factory=dict)


# =========================================================================
# Top-level pipeline result
# =========================================================================

class PipelineResult(BaseModel):
    """
    Complete pipeline result with the final report and all intermediate
    artifacts for full traceability.
    """
    analysis_type: str = ""
    analysis_id: str = ""

    # Final report (raw dict — analysis-agnostic)
    report: MarketEntryReport = Field(default_factory=MarketEntryReport)
    report_raw: Dict[str, Any] = Field(default_factory=dict)

    # Intermediate artifacts
    problem_framing: Optional[ProblemFraming] = None
    enriched_context_summary: str = ""
    research_brief: Optional[ResearchBrief] = None
    specialist_outputs: Optional[SpecialistOutputs] = None
    reviewer_output: Optional[ReviewerValidationOutput] = None
    reviewer_result: Optional[RoleResult] = None
    moderator_result: Optional[RoleResult] = None

    # Metadata
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
    )
    pipeline_trace: Optional[Dict[str, Any]] = None

    # Status
    success: bool = True
    errors: List[str] = Field(default_factory=list)
