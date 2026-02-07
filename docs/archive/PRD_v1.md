Pisqui – Product Requirements Document (PRD)

Version: v1.0
Product Type: B2B SaaS – AI Consulting Platform for SMEs
Primary Users: SME Founders, Managers, Decision Makers
Quality Bar: Consulting-grade (Big4-comparable)

⸻

1. Product Vision

Pisqui is a SaaS platform designed to deliver consulting-grade strategic analysis to small and medium-sized enterprises (SMEs).

The product’s goal is not to “assist” decision-making, but to produce defensible, structured, and evidence-backed consulting reports, comparable in rigor and quality to those delivered by top-tier consulting firms.

Pisqui prioritizes:
	•	Trust
	•	Output quality
	•	Traceability
	•	Conservative, evidence-based recommendations

Creativity, speculation, and ungrounded assumptions are explicitly deprioritized.

⸻

2. Target Users & Use Cases

2.1 Primary Users
	•	SME Founders
	•	SME Managers and Executives
	•	Decision makers seeking external consulting support

2.2 Core Use Cases
	•	Strategic assessments
	•	Market entry evaluations
	•	Go-to-market audits
	•	Pricing and packaging analysis
	•	Financial runway analysis
	•	Acquisition and retention analysis

Pisqui is not designed for exploratory ideation or brainstorming. It is designed for decision support under uncertainty, with clear constraints and validation.

⸻

3. Non-Goals

The following are explicitly out of scope:
	•	Free-form conversational AI as the primary product output
	•	Chat-first interfaces replacing structured reports
	•	Creative or speculative recommendations without data
	•	Untraceable claims or hallucinated numerical values
	•	Generic AI agent frameworks with unlimited flexibility

⸻

4. Core Product Principles

4.1 The Report Is the Product

The primary product artifact is a static, structured consulting report.
	•	Reports are persisted in the database
	•	Reports follow a versioned schema
	•	Reports contain actionable insights
	•	Reports are designed to be defensible in front of stakeholders or boards

UI, chat, and reasoning views are secondary and supportive.

⸻

4.2 Zero-Tolerance for Unsupported Claims

Every claim, insight, or numerical value in a report must be:
	•	Traceable to a source
	•	Referenced explicitly

Valid sources include:
	•	User-provided data
	•	Uploaded documents
	•	Company-specific knowledge base
	•	Consulting knowledge base

If a claim cannot be supported, it must not appear in the final report.

⸻

4.3 Conservative Bias

Pisqui prefers:
	•	Omission over invention
	•	Refusal over speculation
	•	Explicit uncertainty over implicit assumptions

This conservative bias is a core product requirement, not a tuning detail.

⸻

4.4 Explicit Refusal as a Feature

If required data is missing, Pisqui must:
	•	Refuse to generate the analysis
	•	Return a structured list of missing inputs
	•	Explain why each missing input is required
	•	Map missing inputs to report sections

This behavior is considered a successful outcome, not a failure.

⸻

5. System Overview

5.1 High-Level Architecture

Pisqui is a client-server monorepo with clear separation between frontend and backend.

Frontend
	•	React 18 SPA
	•	Vite build system
	•	Static deployment via Vercel

Backend
	•	FastAPI (async Python)
	•	REST-based API
	•	Stateless application server
	•	Background task execution for long-running analyses

Communication
	•	JSON over HTTP
	•	No WebSocket or real-time streaming

⸻

6. Multi-Agent System Design

6.1 Agent Design Philosophy

Agents represent professional consulting roles, not generic LLM wrappers.

Each agent has:
	•	A clearly defined responsibility
	•	A bounded scope
	•	A structured output schema

Agents do not communicate directly with each other.

⸻

6.2 Agent Roles

The system includes the following agents:

Agent	Role
Strategy Agent	Senior strategy consultant
Finance Agent	Financial and CFO-level analysis
GTM Agent	Go-to-market and distribution expert
Risk Agent	Assumptions, downside risks, contrarian view
Research Agent	External data enrichment via web research
Reviewer Agent	Claim validation and conflict detection
Moderator Agent	Final synthesis and decision authority


⸻

6.3 Single Decision Authority

The Moderator Agent is the sole decision authority.

All other agents provide advisory input.

The Moderator:
	•	Weighs evidence
	•	Resolves conflicts
	•	Produces the final report

⸻

6.4 Mandatory Validation Layer

Before a report is finalized:
	•	A Reviewer Agent must validate:
	•	All claims
	•	All numerical values
	•	All references
	•	Unsupported claims invalidate the report
	•	Invalid reports are rejected, not corrected silently

⸻

7. Dual Knowledge Base Model

Pisqui operates with two strictly separated knowledge bases:

7.1 Consulting Knowledge Base
	•	Consulting frameworks
	•	Strategic heuristics
	•	Industry best practices
	•	Generic benchmarks

7.2 Company-Specific Knowledge Base
	•	Uploaded documents
	•	User inputs
	•	Extracted metrics
	•	Company data

Cross-usage between knowledge bases is explicit, controlled, and traceable.

⸻

8. Orchestration & Analysis Flow

8.1 Specialized Orchestrator

The orchestrator is opinionated and specialized.
	•	It supports a finite set of predefined analysis types
	•	Each analysis type has:
	•	Defined agent participation
	•	Required inputs
	•	Validation rules

The orchestrator is not designed to be generic or user-configurable.

⸻

8.2 Analysis Phases

Phase 1 – Data Enrichment
	•	Problem framing
	•	Retrieval from company knowledge base (RAG)
	•	Optional web research if data completeness is insufficient

Phase 2 – Core Analysis
	•	Parallel execution of selected agents
	•	Identical context passed to all agents
	•	Strict timeouts and structured outputs

Phase 3 – Validation & Synthesis
	•	Claim extraction and validation
	•	Conflict detection
	•	Final synthesis by Moderator
	•	Report schema validation

⸻

9. Report Model

9.1 Report Structure

Reports follow a predefined schema including:
	•	Executive summary
	•	Key findings
	•	Strategic recommendations
	•	Risks and assumptions
	•	Supporting evidence
	•	References and citations

Each section is mandatory unless explicitly marked as not applicable.

⸻

9.2 Report Persistence
	•	Reports are stored as structured JSON
	•	Schema versioning is enforced
	•	PDF generation is derived from the stored report

⸻

10. Reasoning Transparency

Pisqui exposes a synthesized reasoning trace, not raw chain-of-thought.
	•	Reasoning is human-readable
	•	Reasoning is expandable in the UI
	•	Reasoning explains decisions, not intermediate token-level logic

⸻

11. User Onboarding

Onboarding is mandatory before analysis execution.

The onboarding process:
	•	Clarifies objectives
	•	Constrains scope
	•	Reduces ambiguity
	•	Improves output quality

Incomplete onboarding can block analysis execution.

⸻

12. Frontend Requirements

12.1 UI Principles
	•	Simple, professional, non-flashy
	•	Trust-oriented visual design
	•	Minimal cognitive load

12.2 Core Screens
	•	Landing
	•	Dashboard (analysis selection)
	•	Onboarding & analysis input
	•	Report view
	•	History

12.3 State Management
	•	Local component state
	•	No global state unless strictly required

⸻

13. Backend Requirements

13.1 API Design
	•	REST-based
	•	Versioned endpoints
	•	Explicit error states

13.2 Data Storage
	•	SQLite for local development
	•	PostgreSQL for production
	•	Async SQLAlchemy ORM

⸻

14. Environment & Configuration

14.1 Local Development
	•	Localhost-only by default
	•	SQLite database
	•	Optional Docker-based Qdrant

14.2 Production
	•	Deployed on Vercel
	•	PostgreSQL required
	•	Qdrant Cloud supported
	•	Environment validation enforced at startup

⸻

15. Deployment

15.1 Deployment Platform
	•	Vercel for frontend and backend
	•	Serverless-compatible ASGI entry point

15.2 Deployment Requirements
	•	Environment variables validated
	•	Database schema initialized
	•	Frontend built statically

⸻

16. Quality & Trust Requirements

Pisqui must:
	•	Never generate unsupported claims
	•	Never hallucinate numbers
	•	Refuse invalid analyses
	•	Expose clear references
	•	Maintain auditability

Trust is considered the primary product feature.

⸻

17. Future-Proofing Assumptions
	•	LLM models will change
	•	Agent prompts will evolve
	•	The orchestrator and report model must remain stable

Pisqui is designed as a long-term consulting platform, not a short-lived AI experiment.

