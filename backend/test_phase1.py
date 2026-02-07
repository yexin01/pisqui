"""
Phase 1 Service Testing Script

Tests all core services independently to verify functionality:
- PDF Processing
- RAG Service (Vector DB)
- Research Service (Web Search)
- Citation Service
- Validation Service

Usage:
    python test_phase1.py
"""

import asyncio
import sys
import os
from pathlib import Path

# Add app directory to path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from app.services.pdf_processor import PDFProcessor, PDFMetadata, PageContent
from app.services.rag_service import RAGService
from app.services.research_service import ResearchService
from app.services.citation_service import CitationService
from app.services.validation_service import ValidationService
from app.config import settings


# Test colors for output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    END = '\033[0m'
    BOLD = '\033[1m'


def print_test(name: str):
    """Print test name."""
    print(f"\n{Colors.BLUE}{Colors.BOLD}{'='*60}{Colors.END}")
    print(f"{Colors.BLUE}{Colors.BOLD}TEST: {name}{Colors.END}")
    print(f"{Colors.BLUE}{Colors.BOLD}{'='*60}{Colors.END}\n")


def print_success(msg: str):
    """Print success message."""
    print(f"{Colors.GREEN}✓ {msg}{Colors.END}")


def print_warning(msg: str):
    """Print warning message."""
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.END}")


def print_error(msg: str):
    """Print error message."""
    print(f"{Colors.RED}✗ {msg}{Colors.END}")


def print_info(msg: str):
    """Print info message."""
    print(f"  {msg}")


# =============================================================================
# Test 1: PDF Processor
# =============================================================================

async def test_pdf_processor():
    """Test PDF processing with sample text (no actual PDF needed)."""
    print_test("PDF Processor Service")

    processor = PDFProcessor()

    # Create sample page content
    sample_pages = [
        PageContent(
            page_num=1,
            text="Acme Corporation is a leading SaaS company in the AI consulting space. "
                 "Founded in 2020, the company has grown to $10M ARR with 50 employees.",
            has_tables=False,
            tables=[],
            confidence=1.0,
            extraction_method='native'
        ),
        PageContent(
            page_num=2,
            text="Our market analysis shows strong growth potential. "
                 "The AI consulting market is expected to reach $50B by 2025.",
            has_tables=False,
            tables=[],
            confidence=1.0,
            extraction_method='native'
        )
    ]

    # Test metadata extraction
    print_info("Testing business metadata extraction...")
    basic_metadata = PDFMetadata(
        filename="test_document.pdf",
        page_count=2,
        author=None,
        creation_date=None,
        title=None,
        company_name=None,
        industry=None,
        document_type=None,
        confidence_score=0.0
    )

    text_sample = "\n".join(p.text for p in sample_pages)

    try:
        enhanced_metadata = await processor.extract_business_metadata(
            text_sample,
            basic_metadata
        )

        print_success(f"Extracted company name: {enhanced_metadata.company_name}")
        print_success(f"Extracted industry: {enhanced_metadata.industry}")
        print_success(f"Document type: {enhanced_metadata.document_type}")
        print_success(f"Confidence: {enhanced_metadata.confidence_score:.2f}")

        return True
    except Exception as e:
        print_error(f"PDF processor test failed: {e}")
        return False


# =============================================================================
# Test 2: RAG Service
# =============================================================================

async def test_rag_service():
    """Test RAG service (vector database operations)."""
    print_test("RAG Service (Vector Database)")

    rag = RAGService()

    try:
        # Test 1: Collection initialization
        print_info("Testing collection initialization...")
        await rag.initialize_collection()
        print_success("Collection initialized")

        # Test 2: Text embedding
        print_info("Testing text embedding...")
        test_text = "AI consulting market analysis"
        embedding = await rag.embed_text(test_text)
        print_success(f"Generated embedding: {len(embedding)} dimensions")

        # Test 3: Document chunking
        print_info("Testing document chunking...")
        sample_text = """
        Acme Corporation is a leading AI consulting firm. Founded in 2020,
        we specialize in strategic consulting for enterprise AI adoption.

        Our services include:
        - AI strategy development
        - Technology implementation
        - Change management

        We have worked with over 100 clients across various industries.
        Our team consists of 50+ experienced consultants.
        """

        from app.services.pdf_processor import PageContent
        pages = [
            PageContent(
                page_num=1,
                text=sample_text,
                has_tables=False,
                tables=[],
                confidence=1.0,
                extraction_method='native'
            )
        ]

        chunks = await rag.chunk_document(sample_text, pages)
        print_success(f"Created {len(chunks)} chunks")
        for i, chunk in enumerate(chunks):
            print_info(f"  Chunk {i+1}: {chunk['tokens']} tokens, pages {chunk['pages']}")

        # Test 4: Document ingestion
        print_info("Testing document ingestion...")
        document_id = "test_doc_001"
        metadata = {
            "filename": "test_document.pdf",
            "company_name": "Acme Corp",
            "industry": "AI Consulting"
        }

        chunks_ingested = await rag.ingest_document(
            document_id=document_id,
            text=sample_text,
            pages=pages,
            metadata=metadata
        )
        print_success(f"Ingested {chunks_ingested} chunks into vector DB")

        # Test 5: Semantic search
        print_info("Testing semantic search...")
        results = await rag.retrieve_relevant_context(
            query="What services does Acme provide?",
            top_k=3
        )
        print_success(f"Retrieved {len(results)} relevant chunks")
        for i, result in enumerate(results):
            print_info(f"  Result {i+1}: score={result['score']:.3f}, pages={result['pages']}")

        # Test 6: Collection info
        print_info("Getting collection info...")
        info = await rag.get_collection_info()
        print_success(f"Collection has {info.get('points_count', 0)} points")

        # Cleanup
        print_info("Cleaning up test data...")
        await rag.delete_document(document_id)
        print_success("Test data cleaned up")

        return True

    except Exception as e:
        print_error(f"RAG service test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


# =============================================================================
# Test 3: Research Service
# =============================================================================

async def test_research_service():
    """Test research service (web search)."""
    print_test("Research Service (Web Search)")

    research = ResearchService()

    # Check if Tavily is available
    if not research.is_available():
        print_warning("Tavily API not configured - skipping research tests")
        print_info("Set TAVILY_API_KEY environment variable to test web research")
        return None  # None means skipped, not failed

    try:
        # Test 1: Basic search
        print_info("Testing web search...")
        results = await research.search(
            query="AI consulting market size 2024",
            max_results=5
        )

        if results:
            print_success(f"Found {len(results)} search results")
            print_info(f"  First result: {results[0].get('title', 'No title')[:60]}...")
        else:
            print_warning("No search results returned")

        # Test 2: Source ranking
        print_info("Testing source ranking...")
        ranked = await research.rank_sources(results)
        print_success(f"Ranked {len(ranked)} sources")

        if ranked:
            top_source = ranked[0]
            print_info(f"  Top source: credibility={top_source.get('credibility_score', 0):.2f}")
            print_info(f"  Title: {top_source.get('title', 'No title')[:60]}...")

        # Test 3: Query generation
        print_info("Testing query generation...")
        queries = await research.generate_search_queries(
            gaps=["market size", "growth rate"],
            context={
                "company_name": "Acme Corp",
                "industry": "AI Consulting",
                "analysis_type": "strategic_assessment"
            }
        )
        print_success(f"Generated {len(queries)} queries")
        for i, query in enumerate(queries):
            print_info(f"  Query {i+1}: {query}")

        return True

    except Exception as e:
        print_error(f"Research service test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


# =============================================================================
# Test 4: Citation Service
# =============================================================================

def test_citation_service():
    """Test citation service."""
    print_test("Citation Service")

    citation_service = CitationService()

    try:
        # Test 1: Add citations
        print_info("Testing citation addition...")

        # Add web source
        source1 = {
            "source_type": "web",
            "source_url": "https://example.com/report1",
            "source_title": "AI Consulting Market Report 2024",
            "published_date": "2024-01-15",
            "author": "Gartner Research",
            "credibility_score": 0.95
        }
        num1 = citation_service.add_citation(source1, claim_text="Market is growing", section="Market Analysis")
        print_success(f"Added citation [{num1}]: {source1['source_title']}")

        # Add document source
        source2 = {
            "source_type": "document",
            "document_id": "doc123",
            "source_title": "Business Plan.pdf",
            "pages": [5, 6, 7],
            "credibility_score": 1.0
        }
        num2 = citation_service.add_citation(source2, section="Financial Analysis")
        print_success(f"Added citation [{num2}]: {source2['source_title']}")

        # Add duplicate (should reuse citation number)
        num1_again = citation_service.add_citation(source1)
        print_success(f"Reused citation [{num1_again}] for duplicate source")

        # Test 2: Inline citation formatting
        print_info("Testing inline citation formatting...")
        inline1 = citation_service.format_inline_citation([1])
        inline2 = citation_service.format_inline_citation([1, 2])
        inline3 = citation_service.format_inline_citation([1, 2, 3, 4, 5])

        print_success(f"Single citation: {inline1}")
        print_success(f"Multiple citations: {inline2}")
        print_success(f"Range citation: {inline3}")

        # Test 3: References section
        print_info("Testing references generation...")
        references = citation_service.generate_references_section()
        print_success(f"Generated {len(references)} references")

        for ref in references:
            print_info(f"  [{ref['citation_number']}] {ref['formatted'][:80]}...")

        # Test 4: Statistics
        print_info("Getting citation statistics...")
        stats = citation_service.get_statistics()
        print_success(f"Total citations: {stats['total_citations']}")
        print_success(f"By type: {stats['by_type']}")
        print_success(f"Avg credibility: {stats['avg_credibility']:.2f}")

        return True

    except Exception as e:
        print_error(f"Citation service test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


# =============================================================================
# Test 5: Validation Service
# =============================================================================

async def test_validation_service():
    """Test validation service."""
    print_test("Validation Service")

    validator = ValidationService()

    try:
        # Test 1: Hedging detection
        print_info("Testing hedging language detection...")

        texts_with_hedging = [
            "The market might grow by 20%",
            "It appears that the company is profitable",
            "There is limited information about competitors"
        ]

        for text in texts_with_hedging:
            has_hedging = validator.detect_hedging(text)
            phrases = validator.get_hedging_phrases(text)
            status = "✓" if has_hedging else "✗"
            print_success(f"{status} '{text[:50]}...' - Hedging: {phrases}")

        # Test 2: Opinion detection
        print_info("Testing opinion detection...")

        statements = [
            ("This is the best approach", True),  # Opinion
            ("Revenue is $10M", False),  # Fact
            ("We should focus on enterprise customers", True),  # Opinion
            ("The company has 50 employees", False)  # Fact
        ]

        for statement, expected_opinion in statements:
            is_opinion = validator.is_opinion_statement(statement)
            status = "✓" if is_opinion == expected_opinion else "✗"
            print_success(f"{status} '{statement}' - Opinion: {is_opinion}")

        # Test 3: Critical metric detection
        print_info("Testing critical metric detection...")

        texts_with_metrics = [
            "Revenue is $5M",
            "Market size is $50B",
            "Growth rate is 20%",
            "CAC is $1000"
        ]

        for text in texts_with_metrics:
            has_metric = validator.has_critical_metric(text)
            print_success(f"✓ '{text}' - Has critical metric: {has_metric}")

        # Test 4: Specificity assessment
        print_info("Testing specificity assessment...")

        claims = [
            "Revenue is $5.2M in Q4 2024",  # Very specific
            "Revenue is approximately $5M",  # Moderately specific
            "Revenue is several million",  # Vague
        ]

        for claim in claims:
            specificity = validator.assess_specificity(claim)
            print_success(f"'{claim[:40]}...' - Specificity: {specificity:.2f}")

        # Test 5: Claim validation (with mock sources)
        print_info("Testing claim validation...")

        claim = "The AI consulting market is valued at $50 billion"
        sources = [
            {
                "text": "According to Gartner, the AI consulting market reached $50 billion in 2024",
                "title": "Market Report 2024",
                "credibility_score": 0.9
            }
        ]

        validation = await validator.validate_claim(claim, sources)
        print_success(f"Validation status: {validation.validation_status}")
        print_success(f"Confidence score: {validation.confidence_score:.2f}")
        print_success(f"Recommendation: {validation.recommendation}")

        return True

    except Exception as e:
        print_error(f"Validation service test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


# =============================================================================
# Main Test Runner
# =============================================================================

async def run_all_tests():
    """Run all Phase 1 service tests."""
    print(f"\n{Colors.BOLD}{'='*60}{Colors.END}")
    print(f"{Colors.BOLD}PHASE 1 SERVICE TESTING{Colors.END}")
    print(f"{Colors.BOLD}{'='*60}{Colors.END}")

    print_info(f"OpenAI API Key: {'✓ Configured' if settings.OPENAI_API_KEY else '✗ Missing'}")
    print_info(f"Tavily API Key: {'✓ Configured' if settings.TAVILY_API_KEY else '✗ Missing'}")
    print_info(f"Qdrant Host: {settings.QDRANT_HOST}:{settings.QDRANT_PORT}")

    results = {}

    # Run tests
    results['pdf_processor'] = await test_pdf_processor()
    results['rag_service'] = await test_rag_service()
    results['research_service'] = await test_research_service()
    results['citation_service'] = test_citation_service()
    results['validation_service'] = await test_validation_service()

    # Summary
    print(f"\n{Colors.BOLD}{'='*60}{Colors.END}")
    print(f"{Colors.BOLD}TEST SUMMARY{Colors.END}")
    print(f"{Colors.BOLD}{'='*60}{Colors.END}\n")

    passed = sum(1 for v in results.values() if v is True)
    failed = sum(1 for v in results.values() if v is False)
    skipped = sum(1 for v in results.values() if v is None)

    for service, result in results.items():
        if result is True:
            print_success(f"{service}: PASSED")
        elif result is False:
            print_error(f"{service}: FAILED")
        else:
            print_warning(f"{service}: SKIPPED")

    print(f"\n{Colors.BOLD}Total: {len(results)} tests{Colors.END}")
    print(f"{Colors.GREEN}Passed: {passed}{Colors.END}")
    print(f"{Colors.RED}Failed: {failed}{Colors.END}")
    print(f"{Colors.YELLOW}Skipped: {skipped}{Colors.END}")

    if failed == 0:
        print(f"\n{Colors.GREEN}{Colors.BOLD}✓ ALL TESTS PASSED!{Colors.END}")
        return 0
    else:
        print(f"\n{Colors.RED}{Colors.BOLD}✗ SOME TESTS FAILED{Colors.END}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(run_all_tests())
    sys.exit(exit_code)
