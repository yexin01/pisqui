# Market Entry – Evidence Map

## Purpose

This document defines the **evidence mapping rules** for the Market Entry analysis.

Its purpose is to:
- Map each truth object to its admissible evidence sources
- Define evidence priority and substitution rules
- Specify behavior when evidence is missing, weak, or conflicting
- Enable deterministic claim validation and confidence calibration

This document is a **product-level truth** and must remain consistent with:
- Consulting Knowledge Base (CKB)
- Analysis Contract
- Truth Objects
- Input Schema

---

## Evidence Source Categories

The Market Entry analysis uses four evidence source categories:

1. User Data  
   Structured inputs provided directly by the user.

2. Company Documents  
   Uploaded documents, extracted data, and KPIs specific to the analysis.

3. External Research  
   Third-party sources retrieved at runtime (market reports, public data, regulatory sources).

4. Consulting Knowledge  
   Methodologies, heuristics, and frameworks defined in the Consulting Knowledge Base.

Inference is allowed only when explicitly labeled and must never replace missing evidence silently.

---

## Evidence Mapping by Truth Object

### 1. MarketScopeSpec

**Primary Sources**
- User Data
- Company Documents

**Secondary Sources**
- Consulting Knowledge (for scoping logic)

**Not Allowed**
- External Research as the sole source for scope definition

**Missing Evidence Policy**
- If scope dimensions cannot be inferred from user data, execution must be refused or annotated as insufficient data.
- Vague scope definitions automatically reduce confidence.

---

### 2. MarketSizingEstimate

**Primary Sources**
- External Research
- Company Documents (if relevant internal data exists)

**Secondary Sources**
- Consulting Knowledge (methodology only)
- Inference (assumptions and triangulation)

**Not Allowed**
- Consulting Knowledge as a numerical source

**Missing Evidence Policy**
- If no credible external sources are available, estimates must be expressed as low-confidence ranges.
- Absence of external data requires explicit “insufficient data” statements.

---

### 3. CompetitorLandscape

**Primary Sources**
- External Research
- Company Documents

**Secondary Sources**
- User Data
- Inference

**Not Allowed**
- Consulting Knowledge as a competitor list source

**Missing Evidence Policy**
- If competitor data is incomplete, the analysis must state limitations explicitly.
- At least one competitor category must be populated or justified.

---

### 4. BarrierRegister

**Primary Sources**
- External Research
- Company Documents

**Secondary Sources**
- Consulting Knowledge (barrier typologies)
- Inference

**Not Allowed**
- Inference without linkage to structural evidence

**Missing Evidence Policy**
- Barriers without supporting evidence must be downgraded in impact or flagged.
- Regulatory barriers without authoritative sources must not anchor decisions.

---

### 5. EntryOptions

**Primary Sources**
- Consulting Knowledge
- Company Documents

**Secondary Sources**
- Inference

**Not Allowed**
- External Research as the sole basis for strategic option generation

**Missing Evidence Policy**
- Options may be proposed with partial evidence but must list explicit prerequisites.
- Evidence gaps must reduce confidence, not block option generation.

---

### 6. EntryRecommendation

**Primary Sources**
- Aggregated Truth Objects

**Secondary Sources**
- Inference

**Not Allowed**
- Direct reliance on raw research or documents without synthesis

**Missing Evidence Policy**
- If upstream truth objects are weak or incomplete, confidence must be reduced.
- A recommendation must still be produced unless explicitly refused.

---

## Cross-Section Evidence Rules

- No claim may implicitly mix evidence categories.
- Numerical claims must never rely solely on inference.
- Consulting Knowledge informs reasoning, not facts.
- External Research must meet recency and credibility standards defined in CKB.

---

## Conflicting Evidence Handling

When evidence conflicts:
- Conflicts must be explicitly acknowledged.
- Differences in scope, timeframe, or methodology must be explained.
- Conservative interpretation is preferred.
- Unresolved conflicts reduce confidence.

---

## Insufficient Evidence Handling

When evidence is insufficient:
- Claims must be labeled as low confidence or omitted.
- Sections affected must include “insufficient data” annotations.
- Confidence must be adjusted accordingly.

---

## Reviewer Validation Expectations

The reviewer must be able to:
- Trace each material claim to an allowed evidence category
- Verify that evidence priority rules were respected
- Identify unsupported or misclassified claims
- Justify confidence adjustments based on evidence quality

Failure to comply with this evidence map invalidates the analysis as decision-grade.
