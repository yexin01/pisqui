"""
Specialist Agent Runner — generic overlay-driven specialist for any analysis type.

Each specialist is configured by:
  - a role name  (e.g. "strategy", "gtm", "risk")
  - an analysis type that determines which overlay + CKB to load

The overlay markdown file IS the system prompt.  The runner handles:
  1. Loading prompts from files  (zero hardcoded prompts)
  2. Calling the LLM with JSON-mode
  3. Validating output against a Pydantic schema
  4. Retrying once with "fix to schema" instructions on validation failure
  5. Proceeding with partial output if retry also fails
"""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional, Tuple, Type

import openai
from pydantic import BaseModel

from app.agents.base_with_retry import RetryMixin
from app.agents import prompt_loader
from app.config import settings
from app.services.skill_registry import get_skill_registry

logger = logging.getLogger(__name__)

# Minimal preamble prepended to every specialist overlay.
# The overlay itself carries the full role definition, schema, etc.
_SPECIALIST_PREAMBLE = (
    "You are a specialist agent within PISQUI, a multi-agent strategic "
    "advisory platform.\n"
    "CRITICAL RULES:\n"
    "1. Return ONLY valid JSON matching the schema in your role instructions.\n"
    "2. No markdown fences, no prose outside JSON, no extra keys.\n"
    "3. Tag factual claims: [USER DATA], [DOCUMENT:CKB], [DOCUMENT:CoKB], "
    "[RESEARCH], or [INFERENCE].\n"
    "4. If data is insufficient, state it explicitly and set confidence to Low.\n"
    "5. Never fabricate data. Use conservative ranges when evidence is weak.\n\n"
)


class SpecialistRunner(RetryMixin):
    """
    Generic specialist agent runner.

    Loads its behaviour entirely from the overlay file for the given
    analysis_type + role combination.  Validates output against a
    Pydantic schema and retries once on failure.
    """

    def __init__(
        self,
        role_name: str,
        display_name: str,
        schema_class: Optional[Type[BaseModel]] = None,
    ):
        self.role_name = role_name
        self.display_name = display_name
        self.schema_class = schema_class
        self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL

    @property
    def name(self) -> str:
        return self.display_name

    # -----------------------------------------------------------------
    # Main entry point
    # -----------------------------------------------------------------

    async def run(
        self,
        analysis_type: str,
        context_text: str,
    ) -> Dict[str, Any]:
        """
        Execute the specialist and return a validated JSON dict.

        Args:
            analysis_type: canonical analysis key (e.g. ``"market_entry"``)
            context_text:  pre-assembled enriched context string

        Returns:
            Raw JSON dict produced by the LLM, validated when possible.
        """
        # 1. Load overlay (= the full system-prompt body for this role)
        overlay = prompt_loader.load_specialist_overlay(analysis_type, self.role_name)
        if not overlay:
            raise ValueError(
                f"No overlay found for {analysis_type}/{self.role_name}_overlay.md"
            )

        # 2. Assemble prompts
        # NOTE: CKB methodology is already included in context_text via
        # EnrichedContext.to_prompt_text(). Previously CKB was loaded again
        # here, duplicating content, wasting tokens, and applying an
        # independent [:4000] truncation. Now context_text is the single
        # source of truth for all context data.

        # 2a. Inject skill-based focus overlay (from SkillRegistry / SKILL.md)
        skill_overlay = ""
        try:
            registry = get_skill_registry()
            focus = registry.get_focus_overlay(analysis_type, self.display_name)
            if focus:
                skill_overlay = f"\n\n## SKILL FOCUS OVERLAY\n{focus}\n"
        except Exception as exc:
            logger.debug("SkillRegistry overlay lookup failed: %s", exc)

        system_prompt = f"{_SPECIALIST_PREAMBLE}{overlay}{skill_overlay}"

        user_prompt = f"## CONTEXT FOR ANALYSIS\n\n{context_text}"

        # 3. First LLM call
        raw_output = await self._call_llm(system_prompt, user_prompt)

        # 5. Validate
        is_valid, error_msg = self._validate(raw_output)
        if is_valid:
            return raw_output

        # 6. Retry with explicit fix instruction
        logger.warning(
            "%s: output validation failed (%s) — retrying",
            self.display_name,
            error_msg,
        )
        fix_prompt = (
            f"Your previous JSON output had validation errors:\n{error_msg}\n\n"
            f"Fix the JSON to match the required schema exactly. "
            f"Return ONLY corrected JSON.\n\n"
            f"Previous output:\n{json.dumps(raw_output, indent=2)[:4000]}"
        )
        try:
            raw_retry = await self._call_llm(system_prompt, fix_prompt)
            is_valid_retry, _ = self._validate(raw_retry)
            if is_valid_retry:
                return raw_retry
        except Exception as exc:
            logger.error("%s: retry also failed: %s", self.display_name, exc)

        # 7. Proceed with partial output (confidence should be reduced downstream)
        logger.warning("%s: proceeding with partial output", self.display_name)
        return raw_output

    # -----------------------------------------------------------------
    # Internals
    # -----------------------------------------------------------------

    async def _call_llm(
        self, system_prompt: str, user_prompt: str
    ) -> Dict[str, Any]:
        response = await self.call_llm_with_retry(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
            max_tokens=4000,
        )
        return json.loads(response.choices[0].message.content)

    def _validate(self, raw: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate against schema_class if provided."""
        if self.schema_class is None:
            return True, None
        try:
            self.schema_class(**raw)
            return True, None
        except Exception as exc:
            return False, str(exc)
