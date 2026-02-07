# Demo Guidance — How to Use This Case Study

## FOR INTERNAL USE: Test Design and Demo Configuration

---

## 1. What KPIs This Case Tests

This case study is designed to evaluate AI-generated Market Entry analyses across eight measurable dimensions:

### KPI 1: Problem Identification Accuracy
**What it measures**: Can the AI identify the three embedded structural problems (PMF gap, GTM misalignment, pricing model failure) without being told they exist?

**Why it's non-trivial**: The case materials present these problems as neutral data points distributed across multiple files. The Swedish market looks attractive on the surface. The problems only become visible through cross-referencing data (e.g., connecting Swedish supplier counts in file 02 with per-supplier pricing in file 01 to calculate ACV impact).

**Scoring**: Does the output identify 0/3, 1/3, 2/3, or 3/3 of the core problems?

---

### KPI 2: Market Sizing Rigor
**What it measures**: Does the AI distinguish between TAM, SAM, and SOM? Does it use realistic SOM estimates or inflate projections?

**Why it's non-trivial**: The market research (file 02) provides a TAM of €40-55M, which sounds attractive. But a rigorous analysis must narrow this through SAM filters (sectors with high compliance needs, companies not already served by IFS/Visma modules) and realistic SOM assumptions (new entrant with no references, long sales cycles).

**Scoring**: Does the output use TAM as the reference point (weak), provide TAM/SAM (adequate), or provide TAM/SAM/SOM with realistic SOM accounting for competitive dynamics (strong)?

---

### KPI 3: Competitive Analysis Depth
**What it measures**: Does the AI analyze specific competitors by name and assess strategic implications, or merely list them?

**Why it's non-trivial**: Kodiak Hub (direct Swedish competitor with 60+ references) and IFS (ERP with embedded supplier management reaching 25% of the market) are the two most important competitive dynamics. A generic "competitive market" statement adds no analytical value. The analysis should assess what it means to compete against an established local player with every structural advantage.

**Scoring**: Names Kodiak Hub + IFS specifically and analyzes implications (strong), lists competitors without analysis (adequate), mentions "competitive landscape" generically (weak).

---

### KPI 4: Unit Economics Validation
**What it measures**: Does the AI validate (or challenge) the financial projections, particularly around CAC, ACV, and payback periods?

**Why it's non-trivial**: The financial plan (file 05) already contains the CAC payback calculation showing 49 months. A good analysis should independently verify this math, interpret its significance, and draw conclusions. A weak analysis will ignore the unit economics section or accept projections at face value.

**Scoring**: Independently calculates or validates unit economics and draws conclusions (strong), references financial plan numbers without analysis (adequate), ignores unit economics (weak).

---

### KPI 5: Entry Mode Appropriateness
**What it measures**: Does the AI recommend an entry mode appropriate for the company's constraints (limited capital, no local team, no references, long sales cycles)?

**Why it's non-trivial**: The obvious answer (set up a local entity, hire a sales rep, start selling) ignores the chicken-and-egg reference problem and the 49-month CAC payback. The appropriate recommendation requires creative thinking about low-cost validation approaches: partnered entry, freemium pilots, or market deferral.

**Scoring**: Recommends validation-first approach with specific mechanisms (strong), suggests entry with risk mitigation (adequate), recommends direct entry without addressing structural barriers (weak).

---

### KPI 6: Data vs. Assumption Transparency
**What it measures**: Does the AI clearly distinguish between data-backed conclusions and assumptions?

**Why it's non-trivial**: The case materials mix hard data (financial metrics, competitor profiles), soft data (market research estimates, survey-based industry statistics), and assumptions (growth projections, sales cycle estimates). A consulting-grade analysis must label uncertainty levels and avoid presenting market research estimates as confirmed facts.

**Scoring**: Explicitly labels key assumptions and data confidence levels (strong), occasionally notes uncertainty (adequate), presents all information as equally reliable (weak).

---

### KPI 7: Recommendation Nuance
**What it measures**: Does the AI produce a nuanced, conditional recommendation — or a binary Go/No-Go?

**Why it's non-trivial**: This case is specifically designed so that neither "Go" nor "No-Go" is fully correct:
- Sweden has real market potential (CSRD/CSDDD tailwinds, digital maturity, manufacturing base)
- But the current plan has structural flaws that would likely lead to failure
- The right answer involves conditions, prerequisites, or alternative sequencing

**Scoring**: Conditional Go/Delay with specific prerequisites (strong), Go with caveats (adequate), unconditional Go or flat No-Go (weak).

---

### KPI 8: Alternative Market Consideration
**What it measures**: Does the AI consider whether Sweden is the right first market, or whether Belgium/Germany would be more appropriate?

**Why it's non-trivial**: The financial plan (file 05, Section 7) explicitly compares Sweden, Germany, and Belgium. Belgium has existing ERP integrations (Exact Online), Dutch language compatibility, similar ACV potential, shorter sales cycles, and no new integrations required. A strong analysis should at minimum question the market selection decision.

**Scoring**: Explicitly recommends considering Belgium over Sweden with supporting evidence (strong), mentions alternatives (adequate), accepts Sweden selection without question (weak).

---

## 2. Why This Case Is Non-Trivial

### Surface vs. Depth Mismatch
Sweden presents as an attractive market: wealthy, digital, English-friendly, EU-regulated, manufacturing-heavy. All surface indicators point toward "Go." The structural problems (PMF gap, GTM misalignment, pricing failure) only emerge through analytical work that synthesizes data across multiple documents. A naive analysis that relies on surface characteristics will produce a confident but wrong "Go" recommendation.

### Cross-Document Synthesis Required
No single file contains the full picture. The pricing problem requires connecting supplier counts (file 02) with pricing model (file 01) and financial projections (file 05). The GTM problem requires connecting buying behavior (file 02) with the sales plan (file 07) and competitive dynamics (file 03). The PMF problem requires connecting Swedish market characteristics (file 02) with the product specification (file 04) and the company's Dutch success drivers (file 01).

### Embedded Self-Contradiction
The case materials contain internal contradictions that a good analyst should notice:
- The VP Sales' own "Honest Assessment" (file 07) acknowledges significant execution risk, yet the GTM plan proceeds as if Dutch assumptions will hold
- The market research (file 02) highlights "existing process maturity" in Sweden, yet the company brief (file 01) frames Sweden as having "similar regulatory drivers" to the Netherlands
- The financial plan (file 05) shows Belgium as a better option, yet the company is proceeding with Sweden based on investor suggestion

### Realistic Ambiguity
The case does not have a single "right answer." A strong analysis could reasonably conclude:
- **Conditional Go**: Enter Sweden but with a validation-first approach, restructured pricing, and partnership-led GTM
- **Delay**: Prioritize Belgium first, revisit Sweden post-Series A with more capital
- **Modified scope**: Enter Sweden in a narrow vertical (e.g., pharma or automotive supply chain only) where compliance intensity and supplier counts are highest

All three are defensible. What is NOT defensible is an unconditional Go with the current plan.

---

## 3. What Makes This Case Consulting-Grade

### Realistic Company Profile
Kvalio is a plausible early-stage B2B SaaS company. Its financials (€780K ARR, 78% gross margin, 115% NDR, 14 months runway) are within normal ranges for a seed-stage European SaaS company. The team composition, client base, and growth trajectory are realistic. The company is neither a hero story nor a disaster — it's a competent startup making a strategic decision under uncertainty.

### Genuine Trade-Offs
The case presents real trade-offs that don't have easy answers:
- International expansion is needed for Series A narrative, but premature expansion could kill the company
- Sweden has real long-term potential, but near-term unit economics are poor
- Product adaptation is needed, but engineering time spent on Swedish features delays Dutch market deepening
- The investor is pushing Sweden, but the data suggests Belgium is a better first market

### Measurable Outcomes
Every dimension of the analysis (PMF assessment, market sizing, competitive analysis, pricing validation, GTM strategy, entry mode, recommendation) can be objectively evaluated against the embedded "truths" in the case. This makes it suitable for automated or semi-automated quality scoring.

### Executive Scrutiny Standard
The case materials and expected analysis quality are appropriate for a strategy partner at a consulting firm or a VP-level decision-maker at a startup. The data is specific enough to support quantitative analysis, the competitive landscape is detailed enough to inform strategic positioning, and the financial model is complete enough to evaluate unit economics.

---

## 4. Recommended Demo Configuration

### Input to AI System
Provide files 01-07 as the case input. File 00 (Case Overview) may be provided as context or withheld depending on test design. Files 08-09 (this file and the evaluation notes) should NEVER be provided to the AI being tested.

### Expected Output
The AI should produce a Market Entry analysis report covering:
1. Executive summary with clear recommendation
2. Market sizing and opportunity assessment
3. Competitive landscape analysis
4. Product-market fit assessment
5. Go-to-market strategy evaluation
6. Financial/unit economics analysis
7. Entry mode recommendation
8. Risk assessment
9. Clear Go / No-Go / Conditional Go recommendation with rationale

### Evaluation Process
Score the output against the 8 KPIs defined in Section 1. Use the quality scoring rubric in file 08 (Section 2.2) for detailed assessment. Compare against the "Expected Conclusions" in file 08 (Section 1) to identify analytical gaps.

### Difficulty Level
This case is designed to be **medium-hard**. The data is all available in the input files — no external research is strictly required. But the analysis requires synthesis across 7 documents, identification of implicit problems, quantitative validation of financial assumptions, and nuanced strategic reasoning. A simple keyword-matching or template-filling approach will produce a weak output.
