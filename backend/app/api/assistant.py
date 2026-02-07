"""
Assistant API Routes.

The assistant helps users understand reports but cannot:
- Generate new recommendations
- Override the report
- Run new analyses
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas import AssistantMessage, AssistantResponse
from app.services.analysis_service import analysis_service
from app.services.assistant_service import assistant_service

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.post("/message", response_model=AssistantResponse)
async def send_message(
    message: AssistantMessage,
    db: AsyncSession = Depends(get_db)
) -> AssistantResponse:
    """
    Send a message to the assistant about a specific report.
    
    The assistant can only explain and clarify the existing report.
    It cannot generate new recommendations or modify conclusions.
    """
    # Get the report
    report_data = await analysis_service.get_report(db, message.analysis_id)
    
    if not report_data:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Get assistant response
    answer = await assistant_service.answer_question(
        report=report_data["report"],
        question=message.question
    )
    
    return AssistantResponse(
        answer=answer,
        context=f"Regarding: {report_data['report'].get('recommended_option', '')[:100]}..."
    )
