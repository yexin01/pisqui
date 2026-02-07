"""
Base agent functionality with retry logic for API calls.

This module provides retry capabilities for OpenAI API calls to handle:
- Rate limit errors (429)
- Temporary network issues
- Service unavailability

Uses exponential backoff to avoid overwhelming the API.
Also captures token usage from each successful call for cost tracking.
"""
import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
import openai

logger = logging.getLogger(__name__)


@dataclass
class LLMUsage:
    """Token usage from a single LLM call."""
    model: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class RetryMixin:
    """
    Mixin class providing retry logic for OpenAI API calls.

    Usage:
        class MyAgent(BaseAgent, RetryMixin):
            async def analyze(...):
                response = await self.call_llm_with_retry(
                    model="gpt-4o",
                    messages=[...],
                    ...
                )
    
    After each successful call, `self.last_llm_usage` contains the
    token breakdown so callers can feed it into PipelineTrace.
    """

    # Populated after every successful call_llm_with_retry invocation
    last_llm_usage: Optional[LLMUsage] = None

    async def call_llm_with_retry(
        self,
        max_retries: int = 3,
        **kwargs: Any
    ) -> Any:
        """
        Call OpenAI API with automatic retry on rate limits and transient errors.

        Args:
            max_retries: Maximum number of retry attempts (default: 3)
            **kwargs: Arguments to pass to OpenAI API

        Returns:
            API response

        Raises:
            openai.APIError: If all retries exhausted
        """
        last_error = None

        for attempt in range(max_retries):
            try:
                # Call OpenAI API
                response = await self.client.chat.completions.create(**kwargs)

                # Capture token usage for cost tracking
                usage = getattr(response, "usage", None)
                model_name = kwargs.get("model", "")
                if usage:
                    self.last_llm_usage = LLMUsage(
                        model=model_name,
                        prompt_tokens=usage.prompt_tokens or 0,
                        completion_tokens=usage.completion_tokens or 0,
                        total_tokens=usage.total_tokens or 0,
                    )
                else:
                    self.last_llm_usage = LLMUsage(model=model_name)

                return response

            except openai.RateLimitError as e:
                last_error = e
                # Rate limit hit - wait longer
                wait_time = min(2 ** attempt * 30, 120)  # 30s, 60s, 120s
                logger.warning(
                    f"Rate limit hit (attempt {attempt + 1}/{max_retries}). "
                    f"Waiting {wait_time}s before retry..."
                )

                if attempt < max_retries - 1:
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"Rate limit exhausted after {max_retries} attempts")
                    raise

            except (openai.APIConnectionError, openai.InternalServerError) as e:
                last_error = e
                # Transient error - retry with exponential backoff
                wait_time = min(2 ** attempt * 2, 10)  # 2s, 4s, 8s (capped at 10s)
                logger.warning(
                    f"API connection error (attempt {attempt + 1}/{max_retries}): {str(e)}. "
                    f"Waiting {wait_time}s before retry..."
                )

                if attempt < max_retries - 1:
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"API connection failed after {max_retries} attempts")
                    raise

            except openai.APIError as e:
                # Other API errors - log and re-raise immediately
                logger.error(f"OpenAI API error: {str(e)}")
                raise

        # Should never reach here, but just in case
        if last_error:
            raise last_error
        raise RuntimeError("Unexpected error in retry logic")
