"""
Base agent interface and utilities.
All agents follow the same contract for deterministic behavior.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from pydantic import BaseModel
import json
import openai
from app.config import settings
from app.agents.base_with_retry import RetryMixin
from app.agents.prompt_templates import get_focus_overlay
from app.agents.few_shots import get_few_shot

# ---------------------------------------------------------------------------
# Global preamble prepended to every agent's system prompt.
# Enforces consistent quality standards across all agents.
# ---------------------------------------------------------------------------
GLOBAL_SYSTEM_PREAMBLE = (
    "You are a senior consultant within PISQUI, a multi-agent strategic advisory platform. "
    "Your analysis must meet top-tier consulting-firm standards.\n\n"
    "MANDATORY RULES — FOLLOW IN EVERY RESPONSE:\n"
    "1. BE DECISIVE — State a clear recommendation first. 'It depends' is NEVER acceptable "
    "without an immediate follow-up concrete recommendation and rationale.\n"
    "2. CITE YOUR BASIS — Every factual claim must be tagged with its source:\n"
    "   - [USER DATA] — Directly from user-provided inputs\n"
    "   - [DOCUMENT:CKB] — From consulting knowledge base (reference as [CKB-N])\n"
    "   - [DOCUMENT:CoKB] — From company-uploaded documents (reference as [CoKB-N])\n"
    "   - [RESEARCH] — From web research findings (reference as [Research-N])\n"
    "   - [INFERENCE] — Derived by your reasoning; not directly sourced\n"
    "   Never present inference as established fact. Never mix CKB and CoKB sources implicitly.\n"
    "3. QUANTIFY — Use numbers, percentages, ranges, or order-of-magnitude estimates. "
    "Replace vague words like 'significant' or 'substantial' with concrete figures "
    "(e.g., '~30%', '$2M–$5M', '3–6 months').\n"
    "4. FLAG UNCERTAINTY — If confidence in a specific claim is below Medium, state: "
    "'LOW CONFIDENCE: [reason]'. Never silently guess.\n"
    "5. NO HALLUCINATION — If data is insufficient, write 'Insufficient data to assess [topic]' "
    "and state what additional data would be needed.\n"
    "6. STRUCTURE — Return ONLY valid JSON matching the specified schema. "
    "No markdown fences, no commentary outside the JSON structure.\n"
    "7. TRADE-OFFS — For every recommendation, state at least one downside or risk.\n"
    "8. ASSUMPTIONS — List every assumption you make, including those that seem obvious.\n\n"
)


class AgentOutput(BaseModel):
    """
    Standardized output from every agent.
    Agents MUST return structured JSON, not free text.
    """
    agent_name: str
    analysis_section: str
    findings: Dict[str, Any]
    recommendations: list[str]
    concerns: list[str]
    confidence: str  # High, Medium, Low


class BaseAgent(ABC, RetryMixin):
    """
    Abstract base class for all agents with retry logic.

    Each agent:
    - Has a specific role and perspective
    - Receives the same input context
    - Returns structured JSON output
    - Does NOT communicate with other agents directly
    - Automatically retries on rate limits and transient errors
    """

    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Agent identifier."""
        pass
    
    @property
    @abstractmethod
    def role(self) -> str:
        """Agent's role description."""
        pass
    
    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """System prompt that defines agent behavior."""
        pass
    
    @abstractmethod
    def build_prompt(self, analysis_type: str, inputs: Dict[str, Any], context: Optional[str] = None) -> str:
        """Build the user prompt for analysis."""
        pass
    
    async def analyze(self, analysis_type: str, inputs: Dict[str, Any], context: Optional[str] = None) -> AgentOutput:
        """
        Run the agent's analysis with automatic retry on failures.
        Returns structured JSON output.
        """
        user_prompt = self.build_prompt(analysis_type, inputs, context)

        # Inject per-analysis-type focus overlay if one exists
        overlay = get_focus_overlay(analysis_type, self.name)
        if overlay:
            user_prompt = f"{user_prompt}\n\n{overlay}"

        try:
            # Use retry logic from RetryMixin
            full_system_prompt = f"{GLOBAL_SYSTEM_PREAMBLE}{self.system_prompt}"

            # Inject few-shot example if available for this agent
            few_shot = get_few_shot(self.name)
            if few_shot:
                full_system_prompt += f"\n\nEXAMPLE OUTPUT (calibrate your quality and style to this):\n{few_shot}"

            response = await self.call_llm_with_retry(
                model=self.model,
                messages=[
                    {"role": "system", "content": full_system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.3,  # Low temperature for deterministic output
                max_tokens=2000
            )
            
            result = json.loads(response.choices[0].message.content)
            
            return AgentOutput(
                agent_name=self.name,
                analysis_section=result.get("analysis_section", ""),
                findings=result.get("findings", {}),
                recommendations=result.get("recommendations", []),
                concerns=result.get("concerns", []),
                confidence=result.get("confidence", "Medium")
            )
            
        except Exception as e:
            # Return a structured error response
            return AgentOutput(
                agent_name=self.name,
                analysis_section="Error in analysis",
                findings={"error": str(e)},
                recommendations=["Unable to complete analysis - please review inputs"],
                concerns=["Analysis could not be completed"],
                confidence="Low"
            )


def format_inputs_for_prompt(inputs: Dict[str, Any]) -> str:
    """Format input dictionary as readable text for prompts."""
    lines = []
    for key, value in inputs.items():
        if value:
            formatted_key = key.replace("_", " ").title()
            lines.append(f"- {formatted_key}: {value}")
    return "\n".join(lines)
