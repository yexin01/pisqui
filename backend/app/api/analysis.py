"""
Analysis API Routes.

Endpoints (matching specification):
- GET  /api/analysis-types     - List available analysis types
- POST /analysis/run           - Run a new analysis  
- GET  /analysis/{id}          - Get analysis status
- GET  /analysis/{id}/report   - Get the completed report
- GET  /analysis/{id}/pdf      - Download report as PDF
- GET  /api/analyses           - List recent analyses (dashboard)
"""
from fastapi import APIRouter, Depends, HTTPException, Response, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import select
from typing import Dict, Any, List
from datetime import datetime, timezone
import uuid
import logging

from app.database import get_db
from app.models import Analysis, CompanyDataSet
from app.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    AnalysisStatusResponse,
    AnalysisTypeEnum
)
from app.services.analysis_types import get_all_analysis_types
from app.services.analysis_service import (
    analysis_service,
    flatten_pipeline_result,
    extract_db_metadata,
)
from app.services.pdf_service import pdf_service
from app.agents.orchestrator import get_orchestrator
from app.agents.registry import normalize_analysis_type
from app.config import settings

logger = logging.getLogger(__name__)


# Router for /api/* endpoints
api_router = APIRouter(prefix="/api", tags=["api"])

# Router for /analysis/* endpoints (as per specification)
analysis_router = APIRouter(prefix="/analysis", tags=["analysis"])


# =============================================================================
# API Endpoints (/api/*)
# =============================================================================

@api_router.get("/analysis-types")
async def list_analysis_types() -> List[Dict[str, Any]]:
    """
    Get all available analysis types with their input schemas.
    
    Used by the frontend to:
    - Render the dashboard with available analyses
    - Generate dynamic input forms for each analysis type
    
    Returns:
        List of analysis types with id, name, description, icon, and input_schema
    """
    return get_all_analysis_types()


@api_router.get("/analyses")
async def list_analyses(
    db: AsyncSession = Depends(get_db),
    limit: int = 20
) -> List[Dict[str, Any]]:
    """
    List recent analyses for the history/dashboard view.
    
    Returns:
        List of recent analyses with basic metadata
    """
    return await analysis_service.list_analyses(db, limit)


# =============================================================================
# Background Task Functions
# =============================================================================

async def run_analysis_background(
    analysis_id: str,
    analysis_type: str,
    inputs: Dict[str, Any],
    use_rag: bool,
    conduct_research: bool
):
    """
    Background task to run analysis without blocking the HTTP request.

    This prevents timeout issues in serverless environments like Vercel.

    Args:
        analysis_id: The analysis ID
        analysis_type: Type of analysis
        inputs: Validated inputs
        use_rag: Whether to use RAG
        conduct_research: Whether to conduct web research
    """
    # Create new database session for background task
    engine = create_async_engine(settings.DATABASE_URL)
    async_session = async_sessionmaker(engine, class_=AsyncSession)

    # Normalise the analysis type
    canonical = normalize_analysis_type(analysis_type)

    async with async_session() as db:
        try:
            logger.info(f"Background analysis started: {analysis_id}")

            # ── Progress callback — updates DB in real time ──────────
            stage_log = []  # accumulates completed stages

            async def progress_callback(stage_key: str, label: str, detail: str = ""):
                """Update analysis record with current pipeline stage."""
                is_done = stage_key.endswith("_done")
                base_key = stage_key.replace("_done", "") if is_done else stage_key
                now = datetime.now(timezone.utc).isoformat()

                if is_done:
                    # Mark the last stage as completed
                    for entry in reversed(stage_log):
                        if entry["key"] == base_key:
                            entry["status"] = "completed"
                            entry["completed_at"] = now
                            entry["detail"] = detail
                            break
                else:
                    stage_log.append({
                        "key": base_key,
                        "label": label,
                        "status": "running",
                        "detail": detail,
                        "started_at": now,
                    })

                try:
                    result_row = await db.execute(
                        select(Analysis).where(Analysis.id == analysis_id)
                    )
                    analysis_row = result_row.scalar_one()
                    analysis_row.current_stage = base_key if not is_done else base_key
                    analysis_row.stage_detail = list(stage_log)
                    await db.commit()
                except Exception as e:
                    logger.warning(f"Progress update failed: {e}")
                    await db.rollback()

            # Run the orchestrator pipeline — returns PipelineResult
            orch = get_orchestrator()
            pipeline_result = await orch.run_analysis(
                analysis_type=canonical,
                inputs=inputs,
                use_rag=use_rag,
                conduct_research=conduct_research,
                analysis_id=analysis_id,
                progress_callback=progress_callback,
            )

            # Flatten PipelineResult → flat dict for DB + frontend
            flat_report = flatten_pipeline_result(pipeline_result, inputs)
            confidence = flat_report.get("confidence_level", "Medium")
            meta = extract_db_metadata(pipeline_result, confidence)

            # Update analysis record
            result = await db.execute(
                select(Analysis).where(Analysis.id == analysis_id)
            )
            analysis = result.scalar_one()

            analysis.report = flat_report
            analysis.status = "completed" if pipeline_result.success else "failed"
            analysis.completed_at = datetime.now(timezone.utc)
            analysis.rag_context_used = meta["rag_context_used"]
            analysis.research_conducted = meta["research_conducted"]
            analysis.reviewer_score = meta["reviewer_score"]
            analysis.citation_count = meta["citation_count"]

            await db.commit()

            logger.info(f"Background analysis completed: {analysis_id}")

        except Exception as e:
            logger.error(f"Background analysis failed: {e}", exc_info=True)

            # Update analysis with error status
            try:
                result = await db.execute(
                    select(Analysis).where(Analysis.id == analysis_id)
                )
                analysis = result.scalar_one()
                analysis.status = "failed"
                analysis.report = {"error": str(e), "message": "Analysis failed"}
                await db.commit()
            except Exception as db_error:
                logger.error(f"Failed to update error status: {db_error}")

        finally:
            await engine.dispose()


# =============================================================================
# Analysis Endpoints (/analysis/*) - As per specification
# =============================================================================

@analysis_router.post("/run", response_model=AnalysisResponse)
async def run_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> AnalysisResponse:
    """
    Run a new analysis with enhanced 3-phase pipeline in the background.

    **Background Processing:** This endpoint returns immediately with a "processing"
    status. The analysis runs in the background to prevent timeout issues in
    serverless environments (Vercel has 60-second limit).

    **Workflow:**
    1. Validates inputs against the analysis type schema
    2. Creates analysis record with "processing" status
    3. Queues background task to execute the multi-agent pipeline:
       - Phase 1: Data Collection (RAG + Research)
       - Phase 2: Core Analysis (Strategy, Finance, GTM)
       - Phase 3: Validation & Synthesis (Reviewer + Moderator)
    4. Returns immediately with analysis ID

    **Check Status:** Use `GET /analysis/{id}` to check completion status.

    **Typical Processing Time:** 30-90 seconds (varies with research).

    Args:
        request: AnalysisRequest with analysis_type, inputs, and optional RAG/research flags
        background_tasks: FastAPI background tasks handler
        db: Database session

    Returns:
        AnalysisResponse with analysis_id and "processing" status
    """
    try:
        # Validate inputs
        validated_inputs = await analysis_service.validate_inputs(
            request.analysis_type.value,
            request.inputs
        )

        # Mandatory-field gate: if a dataset is linked, check completeness
        if request.dataset_id:
            from sqlalchemy.orm import selectinload
            ds_result = await db.execute(
                select(CompanyDataSet)
                .where(CompanyDataSet.id == request.dataset_id)
                .options(selectinload(CompanyDataSet.kpis))
            )
            dataset = ds_result.scalar_one_or_none()

            if not dataset:
                raise HTTPException(status_code=404, detail="Dataset not found")

            if dataset.status == "draft":
                raise HTTPException(
                    status_code=400,
                    detail="Dataset must be confirmed before starting analysis. Call POST /api/datasets/{id}/confirm first."
                )

            if not dataset.mandatory_fields_complete:
                missing = [
                    k.kpi_name for k in dataset.kpis
                    if k.is_required and (not k.kpi_value or not k.is_confirmed)
                ]
                raise HTTPException(
                    status_code=400,
                    detail={
                        "error": "missing_required_data",
                        "missing_fields": missing,
                        "message": "Please provide the missing fields before starting the analysis.",
                    },
                )

            # Lock the dataset
            dataset.status = "locked"
            await db.flush()

        # Generate analysis ID
        analysis_id = str(uuid.uuid4())

        # Create analysis record with "processing" status
        analysis = Analysis(
            id=analysis_id,
            analysis_type=request.analysis_type.value,
            inputs=validated_inputs,
            dataset_id=request.dataset_id,
            status="processing",
            created_at=datetime.now(timezone.utc)
        )

        db.add(analysis)
        await db.commit()

        logger.info(f"Analysis queued: {analysis_id} (type: {request.analysis_type.value})")

        # Queue background task
        background_tasks.add_task(
            run_analysis_background,
            analysis_id,
            request.analysis_type.value,
            validated_inputs,
            request.use_rag,
            request.conduct_research
        )

        return AnalysisResponse(
            analysis_id=analysis_id,
            status="processing",
            message="Analysis started. Check status at /analysis/{id}"
        )

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to queue analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to start analysis: {str(e)}")


@analysis_router.get("/{analysis_id}", response_model=AnalysisStatusResponse)
async def get_analysis_status(
    analysis_id: str,
    db: AsyncSession = Depends(get_db)
) -> AnalysisStatusResponse:
    """
    Get the status of an analysis.
    
    Use this to check if an analysis is complete before fetching the report.
    
    Args:
        analysis_id: The analysis ID returned from /analysis/run
        
    Returns:
        AnalysisStatusResponse with status (pending, running, completed, failed)
    """
    status = await analysis_service.get_analysis_status(db, analysis_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    return AnalysisStatusResponse(**status)


@analysis_router.get("/{analysis_id}/report")
async def get_report(
    analysis_id: str,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get the completed analysis report.
    
    For Market Entry analysis the report includes 11 sections:
    executive_summary, market_definition, market_size_and_attractiveness,
    competitive_landscape, entry_barriers, entry_options, recommendation,
    key_assumptions, key_risks, kill_criteria, confidence_assessment.
    
    The response also includes metadata (analysis_type, company_name,
    generated_at, confidence_level) and the original inputs.
    
    Args:
        analysis_id: The analysis ID
        
    Returns:
        Full report with inputs, report content, and metadata
    """
    report = await analysis_service.get_report(db, analysis_id)
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    return report


@analysis_router.get("/{analysis_id}/pdf")
async def download_pdf(
    analysis_id: str,
    db: AsyncSession = Depends(get_db)
) -> Response:
    """
    Download the analysis report as a PDF.
    
    Generates a professional PDF document with all report sections.
    
    Args:
        analysis_id: The analysis ID
        
    Returns:
        PDF file as binary response
    """
    report_data = await analysis_service.get_report(db, analysis_id)
    
    if not report_data:
        raise HTTPException(status_code=404, detail="Report not found")
    
    try:
        pdf_bytes = pdf_service.generate(
            report=report_data["report"],
            inputs=report_data["inputs"]
        )
        
        # Create a clean filename
        company_name = report_data["inputs"].get("company_name", "analysis")
        analysis_type = report_data["analysis_type"].replace("_", "-")
        filename = f"{company_name}-{analysis_type}.pdf".replace(" ", "_")
        
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            }
        )
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")


# =============================================================================
# Combined Router for backwards compatibility
# =============================================================================
# This maintains the /api/* prefix for frontend compatibility

@api_router.post("/analyze", response_model=AnalysisResponse)
async def run_analysis_api(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> AnalysisResponse:
    """
    Alternative endpoint for running analysis (maintains frontend compatibility).
    Delegates to /analysis/run.
    """
    return await run_analysis(request, background_tasks, db)


@api_router.get("/reports/{analysis_id}")
async def get_report_api(
    analysis_id: str,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Alternative endpoint for getting reports (maintains frontend compatibility).
    Delegates to /analysis/{id}/report.
    """
    return await get_report(analysis_id, db)


@api_router.get("/reports/{analysis_id}/pdf")
async def download_pdf_api(
    analysis_id: str,
    db: AsyncSession = Depends(get_db)
) -> Response:
    """
    Alternative endpoint for PDF download (maintains frontend compatibility).
    Delegates to /analysis/{id}/pdf.
    """
    return await download_pdf(analysis_id, db)


@api_router.delete("/analyses/{analysis_id}")
async def delete_analysis(
    analysis_id: str,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete a single analysis and all related data.

    This operation:
    - Deletes the analysis record
    - Cascade deletes: citations, research findings, KB access logs, claim sources
    - Does NOT delete: documents (may be shared), datasets (may be reused)

    Args:
        analysis_id: The analysis ID to delete

    Returns:
        Success message
    """
    try:
        result = await db.execute(
            select(Analysis).where(Analysis.id == analysis_id)
        )
        analysis = result.scalar_one_or_none()

        if not analysis:
            raise HTTPException(status_code=404, detail="Analysis not found")

        # Delete the analysis (cascade will handle related records)
        await db.delete(analysis)
        await db.commit()

        logger.info(f"Deleted analysis: {analysis_id}")

        return {
            "status": "success",
            "message": f"Analysis {analysis_id} deleted successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete analysis {analysis_id}: {e}", exc_info=True)
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete analysis: {str(e)}")


@api_router.delete("/analyses")
async def clear_all_analyses(
    db: AsyncSession = Depends(get_db),
    confirm: bool = False
) -> Dict[str, Any]:
    """
    Clear all completed and failed analyses from the database.

    This is a destructive operation that:
    - Deletes all analyses with status 'completed' or 'failed'
    - Preserves 'processing' or 'pending' analyses
    - Cascade deletes all related data

    Requires confirmation via query parameter: ?confirm=true

    Args:
        confirm: Must be True to execute deletion
        db: Database session

    Returns:
        Count of deleted analyses
    """
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Confirmation required. Add ?confirm=true to delete all analyses."
        )

    try:
        # Get all completed/failed analyses
        result = await db.execute(
            select(Analysis).where(
                Analysis.status.in_(["completed", "failed"])
            )
        )
        analyses = result.scalars().all()

        count = len(analyses)

        if count == 0:
            return {
                "status": "success",
                "message": "No analyses to delete",
                "deleted_count": 0
            }

        # Delete all
        for analysis in analyses:
            await db.delete(analysis)

        await db.commit()

        logger.info(f"Cleared {count} analyses from history")

        return {
            "status": "success",
            "message": f"Successfully deleted {count} analyses",
            "deleted_count": count
        }

    except Exception as e:
        logger.error(f"Failed to clear analyses: {e}", exc_info=True)
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to clear analyses: {str(e)}")


# Export both routers
router = api_router  # Default export for backwards compatibility
