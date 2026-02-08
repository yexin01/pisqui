"""
Analysis Registry — filesystem-based discovery and gating.

An analysis type is considered "supported" if and only if:
  1. All required spec files exist under  backend/analyses/<type>/
  2. All required prompt files exist under backend/app/agents/prompts/<type>/
     - at least one specialist overlay  (*_overlay.md)
     - reviewer_rules.md
     - moderator_synthesis.md

Discovery is fully automatic — adding a new analysis type requires ONLY:
  - Creating its spec files
  - Creating its prompt overlays
No code changes in this module (or any core module) are necessary.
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
_ANALYSES_ROOT = _BACKEND_ROOT / "analyses_specs"
_PROMPTS_ROOT = Path(__file__).resolve().parent / "prompts"
_CKB_ROOT = _BACKEND_ROOT / "knowledge" / "consulting"

# Every analysis type must have these spec files
_REQUIRED_SPEC_FILES = [
    "analysis_contract.md",
    "truth_objects.md",
    "input_schema.md",
    "evidence_map.md",
]

# Fixed control-role prompt filenames
_REQUIRED_CONTROL_PROMPTS = [
    "reviewer_rules.md",
    "moderator_synthesis.md",
]


# ---------------------------------------------------------------------------
# Analysis bundle — everything needed to run an analysis
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AnalysisBundle:
    """Describes a discovered & validated analysis type."""
    analysis_type: str
    display_name: str

    # Discovered specialist roles  (e.g. ["strategy", "gtm", "risk"])
    specialist_roles: List[str]

    # Loaded contents — populated by get_analysis_bundle()
    specs: Dict[str, str] = field(default_factory=dict)       # filename → content
    prompts: Dict[str, str] = field(default_factory=dict)      # filename → content

    # Filesystem paths (for debugging)
    spec_dir: str = ""
    prompt_dir: str = ""


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _discover_analysis_types() -> List[str]:
    """Return directory names under backend/analyses/ that look like analysis types."""
    if not _ANALYSES_ROOT.is_dir():
        return []
    return [
        d.name
        for d in sorted(_ANALYSES_ROOT.iterdir())
        if d.is_dir() and not d.name.startswith(("_", "."))
    ]


def _check_spec_files(analysis_type: str) -> bool:
    """Return True if all required spec files exist."""
    spec_dir = _ANALYSES_ROOT / analysis_type
    if not spec_dir.is_dir():
        return False
    for fname in _REQUIRED_SPEC_FILES:
        if not (spec_dir / fname).is_file():
            logger.debug("Missing spec %s for '%s'", fname, analysis_type)
            return False
    return True


def _check_control_prompts(analysis_type: str) -> bool:
    """Return True if reviewer_rules.md and moderator_synthesis.md exist."""
    prompt_dir = _PROMPTS_ROOT / analysis_type
    if not prompt_dir.is_dir():
        return False
    for fname in _REQUIRED_CONTROL_PROMPTS:
        if not (prompt_dir / fname).is_file():
            logger.debug("Missing control prompt %s for '%s'", fname, analysis_type)
            return False
    return True


def _discover_specialist_roles(analysis_type: str) -> List[str]:
    """
    Discover specialist roles by scanning for *_overlay.md files.

    E.g.  strategy_overlay.md  →  role = "strategy"
          gtm_overlay.md       →  role = "gtm"
    """
    prompt_dir = _PROMPTS_ROOT / analysis_type
    if not prompt_dir.is_dir():
        return []
    roles: List[str] = []
    for f in sorted(prompt_dir.glob("*_overlay.md")):
        role = f.stem.removesuffix("_overlay")
        if role:
            roles.append(role)
    return roles


def _load_dir_files(directory: Path, extension: str = ".md") -> Dict[str, str]:
    """Load all files with the given extension from a directory."""
    result: Dict[str, str] = {}
    if not directory.is_dir():
        return result
    for f in sorted(directory.glob(f"*{extension}")):
        text = f.read_text(encoding="utf-8").strip()
        if text:
            result[f.name] = text
    return result


def _make_display_name(analysis_type: str) -> str:
    """Convert 'market_entry' to 'Market Entry'."""
    return analysis_type.replace("_", " ").title()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def list_supported_analyses() -> List[str]:
    """
    Return canonical keys of all fully-supported analysis types.

    An analysis is supported iff:
      - All 4 spec files exist
      - reviewer_rules.md + moderator_synthesis.md exist
      - At least one *_overlay.md specialist overlay exists
    """
    supported: List[str] = []
    for atype in _discover_analysis_types():
        if (
            _check_spec_files(atype)
            and _check_control_prompts(atype)
            and len(_discover_specialist_roles(atype)) >= 1
        ):
            supported.append(atype)
    return supported


def is_supported(analysis_type: str) -> bool:
    """Return True if the analysis type is fully supported."""
    return analysis_type in list_supported_analyses()


def get_analysis_bundle(analysis_type: str) -> Optional[AnalysisBundle]:
    """
    Load spec contents + prompt contents + discovered roles for an analysis.

    Returns None if the analysis is not supported.
    """
    if not is_supported(analysis_type):
        return None

    spec_dir = _ANALYSES_ROOT / analysis_type
    prompt_dir = _PROMPTS_ROOT / analysis_type
    roles = _discover_specialist_roles(analysis_type)

    return AnalysisBundle(
        analysis_type=analysis_type,
        display_name=_make_display_name(analysis_type),
        specialist_roles=roles,
        specs=_load_dir_files(spec_dir),
        prompts=_load_dir_files(prompt_dir),
        spec_dir=str(spec_dir),
        prompt_dir=str(prompt_dir),
    )


def get_specialist_roles(analysis_type: str) -> List[str]:
    """Return the discovered specialist role names for a given analysis type."""
    if not is_supported(analysis_type):
        return []
    return _discover_specialist_roles(analysis_type)


def normalize_analysis_type(analysis_type: str) -> str:
    """
    Normalise legacy IDs.

    If the exact type is supported, return it as-is.
    Otherwise try common suffixes/prefixes.
    """
    if is_supported(analysis_type):
        return analysis_type

    # Try common legacy patterns
    for candidate in [
        analysis_type.removesuffix("_scan"),
        analysis_type.removesuffix("_strategy"),
        analysis_type.removeprefix("quick_"),
    ]:
        if is_supported(candidate):
            return candidate

    return analysis_type  # return as-is; will fail at gate check


# Kept for backward compatibility with imports
def get_supported_analyses() -> Dict[str, AnalysisBundle]:
    """Return a dict of all currently supported analysis types."""
    return {
        atype: get_analysis_bundle(atype)
        for atype in list_supported_analyses()
    }


def get_registry_entry(analysis_type: str) -> Optional[AnalysisBundle]:
    """Alias for get_analysis_bundle (backward compat)."""
    return get_analysis_bundle(analysis_type)
