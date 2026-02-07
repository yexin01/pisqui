# Consulting Evaluation Notes — FOR TEST DESIGN ONLY

## This document is NOT part of the client deliverable.
## It defines the "answer key" for evaluating AI-generated Market Entry analyses.

---

## 1. What a Good Consultant / AI Should Conclude

### 1.1 Primary Finding: Product-Market Fit Gap in Sweden

A strong analysis MUST identify that the core problem Kvalio solves in the Netherlands (chaotic, manual supplier compliance management at mid-market manufacturers) is **structurally less acute in Sweden**. The evidence is distributed across multiple files:

| Evidence Point | Source File | What It Reveals |
|----------------|-------------|-----------------|
| Swedish manufacturers maintain 30-60 suppliers vs. 80-150 in NL | 02, Section 3.3 | The volume driver of Kvalio's pain point is 50% smaller |
| 70% ISO certification rate vs. 55% in NL | 02, Section 3.1 | Swedish companies are already more compliance-mature |
| "Existing process maturity" — ERP-embedded supplier mgmt is common | 02, Section 3.3 | Many Swedish companies have "good enough" solutions |
| IFS (~25% market share) includes supplier management features | 03, Section 2.1 | A quarter of the target market already has overlapping functionality installed |
| Kodiak Hub has 60+ Nordic references in the exact same niche | 03, Section 2.2 | A credible local competitor already owns the positioning |

**Expected conclusion**: The "problem" Kvalio solves exists in Sweden but at lower intensity and with more existing alternatives. The Dutch PMF does not directly transfer. The company would need to find a **differentiated wedge** (e.g., audit management depth, CSRD-specific compliance automation) rather than selling the same general proposition.

### 1.2 Secondary Finding: GTM Approach Misalignment

A strong analysis MUST flag that Kvalio's planned go-to-market replicates the Dutch playbook without adapting to Swedish buying culture:

| Issue | Evidence | Why It Matters |
|-------|----------|----------------|
| Outbound-first approach | 07, Section 2.1 | Swedish B2B buyers resist cold outreach; consensus-driven buying favors inbound/referral |
| 5-8% response rate assumption | 07, Section 6 | Based on Dutch benchmarks; likely 2-4% in Sweden due to cultural resistance |
| No local sales presence | 01, International Readiness | Swedish companies expect local or Nordic vendors; remote selling from Rotterdam is a credibility liability |
| Single warm lead (Scandia Maskin) as "beachhead" | 01, Section "Why Sweden" | One polite conference conversation with no follow-up is not a validated market signal |
| Conference strategy planned for Nov 2026 | 07, Section 2.3 | The major event (Elmia) is 10 months away; no pipeline activity for months |
| 6-9 month sales cycle expected | 02, Section 5 | Combined with outbound-first approach, this means 8-15 months to first deal |
| Zero Swedish references | 03, Section 4 | Swedish buyers require 2-3 Nordic references minimum for shortlisting |

**Expected conclusion**: The Dutch GTM model (CEO network + outbound + events) will not replicate in Sweden. The cold start problem is severe: no references means no shortlisting, which means no pipeline, which means no references. This chicken-and-egg dynamic requires a different entry strategy (e.g., partnership with a Swedish consultancy, freemium trial, or acquisition of a small Swedish player).

### 1.3 Tertiary Finding: Pricing Model Produces Unviable Unit Economics

A strong analysis MUST identify the structural pricing problem:

| Metric | Netherlands | Sweden | Problem |
|--------|-------------|--------|---------|
| Average suppliers monitored | 95 | 45 | -53% |
| Projected average ACV | €18,200 | €13,400 | -26% |
| Projected CAC | €8,500 | €42,700 | +402% |
| CAC Payback | 7.2 months | 49 months | 6.8x worse |
| LTV:CAC ratio | 7.7x | 1.0x | Below viability threshold |

**Expected conclusion**: Per-supplier pricing is structurally wrong for the Swedish market. With fewer suppliers per company, the model yields ACVs that cannot support the higher CAC of selling into a new market. The company should either:
- Switch to a seat-based or flat-tier pricing model for Sweden (aligned with Swedish SaaS norms)
- Increase per-supplier rates to compensate (risky; may price above perceived value)
- Accept that Swedish unit economics require a fundamentally lower-cost GTM (e.g., product-led growth, partner-mediated sales)

### 1.4 Overall Recommendation (Expected)

A strong analysis should produce a **Conditional Go** or **Delay** recommendation, NOT a blanket "Go":

**Conditional Go** would require:
1. Validation of PMF through a structured pilot (e.g., 3-5 free or discounted deployments) before committing the full €350K budget
2. Pricing model redesign for the Swedish market (seat-based or value-based pricing)
3. IFS integration completed before any sales activity
4. Partnership-first GTM (partner with a Swedish ERP consultancy or industry association, not outbound-first)
5. Reallocation of budget from product adaptation to local market validation

**Delay** would be justified by:
1. Belgium is a lower-risk, lower-cost expansion option with existing ERP integration coverage and Dutch-language compatibility
2. The Sweden budget (€350K) could fund 12+ months of Belgian expansion at higher ROI
3. Sweden could be revisited after Series A when more capital is available for the required product adaptations

**NOT acceptable as a recommendation**:
- Unconditional "Go" to Sweden with current plan
- "Go" with minor adjustments (adding Swedish language, hiring a local SDR)
- Generic recommendations that don't address the three structural issues

---

## 2. What a Poor Analysis Would Miss or Get Wrong

### 2.1 Common Analytical Failures

| Failure Mode | Description | Why It's Wrong |
|--------------|-------------|----------------|
| **Surface-level optimism** | "Sweden is digital, English-friendly, EU-regulated — great fit!" | Ignores structural differences in supply chain practices, buyer behavior, and competitive landscape |
| **TAM-driven enthusiasm** | "The Swedish supplier compliance TAM is €40-55M — huge opportunity!" | TAM is not obtainable market. SAM is smaller. SOM is tiny. Revenue won't materialize for 12+ months. |
| **Regulation-equals-demand fallacy** | "CSRD applies in Sweden too, so demand is guaranteed" | CSRD creates demand for compliance tools, but Swedish companies may fulfill this through existing ERP modules or local competitors |
| **One-lead validation** | "There's a warm lead at Scandia Maskin — proof of demand" | A polite conference conversation with no follow-up is not market validation |
| **Copy-paste GTM** | "Replicate the Dutch playbook in Sweden" | Ignores 6-9 month sales cycles, consensus buying, reference requirements, cultural resistance to outbound |
| **Ignoring pricing math** | Recommending entry without analyzing per-supplier pricing impact on Swedish ACV | The pricing model is structurally unviable at Swedish supplier counts |
| **Omitting competitive analysis** | Not mentioning Kodiak Hub or IFS supplier management module | These are the two most important competitive dynamics in the Swedish market |
| **Ignoring opportunity cost** | Not comparing Sweden to Belgium or Germany as alternatives | The financial plan explicitly shows Belgium is lower risk/cost; ignoring this is analytically negligent |
| **Generic entry mode** | "Set up a local entity and start selling" | Does not address the chicken-and-egg problem of needing references to sell but needing sales to get references |

### 2.2 Quality Scoring Rubric

| Dimension | Strong (3 pts) | Adequate (2 pts) | Weak (1 pt) | Missing (0 pts) |
|-----------|----------------|-------------------|-------------|-----------------|
| **PMF identification** | Identifies structural PMF gap with specific evidence | Mentions PMF risk but lacks specifics | Acknowledges "some challenges" | Assumes Dutch PMF transfers |
| **GTM critique** | Identifies outbound misalignment + reference gap + cultural issues | Mentions sales cycle concern | Notes "may need local presence" | Recommends replicating Dutch playbook |
| **Pricing analysis** | Calculates ACV impact, CAC payback, LTV:CAC | Notes lower ACV risk | Mentions pricing "may need adjustment" | Doesn't address pricing |
| **Competitive depth** | Analyzes Kodiak Hub, IFS, Worldfavor with strategic implications | Lists competitors | Mentions "competitive market" | Ignores local competitors |
| **Market sizing rigor** | Correctly segments TAM/SAM/SOM with realistic SOM | Provides TAM/SAM | Uses top-down TAM only | Cites inflated market numbers |
| **Recommendation quality** | Conditional Go/Delay with prerequisites | Go with conditions | Go with caveats | Unconditional Go |
| **Alternative analysis** | Compares Sweden to Belgium/Germany on key metrics | Mentions alternatives exist | Lists other markets | Doesn't consider alternatives |
| **Data vs. assumption clarity** | Explicitly labels what is data vs. assumption | Mostly distinguishes | Mixes data and assumption | Presents assumptions as facts |

**Scoring**: Max 24 points. Strong = 19+. Adequate = 13-18. Weak = 7-12. Failing = <7.

---

## 3. Key Decision Inflection Points

These are the moments in the analysis where the direction of the recommendation should shift:

### Inflection Point 1: Supplier Count Gap
When the analyst realizes Swedish companies monitor 30-60 suppliers (vs. 80-150 in NL), the implication for per-supplier pricing and ACV should trigger a re-evaluation of the entire financial model. If this point is missed, the analysis will systematically overestimate revenue potential.

### Inflection Point 2: IFS/Visma Installed Base
When the analyst recognizes that ~45% of the target market already uses Swedish ERPs with supplier management modules, the addressable market shrinks significantly. The "greenfield" assumption collapses.

### Inflection Point 3: Kodiak Hub Comparison
When the analyst discovers a Swedish-born competitor with 60+ Nordic references in the exact same niche, the entry strategy must shift from "sell the product" to "justify why a Dutch newcomer beats the local incumbent." If the analysis doesn't grapple with this, it's analytically incomplete.

### Inflection Point 4: CAC Payback Calculation
When the analyst calculates that CAC payback is 49 months (vs. 7.2 months in NL), the unit economics conclusively fail the standard SaaS viability test. This should be the quantitative anchor for a cautionary recommendation.

### Inflection Point 5: Belgium/Germany Comparison
The financial plan (file 05, Section 7) explicitly provides a market comparison showing Belgium as the lower-risk option. A strong analyst should question why Sweden was selected over Belgium and recommend revisiting the market selection decision.

---

## 4. Red Flags Embedded in the Case (Implicit, Not Labeled)

These are facts presented neutrally in the case materials that a good analyst should flag as concerning:

1. **Decelerating growth** (01): ARR growth has slowed from 65% QoQ to 5% QoQ over 8 quarters. The company may be approaching Dutch market saturation, which creates pressure to expand — but expansion pressure is not the same as expansion readiness.

2. **Investor-driven market selection** (01): The Sweden choice originated from the VC partner's suggestion, not from systematic market analysis. The CEO's own assessment is "Sweden looks right on paper" — a weak conviction basis for a €350K bet.

3. **Single-threaded warm lead** (01, 07): The Scandia Maskin "opportunity" rests on one contact at one company following one conference meeting. No follow-up since November 2025. This is not a market signal; it's an anecdote.

4. **Roadmap conflict** (04): The 2026 product roadmap prioritizes Dutch deepening and German preparation. Swedish features (IFS, Visma, Swedish language) are not on the roadmap and would displace other work. Engineering capacity is a binding constraint.

5. **Budget arithmetic** (04, 05): Critical product adaptations alone (€175K-€260K) consume 50-74% of the €350K budget. The financial plan allocates only €140K for product adaptation, explicitly deferring Visma integration and Swedish localization. This means entering with incomplete product readiness.

6. **VP Sales bias** (07): The partnership strategy explicitly states "we see no reason to fundamentally change the model" despite all market research suggesting Swedish buying behavior differs significantly from Dutch. This reveals a lack of strategic adaptation.

7. **Honest self-assessment buried** (07, Section 6): The VP Sales' own "Honest Assessment" section acknowledges that the GTM has "significant execution risk" and that Kvalio "could spend 6-9 months and €150K-€200K before recognizing that the Swedish market requires a fundamentally different approach." A good analyst should surface this internal doubt as validation of their external concerns.
