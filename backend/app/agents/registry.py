"""
Analysis Registry — central gate for supported analysis types.

An analysis type is considered "supported" if and only if:
1. All required spec files exist under backend/analyses/<type>/
2. All required prompt overlays exist under backend/app/agents/prompts/<type>/

The registry is the single source of truth for which analyses the system
can execute.  Adding a new analysis type requires ONLY:
  - Creating its spec files   (analysis_contract, truth_objects, input_schema, evidence_map)
  - Creating its prompt overlays (per-specialist + reviewer_rules + moderator_synthesis)
  - Adding a registry entry below with display_name, required_prompts, and specialist_roles

No other code changes should be required in the core pipeline.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Filesystem roots (resolved relative to this file → backend/)
# ---------------------------------------------------------------------------
_BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
_ANALYSES_ROOT = _BACKEND_ROOT / "analyses"
_PROMPTS_ROOT = Path(__file__).resolve().parent / "prompts"
_CKB_ROOT = _BACKEND_ROOT / "knowledge" / "consulting"

# Every analysis type must have these four spec files
_REQUIRED_SPEC_FILES = [
    "analysis_contract.md",
    "truth_objects.md",
    "input_schema.md",
    "evidence_map.md",
]

# ---------------------------------------------------------------------------
# Registry entry dataclass
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AnalysisRegistryEntry:
    """Describes a registered analysis type."""
    analysis_type: str
    display_name: str
    required_prompts: List[str]
    specialist_roles: List[str]
    # Control-agent prompts (always required for every analysis type)
    reviewer_prompt: str = "reviewer_rules.md"
    moderator_prompt: str = "moderator_synthesis.md"


# =====================================================================
# Registry configuration
# THE ONLY PLACE where new analysis types are declared.
# =====================================================================

_REGISTRY: Dict[str, AnalysisRegistryEntry] = {
    "market_entry": AnalysisRegistryEntry(
        analysis_type="market_entry",
        display_name="Market Entry",
        required_prompts=[
            "strategy_overlay.md",
            "gtm_overlay.md",
            "risk_overlay.md",
            "reviewer_rules.md",
            "moderator_synthesis.md",
        ],
        specialist_roles=["strategy", "gtm", "risk"],
    ),
}

# Legacy IDs that should map to the canonical registry key
_LEGACY_IDS: Dict[str, str] = {
    "market_entry_scan": "market_entry",
}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _normalize(analysis_type: str) -> str:
    """Resolve legacy IDs to their canonical form."""
    return _LEGACY_IDS.get(analysis_type, analysis_type)


def _check_spec_files(analysis_type: str) -> bool:
    spec_dir = _ANALYSES_ROOT / analysis_type
    if not spec_dir.is_dir():
        return False
    for fname in _REQUIRED_SPEC_FILES:
        if not (spec_dir / fname).is_file():
            logger.warning("Registry: missing spec %s for '%s'", fname, analysis_type)
            return False
    return True


def _check_prompt_files(analysis_type: str, required: List[str]) -> bool:
    prompt_dir = _PROMPTS_ROOT / analysis_type
    if not prompt_dir.is_dir():
        return False
    for fname in required:
        if not (prompt_dir / fname).is_file():
            logger.warning("Registry: missing prompt %s for '%s'", fname, analysis_type)
            return False
    return True


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def is_supported(analysis_type: str) -> bool:
    """Return True only if the analysis type has all spec + prompt files."""
    key = _normalize(analysis_type)
    entry = _REGISTRY.get(key)
    if entry is None:
        return False
    return _check_spec_files(key) and _check_prompt_files(key, entry.required_prompts)


def get_supported_analyses() -> Dict[str, AnalysisRegistryEntry]:
    """Return a dict of all currently supported analysis types."""
    return {
        key: entry
        for key, entry in _REGISTRY.items()
        if _check_spec_files(key) and _check_prompt_files(key, entry.required_prompts)
    }


def get_registry_entry(analysis_type: str) -> Optional[AnalysisRegistryEntry]:
    """Get the entry for an analysis type, or None if unsupported."""
    key = _normalize(analysis_type)
    if not is_supported(key):
        return None
    return _REGISTRY.get(key)


def get_specialist_roles(analysis_type: str) -> List[str]:
    """Return the specialist role names for a given analysis type."""
    key = _normalize(analysis_type)
    entry = _REGISTRY.get(key)
    return list(entry.specialist_roles) if entry else []


def normalize_analysis_type(analysis_type: str) -> str:
    """Public helper — resolve legacy IDs to canonical form."""
    return _normalize(analysis_type)
