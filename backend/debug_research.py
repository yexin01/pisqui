#!/usr/bin/env python3
"""
Debug script to diagnose why research is returning 0 findings.

Usage:
    python debug_research.py
"""

import asyncio
import sys
import os
import logging

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Enable debug logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from app.config import settings
from app.agents.research import ResearchAgent


async def debug_research():
    """Run a simple research test with detailed logging."""
    print("\n" + "="*70)
    print("  Research Debug - Finding why we get 0 findings")
    print("="*70 + "\n")

    # Configuration
    print(f"✓ USE_RESEARCH_V2: {settings.USE_RESEARCH_V2}")
    print(f"✓ ENABLE_WEB_RESEARCH: {settings.ENABLE_WEB_RESEARCH}")
    print(f"✓ MAX_SEARCH_QUERIES: {settings.MAX_SEARCH_QUERIES}")
    print(f"✓ MAX_SEARCH_RESULTS: {settings.MAX_SEARCH_RESULTS}")
    print(f"✓ MIN_SOURCE_CREDIBILITY: {settings.MIN_SOURCE_CREDIBILITY}")
    print(f"✓ TAVILY_API_KEY: {'SET' if settings.TAVILY_API_KEY else 'MISSING'}\n")

    # Initialize agent
    print("Initializing ResearchAgent...")
    agent = ResearchAgent()
    print(f"✓ Agent initialized: {type(agent.research_service).__name__}\n")

    # Test inputs
    company_inputs = {
        "company_name": "TechStartup Inc",
        "product_service": "AI-powered consulting platform",
        "industry": "Technology Consulting",
        "target_geography": "United States",
        "home_market": "US",
        "target_customer_type": "Enterprise",
    }

    context = {
        "problem_framing": "Should TechStartup Inc enter the US enterprise consulting market?",
        "scope": "Market entry analysis for AI consulting platform",
    }

    print("Test inputs:")
    print(f"  Company: {company_inputs['company_name']}")
    print(f"  Industry: {company_inputs['industry']}")
    print(f"  Geography: {company_inputs['target_geography']}\n")

    # Run analysis
    print("="*70)
    print("Starting research analysis...")
    print("="*70 + "\n")

    try:
        output = await agent.analyze(
            analysis_type="market_entry",
            company_inputs=company_inputs,
            context=context,
        )

        print("\n" + "="*70)
        print("RESULTS")
        print("="*70 + "\n")

        print(f"Queries executed: {len(output.queries_executed)}")
        for i, query in enumerate(output.queries_executed, 1):
            print(f"  {i}. {query}")

        print(f"\nSources consulted: {output.sources_consulted}")
        print(f"Findings collected: {len(output.findings)}")

        if output.findings:
            print("\nFindings:")
            for i, finding in enumerate(output.findings[:5], 1):
                print(f"\n  {i}. {finding.claim[:100]}...")
                print(f"     Source: {finding.source_title}")
                print(f"     Confidence: {finding.confidence}")
                print(f"     Relevance: {finding.relevance_score:.2f}")
        else:
            print("\n⚠️  NO FINDINGS COLLECTED - This is the problem!")

        print(f"\nGaps filled: {len(output.gaps_filled)}")
        for gap in output.gaps_filled:
            print(f"  ✓ {gap}")

        print(f"\nGaps remaining: {len(output.gaps_remaining)}")
        for gap in output.gaps_remaining:
            print(f"  ✗ {gap}")

        print(f"\nOverall confidence: {output.confidence}")

        # Diagnosis
        print("\n" + "="*70)
        print("DIAGNOSIS")
        print("="*70 + "\n")

        if len(output.findings) == 0:
            print("❌ ISSUE CONFIRMED: 0 findings collected")
            print("\nPossible causes:")
            print("  1. Search returned no results")
            print("  2. All results filtered out by credibility threshold")
            print("  3. Finding extraction failed")
            print("  4. Tavily API key invalid or rate limited")
            print("\nCheck the debug logs above for ERROR or WARNING messages.")

            if output.sources_consulted == 0:
                print("\n⚠️  0 sources consulted - search is not working!")
                print("    → Check Tavily API key")
                print("    → Check internet connection")
            elif output.sources_consulted > 0:
                print(f"\n⚠️  {output.sources_consulted} sources found but 0 findings extracted!")
                print("    → Finding extraction is failing")
                print("    → Check LLM extraction logic")
        else:
            print(f"✅ Working correctly: {len(output.findings)} findings collected")

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(debug_research())
