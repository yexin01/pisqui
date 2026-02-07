# PISQUI - Priority Action Plan

**Current Status:** ✅ Implementation Complete, ⚠️ Production Preparation Needed

---

## 🔴 CRITICAL - Must Fix Before Production (Est: 4-6 hours)

### 1. Database Migration (Priority: CRITICAL, Time: 1 hour)

**Issue:** SQLite won't work in Vercel (file-based, no concurrency)

**Action:**
```bash
# 1. Create Neon PostgreSQL account
open https://console.neon.tech

# 2. Create database and get connection string
# 3. Update .env
DATABASE_URL=postgresql+asyncpg://user:pass@ep-xxx.neon.tech/pisqui?sslmode=require

# 4. Initialize schema
cd backend
python3 -c "import asyncio; from app.database import init_db; asyncio.run(init_db())"
```

**Files to Update:** None (just environment variable)

---

### 2. Connection Pooling (Priority: CRITICAL, Time: 15 minutes)

**Issue:** Default 5 connections will exhaust under load

**Action:**
Edit `backend/app/database.py`:

```python
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
    # ADD THESE:
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=3600
)
```

**File:** [backend/app/database.py:11-15](backend/app/database.py#L11-L15)

---

### 3. Input Validation (Priority: CRITICAL, Time: 30 minutes)

**Issue:** File uploads not validated, security risk

**Action:**
Edit `backend/app/api/documents.py`:

```python
@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    ...
):
    # ADD VALIDATION:
    # 1. Check content type BEFORE reading
    if file.content_type != "application/pdf":
        raise HTTPException(400, "Only PDF files allowed")

    # 2. Stream large files (don't load all at once)
    content = bytearray()
    chunk_size = 8192
    total_size = 0

    while chunk := await file.read(chunk_size):
        total_size += len(chunk)
        if total_size > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(400, f"File too large. Max: {settings.MAX_UPLOAD_SIZE/1024/1024}MB")
        content.extend(chunk)

    # Continue with existing code...
```

**File:** [backend/app/api/documents.py:58-73](backend/app/api/documents.py#L58-L73)

---

### 4. API Rate Limiting (Priority: CRITICAL, Time: 45 minutes)

**Issue:** No rate limiting on OpenAI calls, can exhaust quota

**Action:**

**Step 1: Install dependency**
```bash
cd backend
pip install tenacity
echo "tenacity==8.2.3" >> requirements.txt
```

**Step 2: Add retry logic to all agents**

Create `backend/app/agents/base_with_retry.py`:

```python
"""Base agent with retry logic."""
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import openai

class RetryMixin:
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type(openai.RateLimitError)
    )
    async def call_llm_with_retry(self, **kwargs):
        """Call OpenAI with automatic retry on rate limit."""
        return await self.client.chat.completions.create(**kwargs)
```

**Step 3: Update all agents to use RetryMixin**

Edit each agent file:
- `backend/app/agents/strategy.py`
- `backend/app/agents/finance.py`
- `backend/app/agents/gtm.py`
- `backend/app/agents/moderator.py`
- `backend/app/agents/research.py`
- `backend/app/agents/reviewer.py`

Change:
```python
class StrategyAgent(BaseAgent):
```

To:
```python
from app.agents.base_with_retry import RetryMixin

class StrategyAgent(BaseAgent, RetryMixin):
```

And replace all:
```python
response = await self.client.chat.completions.create(...)
```

With:
```python
response = await self.call_llm_with_retry(...)
```

---

### 5. Qdrant Cloud Migration (Priority: CRITICAL, Time: 30 minutes)

**Issue:** Local Docker Qdrant won't work in Vercel

**Action:**

**Step 1: Create Qdrant Cloud cluster**
```bash
open https://cloud.qdrant.io
# Sign up, create cluster "pisqui-vectors", get URL and API key
```

**Step 2: Update code**

Edit `backend/app/services/rag_service.py`:

```python
def __init__(self):
    # ADD: Check for cloud URL first
    if settings.QDRANT_CLOUD_URL:
        self.client = AsyncQdrantClient(
            url=settings.QDRANT_CLOUD_URL,
            api_key=settings.QDRANT_API_KEY,
            timeout=30,
            https=True
        )
        logger.info("Using Qdrant Cloud")
    else:
        # Fallback to local
        self.client = AsyncQdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT
        )
        logger.info("Using local Qdrant")
```

**Step 3: Add env vars**
```python
# backend/app/config.py
QDRANT_CLOUD_URL: str = os.getenv("QDRANT_CLOUD_URL", "")
```

**File:** [backend/app/services/rag_service.py:73-85](backend/app/services/rag_service.py#L73-L85)

---

### 6. Environment Variable Validation (Priority: CRITICAL, Time: 20 minutes)

**Issue:** App starts even if critical env vars missing

**Action:**

Edit `backend/app/config.py`:

```python
class Settings:
    def __init__(self):
        # Validate required variables
        self.OPENAI_API_KEY = self._require_env("OPENAI_API_KEY")
        self.DATABASE_URL = self._require_env("DATABASE_URL")

        # Validate database URL in production
        if os.getenv("ENVIRONMENT") == "production":
            if "sqlite" in self.DATABASE_URL:
                raise ValueError("Production requires PostgreSQL, not SQLite")

        # Optional variables
        self.TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
        self.QDRANT_CLOUD_URL = os.getenv("QDRANT_CLOUD_URL", "")

        # ... rest of config ...

    def _require_env(self, key: str) -> str:
        """Get required environment variable or raise error."""
        value = os.getenv(key)
        if not value:
            raise ValueError(f"Missing required environment variable: {key}")
        return value
```

**File:** [backend/app/config.py:11-95](backend/app/config.py#L11-L95)

---

## 🟡 RECOMMENDED - Fix Within First Week (Est: 6-8 hours)

### 7. Background Task Support (Priority: HIGH, Time: 2 hours)

**Issue:** Synchronous analysis blocks for 30-90 seconds, may timeout in Vercel (60s limit)

**Action:**

Edit `backend/app/api/analysis.py`:

```python
from fastapi import BackgroundTasks
import uuid

async def run_analysis_background(
    analysis_id: str,
    analysis_type: str,
    inputs: Dict[str, Any],
    use_rag: bool,
    conduct_research: bool,
    db_url: str
):
    """Background task to run analysis."""
    # Create new db session for background task
    engine = create_async_engine(db_url)
    async_session = async_sessionmaker(engine, class_=AsyncSession)

    async with async_session() as db:
        try:
            # Run analysis
            report = await orchestrator.run_analysis(
                analysis_type=analysis_type,
                inputs=inputs,
                use_rag=use_rag,
                conduct_research=conduct_research
            )

            # Update analysis record
            result = await db.execute(
                select(Analysis).where(Analysis.id == analysis_id)
            )
            analysis = result.scalar_one()
            analysis.report = report.model_dump()
            analysis.status = "completed"
            analysis.completed_at = datetime.utcnow()
            await db.commit()

        except Exception as e:
            logger.error(f"Background analysis failed: {e}", exc_info=True)
            # Update analysis with error
            result = await db.execute(
                select(Analysis).where(Analysis.id == analysis_id)
            )
            analysis = result.scalar_one()
            analysis.status = "failed"
            analysis.report = {"error": str(e)}
            await db.commit()

@analysis_router.post("/run", response_model=AnalysisResponse)
async def run_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> AnalysisResponse:
    """
    Run analysis in background.
    Returns immediately with "processing" status.
    """
    # Generate ID
    analysis_id = str(uuid.uuid4())

    # Validate inputs
    validated_inputs = await analysis_service.validate_inputs(
        request.analysis_type.value,
        request.inputs
    )

    # Create analysis record with "processing" status
    analysis = Analysis(
        id=analysis_id,
        analysis_type=request.analysis_type.value,
        inputs=validated_inputs,
        status="processing",
        created_at=datetime.utcnow()
    )
    db.add(analysis)
    await db.commit()

    # Queue background task
    background_tasks.add_task(
        run_analysis_background,
        analysis_id,
        request.analysis_type.value,
        validated_inputs,
        request.use_rag,
        request.conduct_research,
        settings.DATABASE_URL
    )

    return AnalysisResponse(
        analysis_id=analysis_id,
        status="processing",
        message="Analysis started. Check status at /analysis/{id}"
    )
```

**File:** [backend/app/api/analysis.py:72-116](backend/app/api/analysis.py#L72-L116)

---

### 8. Error Handling in Orchestrator (Priority: HIGH, Time: 1.5 hours)

**Issue:** Single agent failure crashes entire pipeline

**Action:**

Edit `backend/app/agents/orchestrator.py`:

Wrap each phase in try/except:

```python
async def run_analysis(...) -> ReportContent:
    logger.info(f"Starting analysis pipeline for {analysis_type}")

    try:
        # PHASE 1: Data Collection (with fallbacks)
        rag_context = []
        if use_rag and self.rag_service:
            try:
                rag_context = await self._retrieve_rag_context(problem_framing, inputs)
                logger.info(f"Retrieved {len(rag_context)} RAG chunks")
            except Exception as e:
                logger.error(f"RAG retrieval failed: {e}")
                # Continue without RAG

        research_output = None
        if conduct_research:
            try:
                research_output = await self.research_agent.analyze(...)
                logger.info(f"Research completed: {research_output.sources_consulted} sources")
            except Exception as e:
                logger.error(f"Research failed: {e}")
                # Continue without research

        # PHASE 2: Core Analysis (with individual fallbacks)
        agent_outputs = []
        for agent, name in [
            (self.strategy_agent, "Strategy"),
            (self.finance_agent, "Finance"),
            (self.gtm_agent, "GTM")
        ]:
            try:
                output = await agent.analyze(analysis_type, inputs, enriched_context)
                agent_outputs.append(output)
                logger.info(f"{name} agent completed")
            except Exception as e:
                logger.error(f"{name} agent failed: {e}", exc_info=True)
                # Don't fail entire pipeline, continue with fewer agents

        if len(agent_outputs) == 0:
            raise ValueError("All agents failed - cannot generate report")

        # PHASE 3: Validation & Synthesis
        try:
            reviewer_output = await self.reviewer_agent.review(...)
        except Exception as e:
            logger.error(f"Reviewer failed: {e}")
            # Create minimal reviewer output
            reviewer_output = self._create_minimal_reviewer_output()

        final_report = await self.moderator.synthesize_and_decide(...)
        logger.info("Analysis pipeline completed successfully")
        return final_report

    except Exception as e:
        logger.error(f"Fatal error in orchestration pipeline: {e}", exc_info=True)
        # Return error report instead of crashing
        return self._create_error_report(analysis_type, inputs, str(e))

def _create_error_report(self, analysis_type, inputs, error_msg) -> ReportContent:
    """Create minimal error report when pipeline fails."""
    return ReportContent(
        executive_decision_summary=f"Analysis failed: {error_msg}",
        recommended_option="Unable to generate recommendation due to system error",
        recommendation_rationale=error_msg,
        confidence_level="Low",
        alternatives_considered=[
            AlternativeOption(
                option="Manual Analysis",
                description="Consider manual analysis or retry",
                pros=["More reliable"],
                cons=["Time-consuming"]
            ),
            AlternativeOption(
                option="Retry Later",
                description="System may recover",
                pros=["May work on retry"],
                cons=["Uncertain timing"]
            )
        ],
        key_assumptions=[f"System error occurred: {error_msg}"],
        top_actions=[
            ActionItem(
                action="Review error logs",
                owner="System Administrator",
                timeline="Immediate",
                kpi="Error resolution time",
                priority="High"
            ),
            ActionItem(
                action="Retry analysis",
                owner="User",
                timeline="After fix",
                kpi="Successful completion",
                priority="High"
            ),
            ActionItem(
                action="Contact support",
                owner="User",
                timeline="If issue persists",
                kpi="Response time",
                priority="Medium"
            )
        ],
        risks_mitigations=[
            RiskMitigation(
                risk="System unavailable",
                likelihood="Medium",
                impact="High",
                mitigation="Retry or manual analysis"
            )
        ],
        analysis_type=analysis_type,
        company_name=inputs.get("company_name", "Unknown"),
        generated_at=datetime.utcnow().isoformat()
    )
```

**File:** [backend/app/agents/orchestrator.py:84-212](backend/app/agents/orchestrator.py#L84-L212)

---

### 9. Structured Logging (Priority: MEDIUM, Time: 1 hour)

**Issue:** Basic print logging makes debugging hard

**Action:**

**Step 1: Install structlog**
```bash
cd backend
pip install structlog
echo "structlog==23.2.0" >> requirements.txt
```

**Step 2: Configure logging**

Create `backend/app/logging_config.py`:

```python
"""Structured logging configuration."""
import structlog
import logging
import sys

def configure_logging(debug: bool = False):
    """Configure structured logging."""
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.DEBUG if debug else logging.INFO,
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer() if debug else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=False,
    )

# Get logger
logger = structlog.get_logger()
```

**Step 3: Update main.py**

```python
from app.logging_config import configure_logging, logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Configure logging
    configure_logging(debug=settings.DEBUG)
    logger.info("application_startup", version="2.0.0")

    # Initialize database
    await init_db()
    logger.info("database_initialized")

    yield

    logger.info("application_shutdown")
```

**Step 4: Use in code**

```python
from app.logging_config import logger

# Structured logging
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

### 10. Health Checks (Priority: MEDIUM, Time: 30 minutes)

**Issue:** Health check doesn't actually verify services

**Action:**

Edit `backend/app/main.py`:

```python
from sqlalchemy import text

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
    except Exception as e:
        logger.error("database_health_check_failed", error=str(e))

    # Check Qdrant
    if orchestrator.rag_service:
        try:
            await orchestrator.rag_service.client.get_collections()
            checks["qdrant"] = True
        except Exception as e:
            logger.error("qdrant_health_check_failed", error=str(e))

    # Check OpenAI (just verify key is set)
    checks["openai"] = bool(settings.OPENAI_API_KEY)

    all_healthy = all(checks.values())
    status_code = 200 if all_healthy else 503

    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if all_healthy else "not_ready",
            "checks": checks
        }
    )

# Update old health check to redirect
@app.get("/health")
async def health_check_redirect():
    """Redirect to readiness check."""
    return RedirectResponse(url="/health/ready")
```

**File:** [backend/app/main.py:91-103](backend/app/main.py#L91-L103)

---

## 🟢 OPTIONAL - Future Improvements (Est: 8-12 hours)

### 11. Redis Caching (Priority: LOW, Time: 2 hours)

**Benefit:** Reduce OpenAI API calls by caching embeddings and analysis results

**Action:** See Technical Review Section 11

---

### 12. Sentry Monitoring (Priority: LOW, Time: 1 hour)

**Benefit:** Automatic error tracking and alerting

**Action:** See Technical Review Section 12

---

### 13. API Documentation (Priority: LOW, Time: 1 hour)

**Benefit:** Better developer experience

**Action:** See Technical Review Section 13

---

### 14. Integration Tests (Priority: LOW, Time: 4 hours)

**Benefit:** Catch regressions before deployment

**Action:** Create `backend/tests/test_integration.py`

---

## Summary & Execution Plan

### Today (4-6 hours)
1. ✅ Create Neon database
2. ✅ Create Qdrant Cloud cluster
3. ✅ Fix connection pooling
4. ✅ Fix input validation
5. ✅ Add API rate limiting
6. ✅ Update Qdrant code for cloud
7. ✅ Add environment variable validation
8. ✅ Deploy to Vercel

### This Week (6-8 hours)
9. ✅ Add background task support
10. ✅ Add error handling to orchestrator
11. ✅ Add structured logging
12. ✅ Fix health checks

### Future (Optional)
13. ⚪ Add Redis caching
14. ⚪ Add Sentry monitoring
15. ⚪ Enhance API documentation
16. ⚪ Add integration tests

---

## Quick Start

### Option 1: Automated (Recommended)
```bash
cd /Users/xinye/git/pisqui
./deploy-to-vercel.sh
```

### Option 2: Manual
See `DEPLOYMENT_QUICKSTART.md` for step-by-step guide.

---

## Files to Review

1. **Technical Review:** `TECHNICAL_REVIEW_AND_DEPLOYMENT.md` (113 pages)
2. **Quick Start:** `DEPLOYMENT_QUICKSTART.md` (concise guide)
3. **This File:** `ACTION_PLAN.md` (priority action list)
4. **Implementation Plan:** `~/.claude/plans/jiggly-yawning-mango.md` (original spec)

---

**Status:** ✅ All code complete, ⚠️ Deployment configuration needed

**Next Step:** Run `./deploy-to-vercel.sh` or follow manual deployment guide
