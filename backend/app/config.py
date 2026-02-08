"""
Application configuration settings.
Loads API keys and model configuration from environment variables.
Validates required settings on initialization.
"""
import os
from pathlib import Path
from dotenv import load_dotenv
import logging

# Load environment variables — try root .env first, then backend/.env
_root_env = Path(__file__).resolve().parent.parent.parent / ".env"
_backend_env = Path(__file__).resolve().parent.parent / ".env"
if _root_env.exists():
    load_dotenv(_root_env)
elif _backend_env.exists():
    load_dotenv(_backend_env)
else:
    load_dotenv()  # fallback: search cwd

# Get environment (development, staging, production)
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

logger = logging.getLogger(__name__)


class Settings:
    """
    Application settings loaded from environment variables.

    Validates required settings based on environment:
    - Development: Relaxed validation, defaults allowed
    - Production: Strict validation
    - Vercel: SQLite in /tmp (ephemeral)
    """

    def __init__(self):
        """Initialize and validate settings."""
        self._validate_and_load()

    def _require_env(self, key: str, default: str = None) -> str:
        """
        Get required environment variable or use default in development.

        Args:
            key: Environment variable name
            default: Default value (only used in development)

        Returns:
            Environment variable value

        Raises:
            ValueError: If required variable missing in production
        """
        value = os.getenv(key, default)

        if not value:
            if ENVIRONMENT == "production":
                raise ValueError(
                    f"Missing required environment variable in production: {key}"
                )
            else:
                logger.warning(f"Environment variable {key} not set (using default: {default})")

        return value

    def _validate_and_load(self):
        """Load and validate all configuration settings."""

        # =====================================================================
        # LLM API Configuration (REQUIRED)
        # =====================================================================
        self.OPENAI_API_KEY: str = self._require_env(
            "OPENAI_API_KEY",
            os.getenv("API_KEY", "")  # Backward compatibility
        )

        if not self.OPENAI_API_KEY:
            if ENVIRONMENT == "production":
                raise ValueError(
                    "OPENAI_API_KEY is required. Get one at https://platform.openai.com/api-keys"
                )
            else:
                logger.warning(
                    "⚠️  OPENAI_API_KEY not set — server will start but analysis will fail. "
                    "Set it in .env or export OPENAI_API_KEY=sk-..."
                )

        self.OPENAI_MODEL: str = os.getenv(
            "OPENAI_MODEL",
            os.getenv("API_MODEL", "gpt-4o")
        )
        # Lighter / cheaper model for extraction & classification tasks
        self.OPENAI_MODEL_MINI: str = os.getenv(
            "OPENAI_MODEL_MINI", "gpt-4o-mini"
        )

        # =====================================================================
        # Web Research Configuration (OPTIONAL)
        # =====================================================================
        self.TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "")

        # =====================================================================
        # Vector Database Configuration (Qdrant) — OPTIONAL
        # Only used when ENABLE_RAG=true. Not required for core analysis.
        # All consulting knowledge is loaded from files in the repository.
        # =====================================================================
        self.QDRANT_CLOUD_URL: str = os.getenv("QDRANT_CLOUD_URL", "")
        self.QDRANT_API_KEY: str = os.getenv("QDRANT_API_KEY", "")
        self.QDRANT_HOST: str = os.getenv("QDRANT_HOST", "localhost")
        self.QDRANT_PORT: int = int(os.getenv("QDRANT_PORT", "6333"))
        self.QDRANT_COLLECTION_NAME: str = "pisqui_documents"
        self.EMBEDDING_MODEL: str = "text-embedding-3-small"
        self.EMBEDDING_DIMENSION: int = 1536
        self.CKB_COLLECTION_NAME: str = "pisqui_consulting_kb"
        self.COKB_COLLECTION_PREFIX: str = "pisqui_company_"
        self.COKB_RETENTION_DAYS: int = int(os.getenv("COKB_RETENTION_DAYS", "30"))

        # =====================================================================
        # Database (REQUIRED)
        # =====================================================================
        # On Vercel, the filesystem is read-only except /tmp.
        # Use /tmp/pisqui.db for SQLite when running on Vercel.
        _is_vercel = os.getenv("VERCEL", "") == "1"
        _default_db = (
            "sqlite+aiosqlite:////tmp/pisqui.db"
            if _is_vercel
            else "sqlite+aiosqlite:///./pisqui.db"
        )
        self.DATABASE_URL: str = self._require_env(
            "DATABASE_URL",
            _default_db
        )

        # =====================================================================
        # OCR Configuration (OPTIONAL)
        # =====================================================================
        self.TESSERACT_PATH: str = os.getenv("TESSERACT_PATH", "")
        self.TESSERACT_LANG: str = os.getenv("TESSERACT_LANG", "eng")

        # =====================================================================
        # Feature Flags
        # =====================================================================
        self.ENABLE_RAG: bool = os.getenv("ENABLE_RAG", "false").lower() == "true"
        self.ENABLE_WEB_RESEARCH: bool = os.getenv("ENABLE_WEB_RESEARCH", "true").lower() == "true"
        self.ENABLE_OCR: bool = os.getenv("ENABLE_OCR", "true").lower() == "true"

        # =====================================================================
        # Application Settings
        # =====================================================================
        self.ENVIRONMENT: str = ENVIRONMENT
        self.APP_NAME: str = "PISQUI - AI Consulting Platform"
        self.DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

        # =====================================================================
        # File Upload Configuration
        # =====================================================================
        self.MAX_UPLOAD_SIZE: int = int(os.getenv("MAX_UPLOAD_SIZE", "10485760"))
        self.ALLOWED_EXTENSIONS: list = ["pdf"]
        self.COMPANY_ALLOWED_EXTENSIONS: list = ["pdf", "csv", "xlsx", "txt"]

        # =====================================================================
        # RAG & Chunking Configuration
        # =====================================================================
        self.CHUNK_SIZE: int = 512
        self.CHUNK_OVERLAP: int = 50
        self.RAG_TOP_K: int = 10

        # =====================================================================
        # Research Configuration
        # =====================================================================
        self.USE_RESEARCH_V2: bool = os.getenv("USE_RESEARCH_V2", "false").lower() == "true"

        # Basic search settings
        self.MAX_SEARCH_QUERIES: int = int(os.getenv("MAX_SEARCH_QUERIES", "5"))
        self.MAX_SEARCH_RESULTS: int = int(os.getenv("MAX_SEARCH_RESULTS", "10"))
        self.MIN_SOURCE_CREDIBILITY: float = float(os.getenv("MIN_SOURCE_CREDIBILITY", "0.6"))

        # Search provider API keys
        self.SERPAPI_KEY: str = os.getenv("SERPAPI_KEY", "")

        # Research strategy settings
        self.DEFAULT_RESEARCH_DEPTH: str = os.getenv("DEFAULT_RESEARCH_DEPTH", "standard")
        self.RESEARCH_FRESHNESS_MARKET_ENTRY: int = int(os.getenv("RESEARCH_FRESHNESS_MARKET_ENTRY", "180"))
        self.RESEARCH_FRESHNESS_STRATEGIC: int = int(os.getenv("RESEARCH_FRESHNESS_STRATEGIC", "90"))
        self.RESEARCH_FRESHNESS_UNIT_ECON: int = int(os.getenv("RESEARCH_FRESHNESS_UNIT_ECON", "180"))

        # Advanced search settings
        self.SEARCH_TIMEOUT_TAVILY: int = int(os.getenv("SEARCH_TIMEOUT_TAVILY", "10"))
        self.SEARCH_TIMEOUT_OPENAI: int = int(os.getenv("SEARCH_TIMEOUT_OPENAI", "15"))
        self.SEARCH_TIMEOUT_SERPAPI: int = int(os.getenv("SEARCH_TIMEOUT_SERPAPI", "10"))
        self.MAX_QUERY_REFINEMENT_ATTEMPTS: int = int(os.getenv("MAX_QUERY_REFINEMENT_ATTEMPTS", "1"))
        self.ENABLE_SEMANTIC_SEARCH: bool = os.getenv("ENABLE_SEMANTIC_SEARCH", "false").lower() == "true"
        self.SEARCH_CACHE_TTL_HOURS: int = int(os.getenv("SEARCH_CACHE_TTL_HOURS", "24"))
        self.ENABLE_SEARCH_METRICS: bool = os.getenv("ENABLE_SEARCH_METRICS", "true").lower() == "true"

        # Cost controls
        self.MAX_COST_PER_ANALYSIS: float = float(os.getenv("MAX_COST_PER_ANALYSIS", "0.10"))
        self.MONTHLY_SEARCH_BUDGET_ALERT: float = float(os.getenv("MONTHLY_SEARCH_BUDGET_ALERT", "100.00"))
        self.DISABLE_RESEARCH_ON_BUDGET_EXCEEDED: bool = os.getenv("DISABLE_RESEARCH_ON_BUDGET_EXCEEDED", "false").lower() == "true"

        # =====================================================================
        # Validation & Confidence Configuration
        # =====================================================================
        self.MIN_CLAIM_CONFIDENCE: float = 0.3
        self.FLAG_CONFIDENCE_THRESHOLD: float = 0.5
        self.MAX_CLAIMS_TO_VALIDATE: int = 50

        # =====================================================================
        # CORS
        # =====================================================================
        self.FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:3000")

        # Log configuration summary
        logger.info(f"Configuration loaded for environment: {self.ENVIRONMENT}")
        logger.info(f"Database: {self.DATABASE_URL.split('@')[0]}@***")  # Hide credentials
        logger.info(f"RAG enabled: {self.ENABLE_RAG}")
        logger.info(f"Web research enabled: {self.ENABLE_WEB_RESEARCH}")


# ---------------------------------------------------------------------------
# Model routing
# ---------------------------------------------------------------------------
_MINI_TASKS = frozenset({
    "claim_extraction",     # Reviewer: extract verifiable claims
    "conflict_detection",   # Reviewer: find contradictions
    "gap_identification",   # Research: identify knowledge gaps
    "finding_extraction",   # Research: extract findings from search results
})


def get_model_for_task(task: str) -> str:
    """Return the appropriate model name for a given task.

    Lighter extraction / classification tasks use gpt-4o-mini to save cost
    and reduce latency. Reasoning-heavy tasks use the primary model.
    """
    if task in _MINI_TASKS:
        return settings.OPENAI_MODEL_MINI
    return settings.OPENAI_MODEL


# Create singleton settings instance
settings = Settings()
