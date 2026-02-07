"""
Prompt Loader — reads markdown overlay / spec / CKB files from disk.

No prompts should be hardcoded in agent code.  This module is the single
interface for loading prompt content from the filesystem at runtime.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Filesystem roots
# ---------------------------------------------------------------------------
_BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
_PROMPTS_ROOT = Path(__file__).resolve().parent / "prompts"
_CKB_ROOT = _BACKEND_ROOT / "knowledge" / "consulting"
_ANALYSES_ROOT = _BACKEND_ROOT / "analyses"


def _read_md(path: Path) -> Optional[str]:
    """Read a markdown file; return None if missing."""
    if not path.is_file():
        logger.warning("File not found: %s", path)
        return None
    return path.read_text(encoding="utf-8")


# =========================================================================
# Prompt overlays  (backend/app/agents/prompts/<analysis_type>/...)
# =========================================================================

def load_prompt(analysis_type: str, filename: str) -> Optional[str]:
    """Load an arbitrary prompt file for a given analysis type."""
    return _read_md(_PROMPTS_ROOT / analysis_type / filename)


def load_specialist_overlay(analysis_type: str, role: str) -> Optional[str]:
    """Load ``<role>_overlay.md`` for a specialist agent."""
    return load_prompt(analysis_type, f"{role}_overlay.md")


def load_reviewer_rules(analysis_type: str) -> Optional[str]:
    return load_prompt(analysis_type, "reviewer_rules.md")


def load_moderator_synthesis(analysis_type: str) -> Optional[str]:
    return load_prompt(analysis_type, "moderator_synthesis.md")


# =========================================================================
# Consulting Knowledge Base  (backend/knowledge/consulting/<analysis_type>/...)
# =========================================================================

def load_ckb_module(analysis_type: str, filename: str) -> Optional[str]:
    """Load a single CKB markdown module."""
    return _read_md(_CKB_ROOT / analysis_type / filename)


def load_all_ckb_modules(analysis_type: str) -> str:
    """Load and concatenate all *non-placeholder* CKB files for an analysis type."""
    ckb_dir = _CKB_ROOT / analysis_type
    if not ckb_dir.is_dir():
        logger.warning("CKB directory not found: %s", ckb_dir)
        return ""

    parts: list[str] = []
    for md_file in sorted(ckb_dir.glob("*.md")):
        text = md_file.read_text(encoding="utf-8").strip()
        # Skip placeholder-only files
        if text and "Placeholder" not in text:
            parts.append(text)

    return "\n\n---\n\n".join(parts) if parts else ""


# =========================================================================
# Analysis specifications  (backend/analyses/<analysis_type>/...)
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
