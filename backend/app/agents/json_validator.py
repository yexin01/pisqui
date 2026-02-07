"""
JSON Validator + Repair Retry — generic validation for all role outputs.

Flow for each role output:
  1. Validate that output is strict JSON (already guaranteed by json_object mode)
  2. Validate required top-level keys exist
  3. On failure: rerun once with json_repair_prompt + original output + required keys
  4. If still invalid: mark role failed and continue with degraded confidence
"""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional, Tuple, Type

from pydantic import BaseModel

from app.agents import prompt_loader

logger = logging.getLogger(__name__)


def validate_json_keys(
    raw: Dict[str, Any],
    required_keys: List[str],
) -> Tuple[bool, List[str]]:
    """
    Check that all required top-level keys are present in raw.

    Returns (is_valid, list_of_missing_keys).
    """
    missing = [k for k in required_keys if k not in raw]
    return (len(missing) == 0, missing)


def validate_with_schema(
    raw: Dict[str, Any],
    schema_class: Type[BaseModel],
) -> Tuple[bool, Optional[str]]:
    """
    Validate raw dict against a Pydantic model.

    Returns (is_valid, error_message_or_none).
    """
    try:
        schema_class(**raw)
        return True, None
    except Exception as exc:
        return False, str(exc)


def build_repair_prompt(
    errors: str,
    required_keys: List[str],
    previous_output: Dict[str, Any],
) -> Optional[str]:
    """
    Build a repair prompt from the shared template.

    Returns the filled prompt string, or None if template not found.
    """
    template = prompt_loader.load_json_repair_prompt()
    if not template:
        # Fallback inline (should not happen if _shared/ is set up)
        template = (
            "Fix the following JSON output so it passes validation.\n\n"
            "ERRORS:\n{{ERRORS}}\n\n"
            "REQUIRED KEYS:\n{{REQUIRED_KEYS}}\n\n"
            "PREVIOUS OUTPUT:\n{{PREVIOUS_OUTPUT}}\n\n"
            "Return ONLY corrected JSON."
        )

    output_str = json.dumps(previous_output, indent=2, default=str)[:3000]
    keys_str = ", ".join(required_keys)

    return (
        template
        .replace("{{ERRORS}}", errors)
        .replace("{{REQUIRED_KEYS}}", keys_str)
        .replace("{{PREVIOUS_OUTPUT}}", output_str)
    )


def normalize_to_strings(raw: Dict[str, Any]) -> Dict[str, str]:
    """
    Convert all values in *raw* to strings.

    Useful for moderator output where the Pydantic model expects all str fields
    but the LLM sometimes returns lists or nested objects.
    """
    result: Dict[str, str] = {}
    for k, v in raw.items():
        if isinstance(v, str):
            result[k] = v
        elif v is None:
            result[k] = ""
        elif isinstance(v, list):
            parts = []
            for i, item in enumerate(v, 1):
                if isinstance(item, str):
                    parts.append(f"- {item}")
                elif isinstance(item, dict):
                    lines = []
                    for dk, dv in item.items():
                        label = dk.replace("_", " ").title()
                        lines.append(f"{label}: {dv}")
                    parts.append(f"{i}. " + " | ".join(lines))
                else:
                    parts.append(f"- {item}")
            result[k] = "\n".join(parts)
        elif isinstance(v, dict):
            lines = []
            for dk, dv in v.items():
                label = dk.replace("_", " ").title()
                lines.append(f"{label}: {dv}")
            result[k] = "\n".join(lines)
        else:
            result[k] = json.dumps(v, default=str)
    return result
