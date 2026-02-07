"""Add dual knowledge base tables (CKB + CoKB)

Revision ID: 001_dual_kb
Revises: None
Create Date: 2026-02-06
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001_dual_kb"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- consulting_documents ---
    op.create_table(
        "consulting_documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("title", sa.String(500), nullable=True),
        sa.Column("raw_content", sa.Text, nullable=True),
        sa.Column("extracted_metadata", sa.JSON, nullable=True),
        sa.Column("page_count", sa.Integer, nullable=True),
        sa.Column("content_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("embedding_status", sa.String(20), server_default="pending"),
        sa.Column("embedded_at", sa.DateTime, nullable=True),
        sa.Column("uploaded_by", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=True),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("1")),
    )

    # --- company_data_sets ---
    op.create_table(
        "company_data_sets",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "analysis_id",
            sa.String(36),
            sa.ForeignKey("analyses.id"),
            nullable=True,
        ),
        sa.Column("status", sa.String(20), server_default="draft"),
        sa.Column("mandatory_fields_complete", sa.Boolean, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime, nullable=True),
        sa.Column("confirmed_at", sa.DateTime, nullable=True),
    )

    # --- company_documents ---
    op.create_table(
        "company_documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "dataset_id",
            sa.String(36),
            sa.ForeignKey("company_data_sets.id"),
            nullable=False,
        ),
        sa.Column("filename", sa.String(255), nullable=True),
        sa.Column("file_type", sa.String(20), nullable=False),
        sa.Column("raw_content", sa.Text, nullable=True),
        sa.Column("extracted_data", sa.JSON, nullable=True),
        sa.Column("extraction_status", sa.String(20), server_default="pending"),
        sa.Column("page_count", sa.Integer, nullable=True),
        sa.Column("content_hash", sa.String(64), nullable=True),
        sa.Column("embedding_status", sa.String(20), server_default="pending"),
        sa.Column("embedded_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=True),
    )

    # --- company_kpis ---
    op.create_table(
        "company_kpis",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "dataset_id",
            sa.String(36),
            sa.ForeignKey("company_data_sets.id"),
            nullable=False,
        ),
        sa.Column("kpi_name", sa.String(100), nullable=False),
        sa.Column("kpi_value", sa.String(500), nullable=True),
        sa.Column("kpi_unit", sa.String(50), nullable=True),
        sa.Column("source", sa.String(20), server_default="user_input"),
        sa.Column(
            "source_document_id",
            sa.String(36),
            sa.ForeignKey("company_documents.id"),
            nullable=True,
        ),
        sa.Column("is_confirmed", sa.Boolean, server_default=sa.text("0")),
        sa.Column("is_required", sa.Boolean, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime, nullable=True),
        sa.Column("updated_at", sa.DateTime, nullable=True),
    )
    op.create_index(
        "ix_company_kpis_dataset_name", "company_kpis", ["dataset_id", "kpi_name"]
    )

    # --- kb_access_log ---
    op.create_table(
        "kb_access_log",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "analysis_id",
            sa.String(36),
            sa.ForeignKey("analyses.id"),
            nullable=False,
        ),
        sa.Column("agent_name", sa.String(50), nullable=False),
        sa.Column("kb_type", sa.String(10), nullable=False),
        sa.Column("document_id", sa.String(36), nullable=True),
        sa.Column("chunk_ids", sa.JSON, nullable=True),
        sa.Column("query_text", sa.Text, nullable=True),
        sa.Column("result_count", sa.Integer, server_default="0"),
        sa.Column("timestamp", sa.DateTime, nullable=True),
    )
    op.create_index("ix_kb_access_log_analysis", "kb_access_log", ["analysis_id"])
    op.create_index("ix_kb_access_log_kb_type", "kb_access_log", ["kb_type"])

    # --- report_claim_sources ---
    op.create_table(
        "report_claim_sources",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "analysis_id",
            sa.String(36),
            sa.ForeignKey("analyses.id"),
            nullable=False,
        ),
        sa.Column("claim_text", sa.Text, nullable=False),
        sa.Column("claim_section", sa.String(100), nullable=True),
        sa.Column("kb_type", sa.String(10), nullable=False),
        sa.Column("document_id", sa.String(36), nullable=True),
        sa.Column("chunk_ids", sa.JSON, nullable=True),
        sa.Column("page_numbers", sa.JSON, nullable=True),
        sa.Column("confidence_score", sa.Float, nullable=True),
        sa.Column("validation_status", sa.String(20), server_default="pending"),
        sa.Column("created_at", sa.DateTime, nullable=True),
    )
    op.create_index(
        "ix_report_claim_sources_analysis", "report_claim_sources", ["analysis_id"]
    )

    # --- Add new columns to existing analyses table ---
    op.add_column(
        "analyses",
        sa.Column(
            "dataset_id",
            sa.String(36),
            sa.ForeignKey("company_data_sets.id"),
            nullable=True,
        ),
    )
    op.add_column(
        "analyses",
        sa.Column("ckb_documents_used", sa.JSON, nullable=True),
    )
    op.add_column(
        "analyses",
        sa.Column("missing_data_sections", sa.JSON, nullable=True),
    )


def downgrade() -> None:
    # Remove columns from analyses
    op.drop_column("analyses", "missing_data_sections")
    op.drop_column("analyses", "ckb_documents_used")
    op.drop_column("analyses", "dataset_id")

    # Drop new tables in reverse dependency order
    op.drop_table("report_claim_sources")
    op.drop_table("kb_access_log")
    op.drop_table("company_kpis")
    op.drop_table("company_documents")
    op.drop_table("company_data_sets")
    op.drop_table("consulting_documents")
