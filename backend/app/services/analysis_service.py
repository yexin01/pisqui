"""
Analysis Service - Handles analysis execution and persistence.

This service is responsible for:
1. Validating inputs against analysis type schemas
2. Executing the multi-agent pipeline
3. Persisting results to the database
4. Retrieving reports and analysis status
"""
from typing import Dict, Any, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
import uuid

from app.models import Analysis
from app.schemas import ReportContent, AnalysisTypeEnum
from app.agents.orchestrator import get_orchestrator
from app.services.analysis_types import get_analysis_type_by_id, get_input_model_for_type, get_analysis_type_name


class AnalysisService:
    """
    Service for managing analyses.
    
    Responsibilities:
    - Validate inputs against analysis type schemas
    - Execute the multi-agent pipeline
    - Persist results to database
    - Retrieve reports and status
    """
    
    async def validate_inputs(
        self, 
        analysis_type: str, 
        inputs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate and normalize inputs for the given analysis type.
        
        Uses Pydantic models for type validation and coercion.
        
        Args:
            analysis_type: The analysis type ID
            inputs: Raw input dictionary
            
        Returns:
            Validated and normalized input dictionary
            
        Raises:
            ValueError: If inputs don't match the schema
        """
        model_class = get_input_model_for_type(analysis_type)
        
        if not model_class:
            raise ValueError(f"Unknown analysis type: {analysis_type}")
        
        try:
            # Pydantic will validate and convert types
            validated = model_class(**inputs)
            return validated.model_dump()
        except Exception as e:
            raise ValueError(f"Invalid inputs: {str(e)}")
    
    async def run_analysis(
        self,
        db: AsyncSession,
        analysis_type: str,
        inputs: Dict[str, Any],
        use_rag: bool = True,
        conduct_research: Optional[bool] = None
    ) -> str:
        """
        Execute the enhanced analysis pipeline and persist results.

        This is the main entry point for running an analysis:
        1. Validate inputs
        2. Generate analysis ID
        3. Execute the enhanced 3-phase multi-agent orchestration
        4. Validate report completeness
        5. Persist to database with metadata

        Args:
            db: Database session
            analysis_type: One of the 6 analysis types
            inputs: User-provided analysis inputs
            use_rag: Whether to use RAG context from vector database
            conduct_research: Whether to conduct web research (None = auto-decide)

        Returns:
            The analysis ID (UUID string)
        """
        # Step 1: Validate inputs
        validated_inputs = await self.validate_inputs(analysis_type, inputs)

        # Step 2: Generate analysis ID
        analysis_id = str(uuid.uuid4())

        # Step 3: Run the enhanced agent orchestration
        orch = get_orchestrator()
        report = await orch.run_analysis(
            analysis_type=analysis_type,
            inputs=validated_inputs,
            use_rag=use_rag,
            conduct_research=conduct_research
        )

        # Step 4: Validate report completeness
        is_valid = orch.validate_report(report)
        status = "completed" if is_valid else "failed"

        # Step 5: Persist to database with enhanced metadata
        analysis = Analysis(
            id=analysis_id,
            analysis_type=analysis_type,
            inputs=validated_inputs,
            report=report.model_dump(),
            status=status,
            created_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc) if is_valid else None,
            # Enhanced fields
            rag_context_used=getattr(report, 'rag_sources_used', 0) > 0,
            research_conducted=getattr(report, 'web_sources_used', 0) > 0,
            reviewer_score=getattr(report, 'reviewer_confidence', 'Medium'),
            citation_count=len(getattr(report, 'references', []))
        )

        db.add(analysis)
        await db.commit()

        return analysis_id
    
    async def get_analysis_status(
        self,
        db: AsyncSession,
        analysis_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get the status of an analysis.
        
        Args:
            db: Database session
            analysis_id: The analysis ID
            
        Returns:
            Status dict or None if not found
        """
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
            "completed_at": analysis.completed_at.isoformat() if analysis.completed_at else None
        }
    
    async def get_report(
        self,
        db: AsyncSession,
        analysis_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve a completed report by analysis ID.
        
        Args:
            db: Database session
            analysis_id: The analysis ID
            
        Returns:
            Full report dict or None if not found
        """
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
            "completed_at": analysis.completed_at.isoformat() if analysis.completed_at else None,
            "status": analysis.status
        }
    
    async def list_analyses(
        self,
        db: AsyncSession,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        List recent analyses for the dashboard.
        
        Args:
            db: Database session
            limit: Maximum number of analyses to return
            
        Returns:
            List of analysis summaries
        """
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
                "status": a.status
            }
            for a in analyses
        ]


# Singleton instance
analysis_service = AnalysisService()
