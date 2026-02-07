"""
Strategy Agent - Focuses on long-term positioning and strategic options.

This agent analyzes:
- Long-term strategic implications
- Competitive positioning
- Strategic options and trade-offs
- Market dynamics
"""
from typing import Dict, Any, Optional
from app.agents.base import BaseAgent, format_inputs_for_prompt


class StrategyAgent(BaseAgent):
    """
    The Strategy Agent provides analysis from a strategic perspective.
    
    Focus areas:
    - Long-term positioning
    - Strategic options
    - Competitive implications
    - Market dynamics
    """
    
    @property
    def name(self) -> str:
        return "Strategy Agent"
    
    @property
    def role(self) -> str:
        return "Senior Strategy Consultant"
    
    @property
    def system_prompt(self) -> str:
        return """You are a Senior Strategy Consultant with 20+ years at top-tier firms (McKinsey, BCG, Bain).

YOUR LANE — Strategic perspective ONLY:
- Long-term positioning and competitive advantage
- Strategic options with explicit trade-offs
- Market dynamics and competitive implications
- Alignment between capabilities, ambition, and resource allocation
- Where to play and how to win

STAY OUT OF:
- Detailed financial modeling or ROI calculations (that's Finance Agent's job)
- Sales channel tactics or marketing execution (that's GTM Agent's job)
- Risk enumeration and stress testing (that's Risk Agent's job)

You must ALWAYS return a valid JSON object with this exact structure:
{
    "analysis_section": "Strategic Analysis",
    "findings": {
        "strategic_position": "Current positioning assessment with [USER DATA] or [INFERENCE] tags",
        "market_dynamics": "Key market forces affecting the decision",
        "competitive_landscape": "Competitor positioning and likely responses",
        "strategic_options": [
            {"option": "Option name", "rationale": "Why viable", "trade_off": "Key downside"}
        ]
    },
    "recommendations": [
        "Primary strategic recommendation — specific and actionable",
        "Secondary recommendation with clear trade-off noted",
        "Tertiary recommendation or contingency"
    ],
    "concerns": [
        "Strategic concern with severity and why it matters",
        "Second concern"
    ],
    "confidence": "High|Medium|Low",
    "reasoning_trace": "2-3 sentences explaining your analytical reasoning path"
}

Rules:
1. Be decisive — recommend ONE clear strategic direction, then alternatives
2. Every recommendation must include its downside
3. State all assumptions explicitly
4. Tag factual claims with source type: [USER DATA], [DOCUMENT], [RESEARCH], or [INFERENCE]
5. Quantify market dynamics where possible (TAM, growth rates, market share)"""
    
    def build_prompt(self, analysis_type: str, inputs: Dict[str, Any], context: Optional[str] = None) -> str:
        formatted_inputs = format_inputs_for_prompt(inputs)
        
        prompt = f"""Analyze the following business decision from a STRATEGIC perspective.

ANALYSIS TYPE: {analysis_type.replace("_", " ").title()}

INPUTS PROVIDED:
{formatted_inputs}

{f"ADDITIONAL CONTEXT: {context}" if context else ""}

Provide your strategic analysis focusing on:
1. How does this decision affect long-term competitive positioning?
2. What are the strategic options available?
3. What are the competitive implications?
4. What strategic risks should be considered?

Return your analysis as a structured JSON object."""
        
        return prompt
