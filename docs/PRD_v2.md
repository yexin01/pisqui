Pisqui — Product Requirements Document (PRD)

Version: v2.0
Supersedes: PRD v1.0
Product Type: B2B SaaS — AI Consulting Platform for SMEs
Primary Users: SME Founders, Managers, Decision Makers
Quality Bar: Consulting-grade (Big4-comparable)

---

Implementation Status Legend

Each requirement is tagged with its current state:

- [IMPLEMENTED] — Verified in the current codebase
- [PLANNED] — Designed but not yet implemented
- [DEFERRED] — Acknowledged gap; no immediate timeline

---

1. Product Vision

Pisqui is a SaaS platform that delivers consulting-grade strategic analysis to small and medium-sized enterprises (SMEs).

The product's goal is not to "assist" decision-making but to produce defensible, structured, and evidence-backed consulting reports comparable in rigor to those delivered by top-tier consulting firms.

Pisqui prioritizes:

- Trust — every claim traceable to a source
- Output quality — decision-grade, not draft-grade
- Traceability — end-to-end from input data to final recommendation
- Conservative, evidence-based recommendations

Creativity, speculation, and ungrounded assumptions are explicitly deprioritized.

---

2. Target Users & Use Cases

2.1 Primary Users

- SME Founders
- SME Managers and Executives
- Decision makers seeking external consulting support

2.2 Core Use Cases [IMPLEMENTED]

Pisqui supports exactly six predefined analysis types:

| Analysis Type | ID | Description |
|--------------|-----|-------------|
| Strategic Assessment | strategic_assessment | Strategic positioning, competitive advantage, resource alignment |
| Go-To-Market / Channel Audit | gtm_channel_audit | Channel strategy, CAC optimization, distribution effectiveness |
| Pricing & Packaging Review | pricing_packaging_review | Pricing strategy, packaging optimization, value-metric alignment |
| 30-90 Day Cash / Runway Plan | cash_runway_plan | Cash flow projection, burn rate management, runway extension |
| Acquisition & Retention Diagnostic | acquisition_retention_diagnostic | Customer lifecycle, CAC/LTV analysis, churn reduction |
| Market Entry Quick Scan | market_entry_scan | Market sizing, entry barriers, regulatory assessment |

These six types are hardcoded. Adding a new type requires changes to input schemas, agent prompts, focus overlays, and agent gating configuration.

2.3 Non-Goals

The following are explicitly out of scope:

- Free-form conversational AI as the primary product output
- Chat-first interfaces replacing structured reports
- Creative or speculative recommendations without data
- Untraceable claims or hallucinated numerical values
- Generic AI agent frameworks with unlimited flexibility
- User-configurable analysis types or custom agent pipelines

---

3. Core Product Principles

3.1 The Report Is the Product [IMPLEMENTED]

The primary product artifact is a structured consulting report.

- Reports are persisted as structured JSON in the database
- Reports follow a defined schema (see §9)
- Reports contain actionable insights with assigned owners, timelines, and KPIs
- Reports are designed to be defensible in front of stakeholders or boards

UI, chat, and reasoning views are secondary and supportive.

---

3.2 Source Tagging Taxonomy [IMPLEMENTED]

Every factual claim produced by an agent must be tagged with its provenance:

| Tag | Meaning |
|-----|---------|
| [USER DATA] | Directly from user-provided inputs |
| [DOCUMENT] | From an uploaded document via RAG retrieval |
| [RESEARCH] | From web research via Tavily API |
| [INFERENCE] | Derived by the agent; not directly sourced |

This taxonomy is enforced via the global system preamble injected into every agent's system prompt. It is the primary mechanism for claim traceability.

Claims tagged [INFERENCE] carry lower confidence and are subject to stricter validation thresholds.

---

3.3 Claim Validation and Flagging [IMPLEMENTED]

Every analysis includes a validation phase where a Reviewer Agent:

- Extracts factual claims from all agent outputs
- Validates each claim against available sources (user data, documents, research)
- Flags unsupported or contradicted claims
- Detects cross-agent conflicts

Claims that cannot be verified are:
- Tagged with a validation status (Verified, Partially Verified, Unsupported, Contradicted)
- Included in the report's flagged_claims section with explicit warnings
- Assigned a confidence score and a recommendation (keep, flag, or remove)

[PLANNED] Automatic removal of claims below a configurable confidence threshold before report delivery. Currently, flagged claims are tracked but not automatically excluded from the report body.

---

3.4 Conservative Bias [IMPLEMENTED]

Pisqui prefers:

- Omission over invention
- Explicit uncertainty over implicit assumptions
- Flagged inferences over unstated guesses

Agents are instructed via the global preamble to:
- Write "Insufficient data to assess [topic]" when data is lacking
- Flag claims with confidence below Medium as "LOW CONFIDENCE: [reason]"
- State at least one downside for every recommendation
- List every assumption, including those that seem obvious

---

3.5 Input Validation [IMPLEMENTED] / Data Sufficiency Refusal [PLANNED]

Input validation: [IMPLEMENTED]
- Every analysis request is validated against a Pydantic schema specific to the analysis type
- Invalid inputs (wrong types, missing required fields) return HTTP 400 with error details

Data sufficiency checking: [PLANNED]
- If required data is missing or insufficient, the system should refuse to generate the analysis
- The refusal response should include a structured list of missing inputs, why each is required, and which report sections are affected
- Currently, the system accepts all structurally valid inputs regardless of data quality

---

4. System Overview

4.1 High-Level Architecture [IMPLEMENTED]

Pisqui is a client-server monorepo with clear separation between frontend and backend.

Frontend:
- React 18 SPA
- Vite 5 build system
- React Router v6 for navigation
- Local component state only (no global state management)
- Static deployment via Vercel

Backend:
- FastAPI (async Python 3.11+)
- REST-based API
- Stateless application server
- Async background task execution for long-running analyses

Communication:
- JSON over HTTP
- No WebSocket or real-time streaming
- Frontend polls backend for analysis status at 3-second intervals

4.2 Asynchronous Processing Model [IMPLEMENTED]

Analyses run asynchronously to accommodate processing times of 30-90 seconds and to avoid serverless platform timeouts (Vercel 60-second limit).

Flow:
1. Frontend submits POST /analysis/run
2. Backend validates inputs, creates analysis record with status "processing", returns analysis_id immediately
3. Backend queues a background task that executes the full 3-phase pipeline
4. Frontend polls GET /analysis/{id} every 3 seconds
5. When status changes to "completed", frontend fetches the full report

Background tasks create independent database sessions and dispose of connections on completion.

---

5. Multi-Agent System Design

5.1 Agent Design Philosophy [IMPLEMENTED]

Agents represent professional consulting roles, not generic LLM wrappers. Each agent:

- Has a clearly defined professional identity and area of expertise
- Operates within bounded scope with explicit "in lane" and "out of lane" definitions
- Produces structured JSON output conforming to the AgentOutput schema
- Receives identical context — agents do not communicate with each other
- Is stateless across runs

5.2 Agent Roles [IMPLEMENTED]

| Agent | Role | Professional Identity | Primary Focus |
|-------|------|----------------------|---------------|
| Strategy Agent | Core analyst | Senior Strategy Consultant (20+ yr) | Long-term positioning, competitive advantage, strategic options |
| Finance Agent | Core analyst | Chief Financial Advisor | ROI, costs, payback, unit economics, financial risks |
| GTM Agent | Core analyst | Go-To-Market Strategy Lead (15+ yr) | Channel strategy, customer acquisition, commercial execution |
| Risk Agent | Core analyst | Risk & Assumptions Analyst | Hidden assumptions, contrarian view, stress scenarios |
| Research Agent | Data enrichment | Research Analyst | Web research, knowledge gap identification |
| Reviewer Agent | Quality control | Quality Assurance Validator | Claim extraction, source validation, conflict detection |
| Moderator Agent | Synthesis & decision | Lead Partner (McKinsey/BCG caliber) | Problem framing, synthesis, final recommendation |

5.3 Single Decision Authority [IMPLEMENTED]

The Moderator Agent is the sole decision authority. All other agents provide advisory input. The Moderator:

- Frames the problem statement that guides all analysts (Phase 1)
- Weighs evidence from all agent outputs
- Resolves cross-agent conflicts by examining supporting evidence
- Produces the final structured report
- Adjusts confidence levels based on Reviewer findings

5.4 Agent Gating per Analysis Type [IMPLEMENTED]

Not all agents run for every analysis type. The orchestrator selects agents based on analysis relevance:

| Analysis Type | Strategy | Finance | GTM | Risk |
|--------------|----------|---------|-----|------|
| Strategic Assessment | Yes | Yes | Yes | Yes |
| GTM Channel Audit | Yes | — | Yes | Yes |
| Pricing & Packaging | Yes | Yes | — | Yes |
| Cash Runway Plan | — | Yes | — | Yes |
| Acquisition & Retention | Yes | Yes | Yes | Yes |
| Market Entry Scan | Yes | — | Yes | Yes |

Risk Agent participates in all analysis types. Research Agent and Reviewer Agent always run (they are not gated). Moderator Agent always runs as the synthesizer.

5.5 Mandatory Validation Layer [IMPLEMENTED]

Before a report is finalized, the Reviewer Agent:

- Extracts verifiable claims from all agent outputs (via LLM, with regex fallback)
- Validates each claim against available sources in batches of 10
- Detects cross-agent contradictions (via LLM)
- Calculates an overall confidence score
- Generates quality recommendations

The validation results (claims reviewed, verified, flagged, unsupported, conflicts) are attached to the final report as metadata.

[PLANNED] Hard rejection: if reviewer confidence is "Low" and unsupported claims exceed a threshold, the analysis should be rejected with a structured explanation rather than delivered.

---

6. Orchestration & Analysis Flow

6.1 Specialized Orchestrator [IMPLEMENTED]

The orchestrator is opinionated and specialized — not a generic workflow builder.

- It supports exactly six predefined analysis types
- Each analysis type defines: required inputs, participating agents, and focus overlays
- The orchestrator enforces a fixed 3-phase sequential pipeline
- No iterative loops, no agent re-runs, no autonomous behavior

6.2 Analysis Phases [IMPLEMENTED]

Phase 1 — Data Enrichment (Sequential)

1. Problem framing: Moderator generates a structured problem statement using per-analysis-type templates
2. RAG retrieval: If enabled (ENABLE_RAG flag), retrieves top-k document chunks from Qdrant vector store
3. Research decision: Orchestrator auto-decides whether to trigger web research based on:
   - Data completeness score < 0.7 (weighted by field content length)
   - 2 or more critical fields missing (industry, competitive_landscape, market_size, revenue)
   - No RAG context available
4. Web research: If triggered and enabled (ENABLE_WEB_RESEARCH flag), Research Agent identifies knowledge gaps, generates search queries, and retrieves findings via Tavily API
5. Context assembly: Problem framing + top 5 RAG chunks + top 10 research findings + user context combined into enriched context string

Phase 2 — Core Analysis (Parallel)

1. Agent selection based on analysis type (see §5.4)
2. All selected agents receive identical input: (analysis_type, user_inputs, enriched_context)
3. Agents execute in parallel via asyncio.gather with 60-second timeout per agent
4. If gather times out, fallback to sequential execution with individual timeouts
5. Timed-out agents produce synthetic error outputs with confidence "Low"
6. All agents produce AgentOutput: findings (dict), recommendations (list), concerns (list), confidence (High/Medium/Low)

Phase 3 — Validation & Synthesis (Sequential)

1. Reviewer Agent validates all claims from Phase 2 against available sources
2. Moderator Agent synthesizes all agent outputs + reviewer findings into a unified report
3. Report structure is validated against mandatory section rules (see §9)
4. If validation fails, synthesis is retried once
5. Pipeline trace metadata is attached to the report

---

7. Knowledge Architecture

7.1 Knowledge Separation [IMPLEMENTED]

Pisqui operates with two categories of knowledge, separated by mechanism:

Consulting Knowledge (embedded in agent prompts):
- Strategic frameworks and heuristics
- Industry best practices
- Analytical methodologies
- Output structure conventions

This knowledge is encoded in: system prompts, the global preamble, per-analysis-type focus overlays, and few-shot examples. It is static per deployment.

Company-Specific Knowledge (provided at runtime):
- User-provided inputs (form fields)
- Uploaded documents (processed via PDF extraction)
- Retrieved document chunks (via RAG)
- Web research findings (via Tavily)

Cross-usage is made explicit through the source tagging taxonomy (§3.2). Every claim must indicate whether it derives from consulting knowledge [INFERENCE] or company-specific data [USER DATA], [DOCUMENT], [RESEARCH].

[PLANNED] Formal consulting knowledge base: a structured, versioned repository of consulting frameworks and benchmarks that can be updated independently of agent prompts.

---

8. Report Model

8.1 Report Structure [IMPLEMENTED]

Reports follow a predefined schema. All sections are mandatory unless explicitly empty:

| # | Section | Content | Constraints |
|---|---------|---------|-------------|
| 1 | Executive Decision Summary | Situation summary and key decision framing | Minimum 50 characters |
| 2 | Recommended Option | Single, clear, actionable recommendation with rationale | Minimum 10 characters |
| 3 | Confidence Level | High, Medium, or Low | Derived from reviewer validation |
| 4 | Alternatives Considered | Alternative options with pros and cons for each | Minimum 2 alternatives |
| 5 | Key Assumptions | Explicit assumptions underlying the analysis | Minimum 3 assumptions |
| 6 | Top 3 Actions | Prioritized actions with owner, timeline, and KPI | Exactly 3 actions required |
| 7 | Risks & Mitigations | Risks with likelihood, impact, and mitigation strategy | Minimum 1 risk |

Enhanced metadata sections (populated when available):

| Section | Content |
|---------|---------|
| References | Source citations with citation number, title, type, URL, credibility score |
| Section Confidence | Per-section confidence with supporting source count |
| Enhanced Assumptions | Assumptions with sourcing status (sourced/inferred/hypothetical) and impact-if-wrong |
| Flagged Claims | Claims that failed validation, with reason, section, and recommendation (flag/remove) |
| Pipeline Trace | Execution timing and metadata per phase |

8.2 Report Persistence [IMPLEMENTED]

- Reports are stored as structured JSON in the Analysis table
- PDF generation is derived from the stored report via ReportLab
- Report schema is enforced by Pydantic validators at creation time

[PLANNED] Schema versioning: a version field on ReportContent to enable backward-compatible schema evolution.

---

9. Confidence Model [IMPLEMENTED]

Pisqui implements multi-level confidence scoring:

9.1 Agent-Level Confidence

Each agent self-reports confidence as High, Medium, or Low based on data sufficiency and analytical certainty.

9.2 Reviewer-Level Confidence

The Reviewer Agent calculates overall confidence using:

    score = (verification_ratio x 0.5) + (avg_claim_confidence x 0.5) - conflict_penalty

Where:
- verification_ratio = claims_verified / claims_reviewed
- avg_claim_confidence = mean of individual claim confidence scores
- conflict_penalty = min(conflict_count x 0.1, 0.3)

Thresholds: score >= 0.7 = High, >= 0.4 = Medium, < 0.4 = Low

9.3 Report-Level Confidence

The Moderator adjusts the report's confidence_level based on reviewer findings. If many claims are flagged, confidence is lowered.

9.4 Research Credibility Scoring

Web research sources are scored using:

    credibility = (tavily_relevance x 0.4) + (domain_authority x 0.3) + (recency x 0.2) + (content_depth x 0.1)

Domain authority: trusted domains (Bloomberg, McKinsey, HBR, etc.) = 0.3; .gov/.edu = 0.25; other valid = 0.1
Recency: < 180 days = 0.2; < 365 days = 0.15; < 730 days = 0.1
Content depth: > 2000 chars = 0.1; > 1000 chars = 0.05

Sources below 0.6 credibility are filtered out.

---

10. Post-Report Assistant [IMPLEMENTED]

After a report is generated, users can ask clarifying questions via a read-only assistant.

Constraints:
- The assistant is scoped exclusively to the specific report
- It cannot provide new recommendations or modify the report
- It explains findings, clarifies assumptions, and elaborates on reasoning
- Responses are generated via LLM with the report as context

---

11. Reasoning Transparency

11.1 Agent Reasoning Traces [IMPLEMENTED]

Each agent produces a reasoning_trace field (2-3 sentences) explaining its analytical approach. This is stored as part of the agent output.

11.2 UI Exposure [PLANNED]

Reasoning traces are not currently displayed in the frontend. The planned implementation:
- Expandable reasoning sections per report area
- Human-readable summaries, not raw chain-of-thought
- Reasoning explains the decision process, not intermediate token-level logic
- Reasoning is never presented before the final recommendation

---

12. User Onboarding [PLANNED]

12.1 Current State

Users navigate directly from the dashboard to the analysis form, where they upload a document or paste text. Extracted data is presented for review and editing before analysis begins.

12.2 Planned Onboarding Flow

A structured onboarding process before analysis execution:
- Clarifies the user's objectives and decision context
- Constrains scope to prevent overly broad analyses
- Reduces ambiguity in inputs
- Maps user goals to the most appropriate analysis type
- Incomplete onboarding blocks analysis execution

---

13. Frontend Requirements

13.1 UI Principles [IMPLEMENTED]

- Professional, trust-oriented visual design (dark theme, Inter font, minimal decoration)
- Minimal cognitive load — structured layouts, clear section hierarchy
- No global state management — each page manages its own state via React hooks

13.2 Core Screens [IMPLEMENTED]

| Screen | Route | Purpose |
|--------|-------|---------|
| Landing | / | Product overview, agent team showcase, process explanation |
| Dashboard | /dashboard | Analysis type selection (6 types as cards), AI team display |
| Analysis Form | /analysis/:type | Multi-step: input (upload/text) -> extraction -> review/edit -> submit |
| Report View | /report/:id | Report display (6 sections), confidence badge, PDF download, assistant panel |
| History | /history | List of past analyses with status and timestamps |

13.3 Frontend Behavior Constraints [IMPLEMENTED]

- Frontend must never execute business logic
- Frontend must never modify report content
- Frontend must never infer analysis state — it polls the backend for status
- All API communication uses native fetch via a centralized service layer (services/api.js)

13.4 Report Display [IMPLEMENTED] / Citation Display [PLANNED]

Currently displayed:
- All 6 mandatory report sections (summary, recommendation, alternatives, assumptions, actions, risks)
- Overall confidence level badge
- Risk likelihood/impact badges with color coding

[PLANNED] Not yet displayed:
- Inline citations and reference list
- Flagged claims with validation warnings
- Per-section confidence indicators
- Enhanced assumptions with sourcing status

---

14. Backend Requirements

14.1 API Design [IMPLEMENTED]

The backend exposes two router groups for historical compatibility:

| Router | Prefix | Purpose |
|--------|--------|---------|
| api_router | /api | Primary endpoints: analysis-types, analyses, documents, assistant |
| analysis_router | /analysis | Analysis lifecycle: run, status, report, PDF |

Backward-compatible aliases exist: POST /api/analyze, GET /api/reports/{id}, GET /api/reports/{id}/pdf.

Error responses use explicit HTTP status codes:
- 400: Invalid input (Pydantic validation failure)
- 404: Analysis or report not found
- 500: Internal processing error

[PLANNED] API versioning via /v1/ prefix. [PLANNED] Rate limiting on public endpoints.

14.2 Data Storage [IMPLEMENTED]

- SQLite for local development (auto-initialized on startup)
- PostgreSQL for production (enforced via startup validation)
- Async SQLAlchemy ORM with connection pooling in production (pool_size=20, max_overflow=10)

---

15. Environment & Configuration

15.1 Local Development [IMPLEMENTED]

- Localhost-only by default
- SQLite database (auto-created)
- Optional Docker Compose for Qdrant vector database
- Single-command startup: npm run dev (runs backend + frontend via concurrently)

15.2 Production [IMPLEMENTED]

- Deployed on Vercel (serverless backend + static frontend)
- PostgreSQL required (validated at startup)
- Qdrant Cloud supported for vector search
- Environment variable validation fails fast with descriptive errors

15.3 Feature Flags [IMPLEMENTED]

| Flag | Default | Effect When Disabled |
|------|---------|---------------------|
| ENABLE_RAG | false | RAG retrieval skipped; no document chunks in context |
| ENABLE_WEB_RESEARCH | false | Web research skipped even if data completeness is low |
| ENABLE_OCR | false | PDF OCR processing disabled |
| DEBUG | false | Verbose SQL logging and debug output disabled |

---

16. Quality & Trust Requirements

Pisqui enforces trust through specific, verifiable mechanisms:

| Requirement | Mechanism | Status |
|-------------|-----------|--------|
| No unsourced claims | Source tagging taxonomy enforced in global preamble | [IMPLEMENTED] |
| No hallucinated numbers | Agents instructed to write "Insufficient data" when data is lacking | [IMPLEMENTED] |
| Claim validation | Reviewer Agent validates claims against RAG + research sources | [IMPLEMENTED] |
| Conflict detection | Reviewer Agent detects cross-agent contradictions via LLM | [IMPLEMENTED] |
| Confidence scoring | Multi-level scoring: agent, reviewer, report (see §9) | [IMPLEMENTED] |
| Flagged claim tracking | Unsupported/contradicted claims tracked in report metadata | [IMPLEMENTED] |
| Citation generation | CitationService tracks sources with deduplication | [IMPLEMENTED] |
| Citation display | Inline citations and reference list in frontend | [PLANNED] |
| Automatic claim removal | Remove claims below confidence threshold from report body | [PLANNED] |
| Hard analysis refusal | Reject analyses with insufficient data before pipeline runs | [PLANNED] |

---

17. Security & Access

- No authentication in v1 [IMPLEMENTED] — explicitly acknowledged
- All endpoints are publicly accessible
- API keys (OpenAI, Tavily, Qdrant) stored in environment variables, never in code
- CORS restricted to configured frontend origins

[PLANNED] Authentication and multi-tenancy
[PLANNED] Prompt injection mitigation for user-provided inputs passed to LLM prompts
[DEFERRED] Role-based access control

---

18. Future-Proofing Assumptions

- LLM models will change — the system abstracts model selection via configuration
- Agent prompts will evolve — prompts are centralized in dedicated files, not scattered
- Analysis types may be added — but each addition requires coordinated changes across schemas, prompts, overlays, and gating
- The orchestrator's 3-phase pipeline and the report schema must remain stable as the core contracts
- The source tagging taxonomy is a permanent architectural decision

Pisqui is designed as a long-term consulting platform, not a short-lived AI experiment.
