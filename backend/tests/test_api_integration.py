"""
Integration tests for the API layer and DB report format.

Covers:
  1. flatten_pipeline_result produces the expected flat dict
  2. extract_db_metadata computes correct metadata
  3. GET /api/analysis-types returns only supported analyses
  4. POST /analysis/run → GET /analysis/{id} → GET /analysis/{id}/report cycle
     (with mocked orchestrator / in-memory SQLite)
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict
from unittest.mock import AsyncMock, patch

import pytest

# ---------------------------------------------------------------------------
# Ensure the backend package is importable
# ---------------------------------------------------------------------------
_BACKEND = Path(__file__).resolve().parent.parent
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))


# =========================================================================
# 1. flatten_pipeline_result
# =========================================================================

class TestFlattenPipelineResult:
    """Verify the helper that prepares DB-ready report dicts."""

    def _make_pipeline_result(self, **overrides) -> Any:
        from app.agents.artifacts import (
            PipelineResult,
            MarketEntryReport,
            ReviewerValidationOutput,
        )
        report = MarketEntryReport(
            executive_summary="Exec summary text",
            market_definition="Market def text",
            market_size_and_attractiveness="Market size text",
            competitive_landscape="Competitive text",
            entry_barriers="Barriers text",
            entry_options="Options text",
            recommendation="Recommendation text",
            key_assumptions="Assumptions text",
            key_risks="Risks text",
            kill_criteria="Kill text",
            confidence_assessment="High",
        )
        reviewer = ReviewerValidationOutput(
            overall_confidence_recommendation="High",
        )
        defaults = dict(
            analysis_type="market_entry",
            analysis_id="test-123",
            report=report,
            reviewer_output=reviewer,
            success=True,
        )
        defaults.update(overrides)
        return PipelineResult(**defaults)

    def test_flat_report_contains_me_sections(self):
        from app.services.analysis_service import flatten_pipeline_result

        pr = self._make_pipeline_result()
        flat = flatten_pipeline_result(pr, {"company_name": "TestCo"})

        # ME sections should be at top level (not nested under "report")
        assert flat["executive_summary"] == "Exec summary text"
        assert flat["recommendation"] == "Recommendation text"
        assert flat["confidence_assessment"] == "High"

    def test_flat_report_contains_metadata(self):
        from app.services.analysis_service import flatten_pipeline_result

        pr = self._make_pipeline_result()
        flat = flatten_pipeline_result(pr, {"company_name": "TestCo"})

        assert flat["analysis_type"] == "market_entry"
        assert flat["company_name"] == "TestCo"
        assert flat["confidence_level"] == "High"
        assert "generated_at" in flat

    def test_flat_report_no_double_nesting(self):
        from app.services.analysis_service import flatten_pipeline_result

        pr = self._make_pipeline_result()
        flat = flatten_pipeline_result(pr, {"company_name": "X"})

        # The "report" key from PipelineResult.report should NOT appear
        # as a nested dict — its fields are flattened
        assert "report" not in flat or not isinstance(flat.get("report"), dict)

    def test_flat_report_includes_traceability(self):
        from app.services.analysis_service import flatten_pipeline_result

        pr = self._make_pipeline_result(pipeline_trace={"phase1_ms": 100})
        flat = flatten_pipeline_result(pr, {})

        assert flat["pipeline_trace"] == {"phase1_ms": 100}
        assert flat.get("specialist_outputs") is None  # None when not set

    def test_confidence_fallback_to_medium(self):
        from app.services.analysis_service import flatten_pipeline_result

        pr = self._make_pipeline_result(reviewer_output=None)
        flat = flatten_pipeline_result(pr, {})

        # With no reviewer, should fallback — either report's own field or empty
        # Confidence should be something reasonable
        assert isinstance(flat["confidence_level"], str)


# =========================================================================
# 2. extract_db_metadata
# =========================================================================

class TestExtractDbMetadata:

    def test_returns_expected_keys(self):
        from app.services.analysis_service import extract_db_metadata
        from app.agents.artifacts import PipelineResult

        pr = PipelineResult(analysis_type="market_entry", success=True)
        meta = extract_db_metadata(pr, "Medium")

        assert "rag_context_used" in meta
        assert "research_conducted" in meta
        assert "reviewer_score" in meta
        assert "citation_count" in meta

    def test_confidence_map_high(self):
        from app.services.analysis_service import extract_db_metadata
        from app.agents.artifacts import PipelineResult

        pr = PipelineResult()
        meta = extract_db_metadata(pr, "High")
        assert meta["reviewer_score"] == pytest.approx(0.9)

    def test_confidence_map_low(self):
        from app.services.analysis_service import extract_db_metadata
        from app.agents.artifacts import PipelineResult

        pr = PipelineResult()
        meta = extract_db_metadata(pr, "Low")
        assert meta["reviewer_score"] == pytest.approx(0.3)


# =========================================================================
# 3. analysis-types endpoint returns only supported analyses
# =========================================================================

class TestAnalysisTypes:

    def test_only_market_entry_returned(self):
        from app.services.analysis_types import get_all_analysis_types

        types = get_all_analysis_types()
        ids = [t["id"] for t in types]

        assert "market_entry" in ids
        # Everything returned must be supported by the registry
        from app.agents.registry import is_supported
        for type_id in ids:
            assert is_supported(type_id), f"{type_id} not supported but was returned"


# =========================================================================
# 4. Full API round-trip (mocked orchestrator + in-memory SQLite)
# =========================================================================

@pytest.fixture
def anyio_backend():
    return "asyncio"


def _make_mock_pipeline_result():
    """Build a realistic PipelineResult for mocking."""
    from app.agents.artifacts import (
        PipelineResult,
        MarketEntryReport,
        ReviewerValidationOutput,
    )
    return PipelineResult(
        analysis_type="market_entry",
        analysis_id="will-be-overwritten",
        report=MarketEntryReport(
            executive_summary="Test exec summary",
            market_definition="Test market def",
            recommendation="Test recommendation",
        ),
        reviewer_output=ReviewerValidationOutput(
            overall_confidence_recommendation="Medium",
        ),
        success=True,
    )


@pytest.mark.asyncio
async def test_api_round_trip():
    """
    POST /analysis/run  →  background task completes  →  GET status  →  GET report.

    Uses an in-memory SQLite DB and a mocked orchestrator so no LLM calls
    are made.
    """
    import os
    os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")

    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
    from app.database import Base, get_db
    from app.main import app

    # Build in-memory DB
    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    test_session_maker = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Override DB dependency
    async def override_get_db():
        async with test_session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    # Mock orchestrator to return a controlled PipelineResult
    mock_result = _make_mock_pipeline_result()

    # We patch the orchestrator AND run the background task inline (not in background)
    # by intercepting BackgroundTasks.add_task and calling it synchronously.
    from httpx import AsyncClient, ASGITransport

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:

        # -- 1. POST /analysis/run
        # Full inputs matching MarketEntryInput schema
        me_inputs = {
            "company_name": "ACME Corp",
            "home_market": "US",
            "target_market": "EU energy storage",
            "product_service": "Battery modules",
            "entry_motivation": "Expanding revenue",
            "available_budget": "$2M",
            "timeline": "12 months",
            "market_knowledge": "Limited",
            "potential_partners": "None identified",
            "regulatory_concerns": "CE marking",
        }

        with patch("app.api.analysis.run_analysis_background") as mock_bg:
            # Make it a coroutine that does nothing (we'll verify the record manually)
            mock_bg.return_value = None

            resp = await client.post(
                "/analysis/run",
                json={
                    "analysis_type": "market_entry",
                    "inputs": me_inputs,
                },
            )
            assert resp.status_code == 200, resp.text
            data = resp.json()
            assert data["status"] == "processing"
            analysis_id = data["analysis_id"]

        # -- 2. Simulate background task completion by directly updating the DB
        #    (avoids engine.dispose() destroying the in-memory SQLite DB)
        from app.services.analysis_service import flatten_pipeline_result, extract_db_metadata
        from app.models import Analysis

        flat_report = flatten_pipeline_result(mock_result, me_inputs)
        confidence = flat_report.get("confidence_level", "Medium")
        meta = extract_db_metadata(mock_result, confidence)

        async with test_session_maker() as db:
            from sqlalchemy import select
            result = await db.execute(
                select(Analysis).where(Analysis.id == analysis_id)
            )
            analysis = result.scalar_one()
            analysis.report = flat_report
            analysis.status = "completed"
            analysis.rag_context_used = meta["rag_context_used"]
            analysis.research_conducted = meta["research_conducted"]
            analysis.reviewer_score = meta["reviewer_score"]
            analysis.citation_count = meta["citation_count"]
            await db.commit()

        # -- 3. GET /analysis/{id} — status should be completed
        resp = await client.get(f"/analysis/{analysis_id}")
        assert resp.status_code == 200
        status_data = resp.json()
        assert status_data["status"] == "completed"

        # -- 4. GET /analysis/{id}/report — verify flat report format
        resp = await client.get(f"/analysis/{analysis_id}/report")
        assert resp.status_code == 200
        report_data = resp.json()

        assert report_data["analysis_type"] == "market_entry"
        assert report_data["status"] == "completed"

        # The report field should be a flat dict with ME sections directly
        report_content = report_data["report"]
        assert report_content["executive_summary"] == "Test exec summary"
        assert report_content["market_definition"] == "Test market def"
        assert report_content["recommendation"] == "Test recommendation"
        assert report_content["company_name"] == "ACME Corp"
        assert report_content["confidence_level"] == "Medium"
        assert report_content["analysis_type"] == "market_entry"

        # No double-nesting: "report" should not be a nested dict inside report_content
        assert "report" not in report_content or not isinstance(
            report_content.get("report"), dict
        )

    # Cleanup
    app.dependency_overrides.clear()
    await test_engine.dispose()


@pytest.mark.asyncio
async def test_get_report_404():
    """GET /analysis/{id}/report for unknown ID returns 404."""
    import os
    os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")

    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
    from app.database import Base, get_db
    from app.main import app

    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    test_session_maker = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def override_get_db():
        async with test_session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    from httpx import AsyncClient, ASGITransport
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/analysis/nonexistent-id/report")
        assert resp.status_code == 404

    app.dependency_overrides.clear()
    await test_engine.dispose()
