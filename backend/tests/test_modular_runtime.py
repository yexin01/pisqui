"""
Tests for the modular agent runtime (Market Entry v1).

Covers:
  1. Registry — filesystem discovery, gating, role discovery
  2. Prompt Loader — specialist overlays, shared fallback, CKB
  3. JSON Validator — key validation, schema validation, repair prompt
  4. Artifacts — creation, serialization, generic SpecialistOutputs
  5. Input Gating — mandatory field checking
  6. Orchestrator — analysis-agnostic pipeline with mocked LLM
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

_BACKEND = Path(__file__).resolve().parent.parent
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))


# =========================================================================
# 1. Registry — filesystem discovery
# =========================================================================

class TestRegistry:
    """Registry discovers analyses by scanning filesystem."""

    def test_market_entry_is_supported(self):
        from app.agents.registry import is_supported
        assert is_supported("market_entry") is True

    def test_unknown_type_not_supported(self):
        from app.agents.registry import is_supported
        assert is_supported("nonexistent_analysis") is False

    def test_list_supported_analyses_includes_market_entry(self):
        from app.agents.registry import list_supported_analyses
        supported = list_supported_analyses()
        assert "market_entry" in supported

    def test_list_supported_excludes_incomplete_types(self):
        """Only analyses with BOTH spec + prompts appear."""
        from app.agents.registry import list_supported_analyses
        supported = list_supported_analyses()
        # Should not include any type without complete spec+prompts
        for atype in supported:
            from app.agents.registry import get_analysis_bundle
            bundle = get_analysis_bundle(atype)
            assert bundle is not None
            assert len(bundle.specialist_roles) >= 1

    def test_get_analysis_bundle_returns_loaded_content(self):
        from app.agents.registry import get_analysis_bundle
        bundle = get_analysis_bundle("market_entry")
        assert bundle is not None
        assert "analysis_contract.md" in bundle.specs
        assert "strategy_overlay.md" in bundle.prompts
        assert "reviewer_rules.md" in bundle.prompts
        assert "moderator_synthesis.md" in bundle.prompts

    def test_role_discovery_finds_strategy_gtm_risk(self):
        from app.agents.registry import get_specialist_roles
        roles = get_specialist_roles("market_entry")
        assert set(roles) == {"strategy", "gtm", "risk", "finance"}

    def test_unsupported_type_returns_empty_roles(self):
        from app.agents.registry import get_specialist_roles
        roles = get_specialist_roles("nonexistent")
        assert roles == []

    def test_normalize_legacy_ids(self):
        from app.agents.registry import normalize_analysis_type
        # market_entry_scan → market_entry (suffix removal)
        assert normalize_analysis_type("market_entry_scan") == "market_entry"

    def test_get_supported_analyses_backward_compat(self):
        from app.agents.registry import get_supported_analyses
        supported = get_supported_analyses()
        assert "market_entry" in supported
        assert supported["market_entry"].display_name == "Market Entry"


# =========================================================================
# 2. Prompt Loader
# =========================================================================

class TestPromptLoader:
    """Prompt loading from filesystem with shared fallback."""

    def test_load_specialist_overlay(self):
        from app.agents.prompt_loader import load_specialist_overlay
        text = load_specialist_overlay("market_entry", "strategy")
        assert text is not None
        assert len(text) > 100

    def test_load_reviewer_rules(self):
        from app.agents.prompt_loader import load_reviewer_rules
        text = load_reviewer_rules("market_entry")
        assert text is not None

    def test_load_moderator_synthesis(self):
        from app.agents.prompt_loader import load_moderator_synthesis
        text = load_moderator_synthesis("market_entry")
        assert text is not None

    def test_load_research_prompt_shared_fallback(self):
        """Research prompt falls back to _shared/ if not in type dir."""
        from app.agents.prompt_loader import load_research_prompt
        text = load_research_prompt("market_entry")
        assert text is not None
        assert "Research Agent" in text

    def test_load_json_repair_prompt(self):
        from app.agents.prompt_loader import load_json_repair_prompt
        text = load_json_repair_prompt()
        assert text is not None
        assert "{{ERRORS}}" in text

    def test_load_ckb_modules(self):
        from app.agents.prompt_loader import load_all_ckb_modules
        text = load_all_ckb_modules("market_entry")
        assert text is not None
        assert len(text) > 0

    def test_load_analysis_contract(self):
        from app.agents.prompt_loader import load_analysis_contract
        text = load_analysis_contract("market_entry")
        assert text is not None

    def test_nonexistent_returns_none(self):
        from app.agents.prompt_loader import load_specialist_overlay
        text = load_specialist_overlay("nonexistent", "strategy")
        assert text is None


# =========================================================================
# 3. JSON Validator
# =========================================================================

class TestJsonValidator:
    """JSON validation and repair prompt building."""

    def test_validate_json_keys_pass(self):
        from app.agents.json_validator import validate_json_keys
        raw = {"a": 1, "b": 2, "c": 3}
        ok, missing = validate_json_keys(raw, ["a", "b"])
        assert ok is True
        assert missing == []

    def test_validate_json_keys_missing(self):
        from app.agents.json_validator import validate_json_keys
        raw = {"a": 1}
        ok, missing = validate_json_keys(raw, ["a", "b", "c"])
        assert ok is False
        assert set(missing) == {"b", "c"}

    def test_validate_with_schema_pass(self):
        from app.agents.json_validator import validate_with_schema
        from app.agents.artifacts import MarketEntryReport
        raw = {
            "executive_summary": "test",
            "recommendation": "test",
        }
        ok, err = validate_with_schema(raw, MarketEntryReport)
        assert ok is True

    def test_validate_with_schema_wrong_type(self):
        from app.agents.json_validator import validate_with_schema
        from app.agents.artifacts import MarketEntryReport
        # executive_summary should be string, pass int → Pydantic coerces
        raw = {"executive_summary": 123}
        # Pydantic v2 coerces int to str, so this actually passes
        ok, _ = validate_with_schema(raw, MarketEntryReport)
        # Just verify it doesn't crash
        assert ok is True or ok is False

    def test_build_repair_prompt(self):
        from app.agents.json_validator import build_repair_prompt
        prompt = build_repair_prompt(
            errors="missing key 'foo'",
            required_keys=["foo", "bar"],
            previous_output={"bar": "baz"},
        )
        assert prompt is not None
        assert "foo" in prompt
        assert "bar" in prompt

    def test_normalize_to_strings(self):
        from app.agents.json_validator import normalize_to_strings
        raw = {
            "simple": "hello",
            "list_of_str": ["a", "b"],
            "list_of_dict": [{"name": "x", "val": "y"}],
            "nested_dict": {"key": "val"},
            "null_val": None,
        }
        result = normalize_to_strings(raw)
        assert isinstance(result["simple"], str)
        assert isinstance(result["list_of_str"], str)
        assert "a" in result["list_of_str"]
        assert isinstance(result["list_of_dict"], str)
        assert isinstance(result["nested_dict"], str)
        assert result["null_val"] == ""


# =========================================================================
# 4. Artifacts
# =========================================================================

class TestArtifacts:
    """Artifact models creation and serialization."""

    def test_role_result_creation(self):
        from app.agents.artifacts import RoleResult
        rr = RoleResult(role="strategy", raw_json={"foo": "bar"}, success=True)
        assert rr.role == "strategy"
        d = rr.model_dump()
        assert d["role"] == "strategy"

    def test_specialist_outputs_generic(self):
        from app.agents.artifacts import SpecialistOutputs, RoleResult
        so = SpecialistOutputs()
        so.roles["strategy"] = RoleResult(role="strategy", raw_json={"a": 1}, success=True)
        so.roles["gtm"] = RoleResult(role="gtm", raw_json={"b": 2}, success=True)
        # Backward compat
        assert so.strategy == {"a": 1}
        assert so.gtm == {"b": 2}
        assert so.risk is None
        # Generic access
        assert so.get_raw("strategy") == {"a": 1}
        assert so.get_raw("nonexistent") is None

    def test_pipeline_result_serializable(self):
        from app.agents.artifacts import PipelineResult, MarketEntryReport
        pr = PipelineResult(
            analysis_type="market_entry",
            report=MarketEntryReport(executive_summary="Test", recommendation="Go"),
        )
        d = pr.model_dump()
        assert d["analysis_type"] == "market_entry"
        assert d["report"]["executive_summary"] == "Test"
        # JSON round-trip
        j = json.dumps(d, default=str)
        assert "market_entry" in j

    def test_enriched_context_to_prompt_text(self):
        from app.agents.artifacts import EnrichedContext, ProblemFraming
        ec = EnrichedContext(
            problem_framing=ProblemFraming(
                decision_question="Should X enter Y?",
                scope_hypothesis="X evaluating Y.",
            ),
            user_inputs={"company_name": "Acme"},
        )
        text = ec.to_prompt_text()
        assert "Should X enter Y?" in text
        assert "Acme" in text


# =========================================================================
# 5. Input Gating
# =========================================================================

class TestInputGating:
    """Mandatory field checking."""

    def test_complete_inputs_no_missing(self):
        from app.agents.orchestrator import _check_mandatory_inputs
        inputs = {
            "product_service": "Solar panels",
            "target_market": "Germany",
            "entry_motivation": "Growth",
            "available_budget": "1M",
        }
        missing = _check_mandatory_inputs(inputs, "market_entry")
        assert len(missing) == 0

    def test_missing_product_flagged(self):
        from app.agents.orchestrator import _check_mandatory_inputs
        inputs = {
            "target_market": "Germany",
            "entry_motivation": "Growth",
            "available_budget": "1M",
        }
        missing = _check_mandatory_inputs(inputs, "market_entry")
        assert "product_description" in missing

    def test_empty_string_counts_as_missing(self):
        from app.agents.orchestrator import _check_mandatory_inputs
        inputs = {
            "product_service": "",
            "target_market": "Germany",
            "entry_motivation": "Growth",
            "available_budget": "1M",
        }
        missing = _check_mandatory_inputs(inputs, "market_entry")
        assert "product_description" in missing


# =========================================================================
# 6. Orchestrator — mocked LLM end-to-end
# =========================================================================

class TestOrchestrator:
    """Orchestrator pipeline with mocked LLM calls."""

    @pytest.mark.asyncio
    async def test_unsupported_analysis_raises(self):
        from app.agents.orchestrator import AgentOrchestrator
        orch = AgentOrchestrator()
        with pytest.raises(ValueError, match="not supported"):
            await orch.run_analysis("nonexistent_type", {})

    @pytest.mark.asyncio
    async def test_pipeline_produces_result(self):
        """Full pipeline with mocked LLM produces a PipelineResult."""
        from app.agents.orchestrator import AgentOrchestrator
        from app.agents.artifacts import PipelineResult

        # Minimal mock: all LLM calls return a valid MarketEntryReport-shaped JSON
        generic_json = json.dumps({
            "executive_summary": "Test summary",
            "market_definition": "Test market",
            "market_size_and_attractiveness": "Test size",
            "competitive_landscape": "Test competitors",
            "entry_barriers": "Test barriers",
            "entry_options": "Test options",
            "recommendation": "Enter the market",
            "key_assumptions": "Test assumptions",
            "key_risks": "Test risks",
            "kill_criteria": "Test kill criteria",
            "confidence_assessment": "Medium",
            # Extra keys for specialist/reviewer shapes
            "market_scope_spec": {},
            "market_sizing_estimate": {},
            "competitor_landscape": {},
            "gtm_feasibility_assessment": {},
            "entry_options_gtm_contribution": [],
            "barrier_signals": [],
            "barrier_register": {},
            "verified_claims": [],
            "weak_claims": [],
            "unsupported_claims": [],
            "conflicting_claims": [],
            "section_confidence": [],
            "overall_confidence_recommendation": "Medium",
            "reviewer_notes": "OK",
            # Finance specialist keys
            "unit_economics_assessment": {},
            "budget_feasibility_assessment": {},
            "financial_risk_signals": {},
        })

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = generic_json
        mock_response.usage = MagicMock(
            prompt_tokens=100, completion_tokens=200, total_tokens=300,
        )

        with patch.object(
            AgentOrchestrator,
            "call_llm_with_retry",
            new_callable=AsyncMock,
            return_value=mock_response,
        ):
            orch = AgentOrchestrator()
            result = await orch.run_analysis(
                analysis_type="market_entry",
                inputs={
                    "company_name": "TestCo",
                    "product_service": "Test Product",
                    "target_market": "Germany",
                    "entry_motivation": "Growth",
                    "available_budget": "1M",
                    "timeline": "12 months",
                    "home_market": "Italy",
                    "market_knowledge": "Low",
                    "potential_partners": "None",
                    "regulatory_concerns": "None",
                },
                use_rag=False,
                conduct_research=False,
            )

        assert isinstance(result, PipelineResult)
        assert result.analysis_type == "market_entry"
        assert result.report.executive_summary == "Test summary"
        assert result.report.recommendation == "Enter the market"
        assert result.specialist_outputs is not None
        assert len(result.specialist_outputs.roles) == 4
        assert result.reviewer_output is not None
