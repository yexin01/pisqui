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
        """
        Render the enriched context with priority-based ordering and
        explicit source-type labels for evidence traceability.

        Priority order (highest first):
          1. Problem Framing — always full
          2. Data Quality Warnings — missing fields, known gaps
          3. User-Provided Data — primary evidence, never truncated
          4. Company Documents (RAG) — up to 15 chunks, full text
          5. External Research — findings WITH snippets
          6. Consulting Methodology (CKB) — reference only, lower priority
          7. Additional Context
        """
        parts: list[str] = []

        # ── Priority 1: Problem Framing (always full) ──────────────
        pf = self.problem_framing
        parts.append("## PROBLEM FRAMING")
        parts.append(f"Decision Question: {pf.decision_question}")
        parts.append(f"Scope: {pf.scope_hypothesis}")
        if pf.constraints:
            parts.append(f"Constraints: {'; '.join(pf.constraints)}")
        if pf.unknowns:
            parts.append(f"Unknowns: {'; '.join(pf.unknowns)}")

        # ── Priority 2: Data Quality Warnings ──────────────────────
        missing = self.user_inputs.get("_missing_mandatory_fields", [])
        if missing:
            parts.append("\n## WARNING: MISSING MANDATORY INPUTS")
            parts.append(
                f"The following required fields were NOT provided by the user: "
                f"{', '.join(missing)}."
            )
            parts.append(
                "You MUST flag this gap in your output. Reduce confidence for "
                "any conclusion that depends on these missing inputs. Do NOT "
                "silently infer values for missing mandatory fields."
            )

        # ── Priority 3: User-Provided Data (primary evidence) ─────
        parts.append("\n## USER-PROVIDED DATA [SOURCE: USER DATA]")
        parts.append(
            "These are facts provided directly by the client. "
            "Treat as primary evidence unless contradicted by verified external data."
        )
        for k, v in self.user_inputs.items():
            if v and k not in ("additional_context", "_metadata", "_missing_mandatory_fields"):
                parts.append(f"\n### {k.replace('_', ' ').title()}")
                parts.append(str(v))

        # ── Priority 4: Company Documents (RAG chunks) ─────────────
        if self.rag_chunks:
            parts.append("\n## COMPANY & UPLOADED DOCUMENTS [SOURCE: COMPANY DOCUMENTS]")
            parts.append(
                "Document excerpts retrieved from uploaded files. "
                "These are factual evidence from company-specific sources."
            )
            for i, ch in enumerate(self.rag_chunks[:15], 1):
                fname = ch.get("source_filename", "Document")
                kb_type = ch.get("kb_type", "unknown")
                label = f"[Doc-{i}] {fname}"
                if kb_type:
                    label += f" (KB: {kb_type})"
                parts.append(f"\n{label}")
                # Full chunk text — no truncation
                parts.append(ch.get("text", ""))

        # ── Priority 5: External Research ──────────────────────────
        if self.research_brief and self.research_brief.findings:
            parts.append("\n## EXTERNAL RESEARCH [SOURCE: EXTERNAL RESEARCH]")
            parts.append(
                "Third-party data retrieved at runtime. "
                "Verify credibility before treating as fact."
            )
            for i, f in enumerate(self.research_brief.findings[:15], 1):
                parts.append(f"\n[Research-{i}] {f.claim}")
                # Include snippet/evidence — previously dropped
                snippet = f.snippet or f.summary_or_snippet
                if snippet:
                    parts.append(f"  Evidence: {snippet}")
                if f.source_reference or f.source_ref:
                    parts.append(f"  Source: {f.source_reference or f.source_ref}")
                if f.scope or f.scope_or_context:
                    parts.append(f"  Scope: {f.scope or f.scope_or_context}")

            if self.research_brief.gaps:
                parts.append("\n### Research Gaps Identified")
                for gap in self.research_brief.gaps:
                    parts.append(f"- {gap}")

            if self.research_brief.conflicts:
                parts.append("\n### Conflicting Research Findings")
                for c in self.research_brief.conflicts:
                    parts.append(
                        f"- CONFLICT: '{c.claim_a}' (from {c.source_a}) "
                        f"vs '{c.claim_b}' (from {c.source_b}). "
                        f"Nature: {c.nature}"
                    )

        # ── Priority 6: Consulting Methodology (CKB) ──────────────
        if self.ckb_content:
            parts.append("\n## CONSULTING METHODOLOGY [SOURCE: CONSULTING KNOWLEDGE]")
            parts.append(
                "Use for analytical frameworks and reasoning methods ONLY. "
                "CKB content is NEVER a source for factual claims or numbers. "
                "Consulting knowledge informs HOW to reason, not WHAT is true."
            )
            parts.append(self.ckb_content)

        # ── Priority 7: Additional Context ─────────────────────────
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


class PMFDimensionComparison(BaseModel):
    dimension: str = ""
    home_market: str = ""
    target_market: str = ""
    implication: str = ""


class PMFTransferAssessment(BaseModel):
    home_market_pmf_drivers: List[str] = Field(default_factory=list)
    target_market_differences: List[PMFDimensionComparison] = Field(default_factory=list)
    pmf_transfer_verdict: str = ""  # Strong/Partial/Weak/No Transfer
    adaptation_requirements: List[str] = Field(default_factory=list)
    evidence_basis: List[str] = Field(default_factory=list)
    limitations: Optional[str] = None


class StrategySpecialistOutput(BaseModel):
    """Validated output from the Strategy specialist."""
    market_scope_spec: MarketScopeSpec = Field(default_factory=MarketScopeSpec)
    market_sizing_estimate: MarketSizingEstimate = Field(default_factory=MarketSizingEstimate)
    competitor_landscape: CompetitorLandscape = Field(default_factory=CompetitorLandscape)
    pmf_transfer_assessment: Optional[PMFTransferAssessment] = None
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


class PricingModelFeasibility(BaseModel):
    home_market_pricing_model: str = ""
    target_market_pricing_norms: str = ""
    unit_volume_comparison: str = ""
    acv_impact_assessment: str = ""
    pricing_adaptation_needed: str = ""  # None/Minor/Significant/Fundamental Restructure
    recommended_adjustments: List[str] = Field(default_factory=list)
    limitations: Optional[str] = None


class GTMTransferElement(BaseModel):
    gtm_element: str = ""
    home_effectiveness: str = ""
    target_applicability: str = ""
    rationale: str = ""


class HomeMarketGTMComparison(BaseModel):
    home_market_gtm_summary: str = ""
    target_market_buying_culture: str = ""
    transferability_assessment: List[GTMTransferElement] = Field(default_factory=list)
    gtm_transfer_verdict: str = ""  # Directly Transferable / Needs Adaptation / Not Transferable
    key_gaps: List[str] = Field(default_factory=list)
    limitations: Optional[str] = None


class GTMSpecialistOutput(BaseModel):
    """Validated output from the GTM specialist."""
    gtm_feasibility_assessment: GTMFeasibilityAssessment = Field(
        default_factory=GTMFeasibilityAssessment,
    )
    entry_options_gtm_contribution: List[GTMEntryOptionContribution] = Field(
        default_factory=list,
    )
    pricing_model_feasibility: Optional[PricingModelFeasibility] = None
    home_market_gtm_comparison: Optional[HomeMarketGTMComparison] = None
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
# Phase 2 — Finance specialist output (Market Entry)
# =========================================================================

class UnitEconomicsAssessment(BaseModel):
    target_market_acv_estimate: str = ""
    home_market_acv: str = ""
    acv_delta_pct: str = ""
    cac_estimate: str = ""
    cac_payback_months: str = ""
    ltv_cac_ratio: str = ""
    pricing_model_viability: str = ""
    benchmark_comparison: str = ""
    limitations: Optional[str] = None


class BudgetLineItem(BaseModel):
    category: str = ""
    estimated_cost: str = ""
    priority: str = ""


class BudgetFeasibilityAssessment(BaseModel):
    total_budget: str = ""
    required_investment_breakdown: List[BudgetLineItem] = Field(default_factory=list)
    budget_gap_or_surplus: str = ""
    runway_impact_months: str = ""
    budget_sufficiency_verdict: str = ""
    limitations: Optional[str] = None


class FinancialRiskItem(BaseModel):
    risk: str = ""
    severity: str = ""
    rationale: str = ""


class FinancialKillCriterion(BaseModel):
    condition: str = ""
    trigger_signal: str = ""
    rationale: str = ""


class FinancialRiskSignals(BaseModel):
    financial_risks: List[FinancialRiskItem] = Field(default_factory=list)
    kill_criteria_financial: List[FinancialKillCriterion] = Field(default_factory=list)
    break_even_timeline: str = ""


class FinanceSpecialistOutput(BaseModel):
    """Validated output from the Finance specialist."""
    unit_economics_assessment: UnitEconomicsAssessment = Field(
        default_factory=UnitEconomicsAssessment,
    )
    budget_feasibility_assessment: BudgetFeasibilityAssessment = Field(
        default_factory=BudgetFeasibilityAssessment,
    )
    financial_risk_signals: FinancialRiskSignals = Field(
        default_factory=FinancialRiskSignals,
    )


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

    @property
    def finance(self) -> Optional[Dict[str, Any]]:
        r = self.roles.get("finance")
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


class AnalyticalCoverageItem(BaseModel):
    dimension_name: str = ""
    relevance: str = ""  # High / Medium / Low
    coverage_status: str = ""  # Covered / Partially Covered / Not Covered
    notes: str = ""


class ReviewerValidationOutput(BaseModel):
    """Structured output from the Reviewer."""
    verified_claims: List[ReviewedClaim] = Field(default_factory=list)
    weak_claims: List[ReviewedClaim] = Field(default_factory=list)
    unsupported_claims: List[ReviewedClaim] = Field(default_factory=list)
    conflicting_claims: List[ReviewedClaim] = Field(default_factory=list)
    section_confidence: List[SectionConfidence] = Field(default_factory=list)
    analytical_coverage_review: List[AnalyticalCoverageItem] = Field(default_factory=list)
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
# Phase 3 — Moderator final report  (Strategic Assessment)
# =========================================================================

class StrategicAssessmentReport(BaseModel):
    """
    Final Strategic Assessment report.
    Matches the sections defined in the strategic_assessment moderator_synthesis.md.
    """
    # 10 core narrative sections (strings)
    executive_summary: str = ""
    current_state_diagnosis: str = ""
    external_context: str = ""
    strategic_options: str = ""
    option_evaluation: str = ""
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
# Phase 3 — Moderator final report  (Unit Economics Diagnostic)
# =========================================================================

class UnitEconomicsReport(BaseModel):
    """
    Final Unit Economics Diagnostic report.
    Matches the truth objects: MetricDefinitions, BaselineUnitEconomics,
    SustainabilityAssessment, SensitivityScenarios, KeyLeversAnalysis,
    RiskFactors, KillCriteria, OverallConfidence.
    """
    # 10 core narrative sections (strings)
    executive_summary: str = ""
    metric_definitions: str = ""
    baseline_unit_economics: str = ""
    sustainability_assessment: str = ""
    sensitivity_scenarios: str = ""
    key_levers: str = ""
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

    # Final report (typed per analysis — MarketEntryReport, StrategicAssessmentReport, etc.)
    report: Any = Field(default_factory=dict)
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
