"""
Structured metrics logging for the PISQUI agent pipeline.

Emits JSON-structured log entries for:
- Per-analysis run summaries (tokens, cost, latency, error rate)
- Per-agent breakdowns
- Alerting on anomalies (slow steps, high cost, errors)

Output is compatible with ELK stack, Datadog, or any JSON log ingestion.
Use alongside PipelineTrace for full observability.
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, List, Optional

from app.services.pipeline_trace import PipelineTrace

logger = logging.getLogger("pisqui.metrics")

# ---------------------------------------------------------------------------
# Thresholds for alerting
# ---------------------------------------------------------------------------

_ALERT_THRESHOLDS = {
    "step_duration_s": 30.0,       # Alert if any step exceeds 30s
    "total_duration_s": 120.0,     # Alert if full pipeline exceeds 2 min
    "total_cost_usd": 0.50,        # Alert if run costs more than $0.50
    "total_tokens": 50_000,        # Alert if run uses more than 50k tokens
    "error_count": 1,              # Alert on any error
}


class MetricsEvent:
    """A single structured metrics event."""

    def __init__(
        self,
        event_type: str,
        data: Dict[str, Any],
        level: str = "info",
    ):
        self.event_type = event_type
        self.data = data
        self.level = level
        self.timestamp = time.time()

    def to_json(self) -> str:
        return json.dumps(
            {
                "event": self.event_type,
                "timestamp": self.timestamp,
                "level": self.level,
                **self.data,
            },
            default=str,
        )


class PipelineMetrics:
    """
    Extracts and emits structured metrics from a completed PipelineTrace.

    Usage:
        metrics = PipelineMetrics(trace)
        metrics.emit()  # Logs all events via the pisqui.metrics logger
    """

    def __init__(self, trace: PipelineTrace):
        self.trace = trace
        self._events: List[MetricsEvent] = []
        self._build()

    def _build(self) -> None:
        """Construct all metrics events from the trace."""
        # 1. Pipeline-level summary
        self._events.append(MetricsEvent(
            event_type="pipeline.completed",
            data={
                "analysis_id": self.trace.analysis_id,
                "analysis_type": self.trace.analysis_type,
                "total_duration_s": self.trace.total_duration_s,
                "total_tokens": self.trace.total_tokens,
                "prompt_tokens": self.trace.total_prompt_tokens,
                "completion_tokens": self.trace.total_completion_tokens,
                "total_cost_usd": self.trace.total_cost_usd,
                "steps_count": len(self.trace.steps),
                "error_count": len(self.trace.errors),
                "has_errors": self.trace.has_errors,
            },
        ))

        # 2. Per-step breakdowns
        for step in self.trace.steps:
            self._events.append(MetricsEvent(
                event_type="pipeline.step",
                data={
                    "analysis_id": self.trace.analysis_id,
                    "step_name": step.name,
                    "duration_s": step.duration_s,
                    "status": step.status,
                    "model": step.model,
                    "prompt_tokens": step.prompt_tokens,
                    "completion_tokens": step.completion_tokens,
                    "total_tokens": step.total_tokens,
                    "cost_usd": step.cost_usd,
                    "meta": step.meta,
                },
                level="error" if step.status == "error" else "info",
            ))

        # 3. Alert events
        self._check_alerts()

    def _check_alerts(self) -> None:
        """Generate alert events for threshold violations."""
        # Slow pipeline
        if self.trace.total_duration_s > _ALERT_THRESHOLDS["total_duration_s"]:
            self._events.append(MetricsEvent(
                event_type="pipeline.alert.slow",
                data={
                    "analysis_id": self.trace.analysis_id,
                    "total_duration_s": self.trace.total_duration_s,
                    "threshold_s": _ALERT_THRESHOLDS["total_duration_s"],
                },
                level="warning",
            ))

        # High cost
        if self.trace.total_cost_usd > _ALERT_THRESHOLDS["total_cost_usd"]:
            self._events.append(MetricsEvent(
                event_type="pipeline.alert.high_cost",
                data={
                    "analysis_id": self.trace.analysis_id,
                    "total_cost_usd": self.trace.total_cost_usd,
                    "threshold_usd": _ALERT_THRESHOLDS["total_cost_usd"],
                },
                level="warning",
            ))

        # High token usage
        if self.trace.total_tokens > _ALERT_THRESHOLDS["total_tokens"]:
            self._events.append(MetricsEvent(
                event_type="pipeline.alert.high_tokens",
                data={
                    "analysis_id": self.trace.analysis_id,
                    "total_tokens": self.trace.total_tokens,
                    "threshold_tokens": _ALERT_THRESHOLDS["total_tokens"],
                },
                level="warning",
            ))

        # Errors
        if len(self.trace.errors) >= _ALERT_THRESHOLDS["error_count"]:
            for err_step in self.trace.errors:
                self._events.append(MetricsEvent(
                    event_type="pipeline.alert.error",
                    data={
                        "analysis_id": self.trace.analysis_id,
                        "step_name": err_step.name,
                        "error": err_step.error or "unknown",
                        "duration_s": err_step.duration_s,
                    },
                    level="error",
                ))

        # Slow individual steps
        for step in self.trace.steps:
            if step.duration_s > _ALERT_THRESHOLDS["step_duration_s"]:
                self._events.append(MetricsEvent(
                    event_type="pipeline.alert.slow_step",
                    data={
                        "analysis_id": self.trace.analysis_id,
                        "step_name": step.name,
                        "duration_s": step.duration_s,
                        "threshold_s": _ALERT_THRESHOLDS["step_duration_s"],
                    },
                    level="warning",
                ))

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def emit(self) -> None:
        """Write all metrics events to the structured logger."""
        for event in self._events:
            log_fn = getattr(logger, event.level, logger.info)
            log_fn(event.to_json())

    def get_summary(self) -> Dict[str, Any]:
        """Return a summary dict suitable for API responses or dashboards."""
        return {
            "analysis_id": self.trace.analysis_id,
            "analysis_type": self.trace.analysis_type,
            "total_duration_s": self.trace.total_duration_s,
            "total_tokens": self.trace.total_tokens,
            "total_cost_usd": self.trace.total_cost_usd,
            "error_count": len(self.trace.errors),
            "step_count": len(self.trace.steps),
            "alerts": [
                e.data for e in self._events
                if e.event_type.startswith("pipeline.alert")
            ],
            "per_step": self.trace.token_summary_by_step,
        }

    @property
    def events(self) -> List[MetricsEvent]:
        return list(self._events)
