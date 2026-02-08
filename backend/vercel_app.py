"""
Vercel entry point for FastAPI application.

Vercel's Python runtime looks for an 'app' or 'application' variable
in the file specified in vercel.json.

Database: Uses SQLite in /tmp on Vercel (ephemeral storage).
No external database service required.
"""
import os

# Ensure Vercel env is detected for config (Vercel sets VERCEL=1 automatically)
# Set a sensible DATABASE_URL default for Vercel if not explicitly configured
if os.getenv("VERCEL") == "1" and not os.getenv("DATABASE_URL"):
    os.environ["DATABASE_URL"] = "sqlite+aiosqlite:////tmp/pisqui.db"

from app.main import app

# Vercel expects one of these variable names
application = app
