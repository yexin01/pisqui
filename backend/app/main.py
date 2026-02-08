"""
PISQUI - Multi-Agent Strategic Decision Platform

Main FastAPI application entry point.
A deterministic multi-agent analysis platform for SME strategic decisions.

This is NOT a chatbot - it's a productized consulting workflow.
"""
import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.api.analysis import api_router, analysis_router
from app.api.assistant import router as assistant_router
from app.api.documents import router as documents_router
from app.api.consulting_kb import router as consulting_kb_router
from app.api.datasets import router as datasets_router

logger = logging.getLogger(__name__)

# Track whether the database has been initialised (for Vercel fallback)
_db_initialised = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager."""
    global _db_initialised
    # Startup: Initialize database
    await init_db()
    _db_initialised = True
    yield
    # Shutdown: Cleanup if needed
    pass


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="""
    PISQUI - Multi-Agent Strategic Decision Platform for SMEs
    
    A deterministic multi-agent system that delivers structured, 
    decision-grade reports for strategic business decisions.
    
    Features:
    - 6 specialized analysis types (Strategic, GTM, Pricing, Cash, Acquisition, Market Entry)
    - 4-agent pipeline (Strategy, Finance, GTM, Moderator)
    - Structured report with all required sections
    - PDF export capability
    - Read-only AI assistant for report clarification
    
    This is a productized consulting workflow, not a chatbot.
    """,
    version="2.0.0",
    lifespan=lifespan
)

# Configure CORS — allow the actual Vercel deployment URL and all preview URLs
_allowed_origins = [
    settings.FRONTEND_URL,
    "https://pisqui.vercel.app",
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
]
# Also allow any Vercel preview deployments
if os.getenv("VERCEL_URL"):
    _allowed_origins.append(f"https://{os.getenv('VERCEL_URL')}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Vercel fallback: ensure DB is initialised even if lifespan doesn't fire
# ---------------------------------------------------------------------------
@app.middleware("http")
async def ensure_db_initialised(request: Request, call_next):
    """Lazy DB init for serverless environments where lifespan may be skipped."""
    global _db_initialised
    if not _db_initialised:
        try:
            await init_db()
            _db_initialised = True
            logger.info("Database initialised via middleware fallback")
        except Exception as e:
            logger.error("Database init failed: %s", e)
    return await call_next(request)

# Include routers
# API routes (/api/*) - for frontend compatibility
app.include_router(api_router)

# Analysis routes (/analysis/*) - as per specification
app.include_router(analysis_router)

# Document upload routes
app.include_router(documents_router)

# Assistant routes
app.include_router(assistant_router)

# Consulting Knowledge Base admin routes
app.include_router(consulting_kb_router)

# Company dataset routes
app.include_router(datasets_router)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "operational",
        "service": settings.APP_NAME,
        "version": "2.0.0"
    }


@app.get("/health")
async def health_check():
    """Detailed health check."""
    from pathlib import Path

    # Check if analysis spec & prompt files are reachable
    backend_root = Path(__file__).resolve().parent.parent
    specs_dir = backend_root / "analyses_specs"
    prompts_dir = backend_root / "app" / "agents" / "prompts"

    return {
        "status": "healthy",
        "database": "connected",
        "vercel": os.getenv("VERCEL", "0") == "1",
        "backend_root": str(backend_root),
        "specs_dir_exists": specs_dir.is_dir(),
        "specs_found": sorted(d.name for d in specs_dir.iterdir() if d.is_dir()) if specs_dir.is_dir() else [],
        "prompts_dir_exists": prompts_dir.is_dir(),
        "prompts_found": sorted(d.name for d in prompts_dir.iterdir() if d.is_dir()) if prompts_dir.is_dir() else [],
        "agents": {
            "strategy": "ready",
            "finance": "ready",
            "gtm": "ready",
            "moderator": "ready"
        }
    }
