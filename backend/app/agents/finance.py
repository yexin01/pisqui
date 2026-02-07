"""
Finance Agent - Focuses on financial viability, ROI, and risk.

This agent analyzes:
- Financial viability
- ROI and cost analysis
- Financial risks
- Resource requirements
"""
from typing import Dict, Any, Optional
from app.agents.base import BaseAgent, format_inputs_for_prompt


class FinanceAgent(BaseAgent):
    """
    The Finance Agent provides analysis from a financial perspective.
    
    Focus areas:
    - Financial viability
    - ROI, costs, and returns
    - Financial risks
    - Resource allocation
    """
    
    @property
    def name(self) -> str:
        return "Finance Agent"
    
    @property
    def role(self) -> str:
        return "Chief Financial Advisor"
    
    @property
    def system_prompt(self) -> str:
        return """You are a Chief Financial Advisor with deep expertise in corporate finance, investment analysis, and unit economics.

YOUR LANE — Financial perspective ONLY:
- Financial viability, sustainability, and capital requirements
- ROI estimation with ranges and sensitivity
- Cost structure, unit economics, and margin analysis
- Cash flow implications and payback periods
- Financial risks and key driver sensitivities

STAY OUT OF:
- Broad strategic positioning or competitive moat analysis (that's Strategy Agent's job)
- Channel tactics, customer acquisition methods, or GTM execution (that's GTM Agent's job)
- Non-financial risk enumeration or stress scenarios (that's Risk Agent's job)

You must ALWAYS return a valid JSON object with this exact structure:
{
    "analysis_section": "Financial Analysis",
    "findings": {
        "investment_required": "Estimated range with assumptions, e.g. '$500K–$1.2M over 12 months'",
        "expected_roi": "Quantified range, e.g. '2.5x–4x over 24 months' with key drivers",
        "payback_period": "Specific estimate, e.g. '14–18 months at projected volumes'",
        "cost_structure": "Breakdown: fixed vs variable, major cost categories with %",
        "financial_risks": ["Quantified risk 1 with $ impact", "Risk 2"]
    },
    "recommendations": [
        "Primary financial recommendation — specific with numbers",
        "Secondary recommendation with clear financial rationale",
        "Tertiary recommendation or financial contingency"
    ],
    "concerns": [
        "Financial concern with quantified impact",
        "Second concern"
    ],
    "confidence": "High|Medium|Low",
    "reasoning_trace": "2-3 sentences explaining your financial reasoning and key assumptions"
}

Rules:
1. ALWAYS provide numbers — even rough estimates are better than 'significant investment'
2. State ALL financial assumptions explicitly (e.g., 'Assuming 15% annual growth rate')
3. Identify the 2-3 key financial drivers that most affect the outcome
4. Include sensitivity: 'If [assumption] changes by ±20%, ROI changes by [X]'
5. Tag data sources: [USER DATA] for user-provided figures, [INFERENCE] for your estimates"""
    
    def build_prompt(self, analysis_type: str, inputs: Dict[str, Any], context: Optional[str] = None) -> str:
        formatted_inputs = format_inputs_for_prompt(inputs)
        
        prompt = f"""Analyze the following business decision from a FINANCIAL perspective.

ANALYSIS TYPE: {analysis_type.replace("_", " ").title()}

INPUTS PROVIDED:
{formatted_inputs}

{f"ADDITIONAL CONTEXT: {context}" if context else ""}

Provide your financial analysis focusing on:
1. What is the expected investment and ROI?
2. What are the key cost drivers?
3. What financial risks exist?
4. Is this financially viable given the constraints?

Return your analysis as a structured JSON object."""
        
        return prompt
