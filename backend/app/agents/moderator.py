"""
Moderator Agent - Synthesizes all agent outputs and generates final report.

This is the "Lead Partner" that:
- Frames the initial problem
- Receives all agent outputs
- Resolves conflicts between perspectives
- Selects the final recommendation
- Generates the structured report

The Moderator is responsible for ensuring the report contains ALL required sections:
1. Executive Decision Summary
2. Recommended Option
3. Alternatives Considered
4. Key Assumptions
5. Top 3 Actions (with owner + KPI)
6. Risks & Mitigations
"""
from typing import Dict, Any, List
import json
import openai
from datetime import datetime, timezone

from app.config import settings
from app.agents.base import AgentOutput
from app.agents.base_with_retry import RetryMixin
from app.schemas import (
    ReportContent,
    ActionItem,
    RiskMitigation,
    AlternativeOption,
    SourceReference,
    ConfidenceIndicator,
    EnhancedAssumption,
    FlaggedClaim
)
from app.services.analysis_types import get_analysis_type_name
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class ModeratorAgent(RetryMixin):
    """
    The Moderator Agent acts as the Lead Partner.
    
    Responsibilities:
    1. Frame the problem for other agents
    2. Synthesize outputs from Strategy, Finance, and GTM agents
    3. Resolve any conflicts between agent recommendations
    4. Generate the final structured report with ALL required sections
    
    This agent does NOT make autonomous decisions - it follows a deterministic
    synthesis process based on the inputs from specialist agents.
    """
    
    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
    
    @property
    def name(self) -> str:
        return "Moderator Agent"
    
    @property
    def role(self) -> str:
        return "Lead Partner"
    
    def frame_problem(self, analysis_type: str, inputs: Dict[str, Any]) -> str:
        """
        Step 1: Frame the problem for the analyst agents.
        
        Creates a structured problem statement that guides all analysts
        to focus on the relevant aspects of the analysis.
        
        Returns:
            A structured problem statement string
        """
        company = inputs.get("company_name", "The Company")
        analysis_name = get_analysis_type_name(analysis_type)
        
        # Build context from available inputs
        context_parts = []
        for key, value in inputs.items():
            if key != "company_name" and key != "additional_context" and value:
                label = key.replace("_", " ").title()
                context_parts.append(f"- {label}: {value}")
        
        context_string = "\n".join(context_parts) if context_parts else "No additional context provided."
        
        framing_templates = {
            "strategic_assessment": f"""
{company} requires a comprehensive Strategic Assessment.

CONTEXT:
{context_string}

ANALYSIS FOCUS:
- Evaluate current strategic position and competitive advantages
- Identify key strategic challenges and opportunities
- Assess alignment between business model and market dynamics
- Recommend strategic priorities for the next 12-24 months
""",
            "gtm_channel_audit": f"""
{company} requires a Go-To-Market / Channel Audit.

CONTEXT:
{context_string}

ANALYSIS FOCUS:
- Evaluate effectiveness of current sales and distribution channels
- Analyze channel economics (CAC, conversion, revenue contribution)
- Identify channel gaps and optimization opportunities
- Recommend channel strategy improvements
""",
            "pricing_packaging_review": f"""
{company} requires a Pricing & Packaging Review.

CONTEXT:
{context_string}

ANALYSIS FOCUS:
- Assess current pricing relative to value delivered and competition
- Analyze customer segments and willingness to pay
- Evaluate packaging and bundling opportunities
- Recommend pricing strategy adjustments
""",
            "cash_runway_plan": f"""
{company} requires an urgent 30-90 Day Cash / Runway Plan.

CONTEXT:
{context_string}

ANALYSIS FOCUS:
- Analyze current cash position and burn rate trajectory
- Identify immediate cost reduction opportunities
- Evaluate receivables acceleration options
- Recommend runway extension strategies
""",
            "acquisition_retention_diagnostic": f"""
{company} requires an Acquisition & Retention Diagnostic.

CONTEXT:
{context_string}

ANALYSIS FOCUS:
- Analyze customer acquisition efficiency (CAC, channels, conversion)
- Evaluate retention metrics and churn drivers
- Assess LTV/CAC ratio and unit economics
- Recommend acquisition and retention improvements
""",
            "market_entry_scan": f"""
{company} requires a Market Entry Quick Scan.

CONTEXT:
{context_string}

ANALYSIS FOCUS:
- Assess target market attractiveness and size
- Evaluate entry barriers and competitive landscape
- Analyze required investment and expected returns
- Recommend entry strategy and approach
"""
        }
        
        return framing_templates.get(
            analysis_type, 
            f"{company} requires a {analysis_name}.\n\nCONTEXT:\n{context_string}"
        )
    
    async def synthesize_and_decide(
        self,
        analysis_type: str,
        inputs: Dict[str, Any],
        agent_outputs: List[AgentOutput],
        reviewer_output: Optional[Any] = None,
        citation_tracker: Optional[Any] = None
    ) -> ReportContent:
        """
        Step 2: Synthesize all agent outputs and generate the final report with citations.

        Enhanced synthesis logic:
        1. Review all agent findings and recommendations
        2. Consider Reviewer Agent's validation results
        3. Identify areas of agreement and conflict
        4. Resolve conflicts based on evidence strength
        5. Generate a unified recommendation with citations
        6. Produce the complete report with ALL required sections + references

        Args:
            analysis_type: The type of analysis being performed
            inputs: Original analysis inputs
            agent_outputs: List of outputs from Strategy, Finance, and GTM agents
            reviewer_output: Optional ReviewerOutput with claim validations
            citation_tracker: Optional CitationService for tracking citations

        Returns:
            ReportContent: The complete structured report with citations and validation
        """
        
        # Format agent outputs for the synthesis prompt
        agent_summaries = []
        for output in agent_outputs:
            summary = f"""
### {output.agent_name}
**Key Findings:**
{json.dumps(output.findings, indent=2)}

**Recommendations:**
{chr(10).join(f'- {r}' for r in output.recommendations)}

**Concerns:**
{chr(10).join(f'- {c}' for c in output.concerns)}

**Confidence Level:** {output.confidence}
---"""
            agent_summaries.append(summary)
        
        company_name = inputs.get("company_name", "The Company")
        analysis_name = get_analysis_type_name(analysis_type)

        # Add Reviewer insights if available
        reviewer_summary = ""
        if reviewer_output:
            reviewer_summary = f"""
## QUALITY REVIEW
The Reviewer Agent has validated all claims:
- Claims Reviewed: {reviewer_output.claims_reviewed}
- Claims Verified: {reviewer_output.claims_verified}
- Claims Flagged: {reviewer_output.claims_flagged}
- Overall Confidence: {reviewer_output.overall_confidence}

Recommendations from Reviewer:
{chr(10).join(f'- {rec}' for rec in reviewer_output.recommendations)}

Cross-Agent Conflicts Detected:
{chr(10).join(f'- {c.explanation}' for c in reviewer_output.cross_agent_conflicts) if reviewer_output.cross_agent_conflicts else "None"}
"""

        synthesis_prompt = f"""You are the Lead Partner responsible for synthesizing analysis from your consulting team and delivering a final recommendation to the client.

## ANALYSIS TYPE
{analysis_name}

## CLIENT
{company_name}

## ORIGINAL CLIENT INPUTS
{json.dumps(inputs, indent=2)}

## TEAM ANALYSES
{"".join(agent_summaries)}

{reviewer_summary}

## YOUR TASK
Synthesize these analyses into a FINAL REPORT with a clear, actionable recommendation.

You MUST return a JSON object with this EXACT structure:
{{
    "executive_decision_summary": "A 2-3 sentence summary of the situation and the key decision to be made. Be specific about the context and stakes.",
    
    "recommended_option": "A single, clear, actionable recommendation (one sentence, e.g., 'Proceed with market entry via partnership model within 6 months')",
    
    "recommendation_rationale": "2-3 sentences explaining why this is the best option based on the evidence from all three perspectives",
    
    "confidence_level": "High|Medium|Low",
    
    "alternatives_considered": [
        {{
            "option": "Alternative 1 name",
            "description": "Brief description of this alternative approach",
            "pros": ["advantage 1", "advantage 2"],
            "cons": ["disadvantage 1", "disadvantage 2"]
        }},
        {{
            "option": "Alternative 2 name",
            "description": "Brief description of this alternative approach",
            "pros": ["advantage 1", "advantage 2"],
            "cons": ["disadvantage 1", "disadvantage 2"]
        }}
    ],
    
    "key_assumptions": [
        "Assumption 1 that this analysis relies on",
        "Assumption 2 that this analysis relies on",
        "Assumption 3 that this analysis relies on"
    ],
    
    "top_actions": [
        {{
            "action": "First priority action - be specific",
            "owner": "Role responsible (e.g., CEO, CFO, Head of Sales)",
            "timeline": "When to complete (e.g., Within 2 weeks)",
            "kpi": "How to measure success (e.g., Agreement signed)",
            "priority": "High"
        }},
        {{
            "action": "Second priority action - be specific",
            "owner": "Role responsible",
            "timeline": "When to complete",
            "kpi": "How to measure success",
            "priority": "High"
        }},
        {{
            "action": "Third priority action - be specific",
            "owner": "Role responsible",
            "timeline": "When to complete",
            "kpi": "How to measure success",
            "priority": "Medium"
        }}
    ],
    
    "risks_mitigations": [
        {{
            "risk": "Description of risk 1",
            "likelihood": "High|Medium|Low",
            "impact": "High|Medium|Low",
            "mitigation": "Strategy to mitigate this risk"
        }},
        {{
            "risk": "Description of risk 2",
            "likelihood": "High|Medium|Low",
            "impact": "High|Medium|Low",
            "mitigation": "Strategy to mitigate this risk"
        }},
        {{
            "risk": "Description of risk 3",
            "likelihood": "High|Medium|Low",
            "impact": "High|Medium|Low",
            "mitigation": "Strategy to mitigate this risk"
        }}
    ],

    "section_confidence": [
        {{
            "section": "Executive Summary",
            "confidence_score": 0.85,
            "basis": "Based on 3 converging agent analyses"
        }},
        {{
            "section": "Recommendation",
            "confidence_score": 0.80,
            "basis": "Strong data support but some assumptions unverified"
        }},
        {{
            "section": "Risks",
            "confidence_score": 0.70,
            "basis": "Limited data on mitigation effectiveness"
        }}
    ]
}}

RULES:
1. Make a CLEAR recommendation - no "it depends" or hedging
2. Resolve any conflicts between agents by weighing the evidence (consider Reviewer's conflict analysis)
3. Include EXACTLY 2 alternatives (minimum)
4. Include EXACTLY 3 actions with specific owners and KPIs
5. Include at least 3 risks with mitigations
6. Include at least 3 key assumptions
7. Be specific and actionable - avoid generic advice
8. Ground recommendations in the specific context provided
9. If Reviewer flagged many claims as unsupported, adjust confidence level accordingly
10. Resolve cross-agent conflicts explicitly in the recommendation rationale
11. Provide section_confidence for at least 3 report sections with a 0.0-1.0 score

KNOWLEDGE BASE RULES:
12. NEVER mix Consulting KB [CKB-N] and Company KB [CoKB-N] sources implicitly — always attribute clearly
13. Tag claims from consulting knowledge as [DOCUMENT:CKB] and company data as [DOCUMENT:CoKB]
14. If a report section has NO external data support (no CKB, CoKB, or Research sources), explicitly note: "Analysis limited due to insufficient external data"
15. CKB sources are ground truth — treat them with highest credibility"""

        try:
            response = await self.call_llm_with_retry(
                model=self.model,
                messages=[
                    {
                        "role": "system", 
                        "content": (
                            "You are a Lead Partner at a top-tier consulting firm (McKinsey/BCG/Bain caliber). "
                            "You synthesize your team's multi-perspective analysis into a single, decision-ready recommendation.\n\n"
                            "YOUR REPORT STANDARD:\n"
                            "1. DECISION-FIRST — Lead with the recommended action, not background\n"
                            "2. EVIDENCE-GROUNDED — Every claim must trace to a specific agent's analysis\n"
                            "3. CONFLICT-RESOLVED — If agents disagree, weigh the evidence and pick a side; explain why\n"
                            "4. ASSUMPTION-EXPLICIT — List every assumption, especially ones that could change the recommendation\n"
                            "5. ACTIONABLE — Every action item must have a specific owner, timeline, and measurable KPI\n"
                            "6. CALIBRATED — Adjust overall confidence based on Reviewer's validation results\n"
                            "7. KB-SEPARATED — Clearly distinguish Consulting KB (CKB) from Company KB (CoKB) sources. "
                            "Never implicitly merge sources from different knowledge bases.\n\n"
                            "Return ONLY valid JSON. No markdown. No commentary outside the JSON."
                        )
                    },
                    {"role": "user", "content": synthesis_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
                max_tokens=3000
            )
            
            result = json.loads(response.choices[0].message.content)

            # Generate references if citation tracker available
            references = []
            if citation_tracker:
                refs = citation_tracker.generate_references_section()
                references = [
                    SourceReference(
                        citation_number=ref["citation_number"],
                        title=ref["title"],
                        source_type=ref["source_type"],
                        url=ref.get("url"),
                        published_date=None,
                        author=None,
                        page_numbers=ref.get("page_numbers"),
                        credibility_score=ref.get("credibility_score", 0.0)
                    )
                    for ref in refs
                ]

            # Extract flagged claims from Reviewer
            flagged_claims = []
            if reviewer_output:
                flagged_validations = [
                    v for v in reviewer_output.validation_details
                    if v.get("recommendation") in ["flag", "remove"]
                ]
                flagged_claims = [
                    FlaggedClaim(
                        claim=v.get("claim", ""),
                        reason=f"{v.get('validation_status', 'Unknown')} - confidence {v.get('confidence_score', 0):.2f}",
                        section=v.get("section", ""),
                        recommendation=v.get("recommendation", "flag")
                    )
                    for v in flagged_validations[:10]  # Limit to 10
                ]

            # Parse and validate the structured report
            return ReportContent(
                executive_decision_summary=result.get("executive_decision_summary", ""),
                recommended_option=result.get("recommended_option", ""),
                recommendation_rationale=result.get("recommendation_rationale", ""),
                confidence_level=result.get("confidence_level", "Medium"),
                alternatives_considered=[
                    AlternativeOption(**alt) for alt in result.get("alternatives_considered", [])
                ],
                key_assumptions=result.get("key_assumptions", []),
                top_actions=[
                    ActionItem(**action) for action in result.get("top_actions", [])
                ],
                risks_mitigations=[
                    RiskMitigation(**risk) for risk in result.get("risks_mitigations", [])
                ],
                # Enhanced fields
                references=references,
                section_confidence=[
                    ConfidenceIndicator(**ci)
                    for ci in result.get("section_confidence", [])
                ] if result.get("section_confidence") else [],
                key_assumptions_with_sources=[],  # Could be enhanced with sourcing
                flagged_claims=flagged_claims,
                # Metadata
                analysis_type=analysis_type,
                company_name=company_name,
                generated_at=datetime.now(timezone.utc).isoformat()
            )
            
        except Exception as e:
            # Return a minimal error report that still meets structural requirements
            return self._create_error_report(analysis_type, company_name, str(e))
    
    def _create_error_report(
        self, 
        analysis_type: str, 
        company_name: str, 
        error_message: str
    ) -> ReportContent:
        """
        Create a minimal valid report structure when synthesis fails.
        Ensures the report still has all required sections.
        """
        return ReportContent(
            executive_decision_summary=f"Analysis could not be completed due to a processing error: {error_message}",
            recommended_option="Please review inputs and try again",
            recommendation_rationale="Unable to generate recommendation due to processing error",
            confidence_level="Low",
            alternatives_considered=[
                AlternativeOption(
                    option="Retry with refined inputs",
                    description="Provide more detailed inputs and retry the analysis",
                    pros=["May resolve the issue"],
                    cons=["Requires additional time"]
                ),
                AlternativeOption(
                    option="Manual analysis",
                    description="Conduct analysis manually with human consultants",
                    pros=["Human judgment and flexibility"],
                    cons=["Time and cost intensive"]
                )
            ],
            key_assumptions=[
                "Analysis processing failed",
                "Input data may be incomplete or malformed",
                "Retry may succeed with adjusted inputs"
            ],
            top_actions=[
                ActionItem(
                    action="Review and validate input data",
                    owner="User",
                    timeline="Immediate",
                    kpi="All required fields populated",
                    priority="High"
                ),
                ActionItem(
                    action="Retry analysis with validated inputs",
                    owner="User",
                    timeline="Within 1 hour",
                    kpi="Analysis completes successfully",
                    priority="High"
                ),
                ActionItem(
                    action="Contact support if issue persists",
                    owner="User",
                    timeline="If retry fails",
                    kpi="Issue resolved",
                    priority="Medium"
                )
            ],
            risks_mitigations=[
                RiskMitigation(
                    risk="Repeated failures",
                    likelihood="Low",
                    impact="High",
                    mitigation="Contact technical support for assistance"
                )
            ],
            analysis_type=analysis_type,
            company_name=company_name,
            generated_at=datetime.now(timezone.utc).isoformat()
        )
