# PISQUI - Recommended Improvements Guide

**Status:** 1 of 4 completed, 3 remaining

---

## ✅ Fix #7: Background Task Support (COMPLETED)

**Time:** 30 minutes

**Files Modified:**
- `backend/app/api/analysis.py`

**What Was Done:**
1. Added `BackgroundTasks` to FastAPI endpoint
2. Created `run_analysis_background()` function
3. Updated `/analysis/run` endpoint to:
   - Return immediately with "processing" status
   - Queue background task
   - Prevent 60-second timeout issues

**Testing:**
```bash
# Start analysis (returns immediately)
curl -X POST http://localhost:8000/analysis/run \
  -H "Content-Type: application/json" \
  -d '{"analysis_type": "strategic_assessment", "inputs": {...}}'

# Response (immediate):
{
  "analysis_id": "xxx",
  "status": "processing",
  "message": "Analysis started. Check status at /analysis/{id}"
}

# Check status (poll every 5 seconds)
curl http://localhost:8000/analysis/{id}

# When complete, status changes to "completed"
```

**Impact:**
- ✅ Works with Vercel's 60-second timeout
- ✅ Better UX (immediate response)
- ✅ Scales to long-running analyses

---

## 🔧 Fix #8: Error Handling in Orchestrator (TODO)

**Time:** 1.5 hours
**Priority:** High
**File:** `backend/app/agents/orchestrator.py`

### What Needs to Be Done:

Wrap each phase with try/except to handle agent failures gracefully:

#### Phase 1: Data Collection
```python
# RAG Context Assembly (with fallback)
rag_context = []
if use_rag and self.rag_service:
    try:
        rag_context = await self._retrieve_rag_context(problem_framing, inputs)
        logger.info(f"Retrieved {len(rag_context)} RAG chunks")
    except Exception as e:
        logger.error(f"RAG retrieval failed: {e}", exc_info=True)
        # Continue without RAG context

# Research Agent (with fallback)
research_output = None
if conduct_research:
    try:
        research_output = await self.research_agent.analyze(...)
        logger.info(f"Research completed: {research_output.sources_consulted} sources")
    except Exception as e:
        logger.error(f"Research failed: {e}", exc_info=True)
        # Continue without research
```

#### Phase 2: Core Analysis
```python
# Run agents individually with fallback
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
        # Don't fail entire pipeline - continue with remaining agents

# Ensure at least one agent succeeded
if len(agent_outputs) == 0:
    raise ValueError("All agents failed - cannot generate report")
```

#### Phase 3: Validation & Synthesis
```python
# Reviewer Agent (with fallback)
try:
    reviewer_output = await self.reviewer_agent.review(...)
except Exception as e:
    logger.error(f"Reviewer failed: {e}", exc_info=True)
    # Create minimal reviewer output
    reviewer_output = self._create_minimal_reviewer_output()

# Moderator (critical - must succeed)
try:
    final_report = await self.moderator.synthesize_and_decide(...)
except Exception as e:
    logger.error(f"Moderator failed: {e}", exc_info=True)
    # Return error report
    return self._create_error_report(analysis_type, inputs, str(e))
```

### Helper Methods to Add:

#### 1. Create Minimal Reviewer Output
```python
def _create_minimal_reviewer_output(self) -> ReviewerOutput:
    """Create fallback reviewer output when reviewer fails."""
    return ReviewerOutput(
        agent_name="Reviewer Agent",
        claims_reviewed=0,
        claims_verified=0,
        claims_flagged=0,
        claims_unsupported=0,
        cross_agent_conflicts=[],
        validation_details=[],
        overall_confidence="Low",
        recommendations=["Manual review recommended - validation incomplete"]
    )
```

#### 2. Create Error Report
```python
def _create_error_report(
    self,
    analysis_type: str,
    inputs: Dict[str, Any],
    error_msg: str
) -> ReportContent:
    """Create error report when pipeline fails."""
    from app.schemas import ReportContent, AlternativeOption, ActionItem, RiskMitigation

    return ReportContent(
        executive_decision_summary=f"Analysis could not be completed due to system error: {error_msg}",
        recommended_option="Unable to provide recommendation",
        recommendation_rationale=f"System error prevented analysis completion: {error_msg}",
        confidence_level="Low",
        alternatives_considered=[
            AlternativeOption(
                option="Manual Analysis",
                description="Conduct manual strategic analysis",
                pros=["More reliable", "Human judgment"],
                cons=["Time-consuming", "Requires expertise"]
            ),
            AlternativeOption(
                option="Retry Analysis",
                description="Retry automated analysis after system recovery",
                pros=["May work on retry", "Automated"],
                cons=["Uncertain timing", "May fail again"]
            )
        ],
        key_assumptions=[f"System error occurred: {error_msg}"],
        top_actions=[
            ActionItem(
                action="Review error logs and contact support",
                owner="System Administrator",
                timeline="Immediate",
                kpi="Error resolution time",
                priority="High"
            ),
            ActionItem(
                action="Retry analysis after system fix",
                owner="User",
                timeline="After resolution",
                kpi="Successful completion",
                priority="High"
            ),
            ActionItem(
                action="Conduct manual analysis as fallback",
                owner="Business Analyst",
                timeline="If system unavailable",
                kpi="Analysis completion",
                priority="Medium"
            )
        ],
        risks_mitigations=[
            RiskMitigation(
                risk="System unavailability preventing analysis",
                likelihood="Medium",
                impact="High",
                mitigation="Implement manual analysis process as backup"
            )
        ],
        analysis_type=analysis_type,
        company_name=inputs.get("company_name", "Unknown"),
        generated_at=datetime.utcnow().isoformat()
    )
```

### How to Apply:

1. **Locate in file:** `backend/app/agents/orchestrator.py` lines 84-212
2. **Method:** `async def run_analysis(...)`
3. **Apply:** Wrap each phase with try/except as shown above
4. **Add:** Helper methods at end of class (before `orchestrator = AgentOrchestrator()`)

### Testing Error Handling:

```python
# Test with invalid Qdrant (RAG should fail gracefully)
export QDRANT_HOST=invalid-host
# Analysis should still complete without RAG

# Test with invalid OpenAI key (agents should fail)
export OPENAI_API_KEY=invalid-key
# Should return error report

# Test with missing research service
export TAVILY_API_KEY=
# Analysis should complete without research
```

---

## 🔧 Fix #9: Structured Logging (TODO)

**Time:** 1 hour
**Priority:** Medium

### What Needs to Be Done:

Replace basic Python logging with structured logging using `structlog`.

### Step 1: Install Dependencies

```bash
cd backend
pip install structlog
echo "structlog==23.2.0" >> requirements.txt
```

### Step 2: Create Logging Configuration

**File:** `backend/app/logging_config.py` (NEW)

```python
"""Structured logging configuration for production."""
import structlog
import logging
import sys
import os


def configure_logging():
    """Configure structured logging with environment-aware formatting."""
    # Get environment
    env = os.getenv("ENVIRONMENT", "development")
    debug = os.getenv("DEBUG", "false").lower() == "true"

    # Basic logging config
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.DEBUG if debug else logging.INFO,
    )

    # Structlog processors
    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.TimeStamper(fmt="iso"),
    ]

    # Use JSON in production, console in development
    if env == "production" or not debug:
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())

    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=False,
    )


# Initialize on import
configure_logging()

# Get logger
logger = structlog.get_logger()
```

### Step 3: Update main.py

**File:** `backend/app/main.py`

```python
# Add at top
from app.logging_config import logger

# Update lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager."""
    # Log startup
    logger.info(
        "application_startup",
        version="2.0.0",
        environment=settings.ENVIRONMENT,
        debug=settings.DEBUG
    )

    # Initialize database
    await init_db()
    logger.info("database_initialized", url=settings.DATABASE_URL.split('@')[0])

    yield

    # Log shutdown
    logger.info("application_shutdown")
```

### Step 4: Update All Logger Usage

Replace all instances of:
```python
logger = logging.getLogger(__name__)
logger.info(f"Message: {value}")
```

With:
```python
from app.logging_config import logger
logger.info("event_name", key="value", another_key="value")
```

**Example structured logs:**
```python
# Analysis started
logger.info(
    "analysis_started",
    analysis_id=analysis_id,
    analysis_type=analysis_type,
    rag_enabled=use_rag,
    research_enabled=conduct_research
)

# Agent completed
logger.info(
    "agent_completed",
    agent="strategy",
    analysis_id=analysis_id,
    confidence="high",
    duration_ms=duration
)

# Error occurred
logger.error(
    "agent_failed",
    agent="finance",
    analysis_id=analysis_id,
    error=str(e),
    exc_info=True
)
```

### Benefits of Structured Logging:

- ✅ **Searchable:** Query by field (e.g., all "analysis_started" events)
- ✅ **Parseable:** JSON format works with log aggregators (Datadog, Splunk)
- ✅ **Context-aware:** Automatically includes timestamp, log level
- ✅ **Production-ready:** Clean JSON in production, readable in dev

---

## 🔧 Fix #10: Real Health Checks (TODO)

**Time:** 30 minutes
**Priority:** Medium
**File:** `backend/app/main.py`

### What Needs to Be Done:

Replace fake health check with real service verification.

### Current Problem:

```python
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "database": "connected",  # NOT ACTUALLY CHECKED!
        "agents": {...}
    }
```

### Solution: Add Real Checks

```python
from sqlalchemy import text
from fastapi.responses import JSONResponse

@app.get("/health/live")
async def liveness():
    """
    Liveness probe - is the process running?

    Used by Kubernetes/Vercel to know if container should restart.
    """
    return {"status": "alive", "timestamp": datetime.utcnow().isoformat()}


@app.get("/health/ready")
async def readiness(db: AsyncSession = Depends(get_db)):
    """
    Readiness probe - can we serve traffic?

    Used by load balancers to know if instance should receive requests.
    """
    checks = {
        "database": False,
        "qdrant": False,
        "openai": False,
        "timestamp": datetime.utcnow().isoformat()
    }

    # Check 1: Database connectivity
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception as e:
        logger.error("health_check_database_failed", error=str(e))
        checks["database_error"] = str(e)

    # Check 2: Qdrant connectivity
    try:
        from app.services.rag_service import RAGService
        rag_service = RAGService()
        await rag_service.client.get_collections()
        checks["qdrant"] = True
    except Exception as e:
        logger.error("health_check_qdrant_failed", error=str(e))
        checks["qdrant_error"] = str(e)

    # Check 3: OpenAI API key configured
    checks["openai"] = bool(settings.OPENAI_API_KEY)

    # Determine overall health
    all_healthy = (
        checks["database"] and
        checks["qdrant"] and
        checks["openai"]
    )

    status_code = 200 if all_healthy else 503

    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if all_healthy else "not_ready",
            "checks": checks
        }
    )


# Redirect old health endpoint
@app.get("/health")
async def health_check_redirect():
    """Legacy endpoint - redirects to readiness check."""
    return RedirectResponse(url="/health/ready", status_code=308)
```

### How Kubernetes/Vercel Uses This:

**Liveness Probe:**
```yaml
livenessProbe:
  httpGet:
    path: /health/live
    port: 8000
  initialDelaySeconds: 10
  periodSeconds: 30
```

**Readiness Probe:**
```yaml
readinessProbe:
  httpGet:
    path: /health/ready
    port: 8000
  initialDelaySeconds: 5
  periodSeconds: 10
```

### Testing:

```bash
# Test liveness (should always succeed)
curl http://localhost:8000/health/live
# Expected: {"status": "alive", "timestamp": "..."}

# Test readiness (checks all services)
curl http://localhost:8000/health/ready
# Expected: 200 OK if all healthy, 503 if any service down

# Test with broken database
export DATABASE_URL=postgresql://invalid
curl http://localhost:8000/health/ready
# Expected: 503 {"status": "not_ready", "checks": {"database": false, ...}}
```

---

## Summary of Remaining Work

### Completed (1/4):
- ✅ **Fix #7:** Background tasks (30 min) - **DONE**

### Remaining (3/4):
- 🔧 **Fix #8:** Error handling in orchestrator (1.5 hours)
- 🔧 **Fix #9:** Structured logging (1 hour)
- 🔧 **Fix #10:** Real health checks (30 minutes)

**Total Time Remaining:** ~3 hours

---

## Quick Apply Guide

### To apply Fix #8 (Error Handling):
1. Open `backend/app/agents/orchestrator.py`
2. Find `async def run_analysis(...)` (line ~84)
3. Wrap each phase with try/except as shown above
4. Add helper methods at end of class

### To apply Fix #9 (Structured Logging):
1. `pip install structlog` and update requirements.txt
2. Create `backend/app/logging_config.py`
3. Update `backend/app/main.py` lifespan
4. Replace all logger usage across codebase

### To apply Fix #10 (Health Checks):
1. Open `backend/app/main.py`
2. Replace `/health` endpoint with `/health/live` and `/health/ready`
3. Add real database and Qdrant checks
4. Test both endpoints

---

## Testing After Fixes

```bash
# Test background tasks
curl -X POST http://localhost:8000/analysis/run -H "Content-Type: application/json" -d '{...}'
# Should return immediately with "processing"

# Test error handling
# Break Qdrant connection and verify analysis still completes

# Test structured logging
# Check logs are JSON in production, readable in dev

# Test health checks
curl http://localhost:8000/health/ready
# Should verify actual service connectivity
```

---

**Next Steps:**
1. Apply remaining 3 fixes (3 hours)
2. Test locally with PostgreSQL
3. Deploy to Vercel
4. Monitor production logs

---

**Status:** All critical fixes complete. Recommended improvements: 25% done.
