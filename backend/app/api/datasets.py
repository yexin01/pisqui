"""
Company Data Set API Routes.

Manages per-analysis company knowledge base (CoKB) data:
documents (PDF/CSV/Excel/text), structured KPIs, and dataset lifecycle.

Endpoints:
- POST   /api/datasets/                    — Create dataset for an analysis
- GET    /api/datasets/{id}                — Get dataset with completeness status
- POST   /api/datasets/{id}/documents      — Upload company document
- POST   /api/datasets/{id}/kpis           — Submit/update KPIs
- PUT    /api/datasets/{id}/kpis/{kpi_id}  — Edit a single KPI value
- POST   /api/datasets/{id}/confirm        — Confirm dataset (draft → confirmed)
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.database import get_db
from app.models import CompanyDataSet, CompanyDocument, CompanyKPI, Analysis
from app.services.kb_service import KnowledgeBaseService
from app.services.pdf_processor import PDFProcessor
from app.services.tabular_processor import TabularProcessor

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


# ============================================================================
# Request / Response Schemas
# ============================================================================

class CreateDatasetRequest(BaseModel):
    analysis_id: Optional[str] = None


class KPIInput(BaseModel):
    kpi_name: str
    kpi_value: Optional[str] = None
    kpi_unit: Optional[str] = None
    is_required: bool = False


class KPIUpdateRequest(BaseModel):
    kpi_value: Optional[str] = None
    kpi_unit: Optional[str] = None
    is_confirmed: bool = False


class KPIBatchRequest(BaseModel):
    kpis: List[KPIInput]


# ============================================================================
# Dataset Lifecycle
# ============================================================================

@router.post("/")
async def create_dataset(
    request: CreateDatasetRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new company dataset, optionally linked to an analysis.

    The dataset starts in 'draft' status. Documents and KPIs can be added
    while in draft. The dataset must be confirmed before analysis can start.
    """
    dataset = CompanyDataSet(
        id=str(uuid.uuid4()),
        analysis_id=request.analysis_id,
        status="draft",
        mandatory_fields_complete=False,
    )
    db.add(dataset)
    await db.commit()
    await db.refresh(dataset)

    return {
        "dataset_id": dataset.id,
        "analysis_id": dataset.analysis_id,
        "status": dataset.status,
    }


@router.get("/{dataset_id}")
async def get_dataset(
    dataset_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get a dataset with all documents, KPIs, and completeness status.
    """
    result = await db.execute(
        select(CompanyDataSet)
        .where(CompanyDataSet.id == dataset_id)
        .options(
            selectinload(CompanyDataSet.documents),
            selectinload(CompanyDataSet.kpis),
        )
    )
    dataset = result.scalar_one_or_none()

    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    # Compute missing required fields
    required_kpis = [k for k in dataset.kpis if k.is_required]
    missing_required = [
        {"kpi_name": k.kpi_name, "kpi_unit": k.kpi_unit}
        for k in required_kpis
        if not k.kpi_value or not k.is_confirmed
    ]

    return {
        "dataset_id": dataset.id,
        "analysis_id": dataset.analysis_id,
        "status": dataset.status,
        "mandatory_fields_complete": dataset.mandatory_fields_complete,
        "confirmed_at": dataset.confirmed_at.isoformat() if dataset.confirmed_at else None,
        "documents": [
            {
                "id": doc.id,
                "filename": doc.filename,
                "file_type": doc.file_type,
                "extraction_status": doc.extraction_status,
                "embedding_status": doc.embedding_status,
                "created_at": doc.created_at.isoformat() if doc.created_at else None,
            }
            for doc in dataset.documents
        ],
        "kpis": [
            {
                "id": kpi.id,
                "kpi_name": kpi.kpi_name,
                "kpi_value": kpi.kpi_value,
                "kpi_unit": kpi.kpi_unit,
                "source": kpi.source,
                "is_confirmed": kpi.is_confirmed,
                "is_required": kpi.is_required,
            }
            for kpi in dataset.kpis
        ],
        "missing_required_fields": missing_required,
    }


@router.post("/{dataset_id}/confirm")
async def confirm_dataset(
    dataset_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Confirm a dataset, transitioning it from draft → confirmed.

    Checks that all mandatory KPIs are provided and confirmed.
    Once confirmed, the dataset is ready for analysis to begin.
    """
    result = await db.execute(
        select(CompanyDataSet)
        .where(CompanyDataSet.id == dataset_id)
        .options(selectinload(CompanyDataSet.kpis))
    )
    dataset = result.scalar_one_or_none()

    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if dataset.status != "draft":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot confirm dataset in '{dataset.status}' status. Only 'draft' datasets can be confirmed.",
        )

    # Check mandatory fields
    required_kpis = [k for k in dataset.kpis if k.is_required]
    missing = [k.kpi_name for k in required_kpis if not k.kpi_value or not k.is_confirmed]

    if missing:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "missing_required_data",
                "missing_fields": missing,
                "message": "All required KPIs must have values and be confirmed before the dataset can be confirmed.",
            },
        )

    dataset.status = "confirmed"
    dataset.mandatory_fields_complete = True
    dataset.confirmed_at = datetime.now(timezone.utc)
    await db.commit()

    return {
        "dataset_id": dataset.id,
        "status": "confirmed",
        "confirmed_at": dataset.confirmed_at.isoformat(),
    }


# ============================================================================
# Document Uploads
# ============================================================================

@router.post("/{dataset_id}/documents")
async def upload_company_document(
    dataset_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a company document (PDF, CSV, Excel, or text) to the dataset.

    The document is processed, embedded into the per-analysis CoKB collection,
    and any extractable KPIs are auto-populated.
    """
    # Verify dataset exists and is in draft
    result = await db.execute(
        select(CompanyDataSet).where(CompanyDataSet.id == dataset_id)
    )
    dataset = result.scalar_one_or_none()

    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if dataset.status == "locked":
        raise HTTPException(
            status_code=400,
            detail="Dataset is locked. No changes allowed after analysis has started.",
        )

    # Validate file extension
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in settings.COMPANY_ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '.{ext}'. Allowed: {settings.COMPANY_ALLOWED_EXTENSIONS}",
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
    kb_service = KnowledgeBaseService()
    content_hash = kb_service.compute_content_hash(content_bytes)

    # Map extension to file_type
    file_type_map = {"pdf": "pdf", "csv": "csv", "xlsx": "xlsx", "txt": "text"}
    file_type = file_type_map.get(ext, "text")

    # Create document record
    doc_id = str(uuid.uuid4())
    doc = CompanyDocument(
        id=doc_id,
        dataset_id=dataset_id,
        filename=file.filename,
        file_type=file_type,
        extraction_status="pending",
        content_hash=content_hash,
        embedding_status="pending",
    )
    db.add(doc)

    try:
        raw_text = ""
        pages = []
        extracted_kpis = []

        if file_type == "pdf":
            # PDF processing
            pdf_processor = PDFProcessor()
            metadata, pages = await pdf_processor.process_pdf(
                pdf_bytes=content_bytes,
                filename=file.filename,
                extract_tables=True,
                extract_business_meta=True,
            )
            raw_text = "\n\n".join(page.text for page in pages)
            doc.page_count = metadata.page_count
            doc.extracted_data = {
                "company_name": metadata.company_name,
                "industry": metadata.industry,
                "document_type": metadata.document_type,
            }

        elif file_type in ("csv", "xlsx"):
            # Tabular processing
            tabular = TabularProcessor()
            if file_type == "csv":
                parsed = tabular.parse_csv(content_bytes, file.filename)
            else:
                parsed = tabular.parse_excel(content_bytes, file.filename)

            if parsed.get("error"):
                doc.extraction_status = "failed"
                doc.extracted_data = {"error": parsed["error"]}
            else:
                raw_text = parsed.get("raw_text", "")
                doc.extracted_data = {
                    "headers": parsed.get("headers", []),
                    "row_count": parsed.get("row_count", 0),
                }

                # Auto-extract KPIs from tabular data
                extracted_kpis = tabular.extract_kpis(parsed)

        elif file_type == "text":
            # Plain text
            raw_text = content_bytes.decode("utf-8", errors="replace")

        doc.raw_content = raw_text
        doc.extraction_status = "completed"

        # Auto-populate extracted KPIs
        for kpi_data in extracted_kpis:
            kpi = CompanyKPI(
                id=str(uuid.uuid4()),
                dataset_id=dataset_id,
                kpi_name=kpi_data["kpi_name"],
                kpi_value=kpi_data["kpi_value"],
                kpi_unit=kpi_data.get("kpi_unit", ""),
                source="extracted",
                source_document_id=doc_id,
                is_confirmed=False,  # User must confirm extracted values
                is_required=False,
            )
            db.add(kpi)

        await db.commit()
        await db.refresh(doc)

        # Embed into CoKB Qdrant collection
        chunks_embedded = 0
        if raw_text and settings.ENABLE_RAG and dataset.analysis_id:
            try:
                if file_type in ("csv", "xlsx"):
                    # Generate sentences for tabular data
                    tabular = TabularProcessor()
                    parsed = tabular.parse_csv(content_bytes, file.filename) if file_type == "csv" else tabular.parse_excel(content_bytes, file.filename)
                    sentences = tabular.generate_embedding_sentences(parsed)
                    if sentences:
                        chunks_embedded = await kb_service.ingest_kpi_sentences(
                            analysis_id=dataset.analysis_id,
                            document_id=doc_id,
                            sentences=sentences,
                            metadata={"filename": file.filename, "data_type": file_type},
                        )
                else:
                    # PDF / text: use standard chunking
                    from app.services.pdf_processor import PageContent

                    if not pages:
                        pages = [PageContent(page_num=1, text=raw_text)]

                    chunks_embedded = await kb_service.ingest_company_document(
                        analysis_id=dataset.analysis_id,
                        document_id=doc_id,
                        text=raw_text,
                        pages=pages,
                        metadata={"filename": file.filename, "data_type": file_type},
                    )

                doc.embedding_status = "completed"
                doc.embedded_at = datetime.now(timezone.utc)
            except Exception as e:
                logger.error(f"Error embedding company document: {e}")
                doc.embedding_status = "failed"

            await db.commit()

        return {
            "document_id": doc.id,
            "filename": doc.filename,
            "file_type": doc.file_type,
            "extraction_status": doc.extraction_status,
            "embedding": {
                "status": doc.embedding_status,
                "chunks_embedded": chunks_embedded,
            },
            "extracted_kpis": [
                {"kpi_name": k["kpi_name"], "kpi_value": k["kpi_value"], "kpi_unit": k.get("kpi_unit", "")}
                for k in extracted_kpis
            ],
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Company document processing failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


# ============================================================================
# KPI Management
# ============================================================================

@router.post("/{dataset_id}/kpis")
async def submit_kpis(
    dataset_id: str,
    request: KPIBatchRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Submit or update KPIs for the dataset.

    If a KPI with the same name already exists, it is updated.
    Otherwise, a new KPI is created.
    """
    result = await db.execute(
        select(CompanyDataSet)
        .where(CompanyDataSet.id == dataset_id)
        .options(selectinload(CompanyDataSet.kpis))
    )
    dataset = result.scalar_one_or_none()

    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    if dataset.status == "locked":
        raise HTTPException(status_code=400, detail="Dataset is locked.")

    existing_kpis = {k.kpi_name: k for k in dataset.kpis}
    created = []
    updated = []

    for kpi_input in request.kpis:
        if kpi_input.kpi_name in existing_kpis:
            # Update existing
            existing = existing_kpis[kpi_input.kpi_name]
            if kpi_input.kpi_value is not None:
                existing.kpi_value = kpi_input.kpi_value
            if kpi_input.kpi_unit is not None:
                existing.kpi_unit = kpi_input.kpi_unit
            existing.is_required = kpi_input.is_required
            existing.source = "user_input"
            existing.is_confirmed = True  # User-provided values are auto-confirmed
            existing.updated_at = datetime.now(timezone.utc)
            updated.append(existing.kpi_name)
        else:
            # Create new
            kpi = CompanyKPI(
                id=str(uuid.uuid4()),
                dataset_id=dataset_id,
                kpi_name=kpi_input.kpi_name,
                kpi_value=kpi_input.kpi_value,
                kpi_unit=kpi_input.kpi_unit,
                source="user_input",
                is_confirmed=True,  # User-provided values are auto-confirmed
                is_required=kpi_input.is_required,
            )
            db.add(kpi)
            created.append(kpi_input.kpi_name)

    # Recompute mandatory_fields_complete
    await db.flush()
    await db.refresh(dataset, ["kpis"])
    required_kpis = [k for k in dataset.kpis if k.is_required]
    all_complete = all(k.kpi_value and k.is_confirmed for k in required_kpis)
    dataset.mandatory_fields_complete = all_complete

    await db.commit()

    return {
        "dataset_id": dataset_id,
        "created": created,
        "updated": updated,
        "mandatory_fields_complete": dataset.mandatory_fields_complete,
    }


@router.put("/{dataset_id}/kpis/{kpi_id}")
async def update_kpi(
    dataset_id: str,
    kpi_id: str,
    request: KPIUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Edit a single KPI value. Used to correct extracted values before confirmation.
    """
    result = await db.execute(
        select(CompanyKPI).where(
            CompanyKPI.id == kpi_id,
            CompanyKPI.dataset_id == dataset_id,
        )
    )
    kpi = result.scalar_one_or_none()

    if not kpi:
        raise HTTPException(status_code=404, detail="KPI not found in this dataset")

    # Check dataset is not locked
    ds_result = await db.execute(
        select(CompanyDataSet).where(CompanyDataSet.id == dataset_id)
    )
    dataset = ds_result.scalar_one_or_none()
    if dataset and dataset.status == "locked":
        raise HTTPException(status_code=400, detail="Dataset is locked.")

    if request.kpi_value is not None:
        kpi.kpi_value = request.kpi_value
    if request.kpi_unit is not None:
        kpi.kpi_unit = request.kpi_unit
    kpi.is_confirmed = request.is_confirmed
    kpi.source = "user_input"
    kpi.updated_at = datetime.now(timezone.utc)

    # Recompute mandatory_fields_complete
    if dataset:
        ds_result2 = await db.execute(
            select(CompanyDataSet)
            .where(CompanyDataSet.id == dataset_id)
            .options(selectinload(CompanyDataSet.kpis))
        )
        dataset = ds_result2.scalar_one_or_none()
        if dataset:
            required_kpis = [k for k in dataset.kpis if k.is_required]
            dataset.mandatory_fields_complete = all(
                k.kpi_value and k.is_confirmed for k in required_kpis
            )

    await db.commit()

    return {
        "kpi_id": kpi.id,
        "kpi_name": kpi.kpi_name,
        "kpi_value": kpi.kpi_value,
        "kpi_unit": kpi.kpi_unit,
        "is_confirmed": kpi.is_confirmed,
        "source": kpi.source,
    }
