"""
Analysis Service — handles analysis execution and persistence.

This service is the entry-point called by the API layer.  It:
1. Validates inputs against analysis-type schemas
2. Delegates to the pipeline orchestrator
3. Persists results to the database
4. Retrieves reports and status
"""
from typing import Dict, Any, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
import logging
import uuid

from app.models import Analysis
from app.agents.orchestrator import get_orchestrator
from app.agents.registry import is_supported, normalize_analysis_type
from app.services.analysis_types import (
    get_analysis_type_by_id,
    get_input_model_for_type,
    get_analysis_type_name,
)

logger = logging.getLogger(__name__)


# =========================================================================
# Helper: flatten PipelineResult into a DB-ready report dict
# =========================================================================

def flatten_pipeline_result(pipeline_result, inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert a PipelineResult into a flat dict suitable for DB storage and
    direct consumption by the frontend.

    The stored dict contains:
    - Metadata fields expected by the frontend header (analysis_type,
      company_name, generated_at, confidence_level)
    - All MarketEntryReport sections (executive_summary, market_definition, ...)
    - Pipeline trace and specialist outputs for traceability
    """
    # Reviewer confidence → confidence_level for frontend badge
    confidence = "Medium"
    if pipeline_result.reviewer_output:
        confidence = pipeline_result.reviewer_output.overall_confidence_recommendation
    # Also check the report's own confidence_assessment field
    report_confidence = getattr(pipeline_result.report, "confidence_assessment", "")
    if report_confidence and not confidence:
        confidence = report_confidence

    flat: Dict[str, Any] = {
        # Metadata (expected by frontend ReportView header)
        "analysis_type": pipeline_result.analysis_type,
        "company_name": inputs.get("company_name", ""),
        "generated_at": pipeline_result.created_at,
        "confidence_level": confidence,
        # Flatten report sections (analysis-type agnostic)
        **pipeline_result.report.model_dump(),
        # Traceability
        "pipeline_trace": pipeline_result.pipeline_trace,
        "specialist_outputs": (
            pipeline_result.specialist_outputs.model_dump()
            if pipeline_result.specialist_outputs
            else None
        ),
        "reviewer_output": (
            pipeline_result.reviewer_output.model_dump()
            if pipeline_result.reviewer_output
            else None
        ),
    }
    return flat


def extract_db_metadata(pipeline_result, confidence: str) -> Dict[str, Any]:
    """
    Extract metadata columns for the Analysis DB model from PipelineResult.
    Returns a dict suitable for setattr on an Analysis instance.
    """
    _confidence_map = {"high": 0.9, "medium": 0.6, "low": 0.3}
    return {
        "rag_context_used": bool(
            pipeline_result.research_brief
            or (pipeline_result.enriched_context_summary or "").strip()
        ),
        "research_conducted": pipeline_result.research_brief is not None,
        "reviewer_score": _confidence_map.get(confidence.lower(), 0.6),
        "citation_count": 0,
    }


# =========================================================================
# Service
# =========================================================================

class AnalysisService:
    """Service for managing analyses."""

    async def validate_inputs(
        self, analysis_type: str, inputs: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Validate and normalise inputs for the given analysis type."""
        canonical = normalize_analysis_type(analysis_type)

        model_class = get_input_model_for_type(canonical)
        if model_class is None:
            model_class = get_input_model_for_type(analysis_type)
        if model_class is None:
            raise ValueError(f"Unknown analysis type: {analysis_type}")

        try:
            validated = model_class(**inputs)
            return validated.model_dump()
        except Exception as e:
            raise ValueError(f"Invalid inputs: {e}") from e

    async def run_analysis(
        self,
        db: AsyncSession,
        analysis_type: str,
        inputs: Dict[str, Any],
        use_rag: bool = True,
        conduct_research: Optional[bool] = None,
    ) -> str:
        """
        Execute the analysis pipeline and persist results.

        Returns the analysis ID (UUID string).
        """
        canonical = normalize_analysis_type(analysis_type)

        if not is_supported(canonical):
            raise ValueError(
                f"Analysis type '{analysis_type}' is not currently supported. "
                f"Only types with complete specs and prompts can be executed."
            )

        validated_inputs = await self.validate_inputs(canonical, inputs)
        analysis_id = str(uuid.uuid4())

        orch = get_orchestrator()
        pipeline_result = await orch.run_analysis(
            analysis_type=canonical,
            inputs=validated_inputs,
            use_rag=use_rag,
            conduct_research=conduct_research,
            analysis_id=analysis_id,
        )

        status = "completed" if pipeline_result.success else "failed"
        flat_report = flatten_pipeline_result(pipeline_result, validated_inputs)
        meta = extract_db_metadata(
            pipeline_result, flat_report.get("confidence_level", "Medium"),
        )

        analysis = Analysis(
            id=analysis_id,
            analysis_type=canonical,
            inputs=validated_inputs,
            report=flat_report,
            status=status,
            created_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc) if pipeline_result.success else None,
            **meta,
        )

        db.add(analysis)
        await db.commit()

        return analysis_id

    # ------------------------------------------------------------------
    # Read helpers
    # ------------------------------------------------------------------

    async def get_analysis_status(
        self, db: AsyncSession, analysis_id: str,
    ) -> Optional[Dict[str, Any]]:
        result = await db.execute(
            select(Analysis).where(Analysis.id == analysis_id)
        )
        analysis = result.scalar_one_or_none()
        if not analysis:
            return None
        return {
            "analysis_id": analysis.id,
            "analysis_type": analysis.analysis_type,
            "status": analysis.status,
            "created_at": analysis.created_at.isoformat(),
            "completed_at": (
                analysis.completed_at.isoformat() if analysis.completed_at else None
            ),
            "current_stage": getattr(analysis, "current_stage", None),
            "stage_detail": getattr(analysis, "stage_detail", None),
        }

    async def get_report(
        self, db: AsyncSession, analysis_id: str,
    ) -> Optional[Dict[str, Any]]:
        result = await db.execute(
            select(Analysis).where(Analysis.id == analysis_id)
        )
        analysis = result.scalar_one_or_none()
        if not analysis:
            return None
        return {
            "analysis_id": analysis.id,
            "analysis_type": analysis.analysis_type,
            "analysis_type_name": get_analysis_type_name(analysis.analysis_type),
            "inputs": analysis.inputs,
            "report": analysis.report,
            "created_at": analysis.created_at.isoformat(),
            "completed_at": (
                analysis.completed_at.isoformat() if analysis.completed_at else None
            ),
            "status": analysis.status,
        }

    async def list_analyses(
        self, db: AsyncSession, limit: int = 20,
    ) -> List[Dict[str, Any]]:
        result = await db.execute(
            select(Analysis).order_by(Analysis.created_at.desc()).limit(limit)
        )
        analyses = result.scalars().all()
        return [
            {
                "analysis_id": a.id,
                "analysis_type": a.analysis_type,
                "analysis_type_name": get_analysis_type_name(a.analysis_type),
                "company_name": a.inputs.get("company_name", "Unknown"),
                "created_at": a.created_at.isoformat(),
                "status": a.status,
            }
            for a in analyses
        ]


# Singleton instance
analysis_service = AnalysisService()
