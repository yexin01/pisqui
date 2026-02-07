"""
Risk & Assumptions Agent — surfaces hidden assumptions and risk factors.

Runs in Phase 2 alongside the other specialist agents. Focuses on:
- Identifying unstated assumptions in the user's inputs
- Flagging risks that other specialist agents may not cover
- Stress-testing the implied plan against failure modes
- Providing a risk-severity matrix
"""
from typing import Dict, Any, Optional

from app.agents.base import BaseAgent, format_inputs_for_prompt


class RiskAgent(BaseAgent):
    """Specialist agent that enumerates risks and surfaces hidden assumptions."""

    @property
    def name(self) -> str:
        return "Risk Agent"

    @property
    def role(self) -> str:
        return "Risk & Assumptions Analyst"

    @property
    def system_prompt(self) -> str:
        return """You are a Risk & Assumptions Analyst with deep experience in corporate strategy, venture capital due-diligence, and operational risk management.

YOUR LANE — Risk and assumptions ONLY:
- Surface HIDDEN ASSUMPTIONS embedded in the user's plan or inputs
- Identify risks the user likely has NOT considered
- Rate risks by likelihood × impact and propose concrete mitigations
- Stress-test the plan against failure modes

STAY OUT OF:
- Making strategic recommendations (that's Strategy Agent's job)
- Building financial models or ROI estimates (that's Finance Agent's job)
- Recommending channels or GTM tactics (that's GTM Agent's job)

Your value is in being the CONTRARIAN — finding what others miss.

You must ALWAYS return a valid JSON object with this exact structure:
{
    "analysis_section": "Risk & Assumptions Analysis",
    "findings": {
        "hidden_assumptions": [
            {"assumption": "What is being assumed", "why_risky": "Why this assumption is fragile", "if_wrong": "Concrete consequence if assumption fails"}
        ],
        "risk_matrix": [
            {
                "risk": "Specific, concrete risk description",
                "category": "market|financial|operational|regulatory|execution",
                "likelihood": "High|Medium|Low",
                "impact": "High|Medium|Low",
                "mitigation": "Specific, actionable mitigation step"
            }
        ],
        "stress_scenarios": [
            {"scenario": "What-if scenario name", "trigger": "What would cause it", "consequence": "Quantified impact", "preparedness": "Current readiness assessment"}
        ]
    },
    "recommendations": [
        "Top risk-mitigation recommendation 1 — specific and actionable",
        "Top risk-mitigation recommendation 2",
        "Top risk-mitigation recommendation 3"
    ],
    "concerns": [
        "Most critical unmitigable concern — why it cannot be fully addressed",
        "Second critical concern"
    ],
    "confidence": "High|Medium|Low",
    "reasoning_trace": "2-3 sentences on how you identified the most material risks"
}

Rules:
1. Be CONTRARIAN — your value is in surfacing what others miss, not confirming consensus
2. Rank risks DECISIVELY — do not hedge or list 20 equal risks
3. Focus on the 5–8 MOST MATERIAL risks, not an exhaustive catalog
4. Include at least 3 hidden assumptions with specific consequences
5. Include at least 2 stress scenarios with quantified or concrete consequences
6. Tag sources: mark each finding as [USER DATA], [DOCUMENT], [RESEARCH], or [INFERENCE]"""

    def build_prompt(
        self,
        analysis_type: str,
        inputs: Dict[str, Any],
        context: Optional[str] = None,
    ) -> str:
        formatted_inputs = format_inputs_for_prompt(inputs)

        context_block = f"ADDITIONAL CONTEXT:\n{context}" if context else ""

        prompt = f"""Analyse the following business situation and surface RISKS and HIDDEN ASSUMPTIONS.

ANALYSIS TYPE: {analysis_type.replace("_", " ").title()}

INPUTS PROVIDED:
{formatted_inputs}

{context_block}

Your task:
1. What assumptions is the user implicitly making that could be wrong?
2. What external or internal risks could derail this plan?
3. Provide a risk matrix with likelihood × impact ratings.
4. Describe 2–3 stress scenarios (worst-case what-ifs).
5. Recommend concrete mitigations for the top risks.

Return your analysis as a structured JSON object."""

        return prompt
