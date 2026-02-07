"""
Base agent functionality with retry logic for Anthropic API calls.

This module provides retry capabilities for Anthropic Claude API calls to handle:
- Rate limit errors (429)
- Temporary network issues
- Service unavailability

Uses exponential backoff to avoid overwhelming the API.
Also captures token usage from each successful call for cost tracking.

Response Adapter
~~~~~~~~~~~~~~~~
All callers historically use ``response.choices[0].message.content`` (the
OpenAI convention).  To avoid touching every call-site, we wrap Anthropic's
``Message`` object in a thin adapter that exposes the same shape.
"""
import asyncio
import logging
import re
from dataclasses import dataclass
from typing import Any, Optional

import anthropic

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Token usage tracking
# ---------------------------------------------------------------------------

@dataclass
class LLMUsage:
    """Token usage from a single LLM call."""
    model: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


# ---------------------------------------------------------------------------
# Anthropic → OpenAI response adapter  (keeps callers unchanged)
# ---------------------------------------------------------------------------

def _strip_json_fences(text: str) -> str:
    """Strip markdown JSON/code fences that Claude sometimes adds."""
    text = text.strip()
    # Remove leading ```json or ```
    m = re.match(r'^```(?:json)?\s*\n?', text)
    if m:
        text = text[m.end():]
    # Remove trailing ```
    if text.endswith("```"):
        text = text[:-3].rstrip()
    return text.strip()


class _MessageContent:
    """Mimics ``openai.types.chat.ChatCompletionMessage``."""
    __slots__ = ("content",)

    def __init__(self, content: str):
        self.content = content


class _Choice:
    """Mimics ``openai.types.chat.ChatCompletion.Choice``."""
    __slots__ = ("message",)

    def __init__(self, content: str):
        self.message = _MessageContent(content)


class _Usage:
    """Mimics ``openai.types.CompletionUsage``."""
    __slots__ = ("prompt_tokens", "completion_tokens", "total_tokens")

    def __init__(self, input_tokens: int, output_tokens: int):
        self.prompt_tokens = input_tokens
        self.completion_tokens = output_tokens
        self.total_tokens = input_tokens + output_tokens


class _AnthropicResponseAdapter:
    """
    Wraps an ``anthropic.types.Message`` so that callers can still do::

        text = response.choices[0].message.content

    without any changes.
    """
    __slots__ = ("choices", "usage")

    def __init__(self, anthropic_message):
        raw_text = (
            anthropic_message.content[0].text
            if anthropic_message.content
            else ""
        )
        # Claude may wrap JSON in ```json … ``` fences — strip them.
        text = _strip_json_fences(raw_text)
        self.choices = [_Choice(text)]
        self.usage = _Usage(
            input_tokens=anthropic_message.usage.input_tokens,
            output_tokens=anthropic_message.usage.output_tokens,
        )


# ---------------------------------------------------------------------------
# RetryMixin
# ---------------------------------------------------------------------------

class RetryMixin:
    """
    Mixin class providing retry logic for Anthropic API calls.

    Callers pass **kwargs that look like OpenAI-style arguments:

    .. code-block:: python

        response = await self.call_llm_with_retry(
            model="claude-sonnet-4-5-20241022",
            messages=[
                {"role": "system", "content": "..."},
                {"role": "user", "content": "..."},
            ],
            temperature=0.2,
            max_tokens=3000,
            # response_format is silently ignored (Anthropic doesn't support it)
        )
        text = response.choices[0].message.content   # works!

    The mixin automatically:
    - Extracts the ``system`` message from the messages list.
    - Strips the unsupported ``response_format`` kwarg.
    - Returns an adapter object compatible with the OpenAI response shape.
    """

    # Populated after every successful call_llm_with_retry invocation
    last_llm_usage: Optional[LLMUsage] = None

    async def call_llm_with_retry(
        self,
        max_retries: int = 3,
        **kwargs: Any,
    ) -> _AnthropicResponseAdapter:
        """
        Call Anthropic API with automatic retry on rate limits and transient errors.

        Args:
            max_retries: Maximum number of retry attempts (default: 3)
            **kwargs: Arguments — accepts OpenAI-style ``messages`` list
                      (system messages are extracted automatically).

        Returns:
            An adapter wrapping Anthropic's response with OpenAI-compatible
            ``.choices[0].message.content`` access pattern.
        """
        # --- Adapt OpenAI-style kwargs to Anthropic format ----------------

        messages = list(kwargs.pop("messages", []))

        # Extract system prompt from messages or from explicit kwarg
        system_text: str = kwargs.pop("system", "")
        user_messages = []
        for msg in messages:
            if msg.get("role") == "system":
                # Concatenate all system messages (unusual but safe)
                if system_text:
                    system_text += "\n\n"
                system_text += msg["content"]
            else:
                user_messages.append(msg)

        # Drop unsupported kwargs
        kwargs.pop("response_format", None)

        # Anthropic requires max_tokens
        if "max_tokens" not in kwargs:
            kwargs["max_tokens"] = 4096

        # --- Retry loop ---------------------------------------------------

        last_error = None

        for attempt in range(max_retries):
            try:
                response = await self.client.messages.create(
                    system=system_text,
                    messages=user_messages,
                    **kwargs,
                )

                adapted = _AnthropicResponseAdapter(response)

                # Capture token usage for cost tracking
                model_name = kwargs.get("model", "")
                self.last_llm_usage = LLMUsage(
                    model=model_name,
                    prompt_tokens=adapted.usage.prompt_tokens,
                    completion_tokens=adapted.usage.completion_tokens,
                    total_tokens=adapted.usage.total_tokens,
                )

                return adapted

            except anthropic.RateLimitError as e:
                last_error = e
                wait_time = min(2 ** attempt * 30, 120)  # 30s, 60s, 120s
                logger.warning(
                    "Rate limit hit (attempt %d/%d). Waiting %ds before retry...",
                    attempt + 1, max_retries, wait_time,
                )
                if attempt < max_retries - 1:
                    await asyncio.sleep(wait_time)
                else:
                    logger.error("Rate limit exhausted after %d attempts", max_retries)
                    raise

            except (anthropic.APIConnectionError, anthropic.InternalServerError) as e:
                last_error = e
                wait_time = min(2 ** attempt * 2, 10)  # 2s, 4s, 8s (cap 10)
                logger.warning(
                    "API connection error (attempt %d/%d): %s. Waiting %ds...",
                    attempt + 1, max_retries, e, wait_time,
                )
                if attempt < max_retries - 1:
                    await asyncio.sleep(wait_time)
                else:
                    logger.error("API connection failed after %d attempts", max_retries)
                    raise

            except anthropic.APIError as e:
                logger.error("Anthropic API error: %s", e)
                raise

        # Should never reach here, but just in case
        if last_error:
            raise last_error
        raise RuntimeError("Unexpected error in retry logic")
