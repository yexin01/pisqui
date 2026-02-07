"""
Web Research Service - Integrates with Tavily AI for web search.

Responsibilities:
- Execute web searches via Tavily API
- Rank and filter sources by credibility
- Extract relevant information with citations
- Track source metadata for references
"""

import asyncio
import re
from typing import List, Dict, Any, Optional
from datetime import datetime
from urllib.parse import urlparse
import logging

# Tavily AI for web search
try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False
    logging.warning("Tavily not installed. Install tavily-python for web research support.")

# OpenAI for information extraction
import openai
import json

from app.config import settings

logger = logging.getLogger(__name__)


class ResearchService:
    """
    Web research service using Tavily AI.

    Provides web search capabilities with source ranking,
    credibility scoring, and structured information extraction.
    """

    # High-credibility domains to prioritize
    TRUSTED_DOMAINS = [
        "bloomberg.com", "reuters.com", "wsj.com", "ft.com",
        "forbes.com", "economist.com", "businessinsider.com",
        "mckinsey.com", "bcg.com", "bain.com", "deloitte.com",
        "gartner.com", "forrester.com", "idc.com",
        "hbr.org", "sloanreview.mit.edu",
        "techcrunch.com", "venturebeat.com", "theverge.com",
        "gov", "edu"  # Government and educational domains
    ]

    # Domains to exclude
    EXCLUDED_DOMAINS = [
        "pinterest.com", "instagram.com", "facebook.com",
        "twitter.com", "reddit.com", "quora.com",
        "yahoo.com/answers", "ask.com"
    ]

    def __init__(self):
        """Initialize research service with Tavily and OpenAI clients."""
        if not TAVILY_AVAILABLE:
            logger.warning("Tavily not available - web research will not work")
            self.tavily_client = None
        elif not settings.TAVILY_API_KEY:
            logger.warning("TAVILY_API_KEY not configured - web research disabled")
            self.tavily_client = None
        else:
            self.tavily_client = TavilyClient(api_key=settings.TAVILY_API_KEY)

        self.openai_client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    def is_available(self) -> bool:
        """Check if research service is available."""
        return self.tavily_client is not None

    async def search(
        self,
        query: str,
        max_results: int = None,
        search_depth: str = "advanced"
    ) -> List[Dict[str, Any]]:
        """
        Execute web search using Tavily AI.

        Args:
            query: Search query
            max_results: Maximum number of results (default from settings)
            search_depth: "basic" or "advanced" (default: advanced)

        Returns:
            List of search results with metadata

        Raises:
            RuntimeError: If Tavily is not available
        """
        if not self.is_available():
            raise RuntimeError("Tavily research service is not available")

        max_results = max_results or settings.MAX_SEARCH_RESULTS

        try:
            logger.info(f"Executing Tavily search: {query}")

            response = await asyncio.to_thread(
                self.tavily_client.search,
                query=query,
                search_depth=search_depth,
                max_results=max_results,
                include_domains=None,  # Let Tavily decide, we'll filter after
                exclude_domains=self.EXCLUDED_DOMAINS
            )

            results = response.get("results", [])
            logger.info(f"Found {len(results)} results for query: {query}")

            return results

        except Exception as e:
            logger.error(f"Error in Tavily search: {e}")
            return []

    def _extract_domain(self, url: str) -> str:
        """
        Extract domain from URL.

        Args:
            url: Full URL

        Returns:
            Domain name (e.g., "example.com")
        """
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            # Remove www. prefix
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except Exception:
            return ""

    def _is_trusted_domain(self, domain: str) -> bool:
        """
        Check if domain is in trusted list.

        Args:
            domain: Domain name

        Returns:
            True if trusted
        """
        domain_lower = domain.lower()
        return any(
            domain_lower.endswith(trusted) or domain_lower == trusted
            for trusted in self.TRUSTED_DOMAINS
        )

    def _calculate_credibility(self, result: Dict[str, Any]) -> float:
        """
        Calculate credibility score for a source (0-1).

        Factors:
        - Tavily relevance score (40%)
        - Domain authority (30%)
        - Recency (20%)
        - Content depth (10%)

        Args:
            result: Search result from Tavily

        Returns:
            Credibility score (0-1)
        """
        score = 0.0

        # Factor 1: Tavily relevance score (40%)
        tavily_score = result.get("score", 0)
        score += tavily_score * 0.4

        # Factor 2: Domain credibility (30%)
        domain = self._extract_domain(result.get("url", ""))
        if self._is_trusted_domain(domain):
            score += 0.3
        elif domain.endswith(".gov") or domain.endswith(".edu"):
            score += 0.25
        elif len(domain) > 0:
            score += 0.1  # Some credit for having a valid domain

        # Factor 3: Recency (20%)
        published_date = result.get("published_date")
        if published_date:
            try:
                pub_date = datetime.fromisoformat(published_date.replace('Z', '+00:00'))
                age_days = (datetime.now() - pub_date.replace(tzinfo=None)).days

                if age_days < 180:  # Within 6 months
                    score += 0.2
                elif age_days < 365:  # Within 1 year
                    score += 0.15
                elif age_days < 730:  # Within 2 years
                    score += 0.1
            except Exception as e:
                logger.debug(f"Could not parse date {published_date}: {e}")

        # Factor 4: Content depth (10%)
        content_length = len(result.get("content", ""))
        if content_length > 2000:
            score += 0.1
        elif content_length > 1000:
            score += 0.05
        elif content_length > 500:
            score += 0.03

        return min(score, 1.0)

    async def rank_sources(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Rank sources by credibility and add credibility scores.

        Args:
            results: List of search results

        Returns:
            Sorted list with credibility_score added to each result
        """
        # Calculate credibility for each result
        for result in results:
            result["credibility_score"] = self._calculate_credibility(result)

        # Sort by credibility score (descending)
        ranked = sorted(results, key=lambda x: x.get("credibility_score", 0), reverse=True)

        logger.info(f"Ranked {len(ranked)} sources by credibility")
        return ranked

    async def filter_by_credibility(
        self,
        results: List[Dict[str, Any]],
        min_score: float = None
    ) -> List[Dict[str, Any]]:
        """
        Filter results by minimum credibility score.

        Args:
            results: List of search results with credibility_score
            min_score: Minimum credibility score (default from settings)

        Returns:
            Filtered list of results
        """
        min_score = min_score or settings.MIN_SOURCE_CREDIBILITY

        filtered = [r for r in results if r.get("credibility_score", 0) >= min_score]

        logger.info(f"Filtered to {len(filtered)}/{len(results)} sources with credibility >= {min_score}")
        return filtered

    async def extract_structured_info(
        self,
        source: Dict[str, Any],
        extraction_prompt: str
    ) -> Dict[str, Any]:
        """
        Extract structured information from web source using LLM.

        Args:
            source: Search result with content
            extraction_prompt: Specific extraction instructions

        Returns:
            Extracted structured data with source metadata
        """
        try:
            system_prompt = """You are a research analyst extracting factual information from web sources.

Extract ONLY factual, verifiable information. Include:
- Specific claims with supporting data
- Direct quotes where relevant
- Clear attribution

Mark anything inferred or uncertain. Do not speculate."""

            user_prompt = f"""Extract relevant information from this source:

SOURCE: {source.get('title', 'Untitled')}
URL: {source.get('url', 'Unknown')}
PUBLISHED: {source.get('published_date', 'Unknown')}

CONTENT:
{source.get('content', '')[:5000]}

{extraction_prompt}

Return as structured JSON with:
- key_facts: List of factual statements
- data_points: List of specific numbers/metrics
- quotes: List of relevant direct quotes
- confidence: Overall confidence in extraction (0-1)"""

            response = await self.openai_client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
                max_tokens=1000
            )

            extracted = json.loads(response.choices[0].message.content)

            # Add source metadata
            extracted["_source"] = {
                "url": source.get("url"),
                "title": source.get("title"),
                "published_date": source.get("published_date"),
                "credibility_score": source.get("credibility_score", 0),
                "domain": self._extract_domain(source.get("url", ""))
            }

            return extracted

        except Exception as e:
            logger.error(f"Error extracting structured info: {e}")
            return {
                "error": str(e),
                "key_facts": [],
                "data_points": [],
                "quotes": [],
                "confidence": 0.0,
                "_source": source
            }

    async def search_and_extract(
        self,
        query: str,
        extraction_prompt: str,
        max_results: int = None,
        min_credibility: float = None
    ) -> List[Dict[str, Any]]:
        """
        Execute search, rank sources, and extract structured information.

        This is a convenience method that combines search, ranking, filtering,
        and extraction in one call.

        Args:
            query: Search query
            extraction_prompt: Instructions for information extraction
            max_results: Maximum search results
            min_credibility: Minimum credibility threshold

        Returns:
            List of extracted information with source metadata
        """
        # Execute search
        results = await self.search(query, max_results)

        if not results:
            logger.warning(f"No search results found for: {query}")
            return []

        # Rank and filter
        ranked = await self.rank_sources(results)
        filtered = await self.filter_by_credibility(ranked, min_credibility)

        if not filtered:
            logger.warning(f"No sources met credibility threshold for: {query}")
            return []

        # Extract information from top sources
        extractions = []
        for source in filtered[:5]:  # Limit to top 5 for extraction
            extracted = await self.extract_structured_info(source, extraction_prompt)
            extractions.append(extracted)

        logger.info(f"Extracted information from {len(extractions)} sources")
        return extractions

    def format_source_citation(self, source: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format source for citation tracking.

        Args:
            source: Search result with metadata

        Returns:
            Citation-ready dictionary
        """
        return {
            "source_type": "web",
            "source_url": source.get("url"),
            "source_title": source.get("title"),
            "published_date": source.get("published_date"),
            "author": source.get("author"),  # Tavily may not provide this
            "credibility_score": source.get("credibility_score", 0.0),
            "excerpt": source.get("content", "")[:500]  # First 500 chars
        }

    async def generate_search_queries(
        self,
        gaps: List[str],
        context: Dict[str, Any]
    ) -> List[str]:
        """
        Generate targeted search queries for knowledge gaps using LLM.

        Args:
            gaps: List of identified knowledge gaps
            context: Analysis context (company, industry, etc.)

        Returns:
            List of optimized search queries
        """
        try:
            prompt = f"""Generate 2-3 specific search queries to fill these knowledge gaps:

GAPS:
{chr(10).join(f"- {gap}" for gap in gaps)}

CONTEXT:
- Company: {context.get('company_name', 'Unknown')}
- Industry: {context.get('industry', 'Unknown')}
- Analysis Type: {context.get('analysis_type', 'Unknown')}

Generate queries that will find:
- Recent, factual information (2023-2025)
- Industry reports, market research, expert analyses
- Credible news sources (avoid social media)
- Specific data points (market size, growth rates, trends)

Return JSON: {{"queries": ["query1", "query2", "query3"]}}

Make queries specific and targeted. Include industry terms and timeframes where relevant."""

            response = await self.openai_client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are a research expert creating effective search queries."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
                max_tokens=500
            )

            result = json.loads(response.choices[0].message.content)
            queries = result.get("queries", [])

            logger.info(f"Generated {len(queries)} search queries for {len(gaps)} gaps")
            return queries

        except Exception as e:
            logger.error(f"Error generating search queries: {e}")
            # Fallback: create simple queries from gaps
            return [f"{gap} {context.get('industry', '')}" for gap in gaps[:3]]
