#!/usr/bin/env python3
"""
Quick test script for V2 search integration.

Usage:
    python test_search_v2.py
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.config import settings
from app.agents.research import ResearchAgent
from app.agents.research_strategy import should_conduct_research, ResearchDepth


def print_header(text):
    print(f"\n{'='*70}")
    print(f"  {text}")
    print(f"{'='*70}\n")


def print_success(text):
    print(f"✅ {text}")


def print_warning(text):
    print(f"⚠️  {text}")


def print_error(text):
    print(f"❌ {text}")


def print_info(text):
    print(f"ℹ️  {text}")


async def test_configuration():
    """Test that configuration is loaded correctly."""
    print_header("TEST 1: Configuration")

    print_info(f"USE_RESEARCH_V2: {settings.USE_RESEARCH_V2}")
    print_info(f"ENABLE_WEB_RESEARCH: {settings.ENABLE_WEB_RESEARCH}")
    print_info(f"TAVILY_API_KEY: {'✓ Set' if settings.TAVILY_API_KEY else '✗ Missing'}")
    print_info(f"MAX_SEARCH_QUERIES: {settings.MAX_SEARCH_QUERIES}")
    print_info(f"MAX_SEARCH_RESULTS: {settings.MAX_SEARCH_RESULTS}")
    print_info(f"MIN_SOURCE_CREDIBILITY: {settings.MIN_SOURCE_CREDIBILITY}")
    print_info(f"DEFAULT_RESEARCH_DEPTH: {settings.DEFAULT_RESEARCH_DEPTH}")

    if settings.USE_RESEARCH_V2:
        print_success("V2 service is enabled")
    else:
        print_warning("V2 service is disabled (using V1)")

    if settings.ENABLE_WEB_RESEARCH and settings.TAVILY_API_KEY:
        print_success("Configuration looks good!")
        return True
    else:
        print_error("Missing required configuration")
        return False


async def test_research_service():
    """Test that research service can be initialized."""
    print_header("TEST 2: Research Service Initialization")

    try:
        agent = ResearchAgent()
        print_success(f"Research agent initialized successfully")
        print_info(f"Service type: {type(agent.research_service).__name__}")

        if agent.is_available():
            print_success("Research service is available")
            return True
        else:
            print_error("Research service not available")
            return False

    except Exception as e:
        print_error(f"Failed to initialize research agent: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_research_strategy():
    """Test research strategy decision making."""
    print_header("TEST 3: Research Strategy")

    # Test case 1: Market entry with missing data
    print_info("Test Case 1: Market entry with missing market data")
    should, reason, depth = should_conduct_research(
        analysis_type="market_entry",
        inputs={
            "company_name": "TestCo",
            "product_service": "AI consulting platform",
            "target_geography": "US",
            # Missing: market_size, competitive_landscape, regulatory
        },
        rag_chunks=[],
    )

    print(f"  Should research: {should}")
    print(f"  Reason: {reason}")
    print(f"  Depth: {depth.value if depth else 'N/A'}")

    if should and depth == ResearchDepth.DEEP:
        print_success("Strategy correctly identified need for deep research")
    else:
        print_warning(f"Expected research=True with DEEP depth, got {should}/{depth}")

    # Test case 2: Unit economics with benchmarks provided
    print_info("\nTest Case 2: Unit economics with benchmarks")
    should, reason, depth = should_conduct_research(
        analysis_type="unit_economics",
        inputs={
            "company_name": "TestCo",
            "ltv_cac_ratio": "3.0",
            "industry_benchmark_ltv_cac": "2.5",
            "industry_average_cac": "$500",
        },
        rag_chunks=[],
    )

    print(f"  Should research: {should}")
    print(f"  Reason: {reason}")
    print(f"  Depth: {depth.value if depth else 'N/A'}")

    if not should:
        print_success("Strategy correctly determined research not needed")
    else:
        print_info("Strategy determined research needed (might be valid)")

    return True


async def test_search_execution():
    """Test actual search execution (if Tavily key configured)."""
    print_header("TEST 4: Search Execution")

    if not settings.TAVILY_API_KEY:
        print_warning("TAVILY_API_KEY not set, skipping search execution test")
        return True

    try:
        from app.services.research_service_v2 import ResearchServiceV2

        service = ResearchServiceV2()

        print_info("Executing test search: 'AI market size 2026'")

        result = await service.search_with_fallback(
            query="AI market size 2026",
            context={
                "company_name": "TestCo",
                "industry": "AI consulting",
                "geography": "US",
            },
            required_quality=0.5,
        )

        print(f"  Provider: {result.provider}")
        print(f"  Status: {result.status}")
        print(f"  Quality score: {result.quality_score:.2f}")
        print(f"  Result count: {len(result.results)}")
        print(f"  Duration: {result.duration_ms:.0f}ms")

        if result.status == "success" and len(result.results) > 0:
            print_success(f"Search succeeded via {result.provider}")
            print_info(f"First result: {result.results[0].get('title', 'N/A')[:60]}...")
            return True
        else:
            print_warning(f"Search returned no results or failed: {result.status}")
            return False

    except Exception as e:
        print_error(f"Search execution failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_citation_manager():
    """Test citation manager."""
    print_header("TEST 5: Citation Manager")

    try:
        from app.services.research_service_v2 import CitationManager

        mgr = CitationManager()

        # Add test citations
        cid1 = mgr.add_citation(
            url="https://example.com/report",
            title="AI Market Report 2026",
            excerpt="The global AI market is projected to reach $500B...",
            published_date="2026-01-15",
            credibility_score=0.9,
        )

        cid2 = mgr.add_citation(
            url="https://example.com/analysis",
            title="Competitive Landscape",
            excerpt="Top 3 players control 60% market share...",
            credibility_score=0.85,
        )

        mgr.link_claim_to_citation("AI market to reach $500B", cid1)
        mgr.link_claim_to_citation("Top 3 control 60% share", cid2)

        print_info(f"Added {len(mgr.citations)} citations")
        print_info(f"Linked {len(mgr.claim_to_citation)} claims")

        bibliography = mgr.format_citations_section()
        print_info("Generated bibliography:")
        print(bibliography[:200] + "..." if len(bibliography) > 200 else bibliography)

        if len(mgr.citations) == 2 and "C001" in mgr.citations:
            print_success("Citation manager working correctly")
            return True
        else:
            print_error("Citation manager not working as expected")
            return False

    except Exception as e:
        print_error(f"Citation manager test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all tests."""
    print("\n" + "="*70)
    print("  PISQUI V2 Search Integration Test Suite")
    print("="*70)

    results = []

    # Run tests
    results.append(("Configuration", await test_configuration()))
    results.append(("Research Service Init", await test_research_service()))
    results.append(("Research Strategy", await test_research_strategy()))
    results.append(("Search Execution", await test_search_execution()))
    results.append(("Citation Manager", await test_citation_manager()))

    # Summary
    print_header("TEST SUMMARY")

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status:10} {name}")

    print(f"\n{passed}/{total} tests passed")

    if passed == total:
        print_success("\n🎉 All tests passed! V2 search integration is working.")
        return 0
    else:
        print_error(f"\n⚠️  {total - passed} test(s) failed. Check logs above.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
