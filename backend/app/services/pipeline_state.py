"""
PipelineState — typed state object threaded through the analysis pipeline.

Replaces ad-hoc string/dict passing between orchestrator phases with a
single, well-typed Pydantic model. Every phase reads from and writes to
this state, creating a complete, auditable record of the run.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.agents.base import AgentOutput
from app.services.pipeline_trace import PipelineTrace


class PipelineState(BaseModel):
    """Shared state threaded through all pipeline phases."""

    # ---- Identity -----------------------------------------------------------
    analysis_id: str = ""
    analysis_type: str = ""

    # ---- Inputs -------------------------------------------------------------
    inputs: Dict[str, Any] = Field(default_factory=dict)
    use_rag: bool = True
    conduct_research: Optional[bool] = None

    # ---- Phase 1: Data Collection -------------------------------------------
    problem_framing: str = ""
    enriched_context: str = ""
    rag_chunk_count: int = 0
    research_conducted: bool = False
    research_source_count: int = 0

    # ---- Phase 2: Core Analysis ---------------------------------------------
    active_agent_names: List[str] = Field(default_factory=list)
    agent_outputs: Dict[str, AgentOutput] = Field(default_factory=dict)

    # ---- Phase 3: Validation & Synthesis ------------------------------------
    reviewer_claims_reviewed: int = 0
    reviewer_claims_verified: int = 0
    reviewer_confidence: str = "Medium"

    # ---- Execution Tracking -------------------------------------------------
    current_phase: str = "init"  # init | data_collection | core_analysis | validation | complete | error
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    errors: List[Dict[str, str]] = Field(default_factory=list)

    # ---- Observability trace (attached at end) ------------------------------
    trace: Optional[Dict[str, Any]] = None

    class Config:
        arbitrary_types_allowed = True

    # ---- Convenience helpers ------------------------------------------------

    def record_error(self, phase: str, error: str) -> None:
        """Append an error entry."""
        self.errors.append({"phase": phase, "error": error})

    def set_phase(self, phase: str) -> None:
        self.current_phase = phase

    def finalize(self, trace: PipelineTrace) -> None:
        """Snapshot final metrics from the completed trace."""
        self.trace = trace.to_dict()
        self.total_tokens = trace.total_tokens
        self.total_cost_usd = trace.total_cost_usd
        self.current_phase = "complete"

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0
