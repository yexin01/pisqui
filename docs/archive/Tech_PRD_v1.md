Pisqui – Technical Product Requirements Document (Technical PRD)

Version: v1.0
Audience: Engineering, AI Platform, Infrastructure
Scope: System design from local development to production deployment
Quality Target: Deterministic, auditable, consulting-grade AI system

⸻

1. Technical Objectives

The Pisqui platform must technically support the delivery of consulting-grade strategic reports through a multi-agent AI system with strict guarantees on:
	•	Traceability
	•	Validation
	•	Determinism
	•	Auditability
	•	Long-term maintainability

The system must be production-ready, extensible, and resilient to changes in:
	•	LLM providers
	•	Agent logic
	•	Analysis types

⸻

2. System Architecture Overview

2.1 Architecture Style
	•	Client–server architecture
	•	Monorepo structure
	•	Clear separation of concerns
	•	Stateless backend API
	•	Background task execution for long-running workflows

Frontend (SPA)
   ↓ HTTP (JSON)
Backend API (FastAPI)
   ↓
Service Layer
   ↓
Agent Runtime + Orchestrator
   ↓
Validation & Persistence

No shared runtime code between frontend and backend.

⸻

3. Repository Structure (Canonical)

pisqui/
├── frontend/            # React SPA
├── backend/             # FastAPI backend
│   └── app/
│       ├── api/         # HTTP routing layer
│       ├── services/    # Business logic
│       ├── agents/      # Multi-agent system
│       ├── models.py    # ORM models
│       ├── schemas.py   # Pydantic schemas
│       ├── database.py  # Async DB access
│       └── config.py    # Environment & feature flags
├── docker-compose.yml
├── vercel.json
└── deploy-to-vercel.sh

This structure is frozen as baseline. Extensions must respect these boundaries.

⸻

4. Backend Technical Requirements

4.1 Framework & Runtime
	•	Language: Python 3.11+
	•	Framework: FastAPI (async-first)
	•	Server: Uvicorn (ASGI)
	•	Concurrency: asyncio
	•	Background Tasks: FastAPI background execution (non-blocking)

Blocking operations are forbidden on the request thread.

⸻

4.2 API Layer

Responsibilities
	•	Request validation
	•	Schema enforcement
	•	HTTP status management
	•	Async task triggering

Requirements
	•	RESTful endpoints only
	•	JSON request/response bodies
	•	Explicit error codes for:
	•	Invalid input
	•	Missing data
	•	Rejected analyses
	•	Internal validation failures

⸻

5. Data Layer

5.1 Database

Development
	•	SQLite (async, file-based)
	•	Auto-initialized on startup

Production
	•	PostgreSQL (asyncpg)
	•	Connection pooling required
	•	Enforced via startup validation

⸻

5.2 ORM
	•	SQLAlchemy (async)
	•	All persisted entities must be versionable
	•	No dynamic schema generation at runtime

⸻

5.3 Core Entities (Non-Exhaustive)
	•	Document
	•	Analysis
	•	DocumentEmbedding
	•	SourceCitation
	•	ResearchFinding

Each entity must:
	•	Be auditable
	•	Support traceability
	•	Avoid denormalized free-text blobs where possible

⸻

6. Report Model (Technical)

6.1 Report as a First-Class Object
	•	Reports are stored as structured JSON
	•	Schema enforced via Pydantic
	•	Schema version explicitly stored with report

6.2 Report Constraints
	•	Every section must be present or explicitly marked as “not applicable”
	•	Every claim must reference at least one source
	•	Numerical values must reference a source with provenance

If validation fails → report is rejected.

⸻

7. Multi-Agent System Architecture

7.1 Agent Runtime

Agents are stateless and isolated.

Each agent:
	•	Receives immutable input context
	•	Produces structured output
	•	Has no memory across runs unless explicitly injected

⸻

7.2 Base Agent Contract

All agents must:
	•	Extend a shared abstract base class
	•	Enforce JSON-only output
	•	Respect a shared output schema
	•	Support retries with exponential backoff

No agent may:
	•	Call another agent directly
	•	Modify shared state

⸻

7.3 Agent Roles

Agents correspond to consulting roles, not tasks.

Agent	Responsibility
Strategy	Strategic reasoning
Finance	Financial analysis
GTM	Market & channel strategy
Risk	Assumptions & downside
Research	External data
Reviewer	Claim validation
Moderator	Final synthesis


⸻

8. Orchestrator

8.1 Orchestrator Role

The orchestrator is a specialized execution engine, not a generic workflow builder.

Responsibilities:
	•	Agent selection per analysis type
	•	Phase sequencing
	•	Parallelization
	•	Timeout enforcement
	•	Failure handling

⸻

8.2 Orchestration Phases

Phase 1 – Enrichment
	•	Problem framing
	•	RAG retrieval
	•	Optional web research

Phase 2 – Core Analysis
	•	Parallel agent execution
	•	Strict execution timeouts
	•	Identical context for all agents

Phase 3 – Validation & Synthesis
	•	Claim extraction
	•	Conflict detection
	•	Final synthesis
	•	Schema validation

No iterative loops are enabled in v1.

⸻

9. Validation System

9.1 Mandatory Validation Agent

The Reviewer Agent must certify:
	•	Claim validity
	•	Reference presence
	•	Numerical grounding
	•	Conflict detection

Failure at this stage:
	•	Invalidates the analysis
	•	Prevents report persistence

⸻

9.2 Validation Rules
	•	No unsupported claims allowed
	•	No inferred numbers
	•	No unverifiable assumptions
	•	No silent corrections

⸻

10. Knowledge Architecture

10.1 Dual Knowledge Base

Two strictly separated domains:
	1.	Consulting Knowledge
	•	Frameworks
	•	Heuristics
	•	Best practices
	2.	Company Knowledge
	•	Uploaded documents
	•	Extracted data
	•	User inputs

Cross-usage must be explicit and logged.

⸻

10.2 RAG System
	•	Vector database: Qdrant
	•	Chunking + embedding pipeline
	•	Retrieval gated by feature flags
	•	Optional in development, required in production when enabled

⸻

11. Frontend Technical Requirements

11.1 Framework
	•	React 18
	•	Vite
	•	React Router v6
	•	No global state by default

⸻

11.2 Responsibilities
	•	Input collection
	•	Onboarding flow
	•	Polling for analysis status
	•	Report rendering
	•	Reasoning visualization (expandable)

Frontend must never:
	•	Execute business logic
	•	Infer analysis state
	•	Modify report content

⸻

12. Reasoning Exposure
	•	Reasoning is generated post-hoc
	•	Human-readable
	•	Non-token-level
	•	Expandable in UI
	•	Never precedes final recommendation

⸻

13. Environment & Configuration

13.1 Configuration Source
	•	.env files
	•	Environment variables only
	•	No hardcoded secrets

⸻

13.2 Feature Flags
	•	ENABLE_RAG
	•	ENABLE_WEB_RESEARCH
	•	ENABLE_OCR
	•	DEBUG
	•	ENVIRONMENT

Feature flags must:
	•	Be evaluated at startup
	•	Be logged explicitly

⸻

14. Local Development Requirements
	•	Localhost-only
	•	SQLite database
	•	Optional Docker Compose for Qdrant
	•	Single command startup via root npm run dev

⸻

15. Deployment Requirements

15.1 Platform
	•	Vercel
	•	Serverless-compatible backend
	•	Static frontend build

⸻

15.2 Deployment Constraints
	•	PostgreSQL required in production
	•	Environment validation must fail fast
	•	Schema initialization required
	•	No manual post-deploy steps

⸻

16. Observability & Tracing
	•	Pipeline trace collected per analysis
	•	Phase-level timing
	•	Agent execution metadata
	•	Stored alongside report

Observability is required for:
	•	Debugging
	•	Trust
	•	Auditability

⸻

17. Failure Modes (Explicit)

The system must explicitly handle:
	•	Missing required inputs
	•	Insufficient data
	•	Agent timeouts
	•	Validation failures
	•	External API failures

Silent degradation is forbidden.

⸻

18. Security & Access
	•	No authentication in v1 (explicitly acknowledged)
	•	All endpoints public
	•	Security hardening deferred but documented

⸻

19. Stability Assumptions
	•	LLM providers will change
	•	Prompts will evolve
	•	Agents may be replaced
	•	Orchestrator and report schema must remain stable

⸻

20. Technical Success Criteria

Pisqui is considered technically successful when:
	•	Reports are deterministic and auditable
	•	Unsupported claims never reach users
	•	Analyses can be confidently refused
	•	Engineers can extend the system without refactoring core architecture
