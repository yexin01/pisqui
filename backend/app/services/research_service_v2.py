"""
Enhanced Web Research Service with Multi-Provider Fallback

This is the V2 implementation with:
- Multi-provider fallback (Tavily → OpenAI → SerpAPI)
- Query refinement on poor results
- Semantic search integration
- Citation tracking
- Comprehensive metrics

Migration path: Gradual replacement of research_service.py
Can be enabled via feature flag: USE_RESEARCH_V2=true
"""

import asyncio
import time
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
from enum import Enum
from urllib.parse import urlparse
import json

logger = logging.getLogger(__name__)

# Search providers
try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False

# OpenAI for native search and LLM operations
import openai

# Legacy service for backward compatibility
from app.services.research_service import ResearchService as ResearchServiceV1

from app.config import settings


# ============================================================================
# Data Models
# ============================================================================

class SearchProvider(Enum):
    """Available search providers."""
    TAVILY = "tavily"
    OPENAI = "openai"
    SERPAPI = "serpapi"


class ResearchDepth(Enum):
    """Research depth levels."""
    NONE = "none"
    BASIC = "basic"
    STANDARD = "standard"
    DEEP = "deep"


@dataclass
class ResearchResult:
    """Result from a search operation."""
    query: str
    results: List[Dict[str, Any]]
    quality_score: float
    provider: str
    status: str  # success, timeout, error, clarification_needed
    message: Optional[str] = None
    duration_ms: float = 0.0


@dataclass
class HybridSearchResult:
    """Combined web + RAG search result."""
    query: str
    total_chunks: int
    web_count: int
    rag_count: int
    chunks: List[Dict[str, Any]]


# ============================================================================
# Citation Manager
# ============================================================================

@dataclass
class Citation:
    """A single citation/source."""
    id: str
    url: str
    title: str
    excerpt: str
    published_date: Optional[str]
    credibility_score: float
    accessed_date: str


class CitationManager:
    """Manage citations from research through to final report."""

    def __init__(self):
        self.citations: Dict[str, Citation] = {}
        self.claim_to_citation: Dict[str, List[str]] = {}

    def add_citation(
        self,
        url: str,
        title: str,
        excerpt: str,
        published_date: Optional[str] = None,
        credibility_score: float = 0.0,
    ) -> str:
        """
        Add citation and return citation ID.

        Returns: citation_id (e.g., "C001", "C002")
        """
        citation_id = f"C{len(self.citations) + 1:03d}"

        self.citations[citation_id] = Citation(
            id=citation_id,
            url=url,
            title=title,
            excerpt=excerpt[:500],
            published_date=published_date,
            credibility_score=credibility_score,
            accessed_date=datetime.now().isoformat(),
        )

        return citation_id

    def link_claim_to_citation(self, claim: str, citation_id: str):
        """Link a factual claim to its source citation."""
        if claim not in self.claim_to_citation:
            self.claim_to_citation[claim] = []
        self.claim_to_citation[claim].append(citation_id)

    def format_citations_section(self) -> str:
        """Generate bibliography section for report appendix."""
        if not self.citations:
            return ""

        lines = ["## Sources and Citations\n"]

        for cid, citation in sorted(self.citations.items()):
            date_str = citation.published_date or "Date unknown"
            lines.append(
                f"**[{cid}]** {citation.title}. "
                f"{date_str}. "
                f"Retrieved {citation.accessed_date[:10]}. "
                f"<{citation.url}>\n"
            )

        return "\n".join(lines)

    def get_citation_for_claim(self, claim: str) -> List[str]:
        """Get citation IDs for a given claim."""
        return self.claim_to_citation.get(claim, [])


# ============================================================================
# Search Metrics
# ============================================================================

class SearchMetrics:
    """Track search operation metrics."""

    def __init__(self):
        self.searches: List[Dict[str, Any]] = []

    def record_search(
        self,
        provider: str,
        query: str,
        success: bool,
        duration_ms: float,
        result_count: int,
        avg_credibility: float,
        error: Optional[str] = None,
    ):
        """Record a search operation."""
        self.searches.append({
            "provider": provider,
            "query": query[:100],
            "success": success,
            "duration_ms": duration_ms,
            "result_count": result_count,
            "avg_credibility": avg_credibility,
            "error": error,
            "timestamp": datetime.now().isoformat(),
        })

        # Log structured event
        logger.info(json.dumps({
            "event": "search.completed" if success else "search.failed",
            "provider": provider,
            "query": query[:100],
            "result_count": result_count,
            "avg_credibility": avg_credibility,
            "duration_ms": duration_ms,
            "error": error,
        }))

    def get_summary(self) -> Dict[str, Any]:
        """Get metrics summary."""
        if not self.searches:
            return {"total_searches": 0}

        total = len(self.searches)
        successes = sum(1 for s in self.searches if s["success"])

        provider_stats = {}
        for provider in set(s["provider"] for s in self.searches):
            provider_searches = [s for s in self.searches if s["provider"] == provider]
            provider_successes = sum(1 for s in provider_searches if s["success"])
            provider_stats[provider] = {
                "total": len(provider_searches),
                "success_rate": provider_successes / len(provider_searches) if provider_searches else 0,
            }

        return {
            "total_searches": total,
            "success_rate": successes / total,
            "avg_duration_ms": sum(s["duration_ms"] for s in self.searches) / total,
            "avg_result_count": sum(s["result_count"] for s in self.searches) / total,
            "avg_credibility": sum(s["avg_credibility"] for s in self.searches if s["success"]) / successes if successes > 0 else 0,
            "provider_stats": provider_stats,
        }


# ============================================================================
# Query Templates
# ============================================================================

QUERY_TEMPLATES = {
    "market_size": [
        "{industry} market size revenue {geography} {year}",
        "{industry} addressable market TAM SAM {geography} {year}",
        "{industry} market value forecast {geography} {year}",
    ],
    "competitive_landscape": [
        "{industry} top companies market leaders {geography} {year}",
        "{industry} market share competitors ranking {geography}",
        "{industry} competitive analysis key players {geography}",
    ],
    "regulatory": [
        "{industry} regulations compliance requirements {geography} {year}",
        "{industry} legal framework licensing {geography}",
        "{industry} regulatory changes {geography} {year}",
    ],
    "pricing_benchmarks": [
        "{industry} pricing benchmarks average cost {geography} {year}",
        "{industry} pricing models subscription fees {geography}",
        "{industry} price comparison industry rates {geography}",
    ],
    "industry_trends": [
        "{industry} industry trends growth drivers {year}",
        "{industry} market outlook forecast {geography} {year}",
        "{industry} emerging trends technology shifts {year}",
    ],
    "customer_behavior": [
        "{industry} customer preferences buying behavior {geography}",
        "{industry} buyer decision criteria enterprise {geography}",
        "{industry} customer demand patterns {geography} {year}",
    ],
}


# ============================================================================
# Enhanced Research Service
# ============================================================================

class ResearchServiceV2:
    """
    Enhanced research service with multi-provider fallback.

    Features:
    - Multi-provider search (Tavily → OpenAI → SerpAPI)
    - Query refinement on poor results
    - Semantic search integration
    - Citation tracking
    - Comprehensive metrics
    """

    # Inherit domain lists from V1
    TRUSTED_DOMAINS = ResearchServiceV1.TRUSTED_DOMAINS
    EXCLUDED_DOMAINS = ResearchServiceV1.EXCLUDED_DOMAINS

    def __init__(self):
        """Initialize research service with all providers."""
        # Tavily
        self.tavily_client = None
        if TAVILY_AVAILABLE and settings.TAVILY_API_KEY:
            self.tavily_client = TavilyClient(api_key=settings.TAVILY_API_KEY)

        # OpenAI
        self.openai_client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        # Metrics and citations
        self.metrics = SearchMetrics()
        self.citation_mgr = CitationManager()

        # V1 fallback (for legacy methods)
        self.v1_service = ResearchServiceV1()

    def is_available(self) -> bool:
        """Check if at least one search provider is available."""
        return (
            self.tavily_client is not None
            or settings.OPENAI_API_KEY
        )

    # ========================================================================
    # Multi-Provider Search with Fallback
    # ========================================================================

    async def search_with_fallback(
        self,
        query: str,
        context: Dict[str, Any],
        required_quality: float = 0.6,
        max_retries: int = 1,
    ) -> ResearchResult:
        """
        Execute search with multi-level fallback.

        Level 1: Primary provider (Tavily)
        Level 2: Secondary provider (OpenAI)
        Level 3: Query refinement + retry Level 1
        Level 4: Mark for clarification
        """
        providers = []

        # Build provider list based on availability
        if self.tavily_client:
            providers.append((SearchProvider.TAVILY, 10.0))
        if settings.OPENAI_API_KEY:
            providers.append((SearchProvider.OPENAI, 15.0))

        # Try each provider
        for provider, timeout in providers:
            result = await self._try_provider(provider, query, context, timeout)

            if result.quality_score >= required_quality:
                logger.info(
                    f"Search succeeded via {provider.value} "
                    f"(quality={result.quality_score:.2f})"
                )
                return result

            logger.warning(
                f"{provider.value} result quality low "
                f"({result.quality_score:.2f}), trying next provider"
            )

        # All providers failed - try query refinement if retries remaining
        if max_retries > 0 and providers:
            logger.info("All providers failed, trying query refinement")
            refined_query = await self._refine_query(query, result, context)

            if refined_query != query:
                logger.info(f"Refined query: '{query}' → '{refined_query}'")
                return await self.search_with_fallback(
                    refined_query,
                    context,
                    required_quality,
                    max_retries - 1,
                )

        # Exhausted all options
        logger.error(f"All search attempts failed for query: {query}")
        return ResearchResult(
            query=query,
            results=[],
            quality_score=0.0,
            status="clarification_needed",
            provider="none",
            message=(
                f"Unable to find high-quality sources for '{query}'. "
                f"Please provide more specific search terms or context."
            ),
        )

    async def _try_provider(
        self,
        provider: SearchProvider,
        query: str,
        context: Dict[str, Any],
        timeout: float,
    ) -> ResearchResult:
        """Try a single search provider with timeout."""
        start_time = time.time()

        try:
            # Route to provider-specific method
            if provider == SearchProvider.TAVILY:
                results = await asyncio.wait_for(
                    self._search_tavily(query, context),
                    timeout=timeout,
                )
            elif provider == SearchProvider.OPENAI:
                results = await asyncio.wait_for(
                    self._search_openai(query, context),
                    timeout=timeout,
                )
            else:
                raise ValueError(f"Unknown provider: {provider}")

            duration_ms = (time.time() - start_time) * 1000

            # Assess result quality
            quality = self._assess_result_quality(results)

            # Record metrics
            avg_cred = (
                sum(r.get("credibility_score", 0) for r in results) / len(results)
                if results else 0.0
            )
            self.metrics.record_search(
                provider=provider.value,
                query=query,
                success=True,
                duration_ms=duration_ms,
                result_count=len(results),
                avg_credibility=avg_cred,
            )

            return ResearchResult(
                query=query,
                results=results,
                quality_score=quality["score"],
                provider=provider.value,
                status="success",
                duration_ms=duration_ms,
            )

        except asyncio.TimeoutError:
            duration_ms = (time.time() - start_time) * 1000
            logger.warning(f"{provider.value} search timed out after {timeout}s")

            self.metrics.record_search(
                provider=provider.value,
                query=query,
                success=False,
                duration_ms=duration_ms,
                result_count=0,
                avg_credibility=0.0,
                error="timeout",
            )

            return ResearchResult(
                query=query,
                results=[],
                quality_score=0.0,
                provider=provider.value,
                status="timeout",
                duration_ms=duration_ms,
            )

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"{provider.value} search failed: {e}")

            self.metrics.record_search(
                provider=provider.value,
                query=query,
                success=False,
                duration_ms=duration_ms,
                result_count=0,
                avg_credibility=0.0,
                error=str(e),
            )

            return ResearchResult(
                query=query,
                results=[],
                quality_score=0.0,
                provider=provider.value,
                status="error",
                message=str(e),
                duration_ms=duration_ms,
            )

    # ========================================================================
    # Provider-Specific Search Methods
    # ========================================================================

    async def _search_tavily(
        self,
        query: str,
        context: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Execute search via Tavily AI."""
        if not self.tavily_client:
            raise RuntimeError("Tavily client not available")

        response = await asyncio.to_thread(
            self.tavily_client.search,
            query=query,
            search_depth="advanced",
            max_results=settings.MAX_SEARCH_RESULTS,
            exclude_domains=self.EXCLUDED_DOMAINS,
        )

        results = response.get("results", [])

        # Add credibility scores
        for result in results:
            result["credibility_score"] = self.v1_service._calculate_credibility(result)

        return results

    async def _search_openai(
        self,
        query: str,
        context: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """
        Execute search using OpenAI Responses API with web_search tool.

        Note: This is a placeholder for future OpenAI search integration.
        The Responses API with web_search is in preview and may not be
        available on all accounts.
        """
        # TODO: Implement when OpenAI Responses API with web_search is GA
        # For now, return empty (will fallback to other providers)
        logger.info("OpenAI search not yet implemented, skipping")
        return []

    # ========================================================================
    # Result Quality Assessment
    # ========================================================================

    def _assess_result_quality(self, results: List[Dict]) -> Dict[str, Any]:
        """Assess search result quality."""
        if not results:
            return {"score": 0.0, "issues": ["no_results"]}

        avg_credibility = sum(
            r.get("credibility_score", 0) for r in results
        ) / len(results)

        issues = []
        if len(results) < 3:
            issues.append("insufficient_results")
        if avg_credibility < 0.5:
            issues.append("low_credibility")

        # Combined quality score
        score = min(
            len(results) / settings.MAX_SEARCH_RESULTS,  # Coverage
            avg_credibility,  # Credibility
        )

        return {"score": score, "issues": issues}

    # ========================================================================
    # Query Refinement
    # ========================================================================

    async def _refine_query(
        self,
        original_query: str,
        result: ResearchResult,
        context: Dict[str, Any],
    ) -> str:
        """Use LLM to refine query based on poor results."""
        try:
            issues = []
            if not result.results:
                issues.append("no results found")
            elif result.quality_score < 0.5:
                issues.append("low quality results")

            prompt = f"""The search query "{original_query}" produced {', '.join(issues)}.

Context:
- Company: {context.get('company_name', '')}
- Industry: {context.get('industry', '')}
- Geography: {context.get('target_geography', '')}
- Analysis Type: {context.get('analysis_type', '')}

Generate a refined search query that:
1. Is more specific (add industry terms, geography, timeframe)
2. Uses different keywords (synonyms, related terms)
3. Focuses on authoritative sources (add "report", "analysis", "study", "{datetime.now().year}")

Return ONLY the refined query as plain text (no quotes, no explanation).
"""

            response = await self.openai_client.chat.completions.create(
                model=settings.OPENAI_MODEL_MINI,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a search query optimization expert."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=100,
            )

            refined = response.choices[0].message.content.strip().strip('"\'')
            return refined if refined else original_query

        except Exception as e:
            logger.error(f"Query refinement failed: {e}")
            return original_query

    # ========================================================================
    # Hybrid Query Generation (Templates + LLM)
    # ========================================================================

    async def generate_search_queries(
        self,
        gaps: List[str],
        context: Dict[str, Any],
    ) -> List[str]:
        """
        Generate search queries using hybrid approach: templates + LLM.

        NOTE: V2 implementation uses template-based queries for better specificity.
        """
        # Extract context for template filling
        industry = context.get("industry", "")
        geography = context.get("target_geography", context.get("geography", ""))
        company = context.get("company_name", "")
        year = datetime.now().year

        template_queries = []

        # Generate from templates based on gap classification
        for gap in gaps[:5]:  # Check all gaps
            domain = self._classify_gap_domain(gap)
            templates = QUERY_TEMPLATES.get(domain, [])

            if templates:
                # Use first template from each domain
                template = templates[0]
                try:
                    query = template.format(
                        industry=industry,
                        geography=geography,
                        year=year,
                        product_category=industry,  # Fallback
                    )
                    # Clean up extra spaces
                    query = " ".join(query.split())
                    if query and len(query) > 10:  # Ensure meaningful query
                        template_queries.append(query)
                        logger.debug(f"Template query for '{domain}': {query}")
                except (KeyError, ValueError) as e:
                    logger.debug(f"Template format error for '{domain}': {e}")

        # If templates didn't generate enough, use LLM
        if len(template_queries) < settings.MAX_SEARCH_QUERIES:
            try:
                llm_queries = await self._generate_llm_queries(gaps, context)
                template_queries.extend(llm_queries)
            except Exception as e:
                logger.error(f"LLM query generation failed: {e}")

        # Deduplicate and limit
        seen = set()
        unique_queries = []
        for q in template_queries:
            q_lower = q.lower()
            if q_lower not in seen:
                seen.add(q_lower)
                unique_queries.append(q)

        final_queries = unique_queries[:settings.MAX_SEARCH_QUERIES]
        logger.info(f"Generated {len(final_queries)} queries: {final_queries}")
        return final_queries

    def _classify_gap_domain(self, gap: str) -> str:
        """Classify gap into a domain for template selection."""
        gap_lower = gap.lower()

        if any(kw in gap_lower for kw in ["market size", "market growth", "tam", "sam"]):
            return "market_size"
        elif any(kw in gap_lower for kw in ["competitor", "competitive", "market share"]):
            return "competitive_landscape"
        elif any(kw in gap_lower for kw in ["regulation", "legal", "compliance"]):
            return "regulatory"
        elif any(kw in gap_lower for kw in ["pricing", "price", "cost"]):
            return "pricing_benchmarks"
        elif any(kw in gap_lower for kw in ["trend", "outlook", "future"]):
            return "industry_trends"
        elif any(kw in gap_lower for kw in ["customer", "buyer", "preference"]):
            return "customer_behavior"
        else:
            return "general"

    async def _generate_llm_queries(
        self,
        gaps: List[str],
        context: Dict[str, Any],
    ) -> List[str]:
        """Generate queries using LLM (fallback to V1 method)."""
        return await self.v1_service.generate_search_queries(gaps, context)

    # ========================================================================
    # Legacy V1 Methods (Enhanced with V2 Logic)
    # ========================================================================

    async def search(
        self,
        query: str,
        max_results: int = None,
        search_depth: str = "advanced",
    ) -> List[Dict[str, Any]]:
        """
        Legacy V1 search method - now uses V2 search_with_fallback for better reliability.

        This ensures that when research agent calls search(), it automatically
        gets multi-provider fallback.
        """
        # Use V2 fallback logic instead of direct V1 delegation
        result = await self.search_with_fallback(
            query=query,
            context={},
            required_quality=settings.MIN_SOURCE_CREDIBILITY,
        )

        # Return results in V1 format (list of dicts)
        if result.status == "success":
            logger.info(
                f"V2 search succeeded via {result.provider}: "
                f"{len(result.results)} results, quality={result.quality_score:.2f}"
            )
            return result.results
        else:
            logger.warning(
                f"V2 search failed: status={result.status}, "
                f"provider={result.provider}, message={result.message}"
            )
            return []

    async def rank_sources(self, results: List[Dict]) -> List[Dict]:
        """Delegate to V1."""
        return await self.v1_service.rank_sources(results)

    async def filter_by_credibility(
        self, results: List[Dict], min_score: float = None
    ) -> List[Dict]:
        """Delegate to V1."""
        return await self.v1_service.filter_by_credibility(results, min_score)

    def format_source_citation(self, source: Dict[str, Any]) -> Dict[str, Any]:
        """Delegate to V1."""
        return self.v1_service.format_source_citation(source)
