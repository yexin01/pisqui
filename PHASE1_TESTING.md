# Phase 1 Service Testing Guide

This guide explains how to test all Phase 1 services independently to verify they work correctly before proceeding to Phase 2.

## Prerequisites

### 1. Install Dependencies

```bash
cd /Users/xinye/git/pisqui/backend
pip install -r requirements.txt
```

### 2. Set Up Environment Variables

Copy `.env.example` to `.env` and fill in your API keys:

```bash
cp ../.env.example ../.env
```

Edit `.env` and add:
- **OPENAI_API_KEY** (Required for all tests)
- **TAVILY_API_KEY** (Optional - only needed for web research tests)

### 3. Start Qdrant Vector Database

The RAG service requires Qdrant to be running. You have two options:

**Option A: Using Docker Compose (Recommended)**
```bash
cd /Users/xinye/git/pisqui
docker compose up qdrant
```

**Option B: Using Docker directly**
```bash
docker run -d \
  -p 6333:6333 \
  -p 6334:6334 \
  --name pisqui-qdrant \
  qdrant/qdrant:v1.7.3
```

Verify Qdrant is running:
```bash
curl http://localhost:6333/health
# Should return: {"title":"qdrant - vector search engine","version":"1.7.3"}
```

## Running the Tests

### Run All Tests

```bash
cd /Users/xinye/git/pisqui/backend
python test_phase1.py
```

This will test all 5 services:
1. ✅ PDF Processor Service
2. ✅ RAG Service (Vector Database)
3. ✅ Research Service (Web Search)
4. ✅ Citation Service
5. ✅ Validation Service

### Expected Output

```
============================================================
PHASE 1 SERVICE TESTING
============================================================
  OpenAI API Key: ✓ Configured
  Tavily API Key: ✓ Configured
  Qdrant Host: localhost:6333

============================================================
TEST: PDF Processor Service
============================================================

  Testing business metadata extraction...
✓ Extracted company name: Acme Corporation
✓ Extracted industry: AI consulting
✓ Document type: business_plan
✓ Confidence: 0.85

[... more test output ...]

============================================================
TEST SUMMARY
============================================================

✓ pdf_processor: PASSED
✓ rag_service: PASSED
⚠ research_service: SKIPPED (if Tavily not configured)
✓ citation_service: PASSED
✓ validation_service: PASSED

Total: 5 tests
Passed: 4
Failed: 0
Skipped: 1

✓ ALL TESTS PASSED!
```

## What Each Test Validates

### 1. PDF Processor Service
- ✅ Business metadata extraction using LLM
- ✅ Company name detection
- ✅ Industry classification
- ✅ Document type identification
- ✅ Confidence scoring

### 2. RAG Service (Vector Database)
- ✅ Qdrant collection initialization
- ✅ Text embedding generation (OpenAI)
- ✅ Document chunking with semantic boundaries
- ✅ Token counting
- ✅ Document ingestion into vector DB
- ✅ Semantic search and retrieval
- ✅ Cleanup operations

### 3. Research Service (Web Search)
- ✅ Tavily AI integration
- ✅ Web search execution
- ✅ Source ranking by credibility
- ✅ Multi-factor credibility scoring
- ✅ Query generation from knowledge gaps
- ⚠️ Requires TAVILY_API_KEY (skipped if not configured)

### 4. Citation Service
- ✅ Citation addition and deduplication
- ✅ Citation number assignment
- ✅ Inline citation formatting ([1], [1-3], etc.)
- ✅ References section generation
- ✅ Multiple source types (web, document)
- ✅ Statistics and reporting

### 5. Validation Service
- ✅ Hedging language detection
- ✅ Opinion vs fact classification
- ✅ Critical metric identification
- ✅ Specificity assessment
- ✅ Claim validation against sources
- ✅ Confidence scoring

## Troubleshooting

### "Qdrant connection error"
- Make sure Qdrant is running: `curl http://localhost:6333/health`
- Check Docker: `docker ps | grep qdrant`
- Restart Qdrant: `docker compose restart qdrant`

### "OpenAI API error"
- Check your API key is set: `echo $OPENAI_API_KEY`
- Verify key is valid at https://platform.openai.com/api-keys
- Make sure you have credits available

### "Tavily API error"
- Research tests will be skipped if Tavily is not configured
- Get API key at https://tavily.com
- Add to `.env`: `TAVILY_API_KEY=tvly-xxxxx`

### "Import errors"
- Make sure you're in the backend directory
- Install dependencies: `pip install -r requirements.txt`
- Check Python version: `python --version` (should be 3.11+)

### "NLTK data not found"
- The script will auto-download NLTK punkt tokenizer
- If it fails, manually run: `python -c "import nltk; nltk.download('punkt')"`

## Testing Individual Services

If you want to test services individually, you can modify `test_phase1.py`:

```python
# Comment out tests you don't want to run
results = {}
results['pdf_processor'] = await test_pdf_processor()
# results['rag_service'] = await test_rag_service()  # Skip this
# results['research_service'] = await test_research_service()  # Skip this
results['citation_service'] = test_citation_service()
results['validation_service'] = await test_validation_service()
```

## Next Steps

Once all tests pass:
1. ✅ Phase 1 foundation is verified and working
2. 🚀 Ready to proceed to Phase 2: Agent Integration
3. 📝 You can now build Research Agent and Reviewer Agent
4. 🔗 Then integrate them into the Orchestrator pipeline

## Manual Testing

You can also test services interactively in a Python shell:

```python
import asyncio
from app.services.rag_service import RAGService

async def test():
    rag = RAGService()
    await rag.initialize_collection()
    embedding = await rag.embed_text("test")
    print(f"Embedding dimensions: {len(embedding)}")

asyncio.run(test())
```

## Test Data Cleanup

The test script automatically cleans up test data from Qdrant. If you need to manually clean up:

```python
from app.services.rag_service import RAGService
import asyncio

async def cleanup():
    rag = RAGService()
    await rag.delete_document("test_doc_001")

asyncio.run(cleanup())
```

## Success Criteria

✅ Phase 1 is ready for Phase 2 if:
- All tests pass (or only Research tests skipped due to missing API key)
- No errors in test output
- Qdrant connection successful
- OpenAI API calls working
- Services can be imported and instantiated

---

**Questions?** Check the main plan at `/Users/xinye/.claude/plans/jiggly-yawning-mango.md`
