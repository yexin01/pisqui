Pisqui — Technical Product Requirements Document (Technical PRD)

Version: v2.0
Supersedes: Technical PRD v1.0
Audience: Engineering, AI Platform, Infrastructure
Scope: System design from local development to production deployment
Quality Target: Deterministic, auditable, consulting-grade AI system

---

Implementation Status Legend

- [IMPLEMENTED] — Verified in the current codebase
- [PLANNED] — Designed but not yet implemented
- [DEFERRED] — Acknowledged gap; no immediate timeline

---

1. Technical Objectives

The Pisqui platform must technically support the delivery of consulting-grade strategic reports through a multi-agent AI system with strict guarantees on:

- Traceability — every claim tagged to its source type
- Validation — every claim checked against available evidence
- Determinism — low temperature, structured JSON output, fixed pipeline
- Auditability — pipeline trace, citation tracking, confidence scoring
- Long-term maintainability — LLM-agnostic abstractions, centralized prompts

The system must be resilient to changes in:
- LLM providers (abstracted via OpenAI-compatible API)
- Agent logic (modular agent classes with shared contract)
- Analysis types (coordinated addition across schemas, prompts, gating)

---

2. System Architecture Overview [IMPLEMENTED]

2.1 Architecture Style

- Client-server monorepo
- Clear separation of concerns: frontend (UI) / backend (API + business logic + agents)
- Stateless backend API with async background task execution
- No shared runtime code between frontend and backend

```
Frontend (React SPA)
   | HTTP (JSON)
   v
Backend API Layer (FastAPI routers)
   |
   v
Service Layer (business logic, document processing, RAG, research)
   |
   v
Agent Runtime (orchestrator -> agents -> LLM)
   |
   v
Validation & Persistence (reviewer, citation service, database)
```

2.2 Async Processing Model [IMPLEMENTED]

Analysis execution uses FastAPI BackgroundTasks to avoid Vercel's 60-second serverless timeout.

Background task lifecycle:
1. API handler creates Analysis record (status: "processing"), returns immediately
2. Background task creates independent async engine and session
3. Background task executes full 3-phase pipeline
4. On success: updates Analysis with report JSON, status "completed", metadata
5. On failure: updates Analysis with status "failed", logs full traceback
6. Background task disposes of engine connection on completion

This design ensures the HTTP request returns within seconds while processing runs 30-90 seconds.

---

3. Repository Structure (Canonical) [IMPLEMENTED]

```
pisqui/
├── frontend/                  # React 18 SPA (Vite 5, React Router 6)
│   └── src/
│       ├── pages/             # Route components (Landing, Dashboard, AnalysisForm, ReportView, History)
│       ├── components/        # Reusable UI (Header, EditableDataForm, AnalysisIcon, animations)
│       ├── services/api.js    # All backend communication (10 fetch functions)
│       └── styles/            # CSS with design tokens
├── backend/
│   └── app/
│       ├── api/               # HTTP routing: analysis.py, documents.py, assistant.py
│       ├── services/          # Business logic: analysis, RAG, research, citation, validation, PDF, pipeline trace
│       ├── agents/            # Multi-agent system: base, orchestrator, 7 agents, prompts, few-shots
│       ├── models.py          # SQLAlchemy ORM (5 models)
│       ├── schemas.py         # Pydantic schemas (6 input types + ReportContent + API responses)
│       ├── database.py        # Async DB engine, session factory, init
│       └── config.py          # Environment loading, feature flags, model routing
├── docker-compose.yml         # Local dev: Qdrant + backend + frontend
├── vercel.json                # Production deployment routing
└── deploy-to-vercel.sh        # Automated Vercel deployment script
```

This structure is frozen as baseline. Extensions must respect these boundaries.

---

4. Backend Technical Requirements

4.1 Framework & Runtime [IMPLEMENTED]

- Language: Python 3.11+
- Framework: FastAPI (async-first)
- Server: Uvicorn (ASGI)
- Concurrency: asyncio
- Background Tasks: FastAPI BackgroundTasks (non-blocking)

Blocking operations are forbidden on the request thread. All database operations, LLM calls, and vector database queries use async/await.

4.2 API Layer [IMPLEMENTED]

Responsibilities:
- Request validation via Pydantic schemas
- HTTP status code management (400, 404, 500)
- Async background task triggering for analysis execution
- Dual router structure for backward compatibility

Endpoints:

| Method | Path | Purpose |
|--------|------|---------|
| GET | /api/analysis-types | List 6 analysis types with input schemas |
| GET | /api/analyses | List recent analyses (default limit: 20) |
| POST | /analysis/run | Queue new analysis (returns analysis_id immediately) |
| GET | /analysis/{id} | Poll analysis status |
| GET | /analysis/{id}/report | Fetch completed report JSON |
| GET | /analysis/{id}/pdf | Download report as PDF |
| POST | /api/documents/upload | Upload PDF for extraction |
| POST | /api/documents/text | Submit text content |
| GET | /api/documents/{id} | Get document details |
| POST | /api/assistant/message | Chat with read-only assistant |

Backward-compatible aliases: POST /api/analyze, GET /api/reports/{id}, GET /api/reports/{id}/pdf.

[PLANNED] API versioning via /v1/ prefix.
[PLANNED] Rate limiting on public endpoints.
[PLANNED] Request correlation IDs for end-to-end tracing.

---

5. Data Layer

5.1 Database [IMPLEMENTED]

| Environment | Engine | Connection Config |
|-------------|--------|------------------|
| Development | SQLite (aiosqlite) | File-based, auto-initialized on startup, no pooling |
| Production | PostgreSQL (asyncpg) | pool_size=20, max_overflow=10, pool_pre_ping=True, pool_recycle=3600 |

Production startup validates that DATABASE_URL uses PostgreSQL (not SQLite). Fails fast with descriptive error.

Session management: async context manager with rollback on exception and close in finally block.

5.2 ORM [IMPLEMENTED]

- SQLAlchemy with async session support
- DeclarativeBase for all models
- No dynamic schema generation at runtime
- expire_on_commit=False to prevent lazy-loading issues in async context

[PLANNED] Version fields (version, updated_at) on all models for optimistic concurrency control.

5.3 Core Entities [IMPLEMENTED]

| Entity | Table | Key Columns | Audit Fields |
|--------|-------|-------------|-------------|
| Document | documents | id (UUID), filename, source_type, raw_content, extracted_data, extraction_status, embedding_status | created_at |
| Analysis | analyses | id (UUID), document_id (FK), analysis_type (indexed), inputs (JSON), report (JSON), status | created_at, completed_at |
| DocumentEmbedding | document_embeddings | id (UUID), document_id (FK), chunk_id, text, tokens, page_numbers | created_at |
| SourceCitation | source_citations | id (UUID), analysis_id (FK), source_type, source_url, credibility_score, claim_text, citation_number | created_at |
| ResearchFinding | research_findings | id (UUID), analysis_id (FK), query, source_url, excerpt, credibility_score, relevance_score | created_at |

Cascade deletes: DocumentEmbedding, SourceCitation, ResearchFinding are deleted with their parent.

[PLANNED] updated_at fields on all entities.
[PLANNED] Alembic migration framework for non-destructive schema evolution. Currently, schema changes require table recreation.

---

6. Report Model (Technical)

6.1 Report as a First-Class Object [IMPLEMENTED]

- Reports stored as structured JSON in Analysis.report column
- Schema enforced via Pydantic ReportContent model (schemas.py:222-347)
- Validated by Pydantic field validators at creation time

[PLANNED] Schema version field stored with each report to enable backward-compatible evolution.

6.2 Report Schema (ReportContent) [IMPLEMENTED]

Mandatory sections with validation rules:

| Field | Type | Constraint |
|-------|------|-----------|
| executive_decision_summary | str | len > 50 |
| recommended_option | str | len > 10 |
| recommendation_rationale | str | required |
| confidence_level | str | "High", "Medium", or "Low" |
| alternatives_considered | List[AlternativeOption] | len >= 2, each has pros + cons |
| key_assumptions | List[str] | len >= 3 |
| top_actions | List[ActionItem] | len == 3, each has action + owner + timeline + kpi |
| risks_mitigations | List[RiskMitigation] | len >= 1, each has risk + likelihood + impact + mitigation |

Enhanced metadata sections (default to empty, populated when data available):

| Field | Type | Purpose |
|-------|------|---------|
| references | List[SourceReference] | Citations with number, title, type, URL, credibility |
| section_confidence | List[ConfidenceIndicator] | Per-section confidence + source counts |
| key_assumptions_with_sources | List[EnhancedAssumption] | Assumptions with sourcing status and impact-if-wrong |
| flagged_claims | List[FlaggedClaim] | Failed-validation claims with reason and recommendation |
| pipeline_trace | Dict | Execution timing and metadata per pipeline step |
| rag_sources_used | int | Count of RAG chunks used |
| web_sources_used | int | Count of web research sources used |
| reviewer_confidence | str | Overall reviewer confidence level |

6.3 Report Validation [IMPLEMENTED]

The orchestrator validates the report after synthesis:

1. Check all mandatory sections present and meet minimum constraints
2. If validation fails, retry synthesis once with the same inputs
3. If second attempt fails, persist the report with available data

[PLANNED] Hard rejection gate: if critical sections are missing or reviewer confidence is "Low" with high unsupported claim rate, reject the report entirely and return a structured error to the user.

6.4 Claim-Level Traceability

Source tagging: [IMPLEMENTED]
- Every agent is instructed via the global preamble to tag claims as [USER DATA], [DOCUMENT], [RESEARCH], or [INFERENCE]
- Few-shot examples demonstrate consistent tag usage throughout findings and recommendations

Citation-level enforcement: [PLANNED]
- Currently, source tags are embedded in text but not linked to formal citation records at persistence time
- The CitationService exists and can generate references, but the connection from individual claims to specific citations is not yet enforced in the database

---

7. Multi-Agent System Architecture

7.1 Agent Runtime [IMPLEMENTED]

Agents are stateless and isolated.

Each agent:
- Receives immutable input context (analysis_type, inputs, enriched_context)
- Produces structured JSON output conforming to AgentOutput schema
- Has no memory across runs
- Has no access to other agents' outputs during Phase 2

AgentOutput schema:

| Field | Type | Description |
|-------|------|-------------|
| agent_name | str | Agent identifier (e.g., "Strategy Agent") |
| analysis_section | str | Section name (e.g., "Strategic Analysis") |
| findings | Dict[str, Any] | Structured findings (agent-defined schema) |
| recommendations | List[str] | Actionable recommendations |
| concerns | List[str] | Risks and concerns |
| confidence | str | "High", "Medium", or "Low" |

7.2 Base Agent Contract [IMPLEMENTED]

All agents must:
- Extend the BaseAgent abstract class
- Implement: name, role, system_prompt (properties), build_prompt (method)
- Accept the global system preamble as a prefix to their system prompt
- Enforce JSON-only output via response_format={"type": "json_object"}
- Use temperature 0.3 for all analysis calls
- Respect max_tokens=2000 per agent call (3000 for Moderator synthesis)
- Support retries via RetryMixin (exponential backoff on API errors)

No agent may:
- Call another agent directly
- Modify shared state
- Make decisions outside its defined scope ("out of lane" boundaries)

7.3 Prompt Engineering Architecture [IMPLEMENTED]

The prompt system has four layers, applied in order:

| Layer | Source File | Purpose | Applied To |
|-------|-----------|---------|-----------|
| 1. Global Preamble | base.py:19-38 | Universal quality rules: be decisive, cite basis, quantify, flag uncertainty, no hallucination, JSON-only, trade-offs, assumptions | All agents |
| 2. Agent System Prompt | {agent}.py | Professional identity, expertise area, in-lane/out-of-lane boundaries, required JSON output structure | Per agent |
| 3. Focus Overlay | prompt_templates.py | Analysis-type-specific focus areas and instructions | Per (analysis_type, agent) pair |
| 4. Few-Shot Example | few_shots.py | High-quality output example demonstrating source tags, quantification, and structure | Strategy, Finance, GTM agents |

Global preamble enforces 8 mandatory rules:
1. BE DECISIVE — no "it depends" without follow-up recommendation
2. CITE YOUR BASIS — every claim tagged [USER DATA], [DOCUMENT], [RESEARCH], or [INFERENCE]
3. QUANTIFY — replace vague words with numbers, ranges, or estimates
4. FLAG UNCERTAINTY — LOW CONFIDENCE: [reason] for claims below Medium
5. NO HALLUCINATION — "Insufficient data to assess [topic]" when data lacking
6. STRUCTURE — valid JSON only, no markdown
7. TRADE-OFFS — every recommendation includes at least one downside
8. ASSUMPTIONS — list every assumption, including obvious ones

7.4 Agent Roles [IMPLEMENTED]

| Agent | Class | System Prompt Identity | Key "In Lane" Focus | Key "Out of Lane" Exclusions |
|-------|-------|----------------------|---------------------|------------------------------|
| Strategy | StrategyAgent | Senior Strategy Consultant, 20+ yr | Competitive positioning, strategic options, market dynamics | Financial modeling, channel tactics, risk enumeration |
| Finance | FinanceAgent | Chief Financial Advisor | ROI, costs, payback, unit economics, financial risks | Strategic moats, GTM execution, non-financial risk |
| GTM | GTMAgent | GTM Strategy Lead, 15+ yr | Channel strategy, execution, timing, milestones | Strategic positioning, financial modeling, risk analysis |
| Risk | RiskAgent | Risk & Assumptions Analyst | Hidden assumptions, stress scenarios, contrarian view | Strategic recommendations, financial models, channel tactics |
| Research | ResearchAgent | Research Analyst | Knowledge gap identification, web search, source evaluation | Direct analysis or recommendations |
| Reviewer | ReviewerAgent | Quality Assurance Validator | Claim extraction, source validation, conflict detection | Analysis or recommendations |
| Moderator | ModeratorAgent | Lead Partner | Problem framing, synthesis, final recommendation, conflict resolution | Initial analysis (delegates to core agents) |

---

8. Orchestrator

8.1 Orchestrator Role [IMPLEMENTED]

The orchestrator (AgentOrchestrator) is a specialized execution engine. It instantiates all 7 agents and supporting services at construction time.

Singleton initialization:
- strategy_agent, finance_agent, gtm_agent, risk_agent (core analysts)
- moderator (synthesis), research_agent (data enrichment), reviewer_agent (validation)
- rag_service (conditional on ENABLE_RAG), citation_service

8.2 Orchestration Phases [IMPLEMENTED]

Phase 1 — Enrichment (Sequential)

Step 1.1 — Problem Framing:
- Moderator.frame_problem(analysis_type, inputs)
- Uses per-analysis-type templates with company name, context fields, and analysis-specific focus areas
- Returns structured problem statement string

Step 1.2 — RAG Context Retrieval:
- Conditional: requires use_rag=True AND rag_service initialized AND ENABLE_RAG=True
- Queries Qdrant with: "{problem_framing} {company_name} {industry}"
- Retrieves top_k chunks (default: 10)
- Returns list of document chunks or empty list on error (graceful degradation)

Step 1.3 — Research Decision:
- Auto-triggers if _should_trigger_research() returns True
- Decision logic:
  - Data completeness score < 0.7 → trigger (score = weighted sum of field lengths: >100 chars = 1.0, 20-100 = 0.7, 1-20 = 0.3)
  - 2+ critical fields missing from [industry, competitive_landscape, market_size, revenue] → trigger
  - No RAG context available → trigger
- Also triggers if user explicitly sets conduct_research=True

Step 1.4 — Web Research Execution:
- Conditional: requires research decision = True AND ENABLE_WEB_RESEARCH=True AND Tavily API available
- Research Agent identifies 3-5 knowledge gaps via LLM
- Generates up to MAX_SEARCH_QUERIES (default: 5) search queries
- Executes searches via Tavily (advanced depth, social media excluded)
- Ranks and filters sources by credibility (minimum: 0.6)
- Extracts findings from top 3 sources per query

Step 1.5 — Context Assembly:
- Combines into single enriched context string:
  - Problem framing
  - Top 5 RAG chunks (with page numbers, first 500 chars each)
  - Top 10 research findings (claim, source title, credibility score)
  - User-provided additional context

Phase 2 — Core Analysis (Parallel)

- get_agents_for_type(analysis_type) selects core agents (see PRD §5.4)
- All selected agents receive identical: (analysis_type, inputs, enriched_context)
- Execution: asyncio.gather with 60-second timeout per agent
- Timeout fallback: sequential execution with individual 60s timeouts
- Timed-out agents produce synthetic error AgentOutput (confidence: "Low")
- Partial results are collected; pipeline continues even if some agents fail

Phase 3 — Validation & Synthesis (Sequential)

Step 3.1 — Reviewer Validation:
- Receives all Phase 2 AgentOutput dicts + RAG context + research findings
- Extracts claims via LLM (model: gpt-4o-mini, temp: 0.1, max_tokens: 1500)
- Falls back to regex extraction (sentences containing numbers) if LLM fails
- Limits to MAX_CLAIMS_TO_VALIDATE (default: 50)
- Validates claims in batches of 10 (concurrent) against unified source list
- Detects cross-agent conflicts via LLM (model: gpt-4o-mini, temp: 0.1)
- Calculates statistics and overall confidence
- Returns ReviewerOutput with claims_reviewed, verified, flagged, unsupported, conflicts

Step 3.2 — Moderator Synthesis:
- Receives all agent outputs + reviewer output + citation tracker
- Builds synthesis prompt (~125 lines) with:
  - Formatted agent summaries (findings, recommendations, concerns, confidence per agent)
  - Reviewer insights (claim counts, conflicts, overall confidence)
  - Synthesis rules: decide clearly, resolve conflicts, minimum 2 alternatives, exactly 3 actions, 3+ assumptions, 3+ risks
- LLM call: model gpt-4o, temp 0.3, max_tokens 3000, JSON response format
- System prompt enforces: DECISION-FIRST, EVIDENCE-GROUNDED, CONFLICT-RESOLVED, ASSUMPTION-EXPLICIT, ACTIONABLE, CALIBRATED
- Generates references via citation_tracker
- Extracts flagged claims from reviewer validation details (max 10)
- Returns complete ReportContent object

Step 3.3 — Report Validation:
- Validates against structural rules (see §6.3)
- On failure: retries synthesis once
- Attaches pipeline trace metadata

Error handling:
- If ModeratorAgent.synthesize_and_decide() throws, it calls _create_error_report() which returns a minimal valid ReportContent with error message, generic alternatives, and confidence "Low"

---

9. Validation System

9.1 Reviewer Agent Pipeline [IMPLEMENTED]

The Reviewer Agent performs a multi-step validation:

1. Source Combination: Merges RAG chunks and research findings into unified source list
2. Claim Extraction: LLM-based extraction of factual claims (up to 20 per agent output)
   - Model: gpt-4o-mini, temperature: 0.1
   - Focus: specific metrics, business facts, market conditions, verifiable assertions
   - Fallback: regex pattern matching for sentences containing numbers
3. Claim Validation: Each claim validated against sources via ValidationService
   - Opinion detection (regex: "I think", "I believe", "in my opinion")
   - Hedging detection (regex: "might", "possibly", "appears", "suggests")
   - LLM-based source matching (model: gpt-4o, temperature: 0.1)
   - Confidence scoring (see §9.3)
4. Conflict Detection: LLM identifies clear contradictions between agent outputs
   - Model: gpt-4o-mini, temperature: 0.1
   - Only reports clear contradictions, not differences in emphasis
5. Statistics & Recommendations: Generates quality recommendations based on:
   - Unsupported claim ratio (threshold: 30%)
   - Conflict count
   - Source coverage
   - Critical metric support
   - Hedging prevalence (threshold: 40%)

9.2 Validation Rules [IMPLEMENTED]

- Opinions are classified and exempt from source validation
- Inferred values are permitted but must be tagged [INFERENCE] and carry lower confidence
- Claims with critical business metrics ($, %, revenue, CAC, LTV) face stricter confidence threshold (0.7 vs. 0.5)
- Claims below MIN_CLAIM_CONFIDENCE (0.3) are recommended for removal
- Claims between MIN_CLAIM_CONFIDENCE and threshold are recommended for flagging

9.3 Claim Confidence Scoring Algorithm [IMPLEMENTED]

Individual claim confidence:

    confidence = (source_support x 0.4) + (cross_agent_agreement x 0.3) + (specificity x 0.2) + (source_credibility x 0.1)

Where:
- source_support: Verified=1.0, Partially_Verified=0.7, Opinion=1.0, Unsupported/Contradicted/Error=0.0
- cross_agent_agreement: agreement score across agent outputs
- specificity: +0.3 if contains numbers, +0.3 if contains % or $, +0.2 if contains dates, +0.2 if 2+ proper nouns, -0.2 if vague language; clamped to [0, 1]
- source_credibility: average credibility score of supporting sources

Recommendation thresholds:
- confidence < 0.3 → "remove"
- confidence < 0.5 (or 0.7 for critical metrics) → "flag"
- confidence >= threshold → "keep"

9.4 Reviewer Confidence Algorithm [IMPLEMENTED]

Overall pipeline confidence:

    score = (verification_ratio x 0.5) + (avg_claim_confidence x 0.5) - conflict_penalty

Where:
- verification_ratio = claims_verified / claims_reviewed
- avg_claim_confidence = mean confidence across all validated claims
- conflict_penalty = min(conflict_count x 0.1, 0.3)

Result: >= 0.7 = "High", >= 0.4 = "Medium", < 0.4 = "Low"

---

10. Knowledge Architecture

10.1 Knowledge Separation [IMPLEMENTED]

Two domains separated by mechanism:

Consulting Knowledge (static, embedded in deployment):
- Global preamble (base.py) — universal quality rules
- Agent system prompts ({agent}.py) — professional identity and methodology
- Focus overlays (prompt_templates.py) — per-analysis-type specialization
- Few-shot examples (few_shots.py) — output quality anchoring

Company Knowledge (dynamic, provided at runtime):
- User form inputs (validated per analysis type)
- Uploaded documents (processed, extracted, stored)
- RAG-retrieved document chunks (from Qdrant vector store)
- Web research findings (from Tavily, with credibility scoring)

Cross-usage is tracked via the source tagging taxonomy: [USER DATA], [DOCUMENT], [RESEARCH] for company knowledge; [INFERENCE] for conclusions derived by agents using their consulting knowledge.

[PLANNED] Explicit cross-usage logging to database for audit trail.
[PLANNED] Formal consulting knowledge base as a versioned, structured repository.

10.2 RAG System [IMPLEMENTED]

Vector Database: Qdrant (v1.7.3 local, Qdrant Cloud for production)

| Parameter | Value |
|-----------|-------|
| Embedding model | text-embedding-3-small (OpenAI) |
| Embedding dimensions | 1536 |
| Distance metric | Cosine similarity |
| Chunk size | 512 tokens |
| Chunk overlap | 50 tokens |
| Retrieval top_k | 10 (default) |
| Ingestion batch size | 10 points |

Chunking strategy:
- Sentence-level tokenization via NLTK (fallback: split on '.')
- Page number tracking per chunk for citation accuracy
- Overlap ensures context continuity across chunk boundaries

Connection strategy:
- Qdrant Cloud: HTTPS with API key, 30s timeout
- Local Qdrant: HTTP to localhost:6333
- Graceful degradation: retrieval returns empty list on connection failure

Feature-gated: ENABLE_RAG must be True.

---

11. Model Routing Strategy [IMPLEMENTED]

Pisqui uses two model tiers for cost optimization:

| Tier | Model | Temperature | max_tokens | Used For |
|------|-------|-------------|-----------|----------|
| Reasoning | gpt-4o | 0.3 | 2000-3000 | Agent analysis, moderator synthesis, claim validation against sources |
| Extraction | gpt-4o-mini | 0.1-0.2 | 500-1500 | Claim extraction, conflict detection, gap identification, finding extraction |

Routing logic (config.py):
- Tasks in the MINI_TASKS set → gpt-4o-mini: claim_extraction, conflict_detection, gap_identification, finding_extraction
- All other tasks → gpt-4o

All LLM calls enforce:
- response_format: {"type": "json_object"} — structured output only
- JSON parsing with error handling — malformed responses caught and converted to error AgentOutput

---

12. Retry & Error Handling Architecture [IMPLEMENTED]

12.1 LLM API Retry (RetryMixin)

| Error Type | Max Retries | Backoff Strategy | Max Wait |
|-----------|-------------|-----------------|----------|
| RateLimitError | 3 | Exponential: 30s, 60s, 120s | 120s |
| APIConnectionError, InternalServerError | 3 | Exponential: 2s, 4s, 8s | 10s |
| Other APIError | 0 | Immediate failure | — |

After max retries exhausted: exception is re-raised to the calling agent.

12.2 Agent-Level Error Handling

BaseAgent.analyze() wraps all LLM calls in try/except:
- On any exception: returns AgentOutput with findings={"error": str(e)}, confidence="Low"
- This ensures a single agent failure does not crash the pipeline

12.3 Orchestrator-Level Error Handling

| Phase | Failure | Behavior |
|-------|---------|----------|
| Phase 1 RAG | Qdrant unavailable | Returns empty context; pipeline continues |
| Phase 1 Research | Tavily unavailable | Skips research; pipeline continues |
| Phase 2 Agents | Agent timeout (60s) | Synthetic error output; pipeline continues with partial results |
| Phase 2 Agents | asyncio.gather timeout | Falls back to sequential execution |
| Phase 3 Synthesis | Moderator exception | Creates minimal error report (confidence: "Low") |
| Phase 3 Validation | Report validation fails | Retries synthesis once; persists best available result |

12.4 Background Task Error Handling

- All exceptions caught in run_analysis_background()
- On failure: Analysis.status updated to "failed", error logged with exc_info=True
- Database engine disposed in all cases (success or failure)

[PLANNED] Structured error codes in failed analysis records for programmatic error handling.
[PLANNED] Logging of degradation events (RAG skip, research skip, agent timeout) as explicit warnings, not silent fallbacks.

---

13. Citation System [IMPLEMENTED]

13.1 CitationService

Manages source tracking and deduplication throughout a single analysis run.

Deduplication via source key:
- Web sources: key = "url:{url}"
- Document sources: key = "doc:{document_id}:pages:{sorted_page_list}"
- Fallback: key = "title:{normalized_title}"

Same source reused across claims gets the same citation number.

13.2 Inline Citation Formatting

- Single: [1]
- Consecutive range: [1-5]
- Non-consecutive: [1, 3, 5]

13.3 Bibliography Generation

References formatted by source type:
- Web: Author. "Title" (Date). Available at: URL [Accessed: Date]
- Document: "Title" pp. PageRange. (Uploaded document).
- Generic: Author. "Title".

13.4 Citation Statistics

Tracked per analysis: total count, breakdown by type (document/web/research), average credibility, high/medium/low credibility distribution.

---

14. Frontend Technical Requirements

14.1 Framework [IMPLEMENTED]

- React 18.2
- Vite 5.0 (dev server port 3000, proxy to localhost:8000)
- React Router v6
- No global state management (useState/useEffect only)
- Lucide React for icons
- Custom CSS with design tokens (CSS custom properties)

14.2 Responsibilities [IMPLEMENTED]

- Input collection (PDF upload, text input, form editing)
- Analysis status polling (3-second interval, 180-second timeout)
- Report rendering (6 mandatory sections)
- PDF download (blob-based browser download)
- Post-report assistant (chat panel scoped to report)

Frontend must never:
- Execute business logic
- Infer analysis state (must poll backend)
- Modify report content
- Store or cache reports independently

14.3 API Communication [IMPLEMENTED]

All backend calls use native fetch via services/api.js.
Proxy routing in development: /api/* and /analysis/* → localhost:8000.
Error handling: status code checking with descriptive error messages thrown as exceptions.

[PLANNED] Inline citation display and reference list in ReportView.
[PLANNED] Flagged claims section with validation warnings.
[PLANNED] Reasoning trace expandable sections.
[PLANNED] Per-section confidence indicators.

---

15. Environment & Configuration

15.1 Configuration Source [IMPLEMENTED]

- .env files (root > backend > cwd, first found)
- Environment variables only (no config files, no hardcoded secrets)

15.2 Complete Configuration Reference [IMPLEMENTED]

LLM Configuration:

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| OPENAI_API_KEY | Yes (prod) | — | OpenAI API access |
| OPENAI_MODEL | No | gpt-4o | Primary reasoning model |
| OPENAI_MODEL_MINI | No | gpt-4o-mini | Extraction/classification model |

Database:

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| DATABASE_URL | Yes (prod) | sqlite+aiosqlite:///./pisqui.db | Must be PostgreSQL in production |

Vector Database:

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| QDRANT_CLOUD_URL | No | — | Production Qdrant Cloud endpoint |
| QDRANT_API_KEY | No | — | Qdrant Cloud authentication |
| QDRANT_HOST | No | localhost | Local Qdrant host |
| QDRANT_PORT | No | 6333 | Local Qdrant port |

Web Research:

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| TAVILY_API_KEY | No | — | Tavily web search API |

Feature Flags:

| Flag | Default | Effect When True | Effect When False |
|------|---------|-----------------|-------------------|
| ENABLE_RAG | false | RAG retrieval active; Qdrant required | No document chunk retrieval |
| ENABLE_WEB_RESEARCH | false | Web research can trigger | Research always skipped |
| ENABLE_OCR | false | PDF OCR processing enabled | Text-only PDF extraction |
| DEBUG | false | Verbose SQL logging enabled | Minimal logging |

Application:

| Variable | Default | Purpose |
|----------|---------|---------|
| ENVIRONMENT | development | development/staging/production; triggers validation strictness |
| FRONTEND_URL | http://localhost:3000 | CORS allowed origin |
| MAX_UPLOAD_SIZE | 10485760 (10MB) | Maximum PDF upload size |

Hardcoded Parameters (not configurable via env):

| Parameter | Value | Location |
|-----------|-------|----------|
| EMBEDDING_MODEL | text-embedding-3-small | config.py |
| EMBEDDING_DIMENSION | 1536 | config.py |
| CHUNK_SIZE | 512 tokens | config.py |
| CHUNK_OVERLAP | 50 tokens | config.py |
| RAG_TOP_K | 10 | config.py |
| MAX_SEARCH_QUERIES | 5 | config.py |
| MAX_SEARCH_RESULTS | 10 | config.py |
| MIN_SOURCE_CREDIBILITY | 0.6 | config.py |
| MIN_CLAIM_CONFIDENCE | 0.3 | config.py |
| FLAG_CONFIDENCE_THRESHOLD | 0.5 | config.py |
| MAX_CLAIMS_TO_VALIDATE | 50 | config.py |
| QDRANT_COLLECTION_NAME | pisqui_documents | config.py |

15.3 Startup Validation [IMPLEMENTED]

In production (ENVIRONMENT=production):
- OPENAI_API_KEY must be set (raises ValueError)
- DATABASE_URL must use PostgreSQL (raises ValueError if SQLite)
- Missing optional variables log warnings (do not fail)

In development:
- Missing variables use defaults
- Warnings logged but startup continues

[PLANNED] Explicit logging of all feature flag values at startup.

---

16. Observability & Tracing

16.1 Pipeline Trace [IMPLEMENTED]

PipelineTrace is collected per analysis and attached to the report.

Captured per step:
- Step name (e.g., "phase1_framing", "phase2_strategy_agent", "phase3_reviewer")
- Start time (monotonic clock)
- End time and computed duration in seconds
- Status: "ok", "error", "timeout"
- Error message (if status is error)
- Custom metadata dict (tokens used, sources found, etc.)

Pipeline-level:
- Total execution duration
- Count of error steps
- Analysis type and ID

Stored in: ReportContent.pipeline_trace (JSON dict)

[PLANNED] Structured JSON logging in production (currently uses Python logging module).
[PLANNED] Per-analysis cost tracking (token counts per LLM call).
[PLANNED] Monitoring/alerting integration.

---

17. Failure Modes (Explicit)

The system handles failures through graceful degradation with the following explicit behaviors:

| Failure | Current Behavior | Logging | Status |
|---------|-----------------|---------|--------|
| Missing required inputs | HTTP 400 with Pydantic validation error | Logged | [IMPLEMENTED] |
| Insufficient data quality | Analysis proceeds with available data | Not logged | [PLANNED: refusal mechanism] |
| OpenAI rate limit | Retry with backoff (30s, 60s, 120s) | Warning logged per retry | [IMPLEMENTED] |
| OpenAI connection error | Retry with backoff (2s, 4s, 8s) | Warning logged per retry | [IMPLEMENTED] |
| Single agent timeout | Synthetic error output; pipeline continues | Logged in trace | [IMPLEMENTED] |
| All agents timeout | Sequential fallback execution | Logged | [IMPLEMENTED] |
| RAG service unavailable | Empty context; pipeline continues | Error logged | [IMPLEMENTED] |
| Tavily unavailable | Research skipped; pipeline continues | Checked at call time | [IMPLEMENTED] |
| Moderator synthesis failure | Minimal error report generated | Error logged | [IMPLEMENTED] |
| Report validation failure | Retry synthesis once; persist best result | Warning logged | [IMPLEMENTED] |
| Database error | Session rollback; HTTP 500 | Exception logged | [IMPLEMENTED] |
| Background task crash | Analysis status set to "failed" | Full traceback logged | [IMPLEMENTED] |

[PLANNED] All degradation events (RAG skip, research skip, agent partial failure) logged as structured warnings with machine-readable codes, not silently handled.

---

18. Security & Access

18.1 Current State [IMPLEMENTED]

- No authentication — all endpoints publicly accessible
- No authorization — no user isolation or multi-tenancy
- API keys stored in environment variables only
- CORS restricted to configured FRONTEND_URL plus localhost origins
- PDF uploads validated: content-type check, extension check (.pdf only), streaming size check

18.2 Known Security Gaps

[PLANNED] Authentication via Supabase Auth or equivalent JWT-based system.
[PLANNED] Prompt injection mitigation: user-provided inputs are currently passed directly into LLM prompts without sanitization. Input escaping or structural separation between user content and system instructions is required.
[PLANNED] API rate limiting to prevent abuse of public endpoints.
[DEFERRED] Role-based access control.
[DEFERRED] Audit logging of all user actions.

---

19. Local Development Requirements [IMPLEMENTED]

- Localhost-only by default
- SQLite database (auto-created on first startup)
- Optional Docker Compose for Qdrant (required only if ENABLE_RAG=True)
- Single-command startup: npm run dev (runs backend + frontend via concurrently)
- Backend expects Python venv at project root (.venv/)
- Frontend dev server at localhost:3000 proxies to backend at localhost:8000

---

20. Deployment Requirements

20.1 Platform [IMPLEMENTED]

- Vercel: serverless Python backend + static React frontend
- vercel.json routes: /api/* and /analysis/* to backend; /* to frontend static
- ASGI entry point: backend/vercel_app.py

20.2 Deployment Constraints [IMPLEMENTED]

- PostgreSQL required (validated at startup)
- Environment variables must be set in Vercel dashboard
- Frontend must be built before deployment (npm run build)
- Database schema initialized via init_db() on first request

20.3 Automated Deployment [IMPLEMENTED]

deploy-to-vercel.sh provides guided deployment:
- Checks prerequisites (Vercel CLI, Git, Python 3.11+)
- Prompts for external service credentials
- Initializes database schema
- Builds frontend
- Deploys to Vercel with production environment variables

---

21. Testing [PLANNED]

21.1 Current State

- test_phase1.py: Service-level integration tests (PDF, RAG, research, citation, validation)
- No unit test suite
- No integration test suite
- No CI/CD pipeline

21.2 Planned Testing Requirements

| Category | Scope | Priority |
|----------|-------|----------|
| Unit tests | Agent output parsing, validation service, citation service, confidence scoring | High |
| Integration tests | Full pipeline execution with mocked LLM | High |
| Schema tests | ReportContent validation rules | Medium |
| API tests | Endpoint contracts, error codes, validation | Medium |
| E2E tests | Frontend-to-backend flow | Low |

[PLANNED] CI/CD pipeline with automated test execution on pull requests.

---

22. Stability Assumptions

- LLM providers will change — model selection abstracted via OPENAI_MODEL config
- Prompts will evolve — centralized in dedicated files (system prompts, overlays, few-shots)
- Agents may be replaced — shared BaseAgent contract ensures substitutability
- Analysis types may be added — requires coordinated changes: schemas.py, analysis_types.py, prompt_templates.py, few_shots.py
- Temperature and token limits may be tuned — but must remain within determinism-preserving ranges (temp <= 0.5)

The orchestrator's 3-phase pipeline, the AgentOutput contract, and the ReportContent schema are the stable core. Changes to these require major version increments.

---

23. Technical Success Criteria

Pisqui is considered technically successful when:

- Reports are deterministic: same inputs produce structurally consistent outputs [IMPLEMENTED via low temperature + JSON format]
- Reports are auditable: every claim tagged to source, pipeline trace attached [IMPLEMENTED]
- Unsupported claims are flagged with confidence scores [IMPLEMENTED]
- Analyses can be refused when data is insufficient [PLANNED]
- Engineers can extend the system (new analysis types, new agents) without refactoring core architecture [IMPLEMENTED via modular design]
- Citation data flows end-to-end from source to user-visible reference [PLANNED — backend generates, frontend display pending]
