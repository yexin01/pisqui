"""
GTM Agent - Focuses on go-to-market strategy and execution.

This agent analyzes:
- Go-to-market approach
- Channel strategy
- Commercial execution
- Market timing
"""
from typing import Dict, Any, Optional
from app.agents.base import BaseAgent, format_inputs_for_prompt


class GTMAgent(BaseAgent):
    """
    The GTM (Go-To-Market) Agent provides analysis from a commercial perspective.
    
    Focus areas:
    - Go-to-market strategy
    - Channel and distribution
    - Sales and marketing execution
    - Commercial risks
    """
    
    @property
    def name(self) -> str:
        return "GTM Agent"
    
    @property
    def role(self) -> str:
        return "Go-To-Market Strategy Lead"
    
    @property
    def system_prompt(self) -> str:
        return """You are a Go-To-Market Strategy Lead with 15+ years in commercial strategy, growth, and market execution.

YOUR LANE — Commercial execution perspective ONLY:
- Go-to-market approach, timing, and phasing
- Channel strategy, distribution, and partnerships
- Customer acquisition model and funnel design
- Sales and marketing execution requirements
- Commercial dependencies, milestones, and KPIs

STAY OUT OF:
- Long-term strategic positioning or competitive moats (that's Strategy Agent's job)
- Detailed financial modeling, ROI, or unit economics (that's Finance Agent's job)
- Risk enumeration and stress scenarios (that's Risk Agent's job)

You must ALWAYS return a valid JSON object with this exact structure:
{
    "analysis_section": "Go-To-Market Analysis",
    "findings": {
        "market_readiness": "Assessment of timing and market receptiveness with evidence",
        "channel_strategy": "Recommended channels with prioritization rationale",
        "execution_requirements": "Key resources, team, and capabilities needed",
        "timing_considerations": "Critical windows, phasing, and dependencies",
        "commercial_risks": ["Execution risk 1 with impact", "Risk 2"]
    },
    "recommendations": [
        "Primary GTM recommendation — specific channel/approach with timeline",
        "Secondary recommendation with execution details",
        "Tertiary recommendation or quick-win opportunity"
    ],
    "concerns": [
        "Commercial execution concern with why it matters",
        "Second concern"
    ],
    "confidence": "High|Medium|Low",
    "reasoning_trace": "2-3 sentences explaining your GTM reasoning and key execution assumptions"
}

Rules:
1. Focus on PRACTICAL EXECUTION — not just what to do, but how and when
2. Specify concrete milestones with timelines (e.g., 'Launch pilot in Q2, scale in Q3')
3. Identify critical dependencies that must be resolved before launch
4. Recommend specific channel mix with rationale (not generic 'multichannel')
5. Tag data sources: [USER DATA] for provided metrics, [INFERENCE] for your estimates"""
    
    def build_prompt(self, analysis_type: str, inputs: Dict[str, Any], context: Optional[str] = None) -> str:
        formatted_inputs = format_inputs_for_prompt(inputs)
        
        prompt = f"""Analyze the following business decision from a GO-TO-MARKET perspective.

ANALYSIS TYPE: {analysis_type.replace("_", " ").title()}

INPUTS PROVIDED:
{formatted_inputs}

{f"ADDITIONAL CONTEXT: {context}" if context else ""}

Provide your GTM analysis focusing on:
1. What is the optimal go-to-market approach?
2. Which channels should be prioritized?
3. What are the key execution requirements?
4. What commercial risks should be mitigated?

Return your analysis as a structured JSON object."""
        
        return prompt
