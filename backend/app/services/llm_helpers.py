"""
Shared helpers for Anthropic API calls in service modules.

Provides a thin convenience layer so services don't duplicate
the message-format conversion and JSON-fence stripping logic.
"""
import json
import re
import logging
from typing import Any, Dict, Optional

import anthropic

from app.config import settings

logger = logging.getLogger(__name__)

# Module-level shared client (lazy)
_client: Optional[anthropic.AsyncAnthropic] = None


def get_anthropic_client() -> anthropic.AsyncAnthropic:
    """Return a shared ``AsyncAnthropic`` client (created once)."""
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    return _client


def _strip_json_fences(text: str) -> str:
    text = text.strip()
    m = re.match(r'^```(?:json)?\s*\n?', text)
    if m:
        text = text[m.end():]
    if text.endswith("```"):
        text = text[:-3].rstrip()
    return text.strip()


async def call_anthropic_json(
    *,
    system: str,
    user: str,
    model: Optional[str] = None,
    temperature: float = 0.2,
    max_tokens: int = 1000,
) -> Dict[str, Any]:
    """
    Call Anthropic and parse the response as JSON.

    Automatically strips markdown code fences and falls back to
    an error dict on parsing failure.
    """
    client = get_anthropic_client()
    mdl = model or settings.ANTHROPIC_MODEL

    response = await client.messages.create(
        model=mdl,
        system=system + "\nReturn ONLY valid JSON.",
        messages=[{"role": "user", "content": user}],
        temperature=temperature,
        max_tokens=max_tokens,
    )

    raw_text = response.content[0].text if response.content else "{}"
    raw_text = _strip_json_fences(raw_text)
    return json.loads(raw_text)


async def call_anthropic_text(
    *,
    system: str,
    user: str,
    model: Optional[str] = None,
    temperature: float = 0.3,
    max_tokens: int = 500,
) -> str:
    """Call Anthropic and return the raw text response."""
    client = get_anthropic_client()
    mdl = model or settings.ANTHROPIC_MODEL

    response = await client.messages.create(
        model=mdl,
        system=system,
        messages=[{"role": "user", "content": user}],
        temperature=temperature,
        max_tokens=max_tokens,
    )

    return response.content[0].text if response.content else ""
