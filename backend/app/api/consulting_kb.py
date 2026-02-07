"""
Consulting Knowledge Base (CKB) Admin API Routes.

Manages the internal, static consulting knowledge base.
CKB documents are treated as hard sources of truth for reports.

Endpoints:
- POST /api/admin/consulting-kb/upload  — Upload PDF to CKB (with dedup)
- GET  /api/admin/consulting-kb/        — List active CKB documents
- GET  /api/admin/consulting-kb/{id}    — Get a single CKB document
- DELETE /api/admin/consulting-kb/{id}  — Soft-deactivate a CKB document
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import ConsultingDocument
from app.services.kb_service import KnowledgeBaseService
from app.services.pdf_processor import PDFProcessor

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/consulting-kb", tags=["consulting-kb"])


@router.post("/upload")
async def upload_consulting_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    uploaded_by: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a PDF document to the Consulting Knowledge Base.

    Features:
    - Content-hash deduplication (rejects exact duplicates)
    - PDF text extraction with page tracking
    - Auto-embedding into the CKB Qdrant collection
    """
    # Validate file type
    if file.content_type not in ["application/pdf", "application/x-pdf"]:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type: {file.content_type}. CKB only accepts PDF files.",
        )

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported. File must have .pdf extension.",
        )

    # Read file content
    content = bytearray()
    chunk_size = 8192
    total_size = 0

    try:
        while chunk := await file.read(chunk_size):
            total_size += len(chunk)
            if total_size > settings.MAX_UPLOAD_SIZE:
                raise HTTPException(
                    status_code=400,
                    detail=f"File too large. Maximum size is {settings.MAX_UPLOAD_SIZE / 1024 / 1024:.1f}MB",
                )
            content.extend(chunk)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reading uploaded file: {e}")
        raise HTTPException(status_code=500, detail="Failed to read uploaded file")

    content_bytes = bytes(content)

    # Deduplication via content hash
    kb_service = KnowledgeBaseService()
    content_hash = kb_service.compute_content_hash(content_bytes)

    existing = await db.execute(
        select(ConsultingDocument).where(ConsultingDocument.content_hash == content_hash)
    )
    existing_doc = existing.scalar_one_or_none()

    if existing_doc:
        if existing_doc.is_active:
            raise HTTPException(
                status_code=409,
                detail=f"Duplicate document. This file already exists as '{existing_doc.filename}' (id: {existing_doc.id}).",
            )
        else:
            # Re-activate previously deactivated duplicate
            existing_doc.is_active = True
            await db.commit()
            return {
                "document_id": existing_doc.id,
                "filename": existing_doc.filename,
                "status": "reactivated",
                "message": "Previously deactivated document has been reactivated.",
            }

    # Process PDF
    try:
        pdf_processor = PDFProcessor()
        metadata, pages = await pdf_processor.process_pdf(
            pdf_bytes=content_bytes,
            filename=file.filename,
            extract_tables=True,
            extract_business_meta=True,
        )

        raw_text = "\n\n".join(page.text for page in pages)

        # Create consulting document record
        doc_id = str(uuid.uuid4())
        doc = ConsultingDocument(
            id=doc_id,
            filename=file.filename,
            title=title or file.filename,
            raw_content=raw_text,
            extracted_metadata={
                "company_name": metadata.company_name,
                "industry": metadata.industry,
                "document_type": metadata.document_type,
                "confidence_score": metadata.confidence_score,
            },
            page_count=metadata.page_count,
            content_hash=content_hash,
            embedding_status="pending",
            uploaded_by=uploaded_by,
        )

        db.add(doc)
        await db.commit()
        await db.refresh(doc)

        # Embed into CKB Qdrant collection
        chunks_embedded = 0
        if settings.ENABLE_RAG:
            try:
                chunks_embedded = await kb_service.ingest_consulting_document(
                    document_id=doc_id,
                    text=raw_text,
                    pages=pages,
                    metadata={
                        "filename": file.filename,
                        "title": title or file.filename,
                        "data_type": "pdf",
                    },
                )
                doc.embedding_status = "completed"
                doc.embedded_at = datetime.now(timezone.utc)
            except Exception as e:
                logger.error(f"Error embedding CKB document: {e}")
                doc.embedding_status = "failed"

        await db.commit()

        return {
            "document_id": doc.id,
            "filename": doc.filename,
            "title": doc.title,
            "page_count": doc.page_count,
            "content_hash": doc.content_hash,
            "embedding": {
                "status": doc.embedding_status,
                "chunks_embedded": chunks_embedded,
            },
            "status": "created",
        }

    except Exception as e:
        logger.error(f"CKB document processing failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@router.get("/")
async def list_consulting_documents(
    active_only: bool = True,
    db: AsyncSession = Depends(get_db),
):
    """List all consulting knowledge base documents."""
    query = select(ConsultingDocument)
    if active_only:
        query = query.where(ConsultingDocument.is_active == True)
    query = query.order_by(ConsultingDocument.created_at.desc())

    result = await db.execute(query)
    docs = result.scalars().all()

    return {
        "count": len(docs),
        "documents": [
            {
                "id": doc.id,
                "filename": doc.filename,
                "title": doc.title,
                "page_count": doc.page_count,
                "embedding_status": doc.embedding_status,
                "is_active": doc.is_active,
                "created_at": doc.created_at.isoformat() if doc.created_at else None,
            }
            for doc in docs
        ],
    }


@router.get("/{document_id}")
async def get_consulting_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a single consulting knowledge base document."""
    result = await db.execute(
        select(ConsultingDocument).where(ConsultingDocument.id == document_id)
    )
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="CKB document not found")

    return {
        "id": doc.id,
        "filename": doc.filename,
        "title": doc.title,
        "page_count": doc.page_count,
        "content_hash": doc.content_hash,
        "extracted_metadata": doc.extracted_metadata,
        "embedding_status": doc.embedding_status,
        "is_active": doc.is_active,
        "uploaded_by": doc.uploaded_by,
        "created_at": doc.created_at.isoformat() if doc.created_at else None,
        "text_preview": doc.raw_content[:1000] if doc.raw_content else None,
    }


@router.delete("/{document_id}")
async def deactivate_consulting_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Soft-deactivate a CKB document.

    The document is not deleted — it's marked as inactive and excluded
    from future retrieval queries.
    """
    result = await db.execute(
        select(ConsultingDocument).where(ConsultingDocument.id == document_id)
    )
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="CKB document not found")

    if not doc.is_active:
        raise HTTPException(status_code=400, detail="Document is already deactivated")

    doc.is_active = False
    await db.commit()

    return {
        "document_id": doc.id,
        "status": "deactivated",
        "message": f"Document '{doc.filename}' has been deactivated and will no longer appear in CKB queries.",
    }
