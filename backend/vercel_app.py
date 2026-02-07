"""
Vercel entry point for FastAPI application.

Vercel's Python runtime looks for an 'app' or 'application' variable
in the file specified in vercel.json.
"""
from app.main import app

# Vercel expects one of these variable names
application = app
