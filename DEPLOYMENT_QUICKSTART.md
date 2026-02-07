# PISQUI - Deployment Quick Start

**⏱️ Time to Deploy: 15-20 minutes**

---

## Prerequisites (5 minutes)

### 1. Create Neon PostgreSQL Database

```bash
# Go to: https://console.neon.tech
# 1. Sign up (free)
# 2. Create new project: "pisqui-production"
# 3. Copy connection string:
#    postgresql://user:pass@ep-xxx.us-east-1.neon.tech/pisqui?sslmode=require
```

### 2. Create Qdrant Cloud Cluster

```bash
# Go to: https://cloud.qdrant.io
# 1. Sign up (free)
# 2. Create cluster: "pisqui-vectors"
# 3. Copy URL and API key:
#    URL: https://xxx.us-east-1.aws.cloud.qdrant.io
#    API Key: xxx-xxx-xxx
```

### 3. Get OpenAI API Key

```bash
# Go to: https://platform.openai.com/api-keys
# 1. Create new API key
# 2. Add $20+ credits for testing
# 3. Copy key: sk-proj-xxx
```

### 4. Get Tavily API Key (Optional)

```bash
# Go to: https://tavily.com
# 1. Sign up
# 2. Get API key: tvly-xxx
```

---

## Option 1: Automated Deployment (Recommended)

### Run the deployment script:

```bash
cd /Users/xinye/git/pisqui
./deploy-to-vercel.sh
```

The script will:
- ✅ Create `vercel.json` configuration
- ✅ Set up Vercel entry point
- ✅ Collect environment variables
- ✅ Initialize database schema
- ✅ Build frontend
- ✅ Deploy to Vercel

---

## Option 2: Manual Deployment

### Step 1: Install Vercel CLI

```bash
npm install -g vercel
vercel login
```

### Step 2: Create Configuration Files

**Create `vercel.json` in project root:**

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
      "config": { "distDir": "dist" }
    }
  ],
  "routes": [
    { "src": "/api/(.*)", "dest": "backend/app/main.py" },
    { "src": "/analysis/(.*)", "dest": "backend/app/main.py" },
    { "src": "/health", "dest": "backend/app/main.py" },
    { "src": "/(.*)", "dest": "frontend/$1" }
  ],
  "env": {
    "PYTHON_VERSION": "3.11"
  }
}
```

**Create `backend/vercel_app.py`:**

```python
"""Vercel entry point for FastAPI app."""
from app.main import app
application = app
```

### Step 3: Initialize Database

```bash
# Set environment variable
export DATABASE_URL="postgresql://user:pass@ep-xxx.neon.tech/pisqui?sslmode=require"

# Run initialization
cd backend
python3 -c "
import asyncio
from app.database import init_db
asyncio.run(init_db())
"
cd ..
```

### Step 4: Build Frontend

```bash
cd frontend
npm install
npm run build
cd ..
```

### Step 5: Deploy

```bash
vercel --prod
```

### Step 6: Set Environment Variables in Vercel

```bash
# Go to Vercel dashboard → Your Project → Settings → Environment Variables

# Add these variables:
DATABASE_URL=postgresql://user:pass@ep-xxx.neon.tech/pisqui?sslmode=require
OPENAI_API_KEY=sk-proj-xxx
QDRANT_CLOUD_URL=https://xxx.us-east-1.aws.cloud.qdrant.io
QDRANT_API_KEY=xxx-xxx-xxx
TAVILY_API_KEY=tvly-xxx
ENABLE_RAG=true
ENABLE_WEB_RESEARCH=true
ENABLE_OCR=true
DEBUG=false
MAX_UPLOAD_SIZE=10485760
```

---

## Verification

### 1. Test Health Endpoint

```bash
curl https://your-app.vercel.app/health
```

**Expected response:**
```json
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

### 2. Test Analysis Endpoint

```bash
curl -X POST https://your-app.vercel.app/analysis/run \
  -H "Content-Type: application/json" \
  -d '{
    "analysis_type": "strategic_assessment",
    "inputs": {
      "company_name": "Test Corp",
      "industry": "Technology",
      "company_stage": "Growth",
      "current_revenue": "$5M",
      "employee_count": "50",
      "business_model": "SaaS B2B",
      "key_challenges": "Scaling sales, product-market fit",
      "competitive_landscape": "3-4 main competitors",
      "strategic_priorities": "Grow revenue 3x in 12 months"
    }
  }'
```

**Expected response:**
```json
{
  "analysis_id": "uuid-here",
  "status": "completed",
  "message": "Analysis completed successfully"
}
```

### 3. Visit Frontend

```bash
open https://your-app.vercel.app
```

---

## Troubleshooting

### Issue: "Module not found" Error

**Solution:**
```bash
# Check requirements.txt includes all dependencies
cd backend
pip freeze > requirements.txt

# Redeploy
vercel --prod
```

---

### Issue: "Database connection failed"

**Solution:**
```bash
# Check DATABASE_URL is set in Vercel
vercel env ls

# If missing, add it:
vercel env add DATABASE_URL

# Paste your Neon connection string
```

---

### Issue: "Qdrant timeout"

**Solution:**
1. Check Qdrant Cloud cluster is running
2. Verify API key is correct
3. Increase timeout in code:

```python
# backend/app/services/rag_service.py
self.client = AsyncQdrantClient(
    url=settings.QDRANT_CLOUD_URL,
    api_key=settings.QDRANT_API_KEY,
    timeout=60  # Increase from 30
)
```

---

### Issue: "OpenAI rate limit exceeded"

**Solution:**
1. Check usage at https://platform.openai.com/usage
2. Add more credits
3. Implement rate limiting (see TECHNICAL_REVIEW_AND_DEPLOYMENT.md)

---

### Issue: Vercel Function Timeout (60 seconds)

**Current:** Analysis runs synchronously, may timeout

**Temporary Solution:**
- Use faster model for demo: `OPENAI_MODEL=gpt-4o-mini`
- Disable research: `ENABLE_WEB_RESEARCH=false`

**Permanent Solution (Phase 2):**
- Implement background tasks (see Technical Review)

---

## Common Commands

### View Logs

```bash
vercel logs
```

### Redeploy

```bash
vercel --prod
```

### Update Environment Variable

```bash
vercel env add VARIABLE_NAME
```

### Pull Production URL

```bash
vercel --prod --url
```

### Run Locally with Production Config

```bash
vercel dev
```

---

## Performance Optimization Tips

### 1. Reduce Analysis Time

```bash
# In Vercel env vars:
OPENAI_MODEL=gpt-4o-mini  # Faster, cheaper
RAG_TOP_K=5               # Reduce from 10
MAX_SEARCH_QUERIES=3      # Reduce from 5
```

### 2. Enable Caching

```python
# backend/app/services/rag_service.py
# Add simple in-memory cache for embeddings
from functools import lru_cache

@lru_cache(maxsize=1000)
async def embed_text_cached(self, text: str):
    return await self.embed_text(text)
```

### 3. Use Connection Pooling

Already configured in `TECHNICAL_REVIEW_AND_DEPLOYMENT.md` Section 2.

---

## Cost Monitoring

### Track OpenAI Usage

```bash
# Dashboard: https://platform.openai.com/usage

# Expected costs:
# - 100 analyses/month: ~$10-15
# - 1000 analyses/month: ~$100-150
```

### Track Vercel Usage

```bash
# Dashboard: https://vercel.com/dashboard/usage

# Free tier limits:
# - 100 GB bandwidth
# - 100 hours serverless function execution
# - 6000 build minutes
```

### Track Neon Usage

```bash
# Dashboard: https://console.neon.tech/usage

# Free tier limits:
# - 3 GB storage
# - 512 MB RAM
# - 1 project
```

---

## Next Steps After Deployment

### 1. Add Custom Domain (Optional)

```bash
vercel domains add yourdomain.com
```

### 2. Enable Monitoring

```bash
# Add Sentry for error tracking
pip install sentry-sdk

# In backend/app/main.py:
import sentry_sdk
sentry_sdk.init(
    dsn="your-sentry-dsn",
    environment="production"
)
```

### 3. Set Up Backups

Neon auto-backs up daily. To export:
```bash
# Install pg_dump
brew install postgresql

# Export database
pg_dump "$DATABASE_URL" > backup.sql
```

### 4. Implement Critical Fixes

See `TECHNICAL_REVIEW_AND_DEPLOYMENT.md` Section 2 for:
- [ ] Background task support
- [ ] Error handling in orchestrator
- [ ] Rate limiting
- [ ] Health checks
- [ ] Logging infrastructure

---

## Support Resources

- **Technical Review:** `./TECHNICAL_REVIEW_AND_DEPLOYMENT.md`
- **Implementation Plan:** `~/.claude/plans/jiggly-yawning-mango.md`
- **Vercel Docs:** https://vercel.com/docs
- **Neon Docs:** https://neon.tech/docs
- **Qdrant Docs:** https://qdrant.tech/documentation

---

## Emergency Rollback

If something goes wrong:

```bash
# List deployments
vercel ls

# Rollback to previous deployment
vercel rollback [deployment-url]

# Or redeploy from known-good commit
git checkout [good-commit-hash]
vercel --prod
```

---

**🎉 Congratulations! Your PISQUI system is now deployed to production.**

**📧 Questions?** Review the Technical Review document or check Vercel logs for errors.
