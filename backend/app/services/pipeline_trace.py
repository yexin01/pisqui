"""
PipelineTrace — lightweight observability for the agent pipeline.

Records timing, token usage, errors, and per-phase metadata so operators
can diagnose slow runs, budget overruns, and partial failures.
The trace is attached to the ReportContent and persisted alongside the report.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Cost-per-token lookup (USD) — updated for 2026 pricing
# ---------------------------------------------------------------------------

_COST_PER_1K: Dict[str, Dict[str, float]] = {
    # model -> {"prompt": $/1k, "completion": $/1k}
    "gpt-4o":        {"prompt": 0.0025, "completion": 0.0100},
    "gpt-4o-mini":   {"prompt": 0.00015, "completion": 0.0006},
    "gpt-4-turbo":   {"prompt": 0.01,   "completion": 0.03},
    "gpt-4":         {"prompt": 0.03,   "completion": 0.06},
    "gpt-3.5-turbo": {"prompt": 0.0005, "completion": 0.0015},
}


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Estimate USD cost for a single LLM call."""
    rates = _COST_PER_1K.get(model, _COST_PER_1K.get("gpt-4o", {"prompt": 0.0025, "completion": 0.01}))
    return round(
        (prompt_tokens / 1000) * rates["prompt"]
        + (completion_tokens / 1000) * rates["completion"],
        6,
    )


@dataclass
class StepTrace:
    """One step (agent call, retrieval, etc.) in the pipeline."""
    name: str
    started_at: float = 0.0
    ended_at: float = 0.0
    duration_s: float = 0.0
    status: str = "pending"          # pending | ok | error | timeout
    error: Optional[str] = None
    meta: Dict[str, Any] = field(default_factory=dict)

    # Token & cost tracking
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    model: str = ""
    cost_usd: float = 0.0

    def start(self) -> "StepTrace":
        self.started_at = time.monotonic()
        self.status = "running"
        return self

    def finish(self, *, status: str = "ok", error: str | None = None, **meta: Any) -> "StepTrace":
        self.ended_at = time.monotonic()
        self.duration_s = round(self.ended_at - self.started_at, 3)
        self.status = status
        self.error = error
        self.meta.update(meta)
        return self

    def record_llm_usage(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> None:
        """Accumulate token usage from one or more LLM calls within this step."""
        self.model = model
        self.prompt_tokens += prompt_tokens
        self.completion_tokens += completion_tokens
        self.total_tokens = self.prompt_tokens + self.completion_tokens
        self.cost_usd = round(
            self.cost_usd + estimate_cost(model, prompt_tokens, completion_tokens), 6
        )

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "name": self.name,
            "duration_s": self.duration_s,
            "status": self.status,
        }
        if self.error:
            d["error"] = self.error
        if self.total_tokens:
            d["tokens"] = {
                "prompt": self.prompt_tokens,
                "completion": self.completion_tokens,
                "total": self.total_tokens,
            }
            d["model"] = self.model
            d["cost_usd"] = self.cost_usd
        if self.meta:
            d["meta"] = self.meta
        return d


@dataclass
class PipelineTrace:
    """Aggregates traces for a full pipeline run."""
    analysis_id: str = ""
    analysis_type: str = ""
    pipeline_started_at: float = 0.0
    pipeline_ended_at: float = 0.0
    total_duration_s: float = 0.0
    steps: List[StepTrace] = field(default_factory=list)

    # ---- lifecycle helpers --------------------------------------------------

    def start(self, analysis_id: str = "", analysis_type: str = "") -> "PipelineTrace":
        self.analysis_id = analysis_id
        self.analysis_type = analysis_type
        self.pipeline_started_at = time.monotonic()
        return self

    def finish(self) -> "PipelineTrace":
        self.pipeline_ended_at = time.monotonic()
        self.total_duration_s = round(self.pipeline_ended_at - self.pipeline_started_at, 3)
        return self

    # ---- step management ----------------------------------------------------

    def begin_step(self, name: str) -> StepTrace:
        step = StepTrace(name=name)
        step.start()
        self.steps.append(step)
        return step

    # ---- aggregate token / cost accessors -----------------------------------

    @property
    def total_prompt_tokens(self) -> int:
        return sum(s.prompt_tokens for s in self.steps)

    @property
    def total_completion_tokens(self) -> int:
        return sum(s.completion_tokens for s in self.steps)

    @property
    def total_tokens(self) -> int:
        return self.total_prompt_tokens + self.total_completion_tokens

    @property
    def total_cost_usd(self) -> float:
        return round(sum(s.cost_usd for s in self.steps), 6)

    @property
    def token_summary_by_step(self) -> Dict[str, Dict[str, Any]]:
        """Per-step token breakdown for monitoring dashboards."""
        return {
            s.name: {
                "prompt_tokens": s.prompt_tokens,
                "completion_tokens": s.completion_tokens,
                "total_tokens": s.total_tokens,
                "cost_usd": s.cost_usd,
                "model": s.model,
                "duration_s": s.duration_s,
            }
            for s in self.steps
            if s.total_tokens > 0
        }

    # ---- serialisation ------------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:
        return {
            "analysis_id": self.analysis_id,
            "analysis_type": self.analysis_type,
            "total_duration_s": self.total_duration_s,
            "total_tokens": self.total_tokens,
            "total_cost_usd": self.total_cost_usd,
            "token_summary": self.token_summary_by_step,
            "steps": [s.to_dict() for s in self.steps],
        }

    @property
    def errors(self) -> List[StepTrace]:
        return [s for s in self.steps if s.status == "error"]

    @property
    def has_errors(self) -> bool:
        return any(s.status == "error" for s in self.steps)
