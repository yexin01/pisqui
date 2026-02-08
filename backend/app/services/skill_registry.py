"""
SkillRegistry — filesystem-based skill discovery and loading.

Skills are structured knowledge packages stored under `backend/skills/`.
Each skill directory contains:
    SKILL.md        — metadata, agent focus overlays, frameworks, validation criteria
    resources/      — optional JSON/CSV reference data
    templates/      — optional code or prompt templates

The registry:
1. Discovers SKILL.md files on startup
2. Parses agent focus overlays from markdown headings
3. Serves overlays to agents at runtime (replacing hardcoded prompt_templates.py)
4. Loads few-shot examples from skills/few-shots/*.json
5. Caches parsed content to avoid re-reading on every request
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Resolve the skills directory relative to this file
# skill_registry.py → app/services/ → app/ → backend/ → backend/skills/
_SKILLS_DIR = Path(__file__).resolve().parent.parent.parent / "skills"


class SkillMetadata:
    """Parsed metadata from a SKILL.md file."""

    def __init__(
        self,
        name: str,
        version: str,
        analysis_types: List[str],
        applicable_agents: List[str],
        raw_content: str,
        agent_overlays: Dict[str, str],
        frameworks: List[str],
        validation_criteria: List[str],
    ):
        self.name = name
        self.version = version
        self.analysis_types = analysis_types
        self.applicable_agents = applicable_agents
        self.raw_content = raw_content
        self.agent_overlays = agent_overlays      # agent_name -> overlay text
        self.frameworks = frameworks
        self.validation_criteria = validation_criteria

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "analysis_types": self.analysis_types,
            "applicable_agents": self.applicable_agents,
            "agent_overlays": list(self.agent_overlays.keys()),
            "frameworks": self.frameworks,
            "validation_criteria": self.validation_criteria,
        }


class SkillRegistry:
    """
    Discovers, parses, and caches SKILL.md-based knowledge packages.

    Usage:
        registry = SkillRegistry()               # auto-discovers skills
        overlay = registry.get_focus_overlay("strategic_assessment", "Strategy Agent")
        few_shot = registry.get_few_shot("Strategy Agent")
    """

    def __init__(self, skills_dir: Path | None = None):
        self.skills_dir = skills_dir or _SKILLS_DIR
        self._skills: Dict[str, SkillMetadata] = {}       # dir_name -> metadata
        self._analysis_type_map: Dict[str, str] = {}      # analysis_type -> dir_name
        self._few_shots: Dict[str, str] = {}               # agent_name -> JSON string
        self._discover()

    # ------------------------------------------------------------------
    # Discovery
    # ------------------------------------------------------------------

    def _discover(self) -> None:
        """Scan the skills directory for SKILL.md files and few-shot examples."""
        if not self.skills_dir.exists():
            logger.warning(f"Skills directory not found: {self.skills_dir}")
            return

        # Discover SKILL.md files
        for skill_dir in sorted(self.skills_dir.iterdir()):
            if not skill_dir.is_dir():
                continue
            skill_md = skill_dir / "SKILL.md"
            if skill_md.exists():
                try:
                    meta = self._parse_skill_md(skill_md)
                    self._skills[skill_dir.name] = meta
                    for at in meta.analysis_types:
                        self._analysis_type_map[at] = skill_dir.name
                    logger.info(f"Skill loaded: {meta.name} (v{meta.version}) → {meta.analysis_types}")
                except Exception as e:
                    logger.error(f"Error parsing {skill_md}: {e}")

        # Discover few-shot examples
        few_shots_dir = self.skills_dir / "few-shots"
        if few_shots_dir.exists():
            for fs_file in few_shots_dir.glob("*.json"):
                # Map filename to agent name: strategy_agent.json -> "Strategy Agent"
                agent_key = fs_file.stem.replace("_", " ").title()
                try:
                    self._few_shots[agent_key] = fs_file.read_text(encoding="utf-8").strip()
                    logger.info(f"Few-shot loaded for {agent_key}")
                except Exception as e:
                    logger.error(f"Error loading few-shot {fs_file}: {e}")

        logger.info(
            f"SkillRegistry: {len(self._skills)} skills, "
            f"{len(self._few_shots)} few-shot examples"
        )

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------

    def _parse_skill_md(self, path: Path) -> SkillMetadata:
        """Parse a SKILL.md file into structured metadata."""
        content = path.read_text(encoding="utf-8")

        name = self._extract_field(content, "Name") or path.parent.name
        version = self._extract_field(content, "Version") or "1.0"

        # Extract analysis types
        at_raw = self._extract_field(content, "Applicable Analysis Types") or ""
        analysis_types = [t.strip() for t in at_raw.split(",") if t.strip()]

        # Extract applicable agents
        agents_raw = self._extract_field(content, "Applicable Agents") or ""
        applicable_agents = [a.strip() for a in agents_raw.split(",") if a.strip()]

        # Extract per-agent focus overlays from ### headings under ## Agent Focus Overlays
        agent_overlays = self._extract_agent_overlays(content)

        # Extract frameworks
        frameworks = self._extract_list_section(content, "Key Frameworks")

        # Extract validation criteria
        validation_criteria = self._extract_list_section(content, "Validation Criteria")

        return SkillMetadata(
            name=name,
            version=version,
            analysis_types=analysis_types,
            applicable_agents=applicable_agents,
            raw_content=content,
            agent_overlays=agent_overlays,
            frameworks=frameworks,
            validation_criteria=validation_criteria,
        )

    @staticmethod
    def _extract_field(content: str, field_name: str) -> Optional[str]:
        """Extract a metadata field like '- **Name:** value'."""
        pattern = rf'-\s*\*\*{re.escape(field_name)}:\*\*\s*(.+)'
        match = re.search(pattern, content)
        return match.group(1).strip() if match else None

    @staticmethod
    def _extract_agent_overlays(content: str) -> Dict[str, str]:
        """Extract per-agent overlay blocks under ## Agent Focus Overlays."""
        overlays: Dict[str, str] = {}
        # Find the section
        section_match = re.search(
            r'## Agent Focus Overlays\s*\n(.*?)(?=\n## |\Z)',
            content,
            re.DOTALL,
        )
        if not section_match:
            return overlays

        section_text = section_match.group(1)

        # Split by ### Agent Name headings
        agent_blocks = re.split(r'### (.+)\n', section_text)
        # agent_blocks: ['', 'Strategy Agent', 'overlay text...', 'Finance Agent', ...]
        for i in range(1, len(agent_blocks) - 1, 2):
            agent_name = agent_blocks[i].strip()
            overlay_text = agent_blocks[i + 1].strip()
            overlays[agent_name] = overlay_text

        return overlays

    @staticmethod
    def _extract_list_section(content: str, heading: str) -> List[str]:
        """Extract bullet list items under a ## heading."""
        pattern = rf'## {re.escape(heading)}\s*\n(.*?)(?=\n## |\Z)'
        match = re.search(pattern, content, re.DOTALL)
        if not match:
            return []
        items = re.findall(r'^- (.+)$', match.group(1), re.MULTILINE)
        return [item.strip() for item in items]

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_focus_overlay(self, analysis_type: str, agent_name: str) -> Optional[str]:
        """
        Return the focus overlay for an agent + analysis type, or None.

        Uses case-insensitive matching on agent_name so that "Gtm Agent"
        (from role.title()) will match "GTM Agent" (from SKILL.md heading).
        """
        dir_name = self._analysis_type_map.get(analysis_type)
        if not dir_name:
            return None
        skill = self._skills.get(dir_name)
        if not skill:
            return None
        # Exact match first
        overlay = skill.agent_overlays.get(agent_name)
        if overlay:
            return overlay
        # Case-insensitive fallback
        agent_lower = agent_name.lower()
        for key, val in skill.agent_overlays.items():
            if key.lower() == agent_lower:
                return val
        return None

    def get_few_shot(self, agent_name: str) -> Optional[str]:
        """
        Return the few-shot example for an agent, or None.

        Drop-in replacement for few_shots.get_few_shot().
        """
        return self._few_shots.get(agent_name)

    def get_skill_for_analysis(self, analysis_type: str) -> Optional[SkillMetadata]:
        """Return the full skill metadata for an analysis type."""
        dir_name = self._analysis_type_map.get(analysis_type)
        if dir_name:
            return self._skills.get(dir_name)
        return None

    def get_all_skills(self) -> List[Dict[str, Any]]:
        """Return summary of all registered skills."""
        return [s.to_dict() for s in self._skills.values()]

    def get_validation_criteria(self, analysis_type: str) -> List[str]:
        """Return validation criteria for an analysis type."""
        skill = self.get_skill_for_analysis(analysis_type)
        return skill.validation_criteria if skill else []

    def get_frameworks(self, analysis_type: str) -> List[str]:
        """Return applicable frameworks for an analysis type."""
        skill = self.get_skill_for_analysis(analysis_type)
        return skill.frameworks if skill else []


# ---------------------------------------------------------------------------
# Singleton — lazy init
# ---------------------------------------------------------------------------
_registry: SkillRegistry | None = None


def get_skill_registry() -> SkillRegistry:
    """Return the lazily-initialised global SkillRegistry."""
    global _registry
    if _registry is None:
        _registry = SkillRegistry()
    return _registry
