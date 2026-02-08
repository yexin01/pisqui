"""
Analysis Type Definitions — registry-gated.

Only analysis types that pass the registry gate (complete spec + prompts on
disk) are considered "supported".  The full catalogue of type *definitions*
is kept here for backward compatibility with the API/frontend, but
``get_all_analysis_types()`` filters to supported types only.
"""
from typing import Dict, Any, List, Optional
from app.schemas import (
    AnalysisTypeEnum,
    StrategicAssessmentInput,
    GTMChannelAuditInput,
    PricingPackagingInput,
    CashRunwayInput,
    AcquisitionRetentionInput,
    MarketEntryInput,
    UnitEconomicsInput,
)


def get_field_schema(model_class) -> Dict[str, Any]:
    """Convert Pydantic model to frontend-friendly form schema."""
    schema = model_class.model_json_schema()
    properties = schema.get("properties", {})
    required = schema.get("required", [])

    fields = []
    for field_name, field_info in properties.items():
        field_type = "text"
        if any(kw in field_name for kw in ("context", "description", "challenges")):
            field_type = "textarea"

        fields.append({
            "name": field_name,
            "label": field_name.replace("_", " ").title(),
            "type": field_type,
            "required": field_name in required,
            "description": field_info.get("description", ""),
            "placeholder": field_info.get("description", ""),
        })

    return {"fields": fields}


# =====================================================================
# Full catalogue of analysis types (kept for enum / input-schema compat)
# =====================================================================

ANALYSIS_TYPES: List[Dict[str, Any]] = [
    {
        "id": AnalysisTypeEnum.STRATEGIC_ASSESSMENT.value,
        "name": "Strategic Assessment",
        "description": "Structured strategic assessment: strategic direction, options, trade-offs, and a clear recommendation for the next 12-24 months.",
        "icon": "compass",
        "input_schema": get_field_schema(StrategicAssessmentInput),
        "model": StrategicAssessmentInput,
    },
    {
        "id": AnalysisTypeEnum.GTM_CHANNEL_AUDIT.value,
        "name": "Go-To-Market / Channel Audit",
        "description": "Evaluate sales and distribution channels.",
        "icon": "megaphone",
        "input_schema": get_field_schema(GTMChannelAuditInput),
        "model": GTMChannelAuditInput,
    },
    {
        "id": AnalysisTypeEnum.PRICING_PACKAGING.value,
        "name": "Pricing & Packaging Review",
        "description": "Analyze pricing strategy and packaging options.",
        "icon": "tag",
        "input_schema": get_field_schema(PricingPackagingInput),
        "model": PricingPackagingInput,
    },
    {
        "id": AnalysisTypeEnum.CASH_RUNWAY_PLAN.value,
        "name": "30-90 Day Cash / Runway Plan",
        "description": "Urgent cash flow analysis and runway extension planning.",
        "icon": "banknote",
        "input_schema": get_field_schema(CashRunwayInput),
        "model": CashRunwayInput,
    },
    {
        "id": AnalysisTypeEnum.ACQUISITION_RETENTION.value,
        "name": "Acquisition & Retention Diagnostic",
        "description": "Customer acquisition and retention metrics deep dive.",
        "icon": "users",
        "input_schema": get_field_schema(AcquisitionRetentionInput),
        "model": AcquisitionRetentionInput,
    },
    {
        "id": AnalysisTypeEnum.MARKET_ENTRY.value,
        "name": "Market Entry",
        "description": (
            "Structured assessment of a new market opportunity — market "
            "scoping, sizing, competition, entry options, risks, and a "
            "clear go / no-go recommendation."
        ),
        "icon": "globe",
        "input_schema": get_field_schema(MarketEntryInput),
        "model": MarketEntryInput,
    },
    {
        "id": AnalysisTypeEnum.UNIT_ECONOMICS.value,
        "name": "Unit Economics Diagnostic",
        "description": (
            "Evaluate whether the company's growth model is economically "
            "sustainable — CAC/LTV dynamics, payback period, margins, "
            "sensitivity scenarios, and key improvement levers."
        ),
        "icon": "calculator",
        "input_schema": get_field_schema(UnitEconomicsInput),
        "model": UnitEconomicsInput,
    },
]


# =====================================================================
# Public helpers
# =====================================================================

def get_analysis_type_by_id(analysis_type_id: str) -> Optional[Dict[str, Any]]:
    """Get analysis type config by ID."""
    for t in ANALYSIS_TYPES:
        if t["id"] == analysis_type_id:
            return t
    return None


def get_all_analysis_types() -> List[Dict[str, Any]]:
    """
    Return **only** analysis types that pass the registry gate
    (complete spec + prompts on disk).
    """
    from app.agents.registry import is_supported

    return [
        {
            "id": t["id"],
            "name": t["name"],
            "description": t["description"],
            "icon": t["icon"],
            "input_schema": t["input_schema"],
        }
        for t in ANALYSIS_TYPES
        if is_supported(t["id"])
    ]


def get_input_model_for_type(analysis_type_id: str):
    """Get the Pydantic model class for validating inputs."""
    t = get_analysis_type_by_id(analysis_type_id)
    return t.get("model") if t else None


def get_analysis_type_name(analysis_type_id: str) -> str:
    """Human-readable display name for an analysis type."""
    t = get_analysis_type_by_id(analysis_type_id)
    if t:
        return t["name"]
    return analysis_type_id.replace("_", " ").title()


# =====================================================================
# Agent gating — uses the registry for supported types, legacy fallback
# =====================================================================

def get_agents_for_type(analysis_type_id: str) -> List[str]:
    """Return specialist role attribute names for a given analysis type."""
    from app.agents.registry import get_specialist_roles, normalize_analysis_type

    canonical = normalize_analysis_type(analysis_type_id)
    roles = get_specialist_roles(canonical)
    if roles:
        # Map role names to orchestrator attribute names  (e.g. "strategy" → "strategy_agent")
        return [f"{r}_agent" for r in roles]

    # Legacy fallback (unsupported types — kept for backward compat)
    _LEGACY_GATE: Dict[str, List[str]] = {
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
    }
    return _LEGACY_GATE.get(analysis_type_id, ["strategy_agent", "gtm_agent"])
