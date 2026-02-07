# PISQUI - Technical Review & Deployment Strategy

**Generated:** 2026-02-06
**System Version:** 2.0.0 (Enhanced Multi-Agent Pipeline)

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Technical Review & Issues](#technical-review--issues)
3. [Architecture Analysis](#architecture-analysis)
4. [Database Recommendation for Vercel](#database-recommendation-for-vercel)
5. [Vercel Deployment Guide](#vercel-deployment-guide)
6. [Integration Strategy](#integration-strategy)
7. [Security & Secrets Management](#security--secrets-management)
8. [Local vs Production Configuration](#local-vs-production-configuration)
9. [Docker Integration Plan](#docker-integration-plan)
10. [Post-Deployment Checklist](#post-deployment-checklist)

---

## Executive Summary

### Current State

PISQUI is a **production-grade multi-agent AI consulting platform** with:

✅ **Core Functionality**
- 6 specialized analysis types (Strategic Assessment, GTM, Pricing, Cash Runway, Acquisition/Retention, Market Entry)
- 6-agent pipeline: Strategy, Finance, GTM, Moderator, Research, Reviewer
- 3-phase deterministic orchestration (Data Collection → Core Analysis → Validation & Synthesis)
- PDF processing with OCR
- RAG with Qdrant vector database
- Web research with Tavily AI
- Citation tracking and hallucination detection
- Comprehensive report generation

✅ **Tech Stack**
- **Backend:** FastAPI (Python 3.11+), async/await architecture
- **Frontend:** React 18.2 + Vite
- **Database:** SQLite (demo/dev), ready for PostgreSQL
- **Vector DB:** Qdrant (containerized)
- **AI:** OpenAI GPT-4o + embeddings

### Deployment Readiness

**Overall Grade: B+ (Ready with recommended improvements)**

| Category | Status | Priority Fixes |
|----------|--------|----------------|
| Code Quality | ✅ Good | Minor refactoring |
| Architecture | ✅ Solid | Add error boundaries |
| Security | ⚠️ Needs Work | Environment variables, API keys |
| Scalability | ⚠️ Limited | Database migration, connection pooling |
| Documentation | ✅ Excellent | Add API docs |
| Testing | ⚠️ Partial | Add integration tests |

---

## Technical Review & Issues

### 🔴 CRITICAL ISSUES (Must Fix Before Production)

#### 1. **Database: SQLite Not Production-Ready**

**Current Code:** `backend/app/config.py:54`
```python
DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./pisqui.db")
```

**Issue:**
- SQLite file-based database doesn't scale for concurrent users
- No multi-process support (Vercel uses serverless functions)
- File persistence issues in Vercel's ephemeral filesystem

**Impact:** **HIGH** - Application will fail under concurrent load

**Fix:**
Migrate to PostgreSQL (see [Database Recommendation](#database-recommendation-for-vercel))

---

#### 2. **Missing Database Connection Pooling**

**Current Code:** `backend/app/database.py:11-15`
```python
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True
)
```

**Issue:**
- No `pool_size` or `max_overflow` configuration
- Default pool (5 connections) insufficient for serverless
- No connection timeout handling

**Impact:** **HIGH** - Connection exhaustion under load

**Fix:**
```python
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
    pool_size=20,  # Adjust based on expected load
    max_overflow=10,
    pool_pre_ping=True,  # Verify connections before use
    pool_recycle=3600  # Recycle connections every hour
)
```

---

#### 3. **Hardcoded API Keys in Test Files**

**Location:** `backend/test_phase1.py:22-23`
```python
os.environ["OPENAI_API_KEY"] = "test-key"
os.environ["TAVILY_API_KEY"] = "test-key"
```

**Issue:**
- Test files contain API key references (even if placeholder)
- Risk of accidental commit with real keys

**Impact:** **HIGH** - Security risk

**Fix:**
- Remove all API key references from test files
- Use pytest fixtures with `python-dotenv`
- Add `.env.test` to `.gitignore`

---

#### 4. **No Rate Limiting on External APIs**

**Location:** Multiple service files
- `backend/app/services/research_service.py` (Tavily API)
- `backend/app/agents/*.py` (OpenAI API)

**Issue:**
- No rate limiting on OpenAI API calls (can exhaust quota)
- No retry logic with exponential backoff
- No circuit breaker pattern

**Impact:** **HIGH** - API quota exhaustion, cascading failures

**Fix:**
Implement rate limiting and retry logic:
```python
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10)
)
async def call_openai_with_retry(self, ...):
    try:
        response = await self.client.chat.completions.create(...)
        return response
    except openai.RateLimitError:
        await asyncio.sleep(60)  # Wait on rate limit
        raise
```

---

#### 5. **Missing Input Validation & Sanitization**

**Location:** `backend/app/api/documents.py:66-73`
```python
content = await file.read()

# Check file size
if len(content) > settings.MAX_UPLOAD_SIZE:
    raise HTTPException(...)
```

**Issue:**
- No file type validation beyond extension check
- No malware scanning
- No size validation before reading entire file
- No content type verification

**Impact:** **HIGH** - Security vulnerability (malicious file upload)

**Fix:**
```python
# Validate BEFORE reading full content
if file.content_type != "application/pdf":
    raise HTTPException(400, "Only PDF files allowed")

# Stream large files instead of loading into memory
content = bytearray()
chunk_size = 8192
total_size = 0

while chunk := await file.read(chunk_size):
    total_size += len(chunk)
    if total_size > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(400, "File too large")
    content.extend(chunk)
```

---

### 🟡 RECOMMENDED IMPROVEMENTS (Should Fix Soon)

#### 6. **No Background Task Support**

**Current Code:** `backend/app/api/analysis.py:72-116`
```python
@analysis_router.post("/run", response_model=AnalysisResponse)
async def run_analysis(...):
    # Analysis runs synchronously - user waits 30-90 seconds
    analysis_id = await analysis_service.run_analysis(...)
    return AnalysisResponse(analysis_id=analysis_id, status="completed")
```

**Issue:**
- Synchronous processing blocks API request for 30-90 seconds
- Poor UX for long-running analyses
- Vercel serverless functions have 60-second timeout

**Impact:** **MEDIUM** - Timeout failures, poor UX

**Fix:**
Implement background tasks with Celery or FastAPI BackgroundTasks:
```python
from fastapi import BackgroundTasks

@analysis_router.post("/run", response_model=AnalysisResponse)
async def run_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    analysis_id = str(uuid.uuid4())

    # Create analysis record with "processing" status
    analysis = Analysis(
        id=analysis_id,
        status="processing",
        ...
    )
    db.add(analysis)
    await db.commit()

    # Queue background task
    background_tasks.add_task(
        run_analysis_background,
        analysis_id,
        request.analysis_type,
        request.inputs,
        request.use_rag,
        request.conduct_research
    )

    return AnalysisResponse(
        analysis_id=analysis_id,
        status="processing",
        message="Analysis started. Check status at /analysis/{id}"
    )
```

---

#### 7. **Missing Error Handling in Orchestrator**

**Location:** `backend/app/agents/orchestrator.py:84-212`

**Issue:**
- No try/catch blocks around agent execution
- Single agent failure crashes entire pipeline
- No partial result recovery

**Impact:** **MEDIUM** - Poor error handling, no fault tolerance

**Fix:**
```python
async def run_analysis(...) -> ReportContent:
    try:
        # PHASE 1: Data Collection
        try:
            rag_context = await self._retrieve_rag_context(...)
        except Exception as e:
            logger.error(f"RAG retrieval failed: {e}")
            rag_context = []  # Continue without RAG

        try:
            research_output = await self.research_agent.analyze(...)
        except Exception as e:
            logger.error(f"Research failed: {e}")
            research_output = None  # Continue without research

        # PHASE 2: Core Analysis
        agent_outputs = []
        for agent, name in [
            (self.strategy_agent, "Strategy"),
            (self.finance_agent, "Finance"),
            (self.gtm_agent, "GTM")
        ]:
            try:
                output = await agent.analyze(...)
                agent_outputs.append(output)
            except Exception as e:
                logger.error(f"{name} agent failed: {e}")
                # Create placeholder output with error flag
                agent_outputs.append(self._create_error_output(name, str(e)))

        if len(agent_outputs) == 0:
            raise ValueError("All agents failed - cannot generate report")

        # Continue with validation and synthesis...

    except Exception as e:
        logger.error(f"Analysis pipeline failed: {e}", exc_info=True)
        # Return error report
        return self._create_error_report(analysis_type, inputs, str(e))
```

---

#### 8. **No Logging Infrastructure**

**Issue:**
- Basic Python logging configured in code
- No structured logging (JSON logs)
- No centralized log aggregation
- No performance metrics

**Impact:** **MEDIUM** - Difficult to debug production issues

**Fix:**
Add structured logging with `structlog`:
```python
import structlog

logger = structlog.get_logger()

# Usage
logger.info(
    "analysis_started",
    analysis_id=analysis_id,
    analysis_type=analysis_type,
    rag_enabled=use_rag,
    research_enabled=conduct_research
)

logger.error(
    "agent_failed",
    agent="strategy",
    error=str(e),
    analysis_id=analysis_id,
    exc_info=True
)
```

---

#### 9. **Missing Health Check Endpoints**

**Current:** `backend/main.py:91-103`
```python
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "database": "connected",  # Not actually checked!
        ...
    }
```

**Issue:**
- Health check doesn't verify database connectivity
- No check for external services (Qdrant, OpenAI, Tavily)
- No readiness vs liveness distinction

**Impact:** **MEDIUM** - Cannot detect degraded state

**Fix:**
```python
@app.get("/health/live")
async def liveness():
    """Liveness check - is the app running?"""
    return {"status": "alive"}

@app.get("/health/ready")
async def readiness(db: AsyncSession = Depends(get_db)):
    """Readiness check - can we serve traffic?"""
    checks = {
        "database": False,
        "qdrant": False,
        "openai": False
    }

    # Check database
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        pass

    # Check Qdrant
    try:
        await rag_service.client.get_collections()
        checks["qdrant"] = True
    except Exception:
        pass

    # Check OpenAI (simple)
    checks["openai"] = bool(settings.OPENAI_API_KEY)

    all_healthy = all(checks.values())
    status_code = 200 if all_healthy else 503

    return JSONResponse(
        status_code=status_code,
        content={"status": "ready" if all_healthy else "not_ready", "checks": checks}
    )
```

---

#### 10. **Qdrant Vector DB Not Production-Ready**

**Location:** `docker-compose.yml:25-32`
```yaml
qdrant:
  image: qdrant/qdrant:v1.7.3
  ports:
    - "6333:6333"
  volumes:
    - qdrant-data:/qdrant/storage
```

**Issue:**
- Local Docker container not suitable for Vercel
- No managed Qdrant Cloud configuration
- No connection error handling

**Impact:** **MEDIUM** - RAG features won't work in production

**Fix:**
Migrate to Qdrant Cloud:
```python
# backend/app/services/rag_service.py
from qdrant_client import AsyncQdrantClient

# Production configuration
if settings.QDRANT_CLOUD_URL:
    self.client = AsyncQdrantClient(
        url=settings.QDRANT_CLOUD_URL,
        api_key=settings.QDRANT_API_KEY,
        timeout=30
    )
else:
    # Local development fallback
    self.client = AsyncQdrantClient(
        host=settings.QDRANT_HOST,
        port=settings.QDRANT_PORT
    )
```

---

### 🟢 OPTIONAL IMPROVEMENTS (Nice to Have)

#### 11. **No Caching Layer**

**Impact:** **LOW** - Performance optimization

**Fix:**
Add Redis for caching:
- Cache RAG embeddings (reduce OpenAI API calls)
- Cache research results (same queries)
- Cache analysis type schemas

#### 12. **No Monitoring/Observability**

**Impact:** **LOW** - Operational visibility

**Fix:**
Add Sentry for error tracking:
```python
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration

sentry_sdk.init(
    dsn=settings.SENTRY_DSN,
    integrations=[FastApiIntegration()],
    traces_sample_rate=0.1,
    environment=settings.ENVIRONMENT
)
```

#### 13. **No API Documentation**

**Impact:** **LOW** - Developer experience

**Fix:**
FastAPI auto-generates docs at `/docs`, but enhance with:
```python
@app.post("/analysis/run",
    response_model=AnalysisResponse,
    summary="Run a new analysis",
    description="Executes the 3-phase multi-agent pipeline...",
    responses={
        200: {"description": "Analysis completed successfully"},
        400: {"description": "Invalid inputs"},
        500: {"description": "Analysis failed"}
    }
)
```

---

## Architecture Analysis

### Component Responsibilities

#### ✅ **Well-Defined Components**

| Component | Responsibility | Status |
|-----------|---------------|--------|
| **Orchestrator** | 3-phase pipeline coordination | ✅ Clear |
| **Agents** | Domain-specific analysis | ✅ Clear |
| **Services** | External integrations (PDF, RAG, Research) | ✅ Clear |
| **API Layer** | HTTP interface, validation | ✅ Clear |
| **Models** | Database schema | ✅ Clear |
| **Schemas** | API validation | ✅ Clear |

#### ⚠️ **Boundary Issues**

1. **CitationService**
   - Currently used by Moderator only
   - Should be injected into all agents for claim tracking
   - **Fix:** Pass citation_tracker to all agents, not just Moderator

2. **ValidationService**
   - Used by ReviewerAgent, but not accessible to other agents
   - Could be used for self-validation in all agents
   - **Fix:** Make ValidationService a shared dependency

---

### Data Flow

```
[User Input/PDF]
     ↓
[Document Upload API] → [PDFProcessor] → [RAGService] → [Qdrant]
     ↓
[Analysis API]
     ↓
[AnalysisService] → [Orchestrator]
     ↓
[PHASE 1: Data Collection]
├─ [Moderator.frame_problem()]
├─ [RAGService.retrieve()] ← [Qdrant]
└─ [ResearchAgent.analyze()] → [ResearchService] → [Tavily API]
     ↓
[PHASE 2: Core Analysis (Parallel)]
├─ [StrategyAgent.analyze()] → [OpenAI API]
├─ [FinanceAgent.analyze()] → [OpenAI API]
└─ [GTMAgent.analyze()] → [OpenAI API]
     ↓
[PHASE 3: Validation & Synthesis]
├─ [ReviewerAgent.review()] → [ValidationService] → [OpenAI API]
└─ [Moderator.synthesize()] → [CitationService] → [OpenAI API]
     ↓
[ReportContent] → [AnalysisService.persist()] → [PostgreSQL]
     ↓
[API Response]
```

**Key Observations:**
- ✅ Clear separation of concerns
- ✅ Deterministic flow (no loops)
- ⚠️ No retry logic for external API calls
- ⚠️ No timeout handling for long operations
- ⚠️ No partial result recovery

---

### Scalability Bottlenecks

| Bottleneck | Current Limit | Fix |
|------------|---------------|-----|
| **SQLite** | 1 concurrent write | Migrate to PostgreSQL |
| **Synchronous Analysis** | 60-sec timeout | Background tasks |
| **No Connection Pooling** | 5 connections | Configure pool size |
| **Single OpenAI Key** | 90K tokens/min | Implement key rotation |
| **No Caching** | Every request hits APIs | Add Redis cache |
| **Qdrant Local** | Single instance | Migrate to Qdrant Cloud |

**Expected Capacity:**
- **Current:** ~10 concurrent users, 100 analyses/day
- **With Fixes:** ~100 concurrent users, 10K analyses/day

---

## Database Recommendation for Vercel

### Recommended: **Neon PostgreSQL** (Best for Vercel)

**Why Neon?**
1. ✅ **Serverless** - Perfect for Vercel's serverless functions
2. ✅ **Built-in Connection Pooling** - Handles 1000s of connections
3. ✅ **Generous Free Tier** - 3GB storage, 512MB RAM
4. ✅ **PostgreSQL-Compatible** - Drop-in replacement
5. ✅ **Fast Cold Starts** - Auto-wakes from sleep in <100ms
6. ✅ **Branching** - Database branches for preview deployments

**Pricing:**
- **Free Tier:** 0.5 vCPU, 3GB storage, 3 projects → **Sufficient for MVP/demo**
- **Launch Plan:** $19/month, 1 vCPU, 10GB storage → **Production-ready**

**Setup Time:** ~5 minutes

---

### Alternative Options

#### Option 2: **Supabase PostgreSQL**
- **Pros:** Free tier, includes auth/storage, real-time subscriptions
- **Cons:** More features = more complexity, slower than Neon
- **Best For:** If you need auth/storage in future

#### Option 3: **PlanetScale (MySQL)**
- **Pros:** Excellent scaling, database branching
- **Cons:** MySQL not PostgreSQL (requires migration), no free tier
- **Best For:** If you need horizontal scaling

#### Option 4: **Vercel Postgres** (powered by Neon)
- **Pros:** Native Vercel integration, zero config
- **Cons:** More expensive than direct Neon ($20/month vs $19)
- **Best For:** If you want everything in Vercel dashboard

---

### Migration from SQLite to PostgreSQL

**Step 1: Export Data from SQLite**
```bash
# Install dependencies
pip install sqlite-dump

# Export schema and data
sqlite3 pisqui.db .schema > schema.sql
sqlite3 pisqui.db .dump > data.sql
```

**Step 2: Convert to PostgreSQL**
```bash
# Install pgloader
brew install pgloader  # macOS
apt-get install pgloader  # Linux

# Run migration
pgloader pisqui.db postgresql://user:pass@host/dbname
```

**Step 3: Update Connection String**
```python
# .env.production
DATABASE_URL=postgresql+asyncpg://user:pass@ep-xxx-xxx.us-east-1.neon.tech/pisqui?sslmode=require
```

**Step 4: Test Locally**
```bash
# Create local Postgres (optional)
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=test postgres:15

# Update .env.local
DATABASE_URL=postgresql+asyncpg://postgres:test@localhost:5432/pisqui

# Run app
uvicorn app.main:app --reload
```

---

## Vercel Deployment Guide

### Prerequisites

1. ✅ Vercel account (free tier sufficient for testing)
2. ✅ GitHub repository with PISQUI code
3. ✅ OpenAI API key ($20+ credit recommended)
4. ✅ Neon PostgreSQL account (free tier)
5. ✅ Qdrant Cloud account (free tier)
6. ⚠️ Tavily API key (optional, $5/1000 searches)

---

### Step 1: Prepare Backend for Vercel

**1.1 Create `vercel.json` in project root:**

```json
{
  "version": 2,
  "builds": [
    {
      "src": "backend/app/main.py",
      "use": "@vercel/python"
    },
    {
      "src": "frontend/package.json",
      "use": "@vercel/static-build",
      "config": {
        "distDir": "dist"
      }
    }
  ],
  "routes": [
    {
      "src": "/api/(.*)",
      "dest": "backend/app/main.py"
    },
    {
      "src": "/analysis/(.*)",
      "dest": "backend/app/main.py"
    },
    {
      "src": "/(.*)",
      "dest": "frontend/$1"
    }
  ],
  "env": {
    "PYTHON_VERSION": "3.11"
  }
}
```

**1.2 Create `requirements.txt` in `backend/`:**

Already exists, but verify:
```bash
cd backend
cat requirements.txt  # Should include all dependencies
```

**1.3 Add `backend/vercel_app.py` (ASGI entry point):**

```python
"""
Vercel entry point for FastAPI app.
"""
from app.main import app

# Vercel expects 'app' or 'application' variable
application = app
```

---

### Step 2: Set Up Database (Neon)

**2.1 Create Neon Project:**
```bash
# Go to https://console.neon.tech
# Click "New Project"
# Name: pisqui-production
# Region: US East (closest to Vercel)
# Compute: 0.5 vCPU (Free tier)
```

**2.2 Get Connection String:**
```
postgresql://user:password@ep-xxx-xxx.us-east-1.neon.tech/pisqui?sslmode=require
```

**2.3 Create Tables:**
```bash
# Install dependencies
pip install asyncpg sqlalchemy[asyncio]

# Run migration
python -c "
import asyncio
from app.database import init_db
asyncio.run(init_db())
"
```

Or use Alembic for proper migrations:
```bash
# Install Alembic
pip install alembic

# Initialize
alembic init alembic

# Create migration
alembic revision --autogenerate -m "initial"

# Apply to Neon
DATABASE_URL="postgresql://..." alembic upgrade head
```

---

### Step 3: Set Up Vector Database (Qdrant Cloud)

**3.1 Create Qdrant Cluster:**
```bash
# Go to https://cloud.qdrant.io
# Create account (free)
# Create cluster
#   - Name: pisqui-vectors
#   - Region: us-east (same as Neon)
#   - Plan: Free (1GB)
```

**3.2 Get API Credentials:**
```
URL: https://xxx-xxx-xxx.us-east-1.aws.cloud.qdrant.io
API Key: xxx-xxx-xxx-xxx
```

**3.3 Update Code:**
```python
# backend/app/services/rag_service.py

# Add at top
import os

# In __init__
if os.getenv("QDRANT_CLOUD_URL"):
    # Production: Use Qdrant Cloud
    self.client = AsyncQdrantClient(
        url=os.getenv("QDRANT_CLOUD_URL"),
        api_key=os.getenv("QDRANT_API_KEY"),
        timeout=30,
        https=True
    )
else:
    # Development: Use local Docker
    self.client = AsyncQdrantClient(
        host=settings.QDRANT_HOST,
        port=settings.QDRANT_PORT
    )
```

---

### Step 4: Configure Environment Variables

**4.1 In Vercel Dashboard:**
```bash
# Go to Project Settings → Environment Variables

# Add production variables:

## Database
DATABASE_URL = postgresql://user:pass@ep-xxx.us-east-1.neon.tech/pisqui?sslmode=require

## OpenAI
OPENAI_API_KEY = sk-proj-xxx

## Qdrant
QDRANT_CLOUD_URL = https://xxx.us-east-1.aws.cloud.qdrant.io
QDRANT_API_KEY = xxx-xxx-xxx

## Tavily (optional)
TAVILY_API_KEY = tvly-xxx

## Feature Flags
ENABLE_RAG = true
ENABLE_WEB_RESEARCH = true
ENABLE_OCR = true

## Application
DEBUG = false
FRONTEND_URL = https://your-app.vercel.app

## Limits
MAX_UPLOAD_SIZE = 10485760
MAX_SEARCH_QUERIES = 5
```

---

### Step 5: Deploy to Vercel

**5.1 Connect GitHub Repository:**
```bash
# In Vercel dashboard:
# 1. Click "Add New Project"
# 2. Import from GitHub
# 3. Select your pisqui repository
# 4. Configure build settings:
#    - Framework Preset: Other
#    - Root Directory: ./
#    - Build Command: (leave empty, vercel.json handles it)
#    - Output Directory: (leave empty)
```

**5.2 Deploy:**
```bash
# Vercel will automatically:
# 1. Build backend (Python)
# 2. Build frontend (npm run build)
# 3. Deploy to edge network

# Or use CLI:
npm install -g vercel
vercel login
cd /Users/xinye/git/pisqui
vercel --prod
```

**5.3 Verify Deployment:**
```bash
# Test health endpoint
curl https://your-app.vercel.app/health

# Expected response:
{
  "status": "healthy",
  "database": "connected",
  "agents": {
    "strategy": "ready",
    "finance": "ready",
    "gtm": "ready",
    "moderator": "ready"
  }
}
```

---

### Step 6: Frontend Configuration

**6.1 Update API Base URL:**

```javascript
// frontend/src/services/api.js

const API_BASE_URL = process.env.NODE_ENV === 'production'
  ? 'https://your-app.vercel.app'
  : 'http://localhost:8000';

export default API_BASE_URL;
```

**6.2 Build Frontend:**
```bash
cd frontend
npm install
npm run build

# Verify dist/ folder created
ls dist/
```

---

### Step 7: Test Production Deployment

**7.1 End-to-End Test:**
```bash
# 1. Upload a PDF
curl -X POST https://your-app.vercel.app/api/documents/upload \
  -F "file=@test.pdf" \
  -F "analysis_type=strategic_assessment" \
  -F "auto_embed=true"

# 2. Run analysis
curl -X POST https://your-app.vercel.app/analysis/run \
  -H "Content-Type: application/json" \
  -d '{
    "analysis_type": "strategic_assessment",
    "inputs": {
      "company_name": "Test Corp",
      "industry": "Technology",
      ...
    },
    "use_rag": true,
    "conduct_research": true
  }'

# 3. Get report
curl https://your-app.vercel.app/analysis/{analysis_id}/report
```

**7.2 Monitor Logs:**
```bash
# In Vercel dashboard:
# Deployments → Latest → Runtime Logs

# Look for:
✅ "Analysis pipeline complete"
✅ "Database connected"
❌ Any errors or warnings
```

---

## Integration Strategy

### Backend ↔ Database ↔ AI Services

```
┌─────────────────────────────────────────────────────────────┐
│                      Vercel Edge Network                     │
│  ┌────────────────┐          ┌─────────────────────────┐   │
│  │   Frontend     │◄────────►│   Backend (FastAPI)     │   │
│  │   (React SPA)  │  HTTPS   │   (Python Serverless)   │   │
│  └────────────────┘          └───────────┬─────────────┘   │
└────────────────────────────────────────────┼─────────────────┘
                                             │
                    ┌────────────────────────┼────────────────────────┐
                    │                        │                        │
                    ▼                        ▼                        ▼
           ┌────────────────┐      ┌─────────────────┐      ┌────────────────┐
           │  Neon Postgres │      │  Qdrant Cloud   │      │  OpenAI API    │
           │  (Database)    │      │  (Vector DB)    │      │  (LLM)         │
           │                │      │                 │      │                │
           │  - Analyses    │      │  - Embeddings   │      │  - GPT-4o      │
           │  - Documents   │      │  - RAG Context  │      │  - Embeddings  │
           │  - Citations   │      │                 │      │                │
           └────────────────┘      └─────────────────┘      └────────────────┘
                    │                        │                        │
                    └────────────────────────┴────────────────────────┘
                                             │
                                             ▼
                                    ┌─────────────────┐
                                    │   Tavily API    │
                                    │   (Web Search)  │
                                    └─────────────────┘
```

---

### Request Flow Example

**Scenario:** User uploads PDF and runs analysis

```
1. User uploads PDF via frontend
   └─> POST /api/documents/upload
       └─> PDFProcessor.process_pdf()
           ├─> Extract text (pypdf + Tesseract OCR)
           ├─> Chunk document (512 tokens, 50 overlap)
           ├─> Generate embeddings (OpenAI API)
           └─> Store in Qdrant (AsyncQdrantClient)
       └─> Save metadata to Neon (SQLAlchemy async)

2. User starts analysis
   └─> POST /analysis/run
       └─> Orchestrator.run_analysis()

           PHASE 1: Data Collection
           ├─> RAGService.retrieve() → Qdrant Cloud
           ├─> ResearchAgent.analyze() → Tavily API → OpenAI API
           └─> Context assembly

           PHASE 2: Core Analysis (Parallel)
           ├─> StrategyAgent.analyze() → OpenAI API
           ├─> FinanceAgent.analyze() → OpenAI API
           └─> GTMAgent.analyze() → OpenAI API

           PHASE 3: Validation & Synthesis
           ├─> ReviewerAgent.review() → ValidationService → OpenAI API
           └─> Moderator.synthesize() → CitationService → OpenAI API

       └─> AnalysisService.persist() → Neon PostgreSQL

3. User views report
   └─> GET /analysis/{id}/report
       └─> Query Neon PostgreSQL → Return JSON
```

---

### Connection Management

**Neon PostgreSQL:**
```python
# Automatically managed by SQLAlchemy async engine
# Connections pooled and recycled
# No manual connection management needed
```

**Qdrant Cloud:**
```python
# AsyncQdrantClient manages connections internally
# HTTP/2 multiplexing for efficiency
# Auto-reconnect on failure
```

**OpenAI API:**
```python
# AsyncOpenAI client handles connection pooling
# No persistent connections (REST API)
# Retry on rate limits (needs custom implementation)
```

**Tavily API:**
```python
# TavilyClient uses requests library
# No connection pooling (short-lived requests)
# Each search is independent
```

---

## Security & Secrets Management

### Current Issues

❌ **Environment Variables Exposed**
```python
# backend/app/config.py:18
OPENAI_API_KEY: str = os.getenv("API_KEY", os.getenv("OPENAI_API_KEY", ""))
# Default to empty string - should fail loudly if missing
```

❌ **No API Key Rotation**
- Single OpenAI key for all requests
- No Tavily key rotation

❌ **No Request Authentication**
- Public API endpoints
- No rate limiting per user

---

### Recommended Security Measures

#### 1. **Environment Variable Validation**

```python
# backend/app/config.py

import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    """Application settings with validation."""

    def __init__(self):
        # REQUIRED keys - fail if missing
        self.OPENAI_API_KEY = self._require_env("OPENAI_API_KEY")
        self.DATABASE_URL = self._require_env("DATABASE_URL")

        # OPTIONAL keys with defaults
        self.TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
        self.ENABLE_WEB_RESEARCH = self.TAVILY_API_KEY != ""

    def _require_env(self, key: str) -> str:
        """Get required environment variable or raise error."""
        value = os.getenv(key)
        if not value:
            raise ValueError(f"Missing required environment variable: {key}")
        return value

settings = Settings()
```

---

#### 2. **API Key Rotation Strategy**

```python
# backend/app/services/openai_service.py

import random
from typing import List

class OpenAIService:
    """Manages OpenAI API calls with key rotation."""

    def __init__(self):
        # Load multiple API keys
        keys = [
            os.getenv("OPENAI_API_KEY_1"),
            os.getenv("OPENAI_API_KEY_2"),
            os.getenv("OPENAI_API_KEY_3")
        ]
        self.api_keys = [k for k in keys if k]

        if not self.api_keys:
            raise ValueError("No OpenAI API keys configured")

        self.clients = [
            openai.AsyncOpenAI(api_key=key)
            for key in self.api_keys
        ]

    def get_client(self) -> openai.AsyncOpenAI:
        """Get a random client for load balancing."""
        return random.choice(self.clients)
```

---

#### 3. **Secrets Management in Vercel**

**Best Practice: Use Vercel Environment Variables**

```bash
# In Vercel Dashboard:
# Settings → Environment Variables

# Mark as "Sensitive" to encrypt and hide from logs
OPENAI_API_KEY (Sensitive) = sk-proj-xxx
DATABASE_URL (Sensitive) = postgresql://xxx
QDRANT_API_KEY (Sensitive) = xxx

# Never commit these to git
# Never log these values
# Never return these in API responses
```

**Alternative: Use Vercel KV (Redis) for Dynamic Secrets**

```bash
# Install Vercel KV
vercel kv create

# Store secrets
vercel kv set OPENAI_API_KEY_1 "sk-proj-xxx"
vercel kv set OPENAI_API_KEY_2 "sk-proj-yyy"

# Rotate keys without redeployment
vercel kv set OPENAI_API_KEY_3 "sk-proj-zzz"
```

---

#### 4. **Request Authentication (Optional)**

For public demo, authentication not required. For production:

```python
# Add API key authentication
from fastapi import Security, HTTPException
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="X-API-Key")

async def verify_api_key(api_key: str = Security(api_key_header)):
    if api_key != settings.API_KEY:
        raise HTTPException(403, "Invalid API key")
    return api_key

# Protect endpoints
@app.post("/analysis/run", dependencies=[Depends(verify_api_key)])
async def run_analysis(...):
    ...
```

---

#### 5. **Rate Limiting**

```python
# Install slowapi
pip install slowapi

# backend/app/main.py
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(429, _rate_limit_exceeded_handler)

# Apply to endpoints
@app.post("/analysis/run")
@limiter.limit("5/minute")  # 5 analyses per minute per IP
async def run_analysis(...):
    ...
```

---

## Local vs Production Configuration

### Development (.env.local)

```bash
# .env.local (for local development)

# Database (local SQLite)
DATABASE_URL=sqlite+aiosqlite:///./pisqui.db

# Qdrant (local Docker)
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_API_KEY=

# OpenAI (personal key)
OPENAI_API_KEY=sk-xxx
OPENAI_MODEL=gpt-4o

# Tavily (optional)
TAVILY_API_KEY=tvly-xxx

# Feature flags
ENABLE_RAG=true
ENABLE_WEB_RESEARCH=true
ENABLE_OCR=true

# Debug
DEBUG=true

# Frontend
FRONTEND_URL=http://localhost:5173

# Limits (generous for dev)
MAX_UPLOAD_SIZE=52428800  # 50MB
MAX_SEARCH_QUERIES=10
```

---

### Production (.env.production - DO NOT COMMIT)

```bash
# .env.production (stored in Vercel env vars)

# Database (Neon PostgreSQL)
DATABASE_URL=postgresql+asyncpg://user:pass@ep-xxx.us-east-1.neon.tech/pisqui?sslmode=require

# Qdrant (Qdrant Cloud)
QDRANT_CLOUD_URL=https://xxx.us-east-1.aws.cloud.qdrant.io
QDRANT_API_KEY=xxx-xxx-xxx
QDRANT_HOST=  # Not used in production
QDRANT_PORT=  # Not used in production

# OpenAI (production key with higher limits)
OPENAI_API_KEY=sk-proj-xxx
OPENAI_MODEL=gpt-4o

# Tavily (paid tier for production)
TAVILY_API_KEY=tvly-xxx

# Feature flags
ENABLE_RAG=true
ENABLE_WEB_RESEARCH=true
ENABLE_OCR=true

# Debug
DEBUG=false

# Frontend
FRONTEND_URL=https://your-app.vercel.app

# Limits (stricter for production)
MAX_UPLOAD_SIZE=10485760  # 10MB
MAX_SEARCH_QUERIES=5
MIN_CLAIM_CONFIDENCE=0.5
MAX_CLAIMS_TO_VALIDATE=50
```

---

### Configuration Switching Logic

```python
# backend/app/config.py

import os
from dotenv import load_dotenv

# Load environment-specific .env file
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

if ENVIRONMENT == "production":
    load_dotenv(".env.production")
elif ENVIRONMENT == "staging":
    load_dotenv(".env.staging")
else:
    load_dotenv(".env.local")

class Settings:
    ENVIRONMENT: str = ENVIRONMENT

    # Database - switches based on environment
    if ENVIRONMENT == "production":
        # Neon PostgreSQL (required in production)
        DATABASE_URL: str = os.getenv("DATABASE_URL")
        if not DATABASE_URL or "sqlite" in DATABASE_URL:
            raise ValueError("Production requires PostgreSQL, not SQLite")
    else:
        # SQLite for local dev
        DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./pisqui.db")

    # Vector DB - switches based on environment
    QDRANT_CLOUD_URL: str = os.getenv("QDRANT_CLOUD_URL", "")
    if QDRANT_CLOUD_URL:
        # Production: Use Qdrant Cloud
        QDRANT_HOST = None
        QDRANT_PORT = None
    else:
        # Development: Use local Docker
        QDRANT_HOST: str = os.getenv("QDRANT_HOST", "localhost")
        QDRANT_PORT: int = int(os.getenv("QDRANT_PORT", "6333"))

settings = Settings()
```

---

## Docker Integration Plan

### Current State

✅ **docker-compose.yml exists** with Qdrant service
❌ **No Dockerfile for backend**
❌ **No Dockerfile for frontend**
❌ **No multi-service orchestration**

---

### Future Docker Architecture

**Goal:** Self-contained deployment for on-premise or cloud VM deployment

```yaml
# docker-compose.yml (enhanced)

version: '3.8'

services:
  # Backend API
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:password@postgres:5432/pisqui
      - QDRANT_HOST=qdrant
      - QDRANT_PORT=6333
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - TAVILY_API_KEY=${TAVILY_API_KEY}
    depends_on:
      - postgres
      - qdrant
    volumes:
      - ./backend:/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  # Frontend
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "3000:80"
    depends_on:
      - backend
    environment:
      - API_BASE_URL=http://backend:8000

  # PostgreSQL Database
  postgres:
    image: postgres:15-alpine
    ports:
      - "5432:5432"
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
      - POSTGRES_DB=pisqui
    volumes:
      - postgres-data:/var/lib/postgresql/data

  # Qdrant Vector Database
  qdrant:
    image: qdrant/qdrant:v1.7.3
    ports:
      - "6333:6333"
      - "6334:6334"
    volumes:
      - qdrant-data:/qdrant/storage

  # Redis (for caching, optional)
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data

volumes:
  postgres-data:
  qdrant-data:
  redis-data:
```

---

### Backend Dockerfile

```dockerfile
# backend/Dockerfile

FROM python:3.11-slim

# Install system dependencies for OCR
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-eng \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

### Frontend Dockerfile

```dockerfile
# frontend/Dockerfile

# Stage 1: Build
FROM node:18-alpine AS builder

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

# Stage 2: Serve with Nginx
FROM nginx:alpine

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
```

---

### When to Use Docker vs Vercel

| Deployment Type | Best For | Docker | Vercel |
|-----------------|----------|--------|--------|
| **Demo/MVP** | Quick deployment, low cost | ❌ | ✅ |
| **Prototyping** | Fast iteration | ✅ | ✅ |
| **On-Premise** | Customer-hosted, compliance | ✅ | ❌ |
| **High Scale** | 10K+ users/day | ✅ | ✅ |
| **Custom Infrastructure** | Special requirements | ✅ | ❌ |
| **Serverless** | Pay-per-use, auto-scaling | ❌ | ✅ |

**Recommendation:** Start with **Vercel** for demo, keep Docker ready for enterprise customers.

---

## Post-Deployment Checklist

### Pre-Launch

- [ ] All critical issues fixed (Database, connection pooling, error handling)
- [ ] Environment variables configured in Vercel
- [ ] Database migrated to Neon PostgreSQL
- [ ] Qdrant migrated to Qdrant Cloud
- [ ] Health checks returning 200 OK
- [ ] Frontend connecting to backend successfully
- [ ] End-to-end test completed (upload PDF → run analysis → view report)

### Launch Day

- [ ] Monitor Vercel logs for errors
- [ ] Monitor OpenAI API usage (dashboard.openai.com)
- [ ] Monitor Neon database connections
- [ ] Test all 6 analysis types
- [ ] Test PDF upload with various file types
- [ ] Test report PDF export
- [ ] Verify citations are working

### Post-Launch

- [ ] Set up error monitoring (Sentry)
- [ ] Set up uptime monitoring (UptimeRobot, free)
- [ ] Add analytics (optional - Vercel Analytics)
- [ ] Create backup strategy (Neon auto-backups enabled?)
- [ ] Document known issues and workarounds
- [ ] Plan for horizontal scaling if needed

---

## Summary & Next Steps

### Priority 1: Pre-Deployment (This Week)

1. ✅ Create Neon PostgreSQL database
2. ✅ Migrate database schema and test data
3. ✅ Create Qdrant Cloud cluster
4. ✅ Update code for cloud Qdrant
5. ✅ Fix critical issues (connection pooling, error handling)
6. ✅ Configure environment variables in Vercel
7. ✅ Deploy to Vercel
8. ✅ Run end-to-end tests

### Priority 2: Post-Deployment (Next Week)

1. Implement background tasks (FastAPI BackgroundTasks)
2. Add comprehensive error handling
3. Implement rate limiting
4. Add structured logging
5. Set up monitoring (Sentry)

### Priority 3: Future Enhancements

1. Add Redis caching layer
2. Implement API authentication
3. Create Docker deployment option
4. Add integration tests
5. Create API documentation

---

## Cost Estimate

### Monthly Operating Costs (Production)

| Service | Tier | Cost | Notes |
|---------|------|------|-------|
| **Vercel** | Hobby | $0 | 100GB bandwidth, serverless functions |
| **Neon PostgreSQL** | Launch | $19 | 1 vCPU, 10GB storage, connection pooling |
| **Qdrant Cloud** | Free | $0 | 1GB vectors, sufficient for MVP |
| **OpenAI API** | Pay-per-use | $50-200 | ~500-2000 analyses/month |
| **Tavily API** | Basic | $5 | 1000 searches |
| **Total** | | **$74-224/month** | Scales with usage |

### At 1000 Analyses/Month

- OpenAI: ~$100 (10K API calls, ~1M tokens)
- Other costs: $24
- **Total: ~$124/month**

**Cost per analysis: $0.12**

---

## Support & Resources

### Documentation Links

- [Vercel Deployment Docs](https://vercel.com/docs)
- [Neon PostgreSQL Docs](https://neon.tech/docs)
- [Qdrant Cloud Docs](https://qdrant.tech/documentation/cloud/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [OpenAI API Docs](https://platform.openai.com/docs)

### Troubleshooting

**Issue: "Module not found" error in Vercel**
- Check `requirements.txt` includes all dependencies
- Verify Python version in `vercel.json`

**Issue: "Database connection failed"**
- Verify DATABASE_URL env var is set
- Check Neon cluster is awake (auto-sleeps on free tier)
- Test connection locally with same URL

**Issue: "Qdrant timeout"**
- Increase timeout in AsyncQdrantClient (default 5s)
- Check Qdrant Cloud cluster is running
- Verify API key is correct

**Issue: "OpenAI rate limit exceeded"**
- Check usage at platform.openai.com/usage
- Implement rate limiting in code
- Consider OpenAI Enterprise for higher limits

---

**End of Technical Review**

For questions or issues, refer to:
- Implementation Plan: `/Users/xinye/.claude/plans/jiggly-yawning-mango.md`
- Testing Guide: `/Users/xinye/git/pisqui/PHASE1_TESTING.md`
- This document: `/Users/xinye/git/pisqui/TECHNICAL_REVIEW_AND_DEPLOYMENT.md`
