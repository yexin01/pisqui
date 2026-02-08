"""
Prompt Loader — reads markdown overlay / spec / CKB files from disk.

No prompts should be hardcoded in agent code.  This module is the single
interface for loading prompt content from the filesystem at runtime.

Supports:
  - Per-analysis prompts:  prompts/<analysis_type>/<file>.md
  - Shared prompts:        prompts/_shared/<file>.md  (fallback)
  - CKB modules:           knowledge/consulting/<analysis_type>/*.md
  - Analysis specs:        analyses/<analysis_type>/<file>.md
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Filesystem roots
# ---------------------------------------------------------------------------
_BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
_PROMPTS_ROOT = Path(__file__).resolve().parent / "prompts"
_SHARED_ROOT = _PROMPTS_ROOT / "_shared"
_CKB_ROOT = _BACKEND_ROOT / "knowledge" / "consulting"
_ANALYSES_ROOT = _BACKEND_ROOT / "analyses_specs"
_SKILLS_ROOT = _BACKEND_ROOT / "skills"


def _read_md(path: Path) -> Optional[str]:
    """Read a markdown file; return None if missing."""
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8").strip()
    return text if text else None


# =========================================================================
# Prompt overlays  (prompts/<analysis_type>/... with _shared fallback)
# =========================================================================

def load_prompt(analysis_type: str, filename: str) -> Optional[str]:
    """Load a prompt file, falling back to _shared/ if not found in the type dir."""
    # Try analysis-specific first
    content = _read_md(_PROMPTS_ROOT / analysis_type / filename)
    if content:
        return content
    # Fallback to shared
    return _read_md(_SHARED_ROOT / filename)


def load_specialist_overlay(analysis_type: str, role: str) -> Optional[str]:
    """Load ``<role>_overlay.md`` for a specialist agent."""
    return load_prompt(analysis_type, f"{role}_overlay.md")


def load_reviewer_rules(analysis_type: str) -> Optional[str]:
    return load_prompt(analysis_type, "reviewer_rules.md")


def load_moderator_synthesis(analysis_type: str) -> Optional[str]:
    return load_prompt(analysis_type, "moderator_synthesis.md")


def load_research_prompt(analysis_type: str) -> Optional[str]:
    """Load research prompt — analysis-specific or shared fallback."""
    return load_prompt(analysis_type, "research_prompt.md")


def load_json_repair_prompt() -> Optional[str]:
    """Load the shared JSON repair prompt."""
    return _read_md(_SHARED_ROOT / "json_repair_prompt.md")


# =========================================================================
# Consulting Knowledge Base  (knowledge/consulting/<analysis_type>/...)
# =========================================================================

def load_ckb_module(analysis_type: str, filename: str) -> Optional[str]:
    """Load a single CKB markdown module."""
    return _read_md(_CKB_ROOT / analysis_type / filename)


def load_all_ckb_modules(analysis_type: str) -> str:
    """Load and concatenate all *non-placeholder* CKB files for an analysis type."""
    ckb_dir = _CKB_ROOT / analysis_type
    if not ckb_dir.is_dir():
        return ""

    parts: list[str] = []
    for md_file in sorted(ckb_dir.glob("*.md")):
        text = md_file.read_text(encoding="utf-8").strip()
        # Skip placeholder-only files
        if text and "Placeholder" not in text:
            parts.append(text)

    return "\n\n---\n\n".join(parts) if parts else ""


# =========================================================================
# Analysis specifications  (analyses/<analysis_type>/...)
# =========================================================================

def load_spec_file(analysis_type: str, filename: str) -> Optional[str]:
    """Load an analysis spec (product-truth) file."""
    return _read_md(_ANALYSES_ROOT / analysis_type / filename)


def load_analysis_contract(analysis_type: str) -> Optional[str]:
    return load_spec_file(analysis_type, "analysis_contract.md")


def load_truth_objects(analysis_type: str) -> Optional[str]:
    return load_spec_file(analysis_type, "truth_objects.md")


def load_evidence_map(analysis_type: str) -> Optional[str]:
    return load_spec_file(analysis_type, "evidence_map.md")


def load_input_schema(analysis_type: str) -> Optional[str]:
    return load_spec_file(analysis_type, "input_schema.md")


# =========================================================================
# Few-shot examples  (skills/few-shots/<analysis_type>.json)
# =========================================================================

def load_few_shots(analysis_type: str) -> Optional[List[Dict[str, Any]]]:
    """Load few-shot examples from ``skills/few-shots/<analysis_type>.json``.

    Returns the list of example dicts, or *None* if the file is missing or
    contains no examples.
    """
    path = _SKILLS_ROOT / "few-shots" / f"{analysis_type}.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        examples = data.get("examples", [])
        return examples if examples else None
    except (json.JSONDecodeError, KeyError) as exc:
        logger.warning("Failed to load few-shots from %s: %s", path, exc)
        return None
