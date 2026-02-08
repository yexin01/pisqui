"""
Document Upload and Processing API Routes.

Enhanced with:
- PDF processing with OCR fallback
- Business metadata extraction
- Auto-embedding into vector database (RAG)
- Metadata tracking

Endpoints:
- POST /api/documents/upload - Upload a PDF document with auto-embed
- POST /api/documents/text - Submit text content
- GET  /api/documents/{document_id} - Get document and extracted data
- POST /api/documents/{document_id}/reextract - Re-extract with different parameters
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from datetime import datetime, timezone
import uuid
import logging

from app.database import get_db
from app.models import Document
from app.config import settings
from app.services.document_processor import document_processor
from app.services.pdf_processor import PDFProcessor
from app.services.rag_service import RAGService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    analysis_type: str = Form(...),
    auto_embed: bool = Form(True),
    extract_metadata: bool = Form(True),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload a PDF document for analysis with enhanced processing.

    Features:
    - PDF text extraction with OCR fallback
    - Business metadata extraction (company name, industry, etc.)
    - Auto-embedding into vector database for RAG (if enabled)
    - Page-level content tracking

    Args:
        file: PDF file to upload
        analysis_type: Type of analysis to perform
        auto_embed: Whether to automatically embed into vector DB (default: True)
        extract_metadata: Whether to extract business metadata (default: True)
    """
    # SECURITY FIX #1: Validate content type BEFORE reading file
    if file.content_type not in ["application/pdf", "application/x-pdf"]:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type: {file.content_type}. Only PDF files are supported."
        )

    # SECURITY FIX #2: Validate file extension
    if not file.filename or not file.filename.lower().endswith('.pdf'):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported. File must have .pdf extension."
        )

    # SECURITY FIX #3: Stream file in chunks to prevent memory exhaustion
    content = bytearray()
    chunk_size = 8192  # 8KB chunks
    total_size = 0

    try:
        while chunk := await file.read(chunk_size):
            total_size += len(chunk)

            # Check size limit incrementally
            if total_size > settings.MAX_UPLOAD_SIZE:
                raise HTTPException(
                    status_code=400,
                    detail=f"File too large. Maximum size is {settings.MAX_UPLOAD_SIZE / 1024 / 1024:.1f}MB"
                )

            content.extend(chunk)
    except HTTPException:
        raise  # Re-raise our own exceptions
    except Exception as e:
        logger.error(f"Error reading uploaded file: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to read uploaded file"
        )

    # Convert bytearray to bytes for processing
    content = bytes(content)

    try:
        logger.info(f"Processing PDF upload: {file.filename}")

        # Initialize enhanced PDF processor
        pdf_processor = PDFProcessor()

        # Process PDF with enhanced extraction
        metadata, pages = await pdf_processor.process_pdf(
            pdf_bytes=content,
            filename=file.filename,
            extract_tables=True,
            extract_business_meta=extract_metadata
        )

        # Combine all page text and apply consistent text cleaning
        raw_text = "\n\n".join(page.text for page in pages)
        raw_text = document_processor.clean_text(raw_text)

        # Create document record with enhanced metadata
        document_id = str(uuid.uuid4())
        document = Document(
            id=document_id,
            filename=file.filename,
            source_type="pdf",
            raw_content=raw_text,
            extraction_status="pending",
            metadata_extracted=extract_metadata,
            page_count=metadata.page_count,
            embedding_status="pending" if auto_embed and settings.ENABLE_RAG else "disabled"
        )

        db.add(document)
        await db.commit()
        await db.refresh(document)

        # Extract structured data (legacy document processor for now)
        extracted_data = await document_processor.extract_structured_data(
            raw_text,
            analysis_type
        )

        # Enhance with business metadata if extracted
        if extract_metadata and metadata.company_name:
            extracted_data["company_name"] = metadata.company_name
            extracted_data["industry"] = metadata.industry
            extracted_data["document_type"] = metadata.document_type
            extracted_data["confidence_score"] = metadata.confidence_score

        # Update document with extracted data
        document.extracted_data = extracted_data
        document.extraction_status = "completed"

        # Auto-embed into vector database if enabled
        chunks_embedded = 0
        if auto_embed and settings.ENABLE_RAG:
            try:
                logger.info(f"Auto-embedding document {document_id} into RAG")
                rag_service = RAGService()

                # Initialize collection if needed
                await rag_service.initialize_collection()

                # Ingest document
                chunks_embedded = await rag_service.ingest_document(
                    document_id=document_id,
                    text=raw_text,
                    pages=pages,
                    metadata={
                        "filename": file.filename,
                        "company_name": metadata.company_name or "Unknown",
                        "industry": metadata.industry or "Unknown",
                        "page_count": metadata.page_count
                    }
                )

                document.embedding_status = "completed"
                document.embedded_at = datetime.now(timezone.utc)

                logger.info(f"Embedded {chunks_embedded} chunks into vector DB")

            except Exception as e:
                logger.error(f"Error embedding document: {e}")
                document.embedding_status = "failed"
                # Don't fail the whole upload if embedding fails

        await db.commit()

        return {
            "document_id": document.id,
            "filename": document.filename,
            "status": document.extraction_status,
            "extracted_data": extracted_data,
            "metadata": {
                "company_name": metadata.company_name,
                "industry": metadata.industry,
                "document_type": metadata.document_type,
                "page_count": metadata.page_count,
                "confidence_score": metadata.confidence_score
            } if extract_metadata else None,
            "embedding": {
                "status": document.embedding_status,
                "chunks_embedded": chunks_embedded
            } if auto_embed else None,
            "text_preview": raw_text[:500] + "..." if len(raw_text) > 500 else raw_text
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Document processing failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@router.post("/text")
async def submit_text(
    content: str = Form(...),
    analysis_type: str = Form(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Submit text content for analysis.
    
    Use this when pasting text directly instead of uploading a PDF.
    """
    if not content.strip():
        raise HTTPException(status_code=400, detail="Content cannot be empty")
    
    try:
        # Apply consistent text cleaning (same as PDF path)
        content = document_processor.clean_text(content)

        # Create document record
        document = Document(
            id=str(uuid.uuid4()),
            filename=None,
            source_type="text",
            raw_content=content,
            extraction_status="pending"
        )
        
        db.add(document)
        await db.commit()
        await db.refresh(document)
        
        # Extract structured data
        extracted_data = await document_processor.extract_structured_data(
            content,
            analysis_type
        )
        
        # Update document with extracted data
        document.extracted_data = extracted_data
        document.extraction_status = "completed" if "error" not in extracted_data else "failed"
        await db.commit()
        
        return {
            "document_id": document.id,
            "source_type": "text",
            "status": document.extraction_status,
            "extracted_data": extracted_data
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@router.get("/{document_id}")
async def get_document(
    document_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get a document and its extracted data.
    """
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {
        "document_id": document.id,
        "filename": document.filename,
        "source_type": document.source_type,
        "extraction_status": document.extraction_status,
        "extracted_data": document.extracted_data,
        "created_at": document.created_at.isoformat(),
        "text_preview": document.raw_content[:1000] if document.raw_content else None
    }


@router.post("/{document_id}/reextract")
async def reextract_document(
    document_id: str,
    analysis_type: str = Form(...),
    additional_context: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Re-extract data from a document with a different analysis type or additional context.
    """
    result = await db.execute(
        select(Document).where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if not document.raw_content:
        raise HTTPException(status_code=400, detail="No content available for extraction")
    
    try:
        # Re-extract with new parameters
        extracted_data = await document_processor.extract_structured_data(
            document.raw_content,
            analysis_type,
            additional_context
        )
        
        # Update document
        document.extracted_data = extracted_data
        document.extraction_status = "completed" if "error" not in extracted_data else "failed"
        await db.commit()
        
        return {
            "document_id": document.id,
            "status": document.extraction_status,
            "extracted_data": extracted_data
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Re-extraction failed: {str(e)}")
