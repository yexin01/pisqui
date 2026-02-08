"""
Pydantic schemas for API request/response validation.
Defines structured inputs for all 6 analysis types.

Report structure must include ALL of:
1. Executive Decision Summary
2. Recommended Option
3. Alternatives Considered
4. Key Assumptions
5. Top 3 Actions (with owner + KPI placeholders)
6. Risks & Mitigations
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# =============================================================================
# Analysis Type Definitions - Exactly 6 as specified
# =============================================================================

class AnalysisTypeEnum(str, Enum):
    """Supported analysis types."""
    STRATEGIC_ASSESSMENT = "strategic_assessment"
    GTM_CHANNEL_AUDIT = "gtm_channel_audit"
    PRICING_PACKAGING = "pricing_packaging_review"
    CASH_RUNWAY_PLAN = "cash_runway_plan"
    ACQUISITION_RETENTION = "acquisition_retention_diagnostic"
    MARKET_ENTRY = "market_entry"
    UNIT_ECONOMICS = "unit_economics"


# =============================================================================
# Input Schemas for Each Analysis Type
# =============================================================================

class StrategicAssessmentInput(BaseModel):
    """Input schema for Strategic Assessment — aligned with input_schema.md."""
    company_name: str = Field(..., description="Name of the company")
    company_description: str = Field(..., description="Company description: industry, stage, business model, key products/services")
    target_customers: str = Field(..., description="Target customer segments and profiles")
    current_gtm: str = Field(..., description="Current go-to-market strategy and channels")
    strategic_question: str = Field(..., description="The core strategic question to answer (e.g. 'Should we pivot to enterprise?')")
    time_horizon: str = Field(..., description="Time horizon for the assessment (e.g. '12-24 months')")
    success_criteria: str = Field(..., description="How success will be measured")
    constraints: str = Field(..., description="Known constraints (budget, team, regulatory, etc.)")
    revenue_range: Optional[str] = Field(None, description="Current revenue range")
    growth_signals: Optional[str] = Field(None, description="Growth signals and trends")
    known_competitors: Optional[str] = Field(None, description="Known competitors and market position")
    additional_context: Optional[str] = Field(None, description="Any additional context")


class GTMChannelAuditInput(BaseModel):
    """Input schema for Go-To-Market / Channel Audit."""
    company_name: str = Field(..., description="Name of the company")
    product_service: str = Field(..., description="Main product or service")
    target_customer: str = Field(..., description="Ideal customer profile")
    current_channels: str = Field(..., description="Current sales/distribution channels")
    channel_performance: str = Field(..., description="Performance by channel (revenue, CAC)")
    sales_cycle: str = Field(..., description="Average sales cycle length")
    marketing_spend: str = Field(..., description="Annual marketing spend and allocation")
    conversion_rates: str = Field(..., description="Key conversion metrics")
    competitor_channels: str = Field(..., description="How competitors go to market")
    additional_context: Optional[str] = Field(None, description="Any additional context")


class PricingPackagingInput(BaseModel):
    """Input schema for Pricing & Packaging Review."""
    company_name: str = Field(..., description="Name of the company")
    product_service: str = Field(..., description="Product/service being priced")
    current_pricing: str = Field(..., description="Current pricing model and prices")
    pricing_history: str = Field(..., description="Recent pricing changes")
    customer_segments: str = Field(..., description="Customer segments and their willingness to pay")
    competitor_pricing: str = Field(..., description="Competitor pricing information")
    cost_structure: str = Field(..., description="Key costs and margins")
    value_drivers: str = Field(..., description="What customers value most")
    pricing_objectives: str = Field(..., description="Goals for pricing (revenue, market share, etc.)")
    additional_context: Optional[str] = Field(None, description="Any additional context")


class CashRunwayInput(BaseModel):
    """Input schema for 30-90 Day Cash / Runway Plan."""
    company_name: str = Field(..., description="Name of the company")
    current_cash: str = Field(..., description="Current cash on hand")
    monthly_burn: str = Field(..., description="Average monthly burn rate")
    revenue_monthly: str = Field(..., description="Monthly recurring revenue")
    revenue_trend: str = Field(..., description="Revenue trend (growing, flat, declining)")
    major_expenses: str = Field(..., description="Top 5 expense categories")
    accounts_receivable: str = Field(..., description="Outstanding receivables")
    accounts_payable: str = Field(..., description="Outstanding payables")
    planned_investments: str = Field(..., description="Planned investments next 90 days")
    funding_options: str = Field(..., description="Available funding options")
    additional_context: Optional[str] = Field(None, description="Any additional context")


class AcquisitionRetentionInput(BaseModel):
    """Input schema for Acquisition & Retention Diagnostic."""
    company_name: str = Field(..., description="Name of the company")
    business_model: str = Field(..., description="B2B, B2C, or hybrid")
    customer_count: str = Field(..., description="Total active customers")
    cac: str = Field(..., description="Customer acquisition cost")
    ltv: str = Field(..., description="Customer lifetime value")
    churn_rate: str = Field(..., description="Monthly/annual churn rate")
    acquisition_channels: str = Field(..., description="Customer acquisition channels")
    retention_tactics: str = Field(..., description="Current retention strategies")
    nps_csat: str = Field(..., description="NPS or CSAT scores if available")
    cohort_data: str = Field(..., description="Retention by customer cohort")
    additional_context: Optional[str] = Field(None, description="Any additional context")


class MarketEntryInput(BaseModel):
    """Input schema for Market Entry Quick Scan."""
    company_name: str = Field(..., description="Name of the company")
    home_market: str = Field(..., description="Current primary market")
    target_market: str = Field(..., description="Market considering entering")
    product_service: str = Field(..., description="Product/service for new market")
    entry_motivation: str = Field(..., description="Why considering this market")
    available_budget: str = Field(..., description="Budget available for entry")
    timeline: str = Field(..., description="Desired entry timeline")
    market_knowledge: str = Field(..., description="Current knowledge of target market")
    potential_partners: str = Field(..., description="Potential local partners")
    regulatory_concerns: str = Field(..., description="Known regulatory requirements")
    additional_context: Optional[str] = Field(None, description="Any additional context")


class UnitEconomicsInput(BaseModel):
    """Input schema for Unit Economics Diagnostic — aligned with input_schema.md."""
    company_name: str = Field(..., description="Name of the company")
    pricing_model: str = Field(..., description="Pricing model description (subscription, usage-based, one-time, freemium, etc.)")
    customer_type: str = Field(..., description="Customer type description (B2B, B2C, enterprise, SMB, segments)")
    gross_margin: str = Field(..., description="Gross margin estimate or range")
    acquisition_channels: str = Field(..., description="Customer acquisition channels and their relative importance")
    cac_range: Optional[str] = Field(None, description="Customer acquisition cost range by channel")
    arpu_acv: Optional[str] = Field(None, description="Average revenue per user / average contract value")
    churn_retention: Optional[str] = Field(None, description="Churn rate or retention signal (monthly/annual)")
    sales_cycle: Optional[str] = Field(None, description="Average sales cycle length")
    additional_context: Optional[str] = Field(None, description="Any additional context (LTV estimates, cohort data, payback period, etc.)")


# =============================================================================
# Analysis Request Schema
# =============================================================================

class AnalysisRequest(BaseModel):
    """
    Generic analysis request that routes to specific input schemas.

    Enhanced with RAG and research capabilities.
    """
    analysis_type: AnalysisTypeEnum
    inputs: Dict[str, Any]
    document_id: Optional[str] = None  # Reference to uploaded document (legacy)
    dataset_id: Optional[str] = None  # Reference to company data set (dual-KB)

    # Enhanced pipeline parameters
    use_rag: bool = Field(
        default=True,
        description="Whether to retrieve context from vector database (RAG)"
    )
    conduct_research: Optional[bool] = Field(
        default=None,
        description="Whether to conduct web research (None = auto-decide based on data completeness)"
    )


# =============================================================================
# Report Schemas - Matching specification exactly
# =============================================================================

class ActionItem(BaseModel):
    """
    A single action item in the Top 3 Actions.
    Must include owner and KPI placeholders.
    """
    action: str = Field(..., description="Specific action to take")
    owner: str = Field(..., description="Role/person responsible")
    timeline: str = Field(..., description="When to complete")
    kpi: str = Field(..., description="Key performance indicator to measure success")
    priority: str = Field(default="High", description="High, Medium, or Low")


class RiskMitigation(BaseModel):
    """A single risk with its mitigation strategy."""
    risk: str = Field(..., description="Description of the risk")
    likelihood: str = Field(..., description="High, Medium, or Low")
    impact: str = Field(..., description="High, Medium, or Low")
    mitigation: str = Field(..., description="Strategy to mitigate this risk")


class AlternativeOption(BaseModel):
    """An alternative option that was considered."""
    option: str = Field(..., description="Name/description of the alternative")
    description: str = Field(..., description="Brief explanation")
    pros: List[str] = Field(..., description="Advantages of this option")
    cons: List[str] = Field(..., description="Disadvantages of this option")


# =============================================================================
# Enhanced Report Schemas (for citations and confidence tracking)
# =============================================================================

class SourceReference(BaseModel):
    """A single source reference in the report."""
    citation_number: int = Field(..., description="Citation number (e.g., 1 for [1])")
    title: str = Field(..., description="Source title")
    source_type: str = Field(..., description="'document', 'web', or 'research'")
    url: Optional[str] = Field(None, description="URL for web sources")
    published_date: Optional[str] = Field(None, description="Publication date")
    author: Optional[str] = Field(None, description="Author or organization")
    page_numbers: Optional[List[int]] = Field(None, description="Page numbers for document sources")
    credibility_score: float = Field(default=0.0, description="Source credibility (0-1)")


class ConfidenceIndicator(BaseModel):
    """Confidence indicator for a report section."""
    section_name: str = Field(..., description="Name of the report section")
    confidence_level: str = Field(..., description="High, Medium, or Low")
    supporting_sources: int = Field(default=0, description="Number of sources supporting this section")
    flagged_claims: int = Field(default=0, description="Number of flagged claims in this section")


class EnhancedAssumption(BaseModel):
    """An assumption with sourcing status."""
    assumption: str = Field(..., description="The assumption statement")
    status: str = Field(..., description="'sourced', 'inferred', or 'hypothetical'")
    source_citations: List[int] = Field(default=[], description="Citation numbers supporting this")
    impact_if_wrong: str = Field(..., description="High, Medium, or Low impact")


class FlaggedClaim(BaseModel):
    """A claim that needs verification or has low confidence."""
    claim: str = Field(..., description="The claim text")
    reason: str = Field(..., description="Why this was flagged")
    confidence_score: float = Field(default=0.0, description="Confidence score (0-1)")
    section: str = Field(default="", description="Which report section this appears in")
    recommendation: str = Field(default="flag", description="Action recommendation: flag, remove, or verify")


class KBProvenance(BaseModel):
    """Maps a report claim to its source document and KB type."""
    claim: str = Field(..., description="The claim text from the report")
    kb_type: str = Field(..., description="'ckb', 'cokb', 'research', or 'inference'")
    document_id: Optional[str] = Field(None, description="Source document ID")
    source_filename: Optional[str] = Field(None, description="Source filename for display")
    pages: Optional[List[int]] = Field(None, description="Page numbers in the source")
    chunk_ids: Optional[List[int]] = Field(None, description="Chunk IDs that support this claim")
    confidence_score: float = Field(default=0.0, description="Validation confidence (0-1)")
    validation_status: str = Field(default="pending", description="verified / flagged / unsupported")


class MissingDataAnnotation(BaseModel):
    """Annotation for a report section that lacks external data support."""
    section_name: str = Field(..., description="Report section name")
    annotation: str = Field(..., description="Description of what data is missing")
    impact: str = Field(default="Medium", description="High, Medium, or Low impact on section quality")
    suggested_data: Optional[str] = Field(None, description="What data would improve this section")


class CKBVerificationResult(BaseModel):
    """Result of re-verifying a CKB-sourced claim against its original chunk."""
    claim: str = Field(..., description="The CKB claim text")
    original_chunk_text: str = Field(default="", description="The cited CKB chunk text")
    document_id: str = Field(default="", description="CKB document ID")
    source_filename: str = Field(default="", description="CKB document filename")
    verification_status: str = Field(..., description="verified / flagged / unsupported")
    confidence_score: float = Field(default=0.0, description="Re-verification confidence")
    explanation: str = Field(default="", description="Why the claim was verified or flagged")


class ReportContent(BaseModel):
    """
    The structured report output.
    Every analysis MUST produce ALL of these sections.
    If any section is missing, the analysis is INVALID.
    
    Required sections:
    1. Executive Decision Summary
    2. Recommended Option
    3. Alternatives Considered
    4. Key Assumptions
    5. Top 3 Actions (with owner + KPI)
    6. Risks & Mitigations
    """
    # Section 1: Executive Decision Summary
    executive_decision_summary: str = Field(
        ..., 
        description="Clear, concise summary of the situation and decision"
    )
    
    # Section 2: Recommended Option
    recommended_option: str = Field(
        ..., 
        description="The single recommended course of action"
    )
    recommendation_rationale: str = Field(
        ..., 
        description="Why this option is recommended"
    )
    confidence_level: str = Field(
        default="Medium",
        description="High, Medium, or Low confidence in recommendation"
    )
    
    # Section 3: Alternatives Considered
    alternatives_considered: List[AlternativeOption] = Field(
        ..., 
        description="2-4 alternative options that were evaluated"
    )
    
    # Section 4: Key Assumptions
    key_assumptions: List[str] = Field(
        ..., 
        description="All assumptions underlying this analysis"
    )
    
    # Section 5: Top 3 Actions (with owner + KPI)
    top_actions: List[ActionItem] = Field(
        ..., 
        description="Exactly 3 priority actions with owners and KPIs"
    )
    
    # Section 6: Risks & Mitigations
    risks_mitigations: List[RiskMitigation] = Field(
        ...,
        description="Key risks identified with mitigation strategies"
    )

    # === NEW SECTIONS FOR ENHANCED REPORTING ===

    # Section 7: References & Citations
    references: List[SourceReference] = Field(
        default=[],
        description="All sources cited in the report"
    )

    # Section 8: Confidence Tracking
    section_confidence: List[ConfidenceIndicator] = Field(
        default=[],
        description="Confidence scores by section"
    )

    # Section 9: Enhanced Assumptions (with sourcing)
    key_assumptions_with_sources: List[EnhancedAssumption] = Field(
        default=[],
        description="Assumptions with indication of whether sourced or inferred"
    )

    # Section 10: Quality Indicators
    flagged_claims: List[FlaggedClaim] = Field(
        default=[],
        description="Claims that need verification or have low confidence"
    )

    # Section 11: KB Provenance (Phase 3 — traceability)
    kb_provenance: List[KBProvenance] = Field(
        default=[],
        description="Traceability from report claims to source documents and KB type"
    )

    # Section 12: Missing Data Annotations (Phase 3)
    missing_data_annotations: List[MissingDataAnnotation] = Field(
        default=[],
        description="Sections with insufficient external data support"
    )

    # Section 13: CKB Verification Results (Phase 3)
    ckb_verification_results: List[CKBVerificationResult] = Field(
        default=[],
        description="Re-verification results for CKB-sourced claims"
    )

    # Metadata
    analysis_type: str
    company_name: str
    generated_at: str

    # Enhanced metadata
    rag_sources_used: int = Field(default=0, description="Number of RAG sources consulted")
    web_sources_used: int = Field(default=0, description="Number of web sources consulted")
    reviewer_confidence: str = Field(default="Medium", description="Overall reviewer assessment")
    pipeline_trace: Optional[Dict[str, Any]] = Field(default=None, description="Pipeline observability trace")

    @field_validator('top_actions')
    @classmethod
    def validate_actions_count(cls, v):
        """Ensure exactly 3 actions are provided."""
        if len(v) < 3:
            raise ValueError("Report must include at least 3 actions")
        return v[:3]  # Take only first 3 if more provided
    
    @field_validator('alternatives_considered')
    @classmethod
    def validate_alternatives_count(cls, v):
        """Ensure at least 2 alternatives are considered."""
        if len(v) < 2:
            raise ValueError("Report must include at least 2 alternatives")
        return v
    
    @field_validator('key_assumptions')
    @classmethod
    def validate_assumptions_count(cls, v):
        """Ensure assumptions are provided."""
        if len(v) < 1:
            raise ValueError("Report must include at least 1 key assumption")
        return v
    
    @field_validator('risks_mitigations')
    @classmethod
    def validate_risks_count(cls, v):
        """Ensure risks are identified."""
        if len(v) < 1:
            raise ValueError("Report must include at least 1 risk")
        return v


# =============================================================================
# API Response Schemas
# =============================================================================

class AnalysisTypeInfo(BaseModel):
    """Information about an analysis type for the frontend."""
    id: str
    name: str
    description: str
    icon: str
    input_schema: Dict[str, Any]


class AnalysisResponse(BaseModel):
    """Response after starting/completing an analysis."""
    analysis_id: str
    status: str  # pending, running, completed, failed
    message: str


class AnalysisStatusResponse(BaseModel):
    """Response for analysis status check."""
    analysis_id: str
    analysis_type: str
    status: str
    created_at: str
    completed_at: Optional[str] = None
    current_stage: Optional[str] = None
    stage_detail: Optional[list] = None


class ReportResponse(BaseModel):
    """Full report response."""
    analysis_id: str
    analysis_type: str
    inputs: Dict[str, Any]
    report: ReportContent
    status: str
    created_at: str


# =============================================================================
# Assistant Schemas
# =============================================================================

class AssistantMessage(BaseModel):
    """Request to the AI assistant."""
    analysis_id: str = Field(..., description="ID of the analysis for context")
    question: str = Field(..., description="User's question about the report")


class AssistantResponse(BaseModel):
    """Response from the AI assistant."""
    answer: str = Field(..., description="Assistant's explanation")
    context: Optional[str] = Field(
        None, 
        description="Context from the report"
    )
