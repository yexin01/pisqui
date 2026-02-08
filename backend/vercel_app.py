"""
Vercel entry point for FastAPI application.

Vercel's Python runtime looks for an 'app' or 'application' variable
in the file specified in vercel.json.

Database: Uses SQLite in /tmp on Vercel (ephemeral storage).
No external database service required.
"""
import os
import sys
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Vercel-specific environment setup (BEFORE any app imports)
# ---------------------------------------------------------------------------
_is_vercel = os.getenv("VERCEL") == "1"

if _is_vercel:
    # 1. SQLite in /tmp (Vercel filesystem is read-only except /tmp)
    if not os.getenv("DATABASE_URL"):
        os.environ["DATABASE_URL"] = "sqlite+aiosqlite:////tmp/pisqui.db"

    # 2. NLTK data directory — must be writable
    os.environ.setdefault("NLTK_DATA", "/tmp/nltk_data")

    # 3. Ensure the backend directory is on the Python path so that
    #    file-relative path resolution works for specs/prompts/knowledge.
    _backend_dir = os.path.dirname(os.path.abspath(__file__))
    if _backend_dir not in sys.path:
        sys.path.insert(0, _backend_dir)

    logger.info("Vercel environment configured — DB: /tmp, NLTK: /tmp/nltk_data")


# ---------------------------------------------------------------------------
# Import the FastAPI application
# ---------------------------------------------------------------------------
try:
    from app.main import app
except Exception as exc:
    # If the real app fails to load, serve a minimal diagnostic app so
    # Vercel returns useful JSON instead of a generic 500 page.
    logger.exception("Failed to import app.main: %s", exc)
    from fastapi import FastAPI
    app = FastAPI()

    @app.get("/{path:path}")
    async def _fallback(path: str):
        return {
            "error": "Backend failed to start",
            "detail": str(exc),
            "hint": "Check Vercel function logs for the full traceback.",
        }


# Vercel expects one of these variable names
application = app
