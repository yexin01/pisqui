"""
Database models for the PISQUI AI Consulting Platform.
Stores documents, extracted data, analysis reports, citations, research findings,
and dual knowledge base structures (Consulting KB + Company KB).
"""
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Text, JSON, Integer, Boolean, ForeignKey, Float, Index
from sqlalchemy.orm import relationship
from app.database import Base
import uuid


def generate_uuid() -> str:
    """Generate a UUID string."""
    return str(uuid.uuid4())


def _utc_now():
    """Return current UTC time (timezone-aware)."""
    return datetime.now(timezone.utc)


class Document(Base):
    """
    Stores uploaded documents and their extracted data.
    Enhanced with metadata, embeddings, and confidence tracking.
    """
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    filename = Column(String(255), nullable=True)  # Original filename for PDFs
    source_type = Column(String(20), nullable=False)  # 'pdf' or 'text'
    raw_content = Column(Text, nullable=True)  # Raw text content
    extracted_data = Column(JSON, nullable=True)  # Structured JSON data
    extraction_status = Column(String(20), default="pending")  # pending, completed, failed
    created_at = Column(DateTime, default=_utc_now)

    # NEW: Enhanced metadata
    metadata_extracted = Column(JSON, nullable=True)  # Business metadata (company, industry, etc.)
    page_count = Column(Integer, nullable=True)

    # NEW: Embedding tracking
    embedding_status = Column(String(20), default="pending")  # pending, completed, failed
    embedded_at = Column(DateTime, nullable=True)

    # Relationships
    analyses = relationship("Analysis", back_populates="document")
    embeddings = relationship("DocumentEmbedding", back_populates="document", cascade="all, delete-orphan")
    citations = relationship("SourceCitation", back_populates="document", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Document {self.id[:8]}... ({self.source_type})>"


class Analysis(Base):
    """
    Stores completed analyses with their inputs and outputs.
    Enhanced with RAG tracking, research flags, and confidence scores.
    """
    __tablename__ = "analyses"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=True)
    analysis_type = Column(String(100), nullable=False, index=True)
    inputs = Column(JSON, nullable=False)  # Structured inputs (from extraction or form)
    report = Column(JSON, nullable=True)  # Generated report content
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    created_at = Column(DateTime, default=_utc_now)
    completed_at = Column(DateTime, nullable=True)

    # Real-time progress tracking
    current_stage = Column(String(50), nullable=True)  # Current pipeline stage key
    stage_detail = Column(JSON, nullable=True)  # Array of stage objects with status/timing

    # Enhanced analysis tracking
    rag_context_used = Column(Boolean, default=False)
    research_conducted = Column(Boolean, default=False)
    reviewer_score = Column(Float, nullable=True)  # Overall confidence from Reviewer
    citation_count = Column(Integer, default=0)

    # Dual KB tracking (Phase 1)
    dataset_id = Column(String(36), ForeignKey("company_data_sets.id"), nullable=True)
    ckb_documents_used = Column(JSON, nullable=True)  # List of CKB document IDs used
    missing_data_sections = Column(JSON, nullable=True)  # Sections marked incomplete

    # Relationships
    document = relationship("Document", back_populates="analyses")
    dataset = relationship(
        "CompanyDataSet",
        primaryjoin="Analysis.dataset_id == CompanyDataSet.id",
        foreign_keys="[Analysis.dataset_id]",
    )
    citations = relationship("SourceCitation", back_populates="analysis", cascade="all, delete-orphan")
    research_findings = relationship("ResearchFinding", back_populates="analysis", cascade="all, delete-orphan")
    kb_access_logs = relationship("KBAccessLog", back_populates="analysis", cascade="all, delete-orphan")
    claim_sources = relationship("ReportClaimSource", back_populates="analysis", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Analysis {self.id[:8]}... ({self.analysis_type})>"


class DocumentEmbedding(Base):
    """
    Stores document chunks and their metadata.
    Mirrors what's in Qdrant for database tracking.
    """
    __tablename__ = "document_embeddings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False)
    chunk_id = Column(Integer, nullable=False)  # Sequential chunk number

    # Chunk content
    text = Column(Text, nullable=False)
    tokens = Column(Integer, nullable=False)
    page_numbers = Column(JSON, nullable=True)  # List of page numbers

    # Metadata
    created_at = Column(DateTime, default=_utc_now)

    # Relationship
    document = relationship("Document", back_populates="embeddings")

    def __repr__(self):
        return f"<DocumentEmbedding {self.id[:8]}... chunk {self.chunk_id}>"


class SourceCitation(Base):
    """
    Tracks sources cited in analysis reports.
    Links claims to their supporting sources.
    """
    __tablename__ = "source_citations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    analysis_id = Column(String(36), ForeignKey("analyses.id"), nullable=False)

    # Source identification
    source_type = Column(String(20), nullable=False)  # 'document', 'web', 'research'
    source_url = Column(String(500), nullable=True)  # For web sources
    source_title = Column(String(255), nullable=True)
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=True)
    page_numbers = Column(JSON, nullable=True)  # List of page numbers

    # Source metadata
    published_date = Column(String(50), nullable=True)
    author = Column(String(255), nullable=True)
    credibility_score = Column(Float, default=0.0)

    # Usage tracking
    cited_in_section = Column(String(100), nullable=True)  # Which report section
    claim_text = Column(Text, nullable=True)  # The claim this supports
    citation_number = Column(Integer, nullable=True)  # [1], [2], etc.

    created_at = Column(DateTime, default=_utc_now)

    # Relationships
    analysis = relationship("Analysis", back_populates="citations")
    document = relationship("Document", back_populates="citations")

    def __repr__(self):
        return f"<SourceCitation [{self.citation_number}] {self.source_type}>"


class ResearchFinding(Base):
    """
    Stores web research findings.
    Tracks queries, sources, and extracted information.
    """
    __tablename__ = "research_findings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    analysis_id = Column(String(36), ForeignKey("analyses.id"), nullable=False)

    # Research metadata
    query = Column(String(500), nullable=False)
    source_url = Column(String(500), nullable=False)
    source_title = Column(String(255), nullable=True)
    published_date = Column(String(50), nullable=True)

    # Content
    excerpt = Column(Text, nullable=True)
    extracted_data = Column(JSON, nullable=True)

    # Quality metrics
    credibility_score = Column(Float, default=0.0)
    relevance_score = Column(Float, default=0.0)

    created_at = Column(DateTime, default=_utc_now)

    # Relationship
    analysis = relationship("Analysis", back_populates="research_findings")

    def __repr__(self):
        return f"<ResearchFinding {self.id[:8]}... for query: {self.query[:30]}...>"


# ============================================================================
# Dual Knowledge Base Models (Phase 1)
# ============================================================================


class ConsultingDocument(Base):
    """
    Consulting Knowledge Base (CKB) documents.
    Internal to Pisqui, static, treated as hard sources of truth.
    Content must never be mixed implicitly with company data.
    """
    __tablename__ = "consulting_documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    filename = Column(String(255), nullable=False)
    title = Column(String(500), nullable=True)
    raw_content = Column(Text, nullable=True)
    extracted_metadata = Column(JSON, nullable=True)  # Author, date, topic, framework tags
    page_count = Column(Integer, nullable=True)
    content_hash = Column(String(64), nullable=False, unique=True)  # SHA-256 dedup
    embedding_status = Column(String(20), default="pending")  # pending / completed / failed
    embedded_at = Column(DateTime, nullable=True)
    uploaded_by = Column(String(100), nullable=True)  # Admin identifier (future auth)
    created_at = Column(DateTime, default=_utc_now)
    is_active = Column(Boolean, default=True)  # Soft-delete flag

    def __repr__(self):
        return f"<ConsultingDocument {self.id[:8]}... '{self.filename}'>"


class CompanyDataSet(Base):
    """
    Scopes all company-provided data to a single analysis.
    Status transitions: draft → confirmed → locked (once pipeline starts).
    No updates allowed after locked.
    """
    __tablename__ = "company_data_sets"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    analysis_id = Column(String(36), ForeignKey("analyses.id"), nullable=True)
    status = Column(String(20), default="draft")  # draft / confirmed / locked
    mandatory_fields_complete = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utc_now)
    confirmed_at = Column(DateTime, nullable=True)

    # Relationships
    analysis = relationship(
        "Analysis",
        uselist=False,
        primaryjoin="CompanyDataSet.analysis_id == Analysis.id",
        foreign_keys="[CompanyDataSet.analysis_id]",
    )
    documents = relationship("CompanyDocument", back_populates="dataset", cascade="all, delete-orphan")
    kpis = relationship("CompanyKPI", back_populates="dataset", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<CompanyDataSet {self.id[:8]}... status={self.status}>"


class CompanyDocument(Base):
    """
    Documents uploaded per analysis as part of the Company Knowledge Base (CoKB).
    Supports PDF, CSV, Excel, and free text.
    """
    __tablename__ = "company_documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    dataset_id = Column(String(36), ForeignKey("company_data_sets.id"), nullable=False)
    filename = Column(String(255), nullable=True)
    file_type = Column(String(20), nullable=False)  # pdf / csv / xlsx / text
    raw_content = Column(Text, nullable=True)  # Full extracted text (or CSV as text)
    extracted_data = Column(JSON, nullable=True)  # Structured fields extracted
    extraction_status = Column(String(20), default="pending")  # pending / completed / failed
    page_count = Column(Integer, nullable=True)  # Null for non-PDF
    content_hash = Column(String(64), nullable=True)
    embedding_status = Column(String(20), default="pending")
    embedded_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_utc_now)

    # Relationships
    dataset = relationship("CompanyDataSet", back_populates="documents")
    kpis = relationship("CompanyKPI", back_populates="source_document")

    def __repr__(self):
        return f"<CompanyDocument {self.id[:8]}... ({self.file_type})>"


class CompanyKPI(Base):
    """
    Structured KPI values per dataset.
    Individually editable, confirmable, and marked as required/optional.
    """
    __tablename__ = "company_kpis"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    dataset_id = Column(String(36), ForeignKey("company_data_sets.id"), nullable=False)
    kpi_name = Column(String(100), nullable=False)  # e.g. revenue, cac, churn_rate
    kpi_value = Column(String(500), nullable=True)  # String for ranges, currencies, units
    kpi_unit = Column(String(50), nullable=True)  # EUR, %, months, etc.
    source = Column(String(20), default="user_input")  # user_input / extracted / computed
    source_document_id = Column(String(36), ForeignKey("company_documents.id"), nullable=True)
    is_confirmed = Column(Boolean, default=False)
    is_required = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utc_now)
    updated_at = Column(DateTime, default=_utc_now, onupdate=_utc_now)

    # Relationships
    dataset = relationship("CompanyDataSet", back_populates="kpis")
    source_document = relationship("CompanyDocument", back_populates="kpis")

    __table_args__ = (
        Index("ix_company_kpis_dataset_name", "dataset_id", "kpi_name"),
    )

    def __repr__(self):
        return f"<CompanyKPI {self.kpi_name}={self.kpi_value} ({self.source})>"


class KBAccessLog(Base):
    """
    Audit trail for all knowledge base reads by agents.
    Every KB query is logged with agent name, KB type, and results.
    """
    __tablename__ = "kb_access_log"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    analysis_id = Column(String(36), ForeignKey("analyses.id"), nullable=False)
    agent_name = Column(String(50), nullable=False)
    kb_type = Column(String(10), nullable=False)  # ckb / cokb
    document_id = Column(String(36), nullable=True)  # FK to consulting_ or company_documents
    chunk_ids = Column(JSON, nullable=True)  # List of chunk IDs retrieved
    query_text = Column(Text, nullable=True)
    result_count = Column(Integer, default=0)
    timestamp = Column(DateTime, default=_utc_now)

    # Relationships
    analysis = relationship("Analysis", back_populates="kb_access_logs")

    __table_args__ = (
        Index("ix_kb_access_log_analysis", "analysis_id"),
        Index("ix_kb_access_log_kb_type", "kb_type"),
    )

    def __repr__(self):
        return f"<KBAccessLog {self.agent_name} → {self.kb_type} ({self.result_count} results)>"


class ReportClaimSource(Base):
    """
    Maps each report claim to its source document(s).
    Provides full traceability: claim → chunk(s) → document → KB type.
    """
    __tablename__ = "report_claim_sources"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    analysis_id = Column(String(36), ForeignKey("analyses.id"), nullable=False)
    claim_text = Column(Text, nullable=False)
    claim_section = Column(String(100), nullable=True)  # Report section containing the claim
    kb_type = Column(String(10), nullable=False)  # ckb / cokb / inference / research
    document_id = Column(String(36), nullable=True)  # Points to original document (not chunk)
    chunk_ids = Column(JSON, nullable=True)  # Which chunks supported this claim
    page_numbers = Column(JSON, nullable=True)  # Specific pages
    confidence_score = Column(Float, nullable=True)
    validation_status = Column(String(20), default="pending")  # verified / flagged / unsupported
    created_at = Column(DateTime, default=_utc_now)

    # Relationships
    analysis = relationship("Analysis", back_populates="claim_sources")

    __table_args__ = (
        Index("ix_report_claim_sources_analysis", "analysis_id"),
    )

    def __repr__(self):
        return f"<ReportClaimSource [{self.validation_status}] {self.kb_type}: {self.claim_text[:40]}...>"
