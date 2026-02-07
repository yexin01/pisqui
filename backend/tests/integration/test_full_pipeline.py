"""
Integration tests for the PISQUI multi-agent pipeline.

Tests the full orchestrator pipeline end-to-end with mocked LLM responses.
No real API calls are made — all OpenAI interactions are replaced with
deterministic mock responses so tests are fast, free, and reproducible.

Usage:
    cd backend
    python -m pytest tests/integration/ -v
"""
import asyncio
import json
import pytest
from typing import Any, Dict, List
from unittest.mock import AsyncMock, MagicMock, patch

# ---------------------------------------------------------------------------
# Fixtures — mock LLM responses
# ---------------------------------------------------------------------------

MOCK_STRATEGY_OUTPUT = {
    "analysis_section": "Strategic Analysis",
    "findings": {
        "strategic_position": "Test company holds a mid-tier position [USER DATA].",
        "market_dynamics": "Market growing at ~15% CAGR [INFERENCE].",
        "competitive_landscape": "3 competitors identified [INFERENCE].",
        "strategic_options": [
            {"option": "Expand organically", "rationale": "Low risk", "trade_off": "Slower growth"}
        ],
    },
    "recommendations": [
        "Focus on core product — downside: limits diversification",
        "Explore partnership — risk: partner dependency",
        "Invest in R&D — downside: cash impact",
    ],
    "concerns": [
        "Competitive pressure may intensify",
        "Market growth may decelerate",
    ],
    "confidence": "Medium",
    "reasoning_trace": "Analyzed through capability-market alignment lens.",
}

MOCK_FINANCE_OUTPUT = {
    "analysis_section": "Financial Analysis",
    "findings": {
        "investment_required": "$200K–$400K over 12 months [INFERENCE].",
        "expected_roi": "2x–3x over 24 months [INFERENCE].",
        "payback_period": "8–12 months [INFERENCE].",
        "cost_structure": "60% fixed, 40% variable [INFERENCE].",
        "financial_risks": ["Cash flow strain $100K [INFERENCE]"],
    },
    "recommendations": [
        "Phase investment — downside: slower ramp",
        "Secure credit line — risk: interest cost",
        "Monitor unit economics monthly — downside: reporting overhead",
    ],
    "concerns": [
        "Burn rate may exceed projections",
        "Revenue ramp uncertainty",
    ],
    "confidence": "Medium",
    "reasoning_trace": "Built bottom-up cost model from headcount and infra estimates.",
}

MOCK_GTM_OUTPUT = {
    "analysis_section": "Go-To-Market Analysis",
    "findings": {
        "market_readiness": "Target segment is receptive [INFERENCE].",
        "channel_strategy": "Direct + partner channel mix recommended [INFERENCE].",
        "execution_requirements": "2 hires needed [INFERENCE].",
        "timing_considerations": "Q2 launch window optimal [INFERENCE].",
        "commercial_risks": ["Channel conflict risk [INFERENCE]"],
    },
    "recommendations": [
        "Launch D2C first — downside: limited reach",
        "Add partner channel in Q3 — risk: margin share",
        "Test marketplace in Q4 — downside: brand control",
    ],
    "concerns": [
        "Sales cycle may be longer than expected",
        "Partner onboarding takes time",
    ],
    "confidence": "Medium",
    "reasoning_trace": "Assessed through channel-market fit framework.",
}

MOCK_RISK_OUTPUT = {
    "analysis_section": "Risk & Assumptions Analysis",
    "findings": {
        "hidden_assumptions": [
            {"assumption": "Market grows linearly", "why_risky": "Could plateau", "if_wrong": "Revenue miss 20%"}
        ],
        "risk_matrix": [
            {
                "risk": "Key hire leaves",
                "category": "execution",
                "likelihood": "Medium",
                "impact": "High",
                "mitigation": "Retention packages",
            }
        ],
        "stress_scenarios": [
            {"scenario": "Revenue drop", "trigger": "Market shift", "consequence": "$500K gap", "preparedness": "Low"}
        ],
    },
    "recommendations": [
        "Build contingency fund — downside: reduces investment capacity",
        "Diversify customer base — risk: diluted focus",
        "Create risk dashboard — downside: overhead",
    ],
    "concerns": [
        "Single customer dependency",
        "Regulatory changes possible",
    ],
    "confidence": "Medium",
    "reasoning_trace": "Identified risks through pre-mortem analysis.",
}

MOCK_REVIEWER_OUTPUT = {
    "agent_name": "Reviewer Agent",
    "claims_reviewed": 10,
    "claims_verified": 7,
    "claims_flagged": 2,
    "claims_unsupported": 1,
    "cross_agent_conflicts": [],
    "validation_details": [],
    "overall_confidence": "Medium",
    "recommendations": ["Verify market size claim"],
}

MOCK_MODERATOR_REPORT = {
    "executive_decision_summary": "Based on analysis of TestCorp's strategic position, a phased expansion is recommended. The company should focus on core product strengthening before expanding into adjacent markets.",
    "recommended_option": "Phased organic expansion with partnership exploration",
    "recommendation_rationale": "Balances growth ambition with risk management, preserving cash while building market presence. Supported by analysis from Strategy, Finance, and GTM agents.",
    "confidence_level": "Medium",
    "alternatives_considered": [
        {
            "option": "Aggressive expansion",
            "description": "Full market push in Q1",
            "pros": ["Fast market capture", "First-mover advantage"],
            "cons": ["High capital requirement", "Execution risk"],
        },
        {
            "option": "Wait and see",
            "description": "Defer expansion 12 months",
            "pros": ["Preserves cash", "More data"],
            "cons": ["Competitive window closes", "Team morale impact"],
        },
    ],
    "key_assumptions": [
        "Market grows at 15% CAGR [INFERENCE]",
        "Team can be hired within 60 days [INFERENCE]",
        "Product-market fit validated by current retention [USER DATA]",
    ],
    "top_actions": [
        {"action": "Hire sales lead", "owner": "CEO", "timeline": "30 days", "kpi": "Hire completed", "priority": "High"},
        {"action": "Launch pilot program", "owner": "VP Product", "timeline": "60 days", "kpi": "10 pilot users", "priority": "High"},
        {"action": "Secure credit line", "owner": "CFO", "timeline": "45 days", "kpi": "$300K facility", "priority": "Medium"},
    ],
    "risks_mitigations": [
        {"risk": "Slow hiring", "likelihood": "Medium", "impact": "High", "mitigation": "Engage recruiting firm"},
        {"risk": "Competitive response", "likelihood": "High", "impact": "Medium", "mitigation": "Accelerate differentiation"},
        {"risk": "Cash flow strain", "likelihood": "Low", "impact": "High", "mitigation": "Maintain 6-month runway"},
    ],
    "analysis_type": "strategic_assessment",
    "company_name": "TestCorp",
    "generated_at": "2026-02-07T00:00:00Z",
}


def _make_mock_response(content: dict, model: str = "gpt-4o") -> MagicMock:
    """Create a mock OpenAI ChatCompletion response with usage stats."""
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.content = json.dumps(content)

    # Mock usage for token tracking
    response.usage = MagicMock()
    response.usage.prompt_tokens = 500
    response.usage.completion_tokens = 800
    response.usage.total_tokens = 1300
    return response


# ---------------------------------------------------------------------------
# Test inputs
# ---------------------------------------------------------------------------

TEST_INPUTS = {
    "company_name": "TestCorp",
    "industry": "B2B SaaS",
    "company_stage": "growth",
    "current_revenue": "$2M ARR",
    "employee_count": "25",
    "business_model": "Subscription SaaS platform",
    "key_challenges": "Scaling sales, improving retention, entering new market",
    "competitive_landscape": "3 direct competitors, market leader at $50M ARR",
    "strategic_priorities": "Grow revenue 2x, improve NRR to 120%",
}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestPipelineTrace:
    """Test token/cost tracking in PipelineTrace."""

    def test_step_token_recording(self):
        """Step should accumulate token usage from LLM calls."""
        from app.services.pipeline_trace import StepTrace

        step = StepTrace(name="test_step")
        step.start()
        step.record_llm_usage("gpt-4o", prompt_tokens=100, completion_tokens=200)
        step.record_llm_usage("gpt-4o", prompt_tokens=50, completion_tokens=100)
        step.finish()

        assert step.prompt_tokens == 150
        assert step.completion_tokens == 300
        assert step.total_tokens == 450
        assert step.cost_usd > 0
        assert step.model == "gpt-4o"

    def test_pipeline_trace_aggregation(self):
        """PipelineTrace should aggregate tokens across all steps."""
        from app.services.pipeline_trace import PipelineTrace

        trace = PipelineTrace().start(analysis_type="test")
        s1 = trace.begin_step("step1")
        s1.record_llm_usage("gpt-4o", 100, 200)
        s1.finish()

        s2 = trace.begin_step("step2")
        s2.record_llm_usage("gpt-4o-mini", 50, 100)
        s2.finish()

        trace.finish()

        assert trace.total_prompt_tokens == 150
        assert trace.total_completion_tokens == 300
        assert trace.total_tokens == 450
        assert trace.total_cost_usd > 0
        assert "step1" in trace.token_summary_by_step
        assert "step2" in trace.token_summary_by_step

    def test_trace_serialization(self):
        """to_dict should include token/cost data."""
        from app.services.pipeline_trace import PipelineTrace

        trace = PipelineTrace().start(analysis_type="test")
        step = trace.begin_step("llm_call")
        step.record_llm_usage("gpt-4o", 200, 400)
        step.finish()
        trace.finish()

        d = trace.to_dict()
        assert "total_tokens" in d
        assert "total_cost_usd" in d
        assert "token_summary" in d
        assert d["total_tokens"] == 600

    def test_cost_estimation(self):
        """Cost estimation should use correct per-model rates."""
        from app.services.pipeline_trace import estimate_cost

        # gpt-4o: $0.0025/1k prompt, $0.01/1k completion
        cost = estimate_cost("gpt-4o", 1000, 1000)
        assert abs(cost - 0.0125) < 0.001

        # gpt-4o-mini: $0.00015/1k prompt, $0.0006/1k completion
        cost_mini = estimate_cost("gpt-4o-mini", 1000, 1000)
        assert cost_mini < cost  # mini should be cheaper


class TestPipelineState:
    """Test PipelineState lifecycle."""

    def test_state_creation(self):
        from app.services.pipeline_state import PipelineState

        state = PipelineState(
            analysis_id="test-123",
            analysis_type="strategic_assessment",
            inputs=TEST_INPUTS,
        )
        assert state.current_phase == "init"
        assert not state.has_errors

    def test_state_error_recording(self):
        from app.services.pipeline_state import PipelineState

        state = PipelineState()
        state.record_error("core_analysis", "Agent timed out")
        assert state.has_errors
        assert len(state.errors) == 1
        assert state.errors[0]["phase"] == "core_analysis"

    def test_state_finalization(self):
        from app.services.pipeline_state import PipelineState
        from app.services.pipeline_trace import PipelineTrace

        trace = PipelineTrace().start(analysis_type="test")
        step = trace.begin_step("llm_call")
        step.record_llm_usage("gpt-4o", 1000, 2000)
        step.finish()
        trace.finish()

        state = PipelineState(analysis_type="test")
        state.finalize(trace)

        assert state.current_phase == "complete"
        assert state.total_tokens == 3000
        assert state.total_cost_usd > 0
        assert state.trace is not None


class TestSkillRegistry:
    """Test filesystem-based skill discovery and loading."""

    def test_registry_discovers_skills(self):
        from app.services.skill_registry import SkillRegistry
        from pathlib import Path

        skills_dir = Path(__file__).resolve().parent.parent.parent / "skills"
        registry = SkillRegistry(skills_dir)

        skills = registry.get_all_skills()
        assert len(skills) >= 6, f"Expected at least 6 skills, found {len(skills)}"

    def test_overlay_lookup(self):
        from app.services.skill_registry import SkillRegistry
        from pathlib import Path

        skills_dir = Path(__file__).resolve().parent.parent.parent / "skills"
        registry = SkillRegistry(skills_dir)

        overlay = registry.get_focus_overlay("strategic_assessment", "Strategy Agent")
        assert overlay is not None
        assert "defensibility" in overlay.lower() or "moat" in overlay.lower()

    def test_unknown_analysis_type(self):
        from app.services.skill_registry import SkillRegistry
        from pathlib import Path

        skills_dir = Path(__file__).resolve().parent.parent.parent / "skills"
        registry = SkillRegistry(skills_dir)

        overlay = registry.get_focus_overlay("nonexistent_type", "Strategy Agent")
        assert overlay is None

    def test_few_shot_loading(self):
        from app.services.skill_registry import SkillRegistry
        from pathlib import Path

        skills_dir = Path(__file__).resolve().parent.parent.parent / "skills"
        registry = SkillRegistry(skills_dir)

        fs = registry.get_few_shot("Strategy Agent")
        assert fs is not None
        # Should be valid JSON
        parsed = json.loads(fs)
        assert "analysis_section" in parsed

    def test_validation_criteria(self):
        from app.services.skill_registry import SkillRegistry
        from pathlib import Path

        skills_dir = Path(__file__).resolve().parent.parent.parent / "skills"
        registry = SkillRegistry(skills_dir)

        criteria = registry.get_validation_criteria("strategic_assessment")
        assert len(criteria) >= 1


class TestAgentConfigLoader:
    """Test agents.yaml config loader."""

    def test_config_loads(self):
        from app.services.agent_config_loader import AgentConfigLoader
        from pathlib import Path

        config_path = Path(__file__).resolve().parent.parent.parent / "config" / "agents.yaml"
        loader = AgentConfigLoader(config_path)

        assert loader.is_loaded()
        assert loader.get("strategy_agent") is not None
        assert loader.get("finance_agent") is not None

    def test_config_values(self):
        from app.services.agent_config_loader import AgentConfigLoader
        from pathlib import Path

        config_path = Path(__file__).resolve().parent.parent.parent / "config" / "agents.yaml"
        loader = AgentConfigLoader(config_path)

        cfg = loader.get("finance_agent")
        assert cfg is not None
        assert cfg.temperature == 0.2
        assert cfg.max_tokens == 2500
        assert cfg.model == "gpt-4o"

    def test_mini_model_config(self):
        from app.services.agent_config_loader import AgentConfigLoader
        from pathlib import Path

        config_path = Path(__file__).resolve().parent.parent.parent / "config" / "agents.yaml"
        loader = AgentConfigLoader(config_path)

        assert loader.get_mini_model() == "gpt-4o-mini"
        assert "claim_extraction" in loader.get_mini_tasks()


class TestMetrics:
    """Test structured metrics logging."""

    def test_metrics_events_generated(self):
        from app.services.pipeline_trace import PipelineTrace
        from app.services.metrics import PipelineMetrics

        trace = PipelineTrace().start(analysis_id="test-1", analysis_type="strategic_assessment")
        step = trace.begin_step("core_analysis")
        step.record_llm_usage("gpt-4o", 500, 1000)
        step.finish()
        trace.finish()

        metrics = PipelineMetrics(trace)
        events = metrics.events

        # Should have at least pipeline.completed + pipeline.step
        event_types = [e.event_type for e in events]
        assert "pipeline.completed" in event_types
        assert "pipeline.step" in event_types

    def test_alert_on_high_tokens(self):
        from app.services.pipeline_trace import PipelineTrace
        from app.services.metrics import PipelineMetrics

        trace = PipelineTrace().start(analysis_id="test-2", analysis_type="test")
        step = trace.begin_step("huge_call")
        step.record_llm_usage("gpt-4o", 30000, 25000)
        step.finish()
        trace.finish()

        metrics = PipelineMetrics(trace)
        event_types = [e.event_type for e in metrics.events]
        assert "pipeline.alert.high_tokens" in event_types

    def test_summary_output(self):
        from app.services.pipeline_trace import PipelineTrace
        from app.services.metrics import PipelineMetrics

        trace = PipelineTrace().start(analysis_id="test-3", analysis_type="test")
        trace.begin_step("s1").finish()
        trace.finish()

        metrics = PipelineMetrics(trace)
        summary = metrics.get_summary()

        assert "total_duration_s" in summary
        assert "total_tokens" in summary
        assert "total_cost_usd" in summary
        assert "alerts" in summary


class TestLLMUsageCapture:
    """Test that RetryMixin captures token usage."""

    @pytest.mark.asyncio
    async def test_usage_captured_on_success(self):
        from app.agents.base_with_retry import RetryMixin, LLMUsage

        mixin = RetryMixin()
        mixin.client = MagicMock()
        mock_response = _make_mock_response({"test": True})
        mixin.client.chat.completions.create = AsyncMock(return_value=mock_response)

        response = await mixin.call_llm_with_retry(
            model="gpt-4o",
            messages=[{"role": "user", "content": "test"}],
        )

        assert mixin.last_llm_usage is not None
        assert mixin.last_llm_usage.prompt_tokens == 500
        assert mixin.last_llm_usage.completion_tokens == 800
        assert mixin.last_llm_usage.model == "gpt-4o"


class TestFullPipelineIntegration:
    """End-to-end pipeline test with fully mocked LLM."""

    @pytest.mark.asyncio
    async def test_full_pipeline_runs(self):
        """
        Run the complete orchestrator pipeline with mocked LLM responses.
        Verifies that all 3 phases execute and produce a valid report.
        """
        from app.agents.orchestrator import AgentOrchestrator
        from app.schemas import ReportContent

        # Build mock response mapping — each agent gets its mock output
        agent_responses = {
            0: MOCK_STRATEGY_OUTPUT,
            1: MOCK_FINANCE_OUTPUT,
            2: MOCK_GTM_OUTPUT,
            3: MOCK_RISK_OUTPUT,
        }
        call_count = {"n": 0}

        async def mock_create(**kwargs):
            """Mock OpenAI create that returns different outputs per call."""
            messages = kwargs.get("messages", [])
            system_content = messages[0]["content"] if messages else ""

            # Determine which agent is calling based on system prompt content
            if "Strategy Consultant" in system_content:
                content = MOCK_STRATEGY_OUTPUT
            elif "Financial Advisor" in system_content:
                content = MOCK_FINANCE_OUTPUT
            elif "Go-To-Market" in system_content:
                content = MOCK_GTM_OUTPUT
            elif "Risk" in system_content:
                content = MOCK_RISK_OUTPUT
            elif "Reviewer" in system_content or "claims" in system_content.lower():
                # Reviewer uses different output format
                content = MOCK_REVIEWER_OUTPUT
            else:
                # Moderator / other — return the full report
                content = MOCK_MODERATOR_REPORT

            return _make_mock_response(content, kwargs.get("model", "gpt-4o"))

        # Patch all OpenAI clients used by agents
        with patch("openai.AsyncOpenAI") as MockOpenAI:
            mock_client = MagicMock()
            mock_client.chat.completions.create = AsyncMock(side_effect=mock_create)
            MockOpenAI.return_value = mock_client

            orchestrator = AgentOrchestrator()

            # Override all agent clients with the mock
            for agent in [
                orchestrator.strategy_agent,
                orchestrator.finance_agent,
                orchestrator.gtm_agent,
                orchestrator.risk_agent,
                orchestrator.moderator,
                orchestrator.reviewer_agent,
                orchestrator.research_agent,
            ]:
                agent.client = mock_client
                if hasattr(agent, "openai_client"):
                    agent.openai_client = mock_client

            # Run the pipeline with RAG and research disabled
            report = await orchestrator.run_analysis(
                analysis_type="strategic_assessment",
                inputs=TEST_INPUTS,
                use_rag=False,
                conduct_research=False,
            )

            # Verify report structure
            assert isinstance(report, ReportContent)
            assert report.executive_decision_summary
            assert report.recommended_option
            assert len(report.alternatives_considered) >= 2
            assert len(report.key_assumptions) >= 1
            assert len(report.top_actions) >= 3
            assert len(report.risks_mitigations) >= 1
            assert report.analysis_type == "strategic_assessment"
            assert report.company_name == "TestCorp"

            # Verify pipeline trace is attached
            assert report.pipeline_trace is not None
            assert "total_tokens" in report.pipeline_trace
            assert "total_cost_usd" in report.pipeline_trace
            assert "steps" in report.pipeline_trace


class TestAgentOutputTokenUsage:
    """Verify AgentOutput carries LLM usage data."""

    @pytest.mark.asyncio
    async def test_agent_output_includes_usage(self):
        from app.agents.strategy import StrategyAgent

        agent = StrategyAgent()
        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(
            return_value=_make_mock_response(MOCK_STRATEGY_OUTPUT)
        )
        agent.client = mock_client

        output = await agent.analyze(
            analysis_type="strategic_assessment",
            inputs=TEST_INPUTS,
        )

        assert output.agent_name == "Strategy Agent"
        assert output.llm_usage is not None
        assert output.llm_usage["prompt_tokens"] == 500
        assert output.llm_usage["completion_tokens"] == 800
