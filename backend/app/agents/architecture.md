# Multi-Agent Architecture (Pisqui) — System-Level Specification

## Purpose

This document defines the system-level architecture for delivering **consulting-grade strategic analyses** via a deterministic, auditable multi-agent pipeline.

It clarifies:
- Which agents are **core invariants** across all analyses
- Which agents are **specialists** selected per analysis type
- How agents **communicate** (and do not communicate)
- The pipeline phases, artifacts, and governance rules the system relies on

This is a **system architecture** document (not consulting knowledge, not product analysis specs, and not code).

---

## Design Principles

1. **Deterministic execution**
   - Fixed pipeline phases
   - Low-variance prompts (structured outputs; low temperature)
   - Stable artifacts (structured truth objects; consistent schemas)

2. **Auditability and traceability**
   - Every material claim must be classifiable by source category:
     - User Data
     - Company Documents
     - External Research
     - Inference
   - The system must support claim validation and confidence calibration.

3. **Separation of concerns**
   - Consulting Knowledge (how to think) is separated from Product Truth (what must exist).
   - Specialist agents produce analysis; control agents validate and decide.

4. **Graceful degradation**
   - Partial results are allowed when some agents fail or data is missing.
   - Missing data and uncertainty must reduce confidence explicitly.

5. **Extensibility**
   - New analysis types can be added by defining analysis specs and prompt overlays without refactoring the core pipeline.

---

## Core System Components (Invariants)

These components are expected to exist and function across **all** analysis types.

### 1) Orchestrator
**Role:** Execution engine for the full pipeline.

Responsibilities:
- Build a problem framing artifact
- Retrieve relevant context (documents / RAG) when enabled
- Decide whether external research should be triggered
- Run specialist agents (typically in parallel)
- Run validation (Reviewer)
- Run final synthesis and decision (Moderator)
- Persist outputs, references, and pipeline trace metadata

---

### 2) Research Agent (Optional but common)
**Role:** Evidence enrichment (not analysis).

Responsibilities:
- Identify knowledge gaps in the current context
- Generate targeted search queries
- Collect external sources and extract structured findings
- Score source credibility and relevance

Constraints:
- Produces findings and citations only
- Must not produce recommendations or analysis conclusions

---

### 3) Reviewer Agent (Invariant control agent)
**Role:** Quality assurance and claim validation.

Responsibilities:
- Extract material claims from specialist outputs and truth objects
- Validate claims against admissible sources
- Detect cross-agent contradictions
- Produce section-level and overall confidence indicators
- Flag unsupported or weak claims

Constraints:
- Does not generate strategy or recommendations
- Does not rewrite content; only validates and flags

---

### 4) Moderator Agent (Invariant control agent)
**Role:** Final decision and synthesis.

Responsibilities:
- Combine specialist outputs and validated evidence
- Resolve contradictions (using Reviewer signals and evidence strength)
- Produce a single decision-grade recommendation with alternatives
- Ensure required report structure is satisfied (decision-first, assumptions, risks, actions)

Constraints:
- Must not introduce new factual claims without evidence
- Must respect Reviewer flags and confidence calibration rules

---

## Specialist Agents (Selected Per Analysis Type)

Specialists are activated based on the analysis type. Typical specialists include:

- Strategy Agent
- GTM Agent
- Finance Agent
- Risk Agent

Specialists must:
- Stay in-lane (clear scope boundaries)
- Produce structured outputs (truth object contributions)
- Explicitly mark uncertainty and inference
- Avoid assuming missing data

Specialists must not:
- Call other agents directly
- Decide final recommendations (reserved for Moderator)
- Validate claims (reserved for Reviewer)

---

## Communication Model

### No direct agent-to-agent messaging (specialists)
Specialist agents do not communicate with each other directly.

Rationale:
- Prevents groupthink and cascading hallucinations
- Preserves independent viewpoints
- Simplifies parallel execution and failure isolation

### Communication via shared artifacts only
Agents interact only through **immutable artifacts** assembled and managed by the Orchestrator.

Primary artifacts:
- `problem_framing`
- `enriched_context` (includes selected RAG chunks and research findings)
- specialist structured outputs (truth object contributions)
- `reviewer_output` (validation results)
- final `report` (Moderator synthesis)

Only control agents (Reviewer, Moderator) see all specialist outputs.

---

## Pipeline Phases (Fixed)

### Phase 1 — Enrichment (Sequential)
Outputs:
- Problem framing artifact
- Retrieved context (documents / RAG) when enabled
- Optional external research findings

### Phase 2 — Core Analysis (Parallel)
Outputs:
- Specialist agent outputs (structured)
- Partial truth object population

### Phase 3 — Validation & Synthesis (Sequential)
Outputs:
- Reviewer validation results (claims reviewed, verified, flagged, conflicts, confidence)
- Moderator final synthesis (decision, alternatives, actions, assumptions, risks, confidence)

---

## Analysis Specialization Mechanism

An analysis type is defined by:
1. **Analysis specification** (product truth):
   - analysis contract
   - truth objects
   - input schema
   - evidence map

2. **Prompt overlays** (execution):
   - per-agent overlays that map the analysis spec into agent responsibilities

The orchestrator selects specialists for an analysis type and applies the corresponding overlays.

---

## Failure and Confidence Policy

### Failure Handling
- If a specialist agent fails or times out: proceed with partial outputs; confidence must be reduced.
- If research is unavailable: proceed with explicit evidence limitations.
- If validation indicates high unsupported-claim rate: flag claims and reduce confidence; Moderator must reflect this.

### Confidence Ownership
- Reviewer computes evidence-grounded validation signals and section confidence.
- Moderator sets final confidence, constrained by Reviewer signals and evidence completeness.

---

## Knowledge Dependencies

The system relies on a strict separation of knowledge domains:

1. **Consulting Knowledge Base (CKB)**
   - Stable methodologies, frameworks, evidence standards
   - Not company-specific

2. **Company Knowledge Base (CoKB)**
   - User inputs, uploaded documents, extracted KPIs
   - Per-company and per-analysis isolation

3. **External Research**
   - Runtime retrieval of third-party sources
   - Must include credibility / recency evaluation

---

## What the System “Rests On”

The system’s reliability depends on three pillars:

1. **Contracts**
   - Truth objects, evidence map, and input gating define what the system must produce.

2. **Validation**
   - Reviewer enforces evidence discipline and flags weak claims.

3. **Deterministic pipeline**
   - Fixed phases and artifact-based communication prevent uncontrolled drift.

---

## Notes on Extending the System

To add a new analysis type:
- Create its analysis specification (contract, truth objects, input schema, evidence map)
- Create prompt overlays for the relevant specialist agents
- Update the analysis-to-agent mapping in the orchestrator

No changes should be required to the core pipeline structure.
