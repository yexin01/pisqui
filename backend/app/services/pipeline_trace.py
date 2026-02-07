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

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "name": self.name,
            "duration_s": self.duration_s,
            "status": self.status,
        }
        if self.error:
            d["error"] = self.error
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

    # ---- serialisation ------------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:
        return {
            "analysis_id": self.analysis_id,
            "analysis_type": self.analysis_type,
            "total_duration_s": self.total_duration_s,
            "steps": [s.to_dict() for s in self.steps],
        }

    @property
    def errors(self) -> List[StepTrace]:
        return [s for s in self.steps if s.status == "error"]

    @property
    def has_errors(self) -> bool:
        return any(s.status == "error" for s in self.steps)
