# Market Entry – Truth Objects

## Purpose

This document defines the **structured truth objects** that a Market Entry analysis must produce.

Truth objects are:
- The canonical internal representation of analytical outputs
- Independent from agents, prompts, or UI
- The units against which validation, confidence scoring, and synthesis occur

Agents populate truth objects.
The Reviewer validates claims within truth objects.
The Moderator synthesizes truth objects into the final report.

---

## Truth Object Overview

A Market Entry analysis produces the following truth objects:

1. MarketScopeSpec
2. MarketSizingEstimate
3. CompetitorLandscape
4. BarrierRegister
5. EntryOptions
6. EntryRecommendation

Each object has:
- A defined purpose
- Required and optional fields
- Allowed source types per field
- Validation rules

---

## 1. MarketScopeSpec

### Purpose
Define the exact market being evaluated, with explicit boundaries.

### Fields
- market_definition (string, required)  
  One-sentence definition of the market.

- customer_type (string, required)  
  Description of the target customer / ICP.

- use_case (string, required)  
  Primary problem or job-to-be-done.

- geography (string, required)  
  Geographic scope of the market.

- inclusion_criteria (list[string], optional)  
  What is explicitly included in the market.

- exclusion_criteria (list[string], optional)  
  What is explicitly excluded from the market.

### Allowed Source Types
- User Data
- Company Documents
- Inference

### Validation Rules
- market_definition must be a single sentence
- All four core dimensions (customer, use case, geography, willingness to pay) must be inferable
- Vague categories invalidate the object

---

## 2. MarketSizingEstimate

### Purpose
Quantify the size of the market using defensible methods and assumptions.

### Fields
- tam_range (min, max, currency, required)
- sam_range (min, max, currency, required)
- som_range (min, max, currency, required)

- sizing_methods (list[string], required)  
  e.g. top-down, bottom-up, triangulation

- key_assumptions (list[string], required)

- confidence_level (High / Medium / Low, required)

### Allowed Source Types
- External Research
- Company Documents
- Inference

### Validation Rules
- All estimates must be ranges
- At least one explicit assumption per estimate
- Point estimates without ranges are invalid
- Confidence must be justified by evidence quality

---

## 3. CompetitorLandscape

### Purpose
Describe the competitive context from the customer’s perspective.

### Fields
- direct_competitors (list[Competitor], optional)
- indirect_competitors (list[Competitor], optional)
- substitutes (list[Competitor], optional)

Where Competitor includes:
- name (string)
- competitor_type (direct / indirect / substitute)
- rationale (string)
- positioning_notes (string, optional)

### Allowed Source Types
- External Research
- Company Documents
- Inference

### Validation Rules
- Each competitor must include an inclusion rationale
- Feature lists alone are insufficient
- At least one competitor category must be populated unless explicitly justified

---

## 4. BarrierRegister

### Purpose
Identify and assess barriers to market entry and their impact.

### Fields
- barriers (list[Barrier], required)

Where Barrier includes:
- barrier_type (regulatory, distribution, switching_costs, incumbent_advantage, other)
- description (string)
- impact_level (High / Medium / Low)
- mitigation_options (list[string], optional)

### Allowed Source Types
- External Research
- Company Documents
- Inference

### Validation Rules
- Each barrier must link to an impact on feasibility
- Barriers without mitigation increase risk severity
- Impact level must be justified

---

## 5. EntryOptions

### Purpose
Define viable strategic paths for entering the market.

### Fields
- options (list[EntryOption], required)

Where EntryOption includes:
- option_name (string)
- description (string)
- prerequisites (list[string], required)
- key_tradeoffs (list[string], required)
- relative_risk (High / Medium / Low)

### Allowed Source Types
- Consulting Knowledge
- Inference
- Company Documents

### Validation Rules
- At least two options must be defined
- Each option must include downsides
- Prerequisites must be explicit

---

## 6. EntryRecommendation

### Purpose
Produce a clear decision and rationale.

### Fields
- decision (Enter / Do Not Enter)
- recommended_option (string)
- rationale (string)
- key_assumptions (list[string])
- kill_criteria (list[string], required)
- overall_confidence (High / Medium / Low, required)

### Allowed Source Types
- Inference
- Aggregated Truth Objects

### Validation Rules
- Decision must be binary
- Rationale must reference prior truth objects
- Kill criteria must be explicit and testable
- Confidence must reflect evidence quality across objects

---

## Cross-Object Rules

- Truth objects must be internally consistent
- Later objects may reference earlier ones, not vice versa
- Missing or weak truth objects must reduce confidence
- Inference-heavy objects must be explicitly labeled as such

---

## Reviewer Expectations

A reviewer must be able to:
- Extract verifiable claims from each truth object
- Trace claims to source types
- Flag unsupported or conflicting assertions
- Justify confidence scoring

Failure at the truth-object level invalidates the analysis as decision-grade.
