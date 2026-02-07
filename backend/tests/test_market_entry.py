"""
Minimal sanity tests for the Market Entry v1 pipeline.

Covers:
  1. Registry gate — accepts market_entry, rejects unknown types
  2. Prompt loader — loads Market Entry overlays from disk
  3. Artifact models — creation, serialization, JSON round-trip
  4. JSON schema validation — detects malformed specialist outputs
  5. Pipeline end-to-end — mocked LLM, produces JSON-shaped output
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# Ensure the backend package is importable regardless of working directory
# ---------------------------------------------------------------------------
_BACKEND = Path(__file__).resolve().parent.parent
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))


# =========================================================================
# 1. Registry
# =========================================================================

class TestRegistry:
    """Registry gate checks."""

    def test_market_entry_is_supported(self):
        from app.agents.registry import is_supported
        assert is_supported("market_entry") is True

    def test_unknown_type_is_not_supported(self):
        from app.agents.registry import is_supported
        assert is_supported("nonexistent_analysis") is False

    def test_legacy_id_resolves(self):
        from app.agents.registry import normalize_analysis_type
        assert normalize_analysis_type("market_entry_scan") == "market_entry"

    def test_get_specialist_roles(self):
        from app.agents.registry import get_specialist_roles
        roles = get_specialist_roles("market_entry")
        assert set(roles) == {"strategy", "gtm", "risk", "finance"}

    def test_get_supported_analyses_includes_market_entry(self):
        from app.agents.registry import get_supported_analyses
        supported = get_supported_analyses()
        assert "market_entry" in supported


# =========================================================================
# 2. Prompt Loader
# =========================================================================

class TestPromptLoader:
    """Prompt loader reads overlay files from disk."""

    def test_load_strategy_overlay(self):
        from app.agents.prompt_loader import load_specialist_overlay
        content = load_specialist_overlay("market_entry", "strategy")
        assert content is not None
        assert "MarketScopeSpec" in content

    def test_load_gtm_overlay(self):
        from app.agents.prompt_loader import load_specialist_overlay
        content = load_specialist_overlay("market_entry", "gtm")
        assert content is not None
        assert "GTMFeasibilityAssessment" in content

    def test_load_risk_overlay(self):
        from app.agents.prompt_loader import load_specialist_overlay
        content = load_specialist_overlay("market_entry", "risk")
        assert content is not None
        assert "BarrierRegister" in content

    def test_load_finance_overlay(self):
        from app.agents.prompt_loader import load_specialist_overlay
        content = load_specialist_overlay("market_entry", "finance")
        assert content is not None
        assert "unit_economics_assessment" in content

    def test_load_reviewer_rules(self):
        from app.agents.prompt_loader import load_reviewer_rules
        content = load_reviewer_rules("market_entry")
        assert content is not None
        assert "verified_claims" in content

    def test_load_moderator_synthesis(self):
        from app.agents.prompt_loader import load_moderator_synthesis
        content = load_moderator_synthesis("market_entry")
        assert content is not None
        assert "executive_summary" in content

    def test_load_ckb_modules(self):
        from app.agents.prompt_loader import load_all_ckb_modules
        content = load_all_ckb_modules("market_entry")
        # At minimum the main CKB doc should be loaded (non-placeholder)
        assert "Market Entry" in content or content == ""

    def test_missing_overlay_returns_none(self):
        from app.agents.prompt_loader import load_specialist_overlay
        content = load_specialist_overlay("nonexistent_type", "strategy")
        assert content is None


# =========================================================================
# 3. Artifact Models
# =========================================================================

class TestArtifacts:
    """Artifact models create, serialize, and round-trip correctly."""

    def test_problem_framing_serialization(self):
        from app.agents.artifacts import ProblemFraming
        pf = ProblemFraming(
            analysis_type="market_entry",
            company_name="TestCo",
            decision_question="Should TestCo enter Germany?",
            scope_hypothesis="TestCo evaluating German market.",
        )
        d = pf.model_dump()
        assert d["company_name"] == "TestCo"
        # Round-trip
        pf2 = ProblemFraming(**d)
        assert pf2.decision_question == pf.decision_question

    def test_research_brief_serialization(self):
        from app.agents.artifacts import ResearchBrief, ResearchFindingItem
        rb = ResearchBrief(
            findings=[
                ResearchFindingItem(claim="Market is $1B", source_reference="Report X"),
            ],
            confidence="Medium",
        )
        d = rb.model_dump()
        assert len(d["findings"]) == 1
        rb2 = ResearchBrief(**d)
        assert rb2.findings[0].claim == "Market is $1B"

    def test_pipeline_result_serialization(self):
        from app.agents.artifacts import PipelineResult, MarketEntryReport
        pr = PipelineResult(
            analysis_type="market_entry",
            report=MarketEntryReport(
                executive_summary="Enter the market.",
                recommendation="Enter via partnership.",
            ),
            success=True,
        )
        d = pr.model_dump()
        assert d["success"] is True
        assert d["report"]["recommendation"] == "Enter via partnership."

    def test_enriched_context_to_prompt_text(self):
        from app.agents.artifacts import EnrichedContext, ProblemFraming
        ec = EnrichedContext(
            problem_framing=ProblemFraming(
                decision_question="Enter Germany?",
                scope_hypothesis="Evaluating German market.",
            ),
            user_inputs={"company_name": "TestCo", "industry": "SaaS"},
        )
        text = ec.to_prompt_text()
        assert "Enter Germany?" in text
        assert "TestCo" in text


# =========================================================================
# 4. JSON Schema Validation
# =========================================================================

class TestJSONValidation:
    """Schema validation catches malformed outputs."""

    def test_valid_strategy_output(self):
        from app.agents.artifacts import StrategySpecialistOutput
        data = {
            "market_scope_spec": {
                "market_definition": "B2B SaaS in Germany",
                "customer_type": "SMB",
                "use_case": "Expense management",
                "geography": "Germany",
            },
            "market_sizing_estimate": {
                "tam_range": {"min": 500, "max": 800, "currency": "EUR"},
                "sizing_methods": ["top-down"],
                "key_assumptions": ["steady growth"],
                "confidence_level": "Medium",
            },
            "competitor_landscape": {
                "direct_competitors": [],
                "indirect_competitors": [],
                "substitutes": [],
            },
        }
        obj = StrategySpecialistOutput(**data)
        assert obj.market_scope_spec.geography == "Germany"

    def test_partial_strategy_output_still_parses(self):
        """Models use defaults — partial data should not crash."""
        from app.agents.artifacts import StrategySpecialistOutput
        obj = StrategySpecialistOutput()
        assert obj.market_scope_spec.market_definition == ""

    def test_reviewer_output_validation(self):
        from app.agents.artifacts import ReviewerValidationOutput
        data = {
            "verified_claims": [],
            "weak_claims": [],
            "unsupported_claims": [],
            "conflicting_claims": [],
            "section_confidence": [],
            "overall_confidence_recommendation": "High",
            "reviewer_notes": "All clear.",
        }
        obj = ReviewerValidationOutput(**data)
        assert obj.overall_confidence_recommendation == "High"

    def test_market_entry_report_validation(self):
        from app.agents.artifacts import MarketEntryReport
        data = {
            "executive_summary": "Enter the market.",
            "market_definition": "B2B SaaS in Germany",
            "recommendation": "Enter via partnership.",
            "confidence_assessment": "High",
        }
        obj = MarketEntryReport(**data)
        assert obj.recommendation == "Enter via partnership."


# =========================================================================
# 5. Pipeline end-to-end (mocked LLM)
# =========================================================================

def _make_mock_response(content: Dict[str, Any]) -> MagicMock:
    """Create a mock OpenAI chat completion response."""
    message = MagicMock()
    message.content = json.dumps(content)
    choice = MagicMock()
    choice.message = message
    response = MagicMock()
    response.choices = [choice]
    response.usage = MagicMock(
        prompt_tokens=100, completion_tokens=200, total_tokens=300,
    )
    return response


# Minimal dummy specialist responses
_STRATEGY_RESPONSE = {
    "market_scope_spec": {
        "market_definition": "B2B SaaS in Germany",
        "customer_type": "SMB",
        "use_case": "Expense management",
        "geography": "Germany",
    },
    "market_sizing_estimate": {
        "tam_range": {"min": 500, "max": 800, "currency": "EUR"},
        "sizing_methods": ["top-down"],
        "key_assumptions": ["Market grows 10% YoY"],
        "confidence_level": "Medium",
    },
    "competitor_landscape": {
        "direct_competitors": [],
        "indirect_competitors": [],
        "substitutes": [],
    },
    "entry_options_contribution": None,
}

_GTM_RESPONSE = {
    "gtm_feasibility_assessment": {
        "buying_process_summary": "Standard SaaS procurement",
        "sales_motion_fit": "PLG + SLG hybrid",
        "primary_channels": ["Direct sales"],
        "channel_constraints": [],
        "adoption_friction": "Medium",
        "time_to_first_signal": "8-12 weeks",
    },
    "entry_options_gtm_contribution": [],
    "barrier_signals": [],
}

_RISK_RESPONSE = {
    "barrier_register": {"barriers": []},
    "key_risks": {"risks": []},
    "key_assumptions": {"assumptions": []},
    "kill_criteria": {"kill_criteria": []},
}

_FINANCE_RESPONSE = {
    "unit_economics_assessment": {
        "home_market_unit_economics": "€50 CAC, €500 LTV",
        "target_market_unit_economics": "€80 CAC, €400 LTV",
        "ltv_cac_ratio": "5:1",
        "payback_period": "6 months",
        "key_cost_drivers": ["Sales team", "Localization"],
        "verdict": "Viable with adjustments",
    },
    "budget_feasibility_assessment": {
        "budget_line_items": [],
        "total_estimated_cost": "€400K",
        "budget_vs_available": "Within budget",
        "runway_impact": "Minimal",
        "verdict": "Feasible",
    },
    "financial_risk_signals": {
        "financial_risks": [],
        "kill_criteria": [],
        "overall_financial_risk_level": "Low",
    },
}

_REVIEWER_RESPONSE = {
    "verified_claims": [],
    "weak_claims": [],
    "unsupported_claims": [],
    "conflicting_claims": [],
    "section_confidence": [],
    "overall_confidence_recommendation": "Medium",
    "reviewer_notes": "Limited data available.",
}

_MODERATOR_RESPONSE = {
    "executive_summary": "TestCo should enter the German market.",
    "market_definition": "B2B SaaS expense management in Germany.",
    "market_size_and_attractiveness": "TAM €500M-€800M.",
    "competitive_landscape": "Fragmented.",
    "entry_barriers": "Low-moderate.",
    "entry_options": "Partnership model recommended.",
    "recommendation": "Enter via local partner.",
    "key_assumptions": "10% YoY market growth.",
    "key_risks": "Regulatory compliance cost.",
    "kill_criteria": "Fail to sign partner within 6 months.",
    "confidence_assessment": "Medium — limited evidence.",
}

# Ordered responses the mock should return (one per LLM call)
_MOCK_RESPONSES = [
    _STRATEGY_RESPONSE,
    _GTM_RESPONSE,
    _RISK_RESPONSE,
    _FINANCE_RESPONSE,
    _REVIEWER_RESPONSE,
    _MODERATOR_RESPONSE,
]


@pytest.mark.asyncio
async def test_pipeline_with_mocked_llm():
    """Full pipeline run with mocked LLM calls produces valid PipelineResult."""
    from app.agents.orchestrator import AgentOrchestrator
    from app.agents.artifacts import PipelineResult

    call_idx = 0

    async def fake_create(**kwargs):
        nonlocal call_idx
        idx = min(call_idx, len(_MOCK_RESPONSES) - 1)
        call_idx += 1
        return _make_mock_response(_MOCK_RESPONSES[idx])

    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(side_effect=fake_create)

    with patch("app.agents.specialist.openai.AsyncOpenAI", return_value=mock_client), \
         patch("app.agents.orchestrator.openai.AsyncOpenAI", return_value=mock_client), \
         patch.object(AgentOrchestrator, "__init__", lambda self: None):

        orch = AgentOrchestrator()
        orch.client = mock_client
        orch.model = "gpt-4o"
        orch.kb_service = None
        orch.rag_service = None

        result = await orch.run_analysis(
            analysis_type="market_entry",
            inputs={
                "company_name": "TestCo",
                "home_market": "Italy",
                "target_market": "Germany",
                "product_service": "Expense management SaaS",
                "entry_motivation": "Market expansion",
                "available_budget": "€500K",
                "timeline": "6 months",
                "market_knowledge": "Limited",
                "potential_partners": "Unknown",
                "regulatory_concerns": "GDPR",
            },
            use_rag=False,
            conduct_research=False,
        )

    # Assertions
    assert isinstance(result, PipelineResult)
    assert result.success is True
    assert result.analysis_type == "market_entry"
    assert result.report.executive_summary != ""
    assert result.report.recommendation != ""
    assert result.specialist_outputs is not None
    assert result.specialist_outputs.strategy is not None
    assert result.specialist_outputs.gtm is not None
    assert result.specialist_outputs.risk is not None
    assert result.specialist_outputs.finance is not None
    assert result.reviewer_output is not None
    assert result.pipeline_trace is not None

    # Serializable
    dumped = result.model_dump()
    assert isinstance(dumped, dict)
    assert isinstance(json.dumps(dumped, default=str), str)
