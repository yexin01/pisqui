"""
AgentConfigLoader — reads agents.yaml and provides typed access.

This decouples agent configuration (model, temperature, max_tokens, skills)
from Python code so operators can tune settings without code changes.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Resolve config path relative to this file
_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "agents.yaml"


class AgentConfig:
    """Configuration for a single agent."""

    def __init__(
        self,
        key: str,
        display_name: str,
        role: str,
        model: str,
        temperature: float,
        max_tokens: int,
        skills: List[str],
        retry_max: int = 3,
    ):
        self.key = key
        self.display_name = display_name
        self.role = role
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.skills = skills
        self.retry_max = retry_max

    def to_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "display_name": self.display_name,
            "role": self.role,
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "skills": self.skills,
            "retry_max": self.retry_max,
        }


class AgentConfigLoader:
    """
    Loads and caches agent configuration from agents.yaml.

    Usage:
        loader = AgentConfigLoader()
        cfg = loader.get("strategy_agent")
        print(cfg.model, cfg.temperature)
    """

    def __init__(self, config_path: Path | None = None):
        self._path = config_path or _CONFIG_PATH
        self._agents: Dict[str, AgentConfig] = {}
        self._defaults: Dict[str, Any] = {}
        self._mini_tasks: Dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        """Parse agents.yaml and populate agent configs."""
        if not self._path.exists():
            logger.warning(f"agents.yaml not found at {self._path}, using defaults")
            return

        try:
            import yaml
        except ImportError:
            logger.warning("PyYAML not installed — agents.yaml will not be loaded. pip install pyyaml")
            return

        try:
            raw = yaml.safe_load(self._path.read_text(encoding="utf-8"))
        except Exception as e:
            logger.error(f"Failed to parse agents.yaml: {e}")
            return

        if not isinstance(raw, dict):
            logger.error("agents.yaml root must be a mapping")
            return

        self._defaults = raw.get("defaults", {})
        self._mini_tasks = raw.get("mini_tasks", {})

        agents_section = raw.get("agents", {})
        for key, agent_raw in agents_section.items():
            self._agents[key] = AgentConfig(
                key=key,
                display_name=agent_raw.get("display_name", key),
                role=agent_raw.get("role", ""),
                model=agent_raw.get("model", self._defaults.get("model", "gpt-4o")),
                temperature=float(agent_raw.get("temperature", self._defaults.get("temperature", 0.3))),
                max_tokens=int(agent_raw.get("max_tokens", self._defaults.get("max_tokens", 2000))),
                skills=agent_raw.get("skills", []),
                retry_max=int(agent_raw.get("retry_max", self._defaults.get("retry_max", 3))),
            )

        logger.info(f"AgentConfigLoader: {len(self._agents)} agents loaded from {self._path}")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get(self, agent_key: str) -> Optional[AgentConfig]:
        """Return config for an agent by its key (e.g. 'strategy_agent')."""
        return self._agents.get(agent_key)

    def get_all(self) -> Dict[str, AgentConfig]:
        """Return all agent configs."""
        return dict(self._agents)

    def get_default_model(self) -> str:
        return self._defaults.get("model", "gpt-4o")

    def get_default_temperature(self) -> float:
        return float(self._defaults.get("temperature", 0.3))

    def get_default_max_tokens(self) -> int:
        return int(self._defaults.get("max_tokens", 2000))

    def get_mini_model(self) -> str:
        """Model name for lightweight extraction tasks."""
        return self._mini_tasks.get("model", "gpt-4o-mini")

    def get_mini_tasks(self) -> List[str]:
        """Task names that should use the mini model."""
        return self._mini_tasks.get("tasks", [])

    def is_loaded(self) -> bool:
        return len(self._agents) > 0


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------
_loader: AgentConfigLoader | None = None


def get_agent_config_loader() -> AgentConfigLoader:
    """Return the lazily-initialised global AgentConfigLoader."""
    global _loader
    if _loader is None:
        _loader = AgentConfigLoader()
    return _loader
