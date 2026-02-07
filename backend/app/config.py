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
    - Production: Strict validation, PostgreSQL required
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
        # LLM API Configuration — Anthropic (PRIMARY)
        # =====================================================================
        self.ANTHROPIC_API_KEY: str = self._require_env(
            "ANTHROPIC_API_KEY", ""
        )

        if not self.ANTHROPIC_API_KEY:
            if ENVIRONMENT == "production":
                raise ValueError(
                    "ANTHROPIC_API_KEY is required. Get one at https://console.anthropic.com/settings/keys"
                )
            else:
                logger.warning(
                    "⚠️  ANTHROPIC_API_KEY not set — server will start but analysis will fail. "
                    "Set it in .env or export ANTHROPIC_API_KEY=sk-ant-..."
                )

        self.ANTHROPIC_MODEL: str = os.getenv(
            "ANTHROPIC_MODEL", "claude-sonnet-4-5-20241022"
        )
        # Lighter / cheaper model for extraction & classification tasks
        self.ANTHROPIC_MODEL_MINI: str = os.getenv(
            "ANTHROPIC_MODEL_MINI", "claude-haiku-4-5-20241022"
        )

        # =====================================================================
        # LLM API Configuration — OpenAI (kept for embeddings / backward compat)
        # =====================================================================
        self.OPENAI_API_KEY: str = self._require_env(
            "OPENAI_API_KEY",
            os.getenv("API_KEY", "")  # Backward compatibility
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
        # Vector Database Configuration (Qdrant)
        # =====================================================================
        # Support both cloud (production) and local (development)
        self.QDRANT_CLOUD_URL: str = os.getenv("QDRANT_CLOUD_URL", "")
        self.QDRANT_API_KEY: str = os.getenv("QDRANT_API_KEY", "")

        # Local Qdrant settings (fallback for development)
        self.QDRANT_HOST: str = os.getenv("QDRANT_HOST", "localhost")
        self.QDRANT_PORT: int = int(os.getenv("QDRANT_PORT", "6333"))
        self.QDRANT_COLLECTION_NAME: str = "pisqui_documents"

        # Embedding Configuration
        self.EMBEDDING_MODEL: str = "text-embedding-3-small"
        self.EMBEDDING_DIMENSION: int = 1536

        # Dual Knowledge Base Configuration
        self.CKB_COLLECTION_NAME: str = "pisqui_consulting_kb"
        self.COKB_COLLECTION_PREFIX: str = "pisqui_company_"  # + analysis_id
        self.COKB_RETENTION_DAYS: int = int(os.getenv("COKB_RETENTION_DAYS", "30"))

        # =====================================================================
        # Database (REQUIRED, with production validation)
        # =====================================================================
        self.DATABASE_URL: str = self._require_env(
            "DATABASE_URL",
            "sqlite+aiosqlite:///./pisqui.db"
        )

        # Production validation: PostgreSQL required
        if ENVIRONMENT == "production" and "sqlite" in self.DATABASE_URL.lower():
            raise ValueError(
                "Production requires PostgreSQL, not SQLite. "
                "Get a free PostgreSQL database at https://console.neon.tech"
            )

        # =====================================================================
        # OCR Configuration (OPTIONAL)
        # =====================================================================
        self.TESSERACT_PATH: str = os.getenv("TESSERACT_PATH", "")
        self.TESSERACT_LANG: str = os.getenv("TESSERACT_LANG", "eng")

        # =====================================================================
        # Feature Flags
        # =====================================================================
        self.ENABLE_RAG: bool = os.getenv("ENABLE_RAG", "true").lower() == "true"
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
        self.MAX_SEARCH_QUERIES: int = 5
        self.MAX_SEARCH_RESULTS: int = 10
        self.MIN_SOURCE_CREDIBILITY: float = 0.6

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
    """Return the appropriate Anthropic model name for a given task.

    Lighter extraction / classification tasks use claude-haiku to save cost
    and reduce latency. Reasoning-heavy tasks use the primary model.
    """
    if task in _MINI_TASKS:
        return settings.ANTHROPIC_MODEL_MINI
    return settings.ANTHROPIC_MODEL


# Create singleton settings instance
settings = Settings()
