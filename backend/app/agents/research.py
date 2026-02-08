"""
Research Agent - Conducts web research to fill knowledge gaps.

Responsibilities:
- Identify missing critical information in company data
- Generate precise search queries
- Execute web searches via ResearchService
- Evaluate source credibility
- Extract relevant facts with citations
- Mark uncertainty clearly
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
import logging
import json

import openai
from app.config import settings, get_model_for_task
from app.agents.base_with_retry import RetryMixin
from app.services.research_service import ResearchService

# Import V2 service if available
try:
    from app.services.research_service_v2 import ResearchServiceV2
    V2_AVAILABLE = True
except ImportError:
    V2_AVAILABLE = False
    logger.warning("ResearchServiceV2 not available, using V1")

logger = logging.getLogger(__name__)


# ============================================================================
# Output Models
# ============================================================================

class ResearchFinding(BaseModel):
    """A single research finding from web search."""
    claim: str = Field(description="The factual claim or information found")
    source_url: str = Field(description="URL of the source")
    source_title: str = Field(description="Title of the source")
    source_date: Optional[str] = Field(default=None, description="Publication date if available")
    confidence: str = Field(description="High, Medium, or Low confidence in this finding")
    relevance_score: float = Field(description="How relevant this is to the analysis (0-1)")
    excerpt: str = Field(description="Relevant excerpt from the source")
    credibility_score: float = Field(default=0.0, description="Source credibility (0-1)")


class ResearchOutput(BaseModel):
    """Output from Research Agent."""
    agent_name: str = Field(default="Research Agent")
    queries_executed: List[str] = Field(description="Search queries that were executed")
    findings: List[ResearchFinding] = Field(description="Research findings with citations")
    gaps_filled: List[str] = Field(description="Knowledge gaps that were filled")
    gaps_remaining: List[str] = Field(description="Knowledge gaps that could not be filled")
    sources_consulted: int = Field(description="Total number of sources consulted")
    confidence: str = Field(description="Overall confidence: High, Medium, Low")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "agent_name": self.agent_name,
            "queries_executed": self.queries_executed,
            "findings": [f.model_dump() for f in self.findings],
            "gaps_filled": self.gaps_filled,
            "gaps_remaining": self.gaps_remaining,
            "sources_consulted": self.sources_consulted,
            "confidence": self.confidence
        }


# ============================================================================
# Research Agent
# ============================================================================

class ResearchAgent(RetryMixin):
    """
    Research Agent conducts targeted web research to fill knowledge gaps.

    Used by orchestrator when data completeness is insufficient for
    high-quality analysis.
    """

    def __init__(self):
        """Initialize Research Agent with OpenAI and ResearchService."""
        self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.openai_client = self.client  # backward compat

        # Use V2 service if enabled and available
        if settings.USE_RESEARCH_V2 and V2_AVAILABLE:
            logger.info("Using ResearchServiceV2 (multi-provider with fallback)")
            self.research_service = ResearchServiceV2()
        else:
            logger.info("Using ResearchService V1 (Tavily only)")
            self.research_service = ResearchService()

    def is_available(self) -> bool:
        """Check if research capabilities are available."""
        return self.research_service.is_available()

    async def analyze(
        self,
        analysis_type: str,
        company_inputs: Dict[str, Any],
        context: Dict[str, Any]
    ) -> ResearchOutput:
        """
        Conduct web research to fill knowledge gaps.

        Args:
            analysis_type: Type of analysis being performed
            company_inputs: Company data provided by user
            context: Additional context (problem framing, etc.)

        Returns:
            ResearchOutput with findings and citations
        """
        try:
            logger.info(f"Research Agent starting for analysis type: {analysis_type}")

            # Check if research is available
            if not self.is_available():
                logger.warning("Research service not available - returning empty results")
                return ResearchOutput(
                    queries_executed=[],
                    findings=[],
                    gaps_filled=[],
                    gaps_remaining=["Web research not available"],
                    sources_consulted=0,
                    confidence="Low"
                )

            # Step 1: Identify knowledge gaps
            gaps = await self._identify_gaps(analysis_type, company_inputs, context)

            if not gaps:
                logger.info("No knowledge gaps identified")
                return ResearchOutput(
                    queries_executed=[],
                    findings=[],
                    gaps_filled=[],
                    gaps_remaining=[],
                    sources_consulted=0,
                    confidence="High"
                )

            logger.info(f"Identified {len(gaps)} knowledge gaps: {gaps}")

            # Step 2: Generate search queries
            queries = await self.research_service.generate_search_queries(
                gaps=gaps,
                context={
                    "company_name": company_inputs.get("company_name", ""),
                    "industry": company_inputs.get("industry", ""),
                    "analysis_type": analysis_type
                }
            )

            # Limit queries
            queries = queries[:settings.MAX_SEARCH_QUERIES]
            logger.info(f"Generated {len(queries)} search queries")

            # Step 3: Execute searches and collect findings
            all_findings = []
            all_sources = []

            for query in queries:
                try:
                    # Execute search
                    results = await self.research_service.search(
                        query=query,
                        max_results=settings.MAX_SEARCH_RESULTS
                    )

                    if not results:
                        logger.warning(f"No results for query: {query}")
                        continue

                    # Rank and filter sources
                    ranked = await self.research_service.rank_sources(results)
                    filtered = await self.research_service.filter_by_credibility(
                        ranked,
                        min_score=settings.MIN_SOURCE_CREDIBILITY
                    )

                    all_sources.extend(filtered)

                    # Extract findings from top sources
                    for source in filtered[:3]:  # Top 3 per query
                        findings = await self._extract_findings(
                            source,
                            gaps,
                            analysis_type
                        )
                        all_findings.extend(findings)

                except Exception as e:
                    logger.error(f"Error processing query '{query}': {e}")
                    continue

            logger.info(f"Collected {len(all_findings)} findings from {len(all_sources)} sources")

            # Step 4: Determine which gaps were filled
            gaps_filled, gaps_remaining = await self._assess_gap_coverage(
                gaps,
                all_findings
            )

            # Step 5: Calculate overall confidence
            confidence = self._calculate_confidence(
                gaps_filled,
                gaps_remaining,
                all_findings
            )

            return ResearchOutput(
                queries_executed=queries,
                findings=all_findings,
                gaps_filled=gaps_filled,
                gaps_remaining=gaps_remaining,
                sources_consulted=len(all_sources),
                confidence=confidence
            )

        except Exception as e:
            logger.error(f"Error in Research Agent: {e}", exc_info=True)
            return ResearchOutput(
                queries_executed=[],
                findings=[],
                gaps_filled=[],
                gaps_remaining=["Research failed due to error"],
                sources_consulted=0,
                confidence="Low"
            )

    async def _identify_gaps(
        self,
        analysis_type: str,
        company_inputs: Dict[str, Any],
        context: Dict[str, Any]
    ) -> List[str]:
        """
        Identify knowledge gaps that need research.

        Uses LLM to analyze what's missing for this analysis type.

        Args:
            analysis_type: Type of analysis
            company_inputs: Company data provided
            context: Additional context

        Returns:
            List of gap descriptions
        """
        try:
            # Build prompt to identify gaps
            prompt = f"""Analyze the provided company data and identify critical knowledge gaps for a {analysis_type} analysis.

COMPANY DATA:
{json.dumps(company_inputs, indent=2)}

CONTEXT:
{json.dumps(context, indent=2)}

Identify 3-5 critical pieces of missing information that would significantly improve the analysis quality. Focus on:
- Market data (size, growth, trends)
- Competitive landscape
- Industry benchmarks
- Recent news or developments
- Financial metrics or projections

Return JSON: {{"gaps": ["gap1", "gap2", "gap3"]}}

Only list gaps that can potentially be filled with web research. Skip gaps requiring proprietary or internal data."""

            response = await self.call_llm_with_retry(
                model=get_model_for_task("gap_identification"),
                messages=[
                    {
                        "role": "system",
                        "content": "You are a research analyst identifying knowledge gaps for strategic consulting."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
                max_tokens=500
            )

            result = json.loads(response.choices[0].message.content)
            gaps = result.get("gaps", [])

            # Limit to max 5 gaps
            return gaps[:5]

        except Exception as e:
            logger.error(f"Error identifying gaps: {e}")
            # Return default gaps based on analysis type
            return self._get_default_gaps(analysis_type)

    def _get_default_gaps(self, analysis_type: str) -> List[str]:
        """Get default gaps when LLM gap identification fails."""
        default_gaps = {
            "strategic_assessment": [
                "Current market size and growth rate",
                "Main competitors and their market share",
                "Industry trends and future outlook"
            ],
            "cash_runway_plan": [
                "Industry burn rate benchmarks",
                "Typical funding rounds and valuations",
                "Cost reduction strategies in industry"
            ],
            "market_entry_scan": [
                "Market size and growth",
                "Regulatory requirements",
                "Competitive landscape"
            ],
            "gtm_channel_audit": [
                "Channel effectiveness benchmarks",
                "Competitor distribution strategies",
                "Customer acquisition cost by channel"
            ],
            "pricing_packaging_review": [
                "Competitor pricing models",
                "Industry pricing benchmarks",
                "Customer willingness to pay"
            ],
            "acquisition_retention_diagnostic": [
                "Industry churn rate benchmarks",
                "Customer acquisition costs in industry",
                "LTV/CAC ratio benchmarks"
            ]
        }

        return default_gaps.get(analysis_type, [
            "Market size and trends",
            "Competitive landscape",
            "Industry benchmarks"
        ])

    async def _extract_findings(
        self,
        source: Dict[str, Any],
        gaps: List[str],
        analysis_type: str
    ) -> List[ResearchFinding]:
        """
        Extract structured findings from a web source.

        Args:
            source: Search result with content
            gaps: Knowledge gaps we're trying to fill
            analysis_type: Type of analysis

        Returns:
            List of research findings
        """
        try:
            prompt = f"""Extract factual information from this source that addresses the knowledge gaps for a {analysis_type} analysis.

SOURCE: {source.get('title', 'Untitled')}
URL: {source.get('url', 'Unknown')}
PUBLISHED: {source.get('published_date', 'Unknown')}

CONTENT:
{source.get('content', '')[:3000]}

KNOWLEDGE GAPS TO ADDRESS:
{chr(10).join(f"- {gap}" for gap in gaps)}

Extract specific, factual claims that address these gaps. For each finding, provide:
- The factual claim
- Relevant excerpt from source
- Relevance score (0-1)
- Confidence (High/Medium/Low)

Return JSON: {{
    "findings": [
        {{
            "claim": "specific factual statement",
            "excerpt": "supporting excerpt from source",
            "relevance_score": 0.8,
            "confidence": "High"
        }}
    ]
}}

Only extract FACTUAL information with clear support in the source. Skip opinions or speculation."""

            response = await self.call_llm_with_retry(
                model=get_model_for_task("finding_extraction"),
                messages=[
                    {
                        "role": "system",
                        "content": "You are a research analyst extracting factual information from sources."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
                max_tokens=1000
            )

            result = json.loads(response.choices[0].message.content)
            extracted = result.get("findings", [])

            # Convert to ResearchFinding objects
            findings = []
            for item in extracted:
                finding = ResearchFinding(
                    claim=item.get("claim", ""),
                    source_url=source.get("url", ""),
                    source_title=source.get("title", "Unknown"),
                    source_date=source.get("published_date"),
                    confidence=item.get("confidence", "Medium"),
                    relevance_score=item.get("relevance_score", 0.5),
                    excerpt=item.get("excerpt", ""),
                    credibility_score=source.get("credibility_score", 0.0)
                )
                findings.append(finding)

            return findings

        except Exception as e:
            logger.error(f"Error extracting findings: {e}")
            return []

    async def _assess_gap_coverage(
        self,
        gaps: List[str],
        findings: List[ResearchFinding]
    ) -> tuple[List[str], List[str]]:
        """
        Assess which gaps were filled by research findings.

        Args:
            gaps: Original knowledge gaps
            findings: Research findings collected

        Returns:
            Tuple of (gaps_filled, gaps_remaining)
        """
        if not findings:
            return [], gaps

        try:
            prompt = f"""Determine which knowledge gaps were addressed by the research findings.

KNOWLEDGE GAPS:
{chr(10).join(f"{i+1}. {gap}" for i, gap in enumerate(gaps))}

RESEARCH FINDINGS:
{chr(10).join(f"- {f.claim}" for f in findings[:20])}

For each gap, determine if it was adequately addressed (filled) or remains unanswered.

Return JSON: {{
    "gaps_filled": ["gap text that was filled"],
    "gaps_remaining": ["gap text that remains"]
}}"""

            response = await self.call_llm_with_retry(
                model=get_model_for_task("finding_extraction"),
                messages=[
                    {
                        "role": "system",
                        "content": "You are assessing research coverage of knowledge gaps."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=500
            )

            result = json.loads(response.choices[0].message.content)
            gaps_filled = result.get("gaps_filled", [])
            gaps_remaining = result.get("gaps_remaining", [])

            return gaps_filled, gaps_remaining

        except Exception as e:
            logger.error(f"Error assessing gap coverage: {e}")
            # Fallback: consider gaps filled if we have findings
            if len(findings) >= len(gaps) / 2:
                return gaps[:len(findings)], gaps[len(findings):]
            else:
                return [], gaps

    def _calculate_confidence(
        self,
        gaps_filled: List[str],
        gaps_remaining: List[str],
        findings: List[ResearchFinding]
    ) -> str:
        """
        Calculate overall research confidence.

        Args:
            gaps_filled: Gaps that were addressed
            gaps_remaining: Gaps that remain
            findings: All findings collected

        Returns:
            Confidence level: High, Medium, Low
        """
        if not gaps_filled and not gaps_remaining:
            return "High"  # No gaps to fill

        total_gaps = len(gaps_filled) + len(gaps_remaining)
        if total_gaps == 0:
            return "High"

        # Calculate coverage ratio
        coverage_ratio = len(gaps_filled) / total_gaps

        # Calculate finding quality (average credibility)
        if findings:
            avg_credibility = sum(f.credibility_score for f in findings) / len(findings)
        else:
            avg_credibility = 0.0

        # Combined score
        score = (coverage_ratio * 0.7) + (avg_credibility * 0.3)

        if score >= 0.7:
            return "High"
        elif score >= 0.4:
            return "Medium"
        else:
            return "Low"
