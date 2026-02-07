"""
Analysis Type Definitions - The 6 hard-coded analysis types.

Each analysis type has:
- Unique ID
- Display name
- Description
- Icon identifier
- Input schema definition
- Input model class for validation

The 6 specified analysis types:
1. Strategic Assessment
2. Go-To-Market / Channel Audit
3. Pricing & Packaging Review
4. 30-90 Day Cash / Runway Plan
5. Acquisition & Retention Diagnostic
6. Market Entry Quick Scan
"""
from typing import Dict, Any, List, Optional
from app.schemas import (
    AnalysisTypeEnum,
    StrategicAssessmentInput,
    GTMChannelAuditInput,
    PricingPackagingInput,
    CashRunwayInput,
    AcquisitionRetentionInput,
    MarketEntryInput
)


def get_field_schema(model_class) -> Dict[str, Any]:
    """
    Convert Pydantic model to frontend-friendly schema.
    Generates form field definitions from the model.
    """
    schema = model_class.model_json_schema()
    properties = schema.get("properties", {})
    required = schema.get("required", [])
    
    fields = []
    for field_name, field_info in properties.items():
        # Determine field type for frontend
        field_type = "text"
        if "context" in field_name or "description" in field_name or "challenges" in field_name:
            field_type = "textarea"
        
        fields.append({
            "name": field_name,
            "label": field_name.replace("_", " ").title(),
            "type": field_type,
            "required": field_name in required,
            "description": field_info.get("description", ""),
            "placeholder": field_info.get("description", "")
        })
    
    return {"fields": fields}


# =============================================================================
# The 6 Analysis Types with Metadata
# =============================================================================

ANALYSIS_TYPES: List[Dict[str, Any]] = [
    {
        "id": AnalysisTypeEnum.STRATEGIC_ASSESSMENT.value,
        "name": "Strategic Assessment",
        "description": "Comprehensive strategic review of your business position, competitive landscape, and strategic priorities. Ideal for annual planning or major pivots.",
        "icon": "compass",
        "input_schema": get_field_schema(StrategicAssessmentInput),
        "model": StrategicAssessmentInput
    },
    {
        "id": AnalysisTypeEnum.GTM_CHANNEL_AUDIT.value,
        "name": "Go-To-Market / Channel Audit",
        "description": "Evaluate your current sales and distribution channels, identify gaps, and optimize your go-to-market strategy for better conversion and efficiency.",
        "icon": "megaphone",
        "input_schema": get_field_schema(GTMChannelAuditInput),
        "model": GTMChannelAuditInput
    },
    {
        "id": AnalysisTypeEnum.PRICING_PACKAGING.value,
        "name": "Pricing & Packaging Review",
        "description": "Analyze your pricing strategy, competitive positioning, and packaging options to optimize revenue and customer value perception.",
        "icon": "tag",
        "input_schema": get_field_schema(PricingPackagingInput),
        "model": PricingPackagingInput
    },
    {
        "id": AnalysisTypeEnum.CASH_RUNWAY_PLAN.value,
        "name": "30-90 Day Cash / Runway Plan",
        "description": "Urgent cash flow analysis and runway extension planning. Prioritize expenses, accelerate receivables, and identify quick funding options.",
        "icon": "banknote",
        "input_schema": get_field_schema(CashRunwayInput),
        "model": CashRunwayInput
    },
    {
        "id": AnalysisTypeEnum.ACQUISITION_RETENTION.value,
        "name": "Acquisition & Retention Diagnostic",
        "description": "Deep dive into customer acquisition and retention metrics. Identify CAC/LTV optimization opportunities and reduce churn.",
        "icon": "users",
        "input_schema": get_field_schema(AcquisitionRetentionInput),
        "model": AcquisitionRetentionInput
    },
    {
        "id": AnalysisTypeEnum.MARKET_ENTRY.value,
        "name": "Market Entry Quick Scan",
        "description": "Rapid assessment of a new market opportunity. Evaluate market attractiveness, entry barriers, and go-to-market approach.",
        "icon": "globe",
        "input_schema": get_field_schema(MarketEntryInput),
        "model": MarketEntryInput
    }
]


def get_analysis_type_by_id(analysis_type_id: str) -> Optional[Dict[str, Any]]:
    """
    Get analysis type configuration by ID.
    
    Args:
        analysis_type_id: The analysis type identifier
        
    Returns:
        Analysis type configuration dict or None if not found
    """
    for analysis_type in ANALYSIS_TYPES:
        if analysis_type["id"] == analysis_type_id:
            return analysis_type
    return None


def get_all_analysis_types() -> List[Dict[str, Any]]:
    """
    Get all analysis types for the frontend dashboard.
    Excludes the model class (not JSON serializable).
    """
    return [
        {
            "id": t["id"],
            "name": t["name"],
            "description": t["description"],
            "icon": t["icon"],
            "input_schema": t["input_schema"]
        }
        for t in ANALYSIS_TYPES
    ]


def get_input_model_for_type(analysis_type_id: str):
    """
    Get the Pydantic model class for validating inputs.
    
    Args:
        analysis_type_id: The analysis type identifier
        
    Returns:
        Pydantic model class or None if not found
    """
    analysis_type = get_analysis_type_by_id(analysis_type_id)
    if analysis_type:
        return analysis_type.get("model")
    return None


def get_analysis_type_name(analysis_type_id: str) -> str:
    """
    Get the display name for an analysis type.
    Single source of truth for analysis type names.

    Args:
        analysis_type_id: The analysis type identifier

    Returns:
        Human-readable display name
    """
    analysis_type = get_analysis_type_by_id(analysis_type_id)
    if analysis_type:
        return analysis_type["name"]
    return analysis_type_id.replace("_", " ").title()


# =============================================================================
# Agent Gating — which specialist agents run per analysis type
# =============================================================================
# Keys are AnalysisTypeEnum values. Values list the agent attribute names on
# AgentOrchestrator that should participate in Phase 2.
# Every type MUST include at least strategy_agent (backbone of analysis).

AGENT_GATE: Dict[str, List[str]] = {
    AnalysisTypeEnum.STRATEGIC_ASSESSMENT.value: [
        "strategy_agent", "finance_agent", "gtm_agent", "risk_agent",
    ],
    AnalysisTypeEnum.GTM_CHANNEL_AUDIT.value: [
        "strategy_agent", "gtm_agent", "risk_agent",
    ],
    AnalysisTypeEnum.PRICING_PACKAGING.value: [
        "strategy_agent", "finance_agent", "risk_agent",
    ],
    AnalysisTypeEnum.CASH_RUNWAY_PLAN.value: [
        "finance_agent", "risk_agent",
    ],
    AnalysisTypeEnum.ACQUISITION_RETENTION.value: [
        "strategy_agent", "finance_agent", "gtm_agent", "risk_agent",
    ],
    AnalysisTypeEnum.MARKET_ENTRY.value: [
        "strategy_agent", "gtm_agent", "risk_agent",
    ],
}


def get_agents_for_type(analysis_type_id: str) -> List[str]:
    """Return the list of agent attribute names that should run for a given analysis type.

    Falls back to all three agents when the type is unknown.
    """
    return AGENT_GATE.get(
        analysis_type_id,
        ["strategy_agent", "finance_agent", "gtm_agent"],
    )
