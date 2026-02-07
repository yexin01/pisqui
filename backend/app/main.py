"""
PISQUI - Multi-Agent Strategic Decision Platform

Main FastAPI application entry point.
A deterministic multi-agent analysis platform for SME strategic decisions.

This is NOT a chatbot - it's a productized consulting workflow.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.api.analysis import api_router, analysis_router
from app.api.assistant import router as assistant_router
from app.api.documents import router as documents_router
from app.api.consulting_kb import router as consulting_kb_router
from app.api.datasets import router as datasets_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager."""
    # Startup: Initialize database
    await init_db()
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

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "https://pisqui.vercel.app",
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    return {
        "status": "healthy",
        "database": "connected",
        "agents": {
            "strategy": "ready",
            "finance": "ready",
            "gtm": "ready",
            "moderator": "ready"
        }
    }
