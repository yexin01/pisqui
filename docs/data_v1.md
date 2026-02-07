# Database & Dual Knowledge Base Architecture — Implementation Tracker

## Current State Summary

The existing system has:
- A single Document model with no distinction between consulting and company documents
- One Qdrant collection (pisqui_documents) for all embeddings
- No per-analysis isolation of company data
- No KB access logging or audit trail
- No support for CSV/Excel/structured KPIs
- No mandatory-field blocking before analysis

---

## Phase 1: Foundation (Database + Vector Separation)

**Goal:** Establish the dual-KB data layer without changing agent behavior.

### 1.1 New SQLAlchemy Models
- [x] `consulting_documents` — CKB documents (internal, static)
- [x] `company_data_sets` — Scopes company data to a single analysis
- [x] `company_documents` — Documents uploaded per analysis (PDF/CSV/Excel/text)
- [x] `company_kpis` — Structured KPI values per dataset
- [x] `kb_access_log` — Audit trail for all KB reads by agents
- [x] `report_claim_sources` — Maps report claims to source documents

### 1.2 Modify Existing Tables
- [x] Add `dataset_id` (FK → company_data_sets) to `analyses`
- [x] Add `ckb_documents_used` (JSON) to `analyses`
- [x] Add `missing_data_sections` (JSON) to `analyses`

### 1.3 Alembic Migration Support
- [x] Add Alembic to project dependencies
- [x] Initialize Alembic with async SQLAlchemy config
- [x] Create initial migration capturing existing schema + new tables

### 1.4 KnowledgeBaseService
- [x] Create `backend/app/services/kb_service.py`
- [x] Wrap existing RAGService internally
- [x] Manage two Qdrant collections (`pisqui_consulting_kb`, `pisqui_company_{analysis_id}`)
- [x] Expose `query_consulting_kb(query, agent_name, analysis_id)`
- [x] Expose `query_company_kb(query, agent_name, analysis_id)`
- [x] Expose `query_both(query, agent_name, analysis_id)`
- [x] Write to `kb_access_log` on every query

### 1.5 CKB Admin Endpoints
- [x] `POST /api/admin/consulting-kb/upload` — Upload PDF to CKB (with content_hash dedup)
- [x] `GET /api/admin/consulting-kb/` — List active CKB documents
- [x] `DELETE /api/admin/consulting-kb/{id}` — Soft-deactivate a CKB document

### 1.6 Company Data Endpoints
- [x] `POST /api/datasets/` — Create dataset for an analysis
- [x] `POST /api/datasets/{id}/documents` — Upload company document (PDF/CSV/Excel/text)
- [x] `POST /api/datasets/{id}/kpis` — Submit/update KPIs
- [x] `GET /api/datasets/{id}` — Get dataset with extracted data and completeness status
- [x] `PUT /api/datasets/{id}/kpis/{kpi_id}` — Edit extracted KPI value
- [x] `POST /api/datasets/{id}/confirm` — Confirm dataset (draft → confirmed)

### 1.7 CSV/Excel Processing
- [x] Create `backend/app/services/tabular_processor.py`
- [x] CSV/Excel parsing via pandas
- [x] Extract column headers and rows
- [x] Generate natural-language sentences for embedding

### 1.8 Config Updates
- [x] Add CKB collection name setting
- [x] Add CoKB retention period setting
- [x] Add allowed file extensions for company uploads (pdf, csv, xlsx, txt)

### 1.9 Phase 1 Tests
- [ ] KnowledgeBaseService collection routing
- [ ] Access log writes
- [ ] Dataset status transitions (draft → confirmed → locked)
- [ ] Mandatory field completeness computation

**Phase 1 Milestone:** Two separate Qdrant collections exist. CKB documents can be uploaded and embedded. Company data can be uploaded per analysis. Access is logged. No agent changes yet.

---

## Phase 2: Agent Integration

**Goal:** Agents consume the dual-KB context and produce KB-tagged claims.

### 2.1 Orchestrator Updates
- [x] Update `_retrieve_rag_context` — replace single RAGService call with two KnowledgeBaseService calls (CKB + CoKB)
- [x] Pass `agent_name="orchestrator"` and `analysis_id` for logging
- [x] Update `_assemble_context` to produce separated format (CKB section / CoKB section / Research section)

### 2.2 Global System Preamble
- [x] Update agent base preamble to require `[DOCUMENT:CKB]` and `[DOCUMENT:CoKB]` tags
- [x] Instruct agents to reference specific source markers (`[CKB-1]`, `[CoKB-2]`)

### 2.3 Specialist Agent Prompts
- [x] Update focus overlay prompts for strategy, finance, gtm, risk to mention both KB types
- [x] No structural code changes needed — context format is backward-compatible

### 2.4 Reviewer Agent Updates
- [x] Pass `kb_access_log` entries as additional context
- [x] Tag each source with `kb_type` in `_combine_sources`
- [x] Write validation results to `report_claim_sources` table

### 2.5 Moderator Agent Updates
- [x] Receives KB-separated context
- [x] Receives Reviewer output with KB-typed validation details
- [x] Updated synthesis prompt: (a) never mix CKB/CoKB implicitly, (b) mark sections with insufficient external data

### 2.6 Mandatory Field Gate
- [x] Check `dataset.mandatory_fields_complete` in `POST /analysis/run`
- [x] Return HTTP 400 with structured error if false (missing_fields, affected_sections)

### 2.7 Phase 2 Tests
- [ ] Full pipeline run with both KBs populated
- [ ] Pipeline run with missing mandatory fields (expect 400)
- [ ] Verify `kb_access_log` entries are created
- [ ] Verify `report_claim_sources` entries match report claims

**Phase 2 Milestone:** Agents receive dual-KB context with clear separation. Claims are tagged by KB type. Access is logged. Mandatory fields are enforced.

---

## Phase 3: Validation, Traceability & Cleanup

**Goal:** Full traceability, CKB re-verification, missing-data annotations, and CoKB lifecycle management.

### 3.1 CKB Ground Truth Re-verification
- [x] After Moderator synthesis, extract all claims tagged `[DOCUMENT:CKB]`
- [x] Retrieve cited chunks from `pisqui_consulting_kb`
- [x] Re-validate using `ValidationService.validate_claim`
- [x] Downgrade unverifiable claims to `flagged` in `report_claim_sources`

### 3.2 Missing-Data Section Annotations
- [x] Scan report sections after pipeline completion
- [x] Inject annotation for sections with no external data support
- [x] Store in `analyses.missing_data_sections`

### 3.3 CoKB Lifecycle Management
- [x] Delete per-analysis Qdrant collection after retention period (default: 30 days)
- [x] Keep `company_documents` and `company_kpis` in PostgreSQL for audit
- [x] Add background cleanup task or management command

### 3.4 Report Schema Updates
- [x] Add `kb_provenance` field to `ReportContent` (list of {claim, kb_type, document_id, pages})
- [x] Add `missing_data_annotations` field
- [x] Add `ckb_verification_results` field

### 3.5 CitationService Updates
- [x] Expand `source_type` values: `document:ckb`, `document:cokb`, `web`, `research`
- [x] Update `_format_document_reference` to show KB type

### 3.6 PDF Generation Updates
- [x] Render KB-typed references (e.g., "Source: Consulting KB — 'Strategic Framework Guide', pp. 12-14")
- [x] Render missing-data annotations as styled callout boxes

### 3.7 Data Migration (Legacy)
- [x] Move existing `documents` rows to `company_documents`
- [x] Re-tag existing Qdrant points with `kb_type: "cokb"` via payload update

### 3.8 Phase 3 Tests
- [ ] Full pipeline with CKB + CoKB → verify report traceability
- [ ] CKB re-verification catches incorrect claim → verify downgrade
- [ ] Missing external data → verify section annotation
- [ ] Dataset lifecycle: create → upload → confirm → lock → analysis → cleanup

**Phase 3 Milestone:** Full traceability from claim to original document. CKB claims re-verified. Missing data explicitly surfaced. CoKB lifecycle managed. System is audit-ready.

---

## Files Affected Summary

| File | Change Type | Phase |
|------|------------|-------|
| `models.py` | New models + modify Analysis | 1 |
| New: `kb_service.py` | New service | 1 |
| New: `tabular_processor.py` | New service (CSV/Excel) | 1 |
| `rag_service.py` | Refactored into KnowledgeBaseService internals | 1 |
| `config.py` | New settings for CKB collection name, retention period | 1 |
| New: API routes for admin + datasets | New endpoints | 1 |
| `orchestrator.py` | Phase 1 context retrieval, Phase 3 re-verification | 2, 3 |
| Agent base preamble | Updated source tags | 2 |
| `reviewer.py` | KB-typed validation, access log input | 2 |
| `citation_service.py` | KB-typed citations | 3 |
| `schemas.py` | Report schema additions | 3 |
| `pdf_service.py` | KB-typed references rendering | 3 |

## Design Decisions

- **Separate Qdrant collections** (not payload filtering) — physical isolation prevents accidental cross-contamination
- **Per-analysis CoKB collections** — enforces isolation by default, simplifies cleanup
- **No versioning on CKB** — PRD says not required; content_hash + soft-delete suffices
- **KPIs as explicit rows** — enables per-field editing, confirmation, and required/optional marking
- **Access log as separate table** — supports cross-analysis audit queries
