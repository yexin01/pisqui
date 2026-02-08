"""
Research Strategy Module — Analysis-Type-Aware Research Invocation

This module determines:
1. Whether to conduct research for a given analysis
2. What depth of research is appropriate
3. Which domains require external research
4. When to use cached vs fresh research

Usage:
    strategy = ResearchStrategy()
    should_research, reason = strategy.should_research(
        analysis_type="market_entry",
        inputs=user_inputs,
        rag_chunks=rag_results,
    )
    depth = strategy.determine_depth(analysis_type, missing_domains)
"""

from typing import Dict, Any, List, Tuple, Set
from enum import Enum
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# Research Configuration
# ============================================================================

class ResearchDepth(Enum):
    """Research depth levels."""
    NONE = "none"
    BASIC = "basic"      # 2-3 queries, top 5 results
    STANDARD = "standard"  # 5 queries, top 10 results
    DEEP = "deep"        # 10+ queries, top 20 results + semantic search


# Research requirements per analysis type
RESEARCH_REQUIREMENTS = {
    "market_entry": {
        "mandatory": [
            "market_size",
            "competitive_landscape",
            "regulatory_environment",
        ],
        "optional": [
            "customer_preferences",
            "pricing_benchmarks",
            "entry_barriers",
        ],
        "default_depth": ResearchDepth.DEEP,
        "freshness_requirement_days": 180,  # 6 months
    },
    "strategic_assessment": {
        "mandatory": [
            "industry_trends",
            "competitive_dynamics",
        ],
        "optional": [
            "technology_disruption",
            "market_outlook",
            "financial_benchmarks",
        ],
        "default_depth": ResearchDepth.STANDARD,
        "freshness_requirement_days": 90,  # 3 months
    },
    "unit_economics": {
        "mandatory": [
            "industry_benchmarks",
        ],
        "optional": [
            "pricing_models",
            "cost_structure",
            "ltv_cac_benchmarks",
        ],
        "default_depth": ResearchDepth.BASIC,
        "freshness_requirement_days": 180,
    },
}

# Domain keywords for gap classification
DOMAIN_KEYWORDS = {
    "market_size": [
        "market size", "tam", "sam", "som", "market value",
        "addressable market", "market growth", "market forecast",
    ],
    "competitive_landscape": [
        "competitor", "competition", "competitive", "market share",
        "industry leader", "competitive advantage", "market position",
    ],
    "regulatory_environment": [
        "regulation", "regulatory", "compliance", "legal requirement",
        "law", "policy", "government", "licensing",
    ],
    "customer_preferences": [
        "customer preference", "buyer behavior", "consumer",
        "demand", "customer need", "pain point",
    ],
    "pricing_benchmarks": [
        "pricing", "price", "cost", "pricing model", "pricing strategy",
        "willingness to pay", "price point",
    ],
    "entry_barriers": [
        "barrier to entry", "entry obstacle", "market entry difficulty",
        "capital requirement", "brand loyalty", "switching cost",
    ],
    "industry_trends": [
        "trend", "outlook", "future", "forecast", "emerging",
        "shift", "evolution", "change",
    ],
    "competitive_dynamics": [
        "competitive dynamic", "industry rivalry", "competitive force",
        "market consolidation", "competitive pressure",
    ],
    "technology_disruption": [
        "disruption", "innovation", "technology", "digital transformation",
        "automation", "ai", "blockchain",
    ],
    "industry_benchmarks": [
        "benchmark", "industry standard", "peer comparison",
        "average", "median", "percentile",
    ],
}


# ============================================================================
# Research Strategy
# ============================================================================

class ResearchStrategy:
    """
    Determine research strategy for an analysis.

    Key decisions:
    1. Should we conduct research? (binary)
    2. What depth? (none/basic/standard/deep)
    3. Which domains need research? (list)
    4. Is cached research sufficient? (freshness check)
    """

    def __init__(self):
        """Initialize research strategy."""
        pass

    # ========================================================================
    # Main Decision: Should Research?
    # ========================================================================

    def should_research(
        self,
        analysis_type: str,
        inputs: Dict[str, Any],
        rag_chunks: List[Dict[str, Any]],
        previous_research: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str]:
        """
        Determine if research should be conducted.

        Returns:
            (should_research: bool, reason: str)

        Reasons:
            - "Missing mandatory research domains: X, Y"
            - "User explicitly requested research"
            - "RAG data is stale (>180 days)"
            - "No previous research found"
            - "Sufficient data coverage, no research needed"
        """
        # Check explicit user request
        if inputs.get("request_research", False):
            return (True, "User explicitly requested research")

        # Get requirements for this analysis type
        reqs = RESEARCH_REQUIREMENTS.get(analysis_type, {})
        mandatory_domains = reqs.get("mandatory", [])
        freshness_days = reqs.get("freshness_requirement_days", 180)

        # Check domain coverage
        covered_domains = self._check_domain_coverage(
            domains=mandatory_domains,
            inputs=inputs,
            rag_chunks=rag_chunks,
        )

        missing_domains = set(mandatory_domains) - covered_domains

        if missing_domains:
            return (
                True,
                f"Missing mandatory research domains: {', '.join(sorted(missing_domains))}"
            )

        # Check if previous research exists and is fresh
        if previous_research:
            is_fresh = self._is_research_fresh(
                previous_research,
                threshold_days=freshness_days,
            )
            if not is_fresh:
                return (
                    True,
                    f"Previous research is stale (>{freshness_days} days), refresh needed"
                )

        # Check RAG data freshness
        if rag_chunks:
            is_stale = self._is_rag_stale(
                rag_chunks,
                threshold_days=freshness_days,
            )
            if is_stale:
                return (
                    True,
                    f"RAG data is stale (>{freshness_days} days), research needed for current info"
                )

        # Check input completeness (fallback to simple heuristic)
        filled = sum(1 for v in inputs.values() if v and str(v).strip())
        total = max(len(inputs), 1)
        completeness = filled / total

        if completeness < 0.5:
            return (
                True,
                f"Input completeness low ({completeness:.0%}), research needed to fill gaps"
            )

        # All checks passed - no research needed
        return (
            False,
            "Sufficient data coverage from inputs and RAG, no research needed"
        )

    # ========================================================================
    # Research Depth Determination
    # ========================================================================

    def determine_depth(
        self,
        analysis_type: str,
        missing_domains: List[str],
        user_requested_depth: Optional[str] = None,
    ) -> ResearchDepth:
        """
        Determine appropriate research depth.

        Args:
            analysis_type: Type of analysis
            missing_domains: List of domains that need research
            user_requested_depth: Optional user override

        Returns:
            ResearchDepth enum
        """
        # User override
        if user_requested_depth:
            try:
                return ResearchDepth(user_requested_depth.lower())
            except ValueError:
                logger.warning(f"Invalid depth '{user_requested_depth}', using default")

        # Get default depth for analysis type
        reqs = RESEARCH_REQUIREMENTS.get(analysis_type, {})
        default_depth = reqs.get("default_depth", ResearchDepth.STANDARD)

        # No missing domains → no research
        if not missing_domains:
            return ResearchDepth.NONE

        # Scale depth based on number of missing domains
        num_missing = len(missing_domains)

        if analysis_type == "market_entry":
            # Market entry is high-stakes, requires deep research
            if num_missing >= 3:
                return ResearchDepth.DEEP
            elif num_missing >= 1:
                return ResearchDepth.STANDARD
            else:
                return ResearchDepth.BASIC

        elif analysis_type == "strategic_assessment":
            # Strategic assessment needs good external context
            if num_missing >= 2:
                return ResearchDepth.DEEP
            else:
                return ResearchDepth.STANDARD

        elif analysis_type == "unit_economics":
            # Unit economics is more internal, lighter research
            if num_missing >= 2:
                return ResearchDepth.STANDARD
            else:
                return ResearchDepth.BASIC

        # Default
        return default_depth

    # ========================================================================
    # Helper Methods
    # ========================================================================

    def _check_domain_coverage(
        self,
        domains: List[str],
        inputs: Dict[str, Any],
        rag_chunks: List[Dict[str, Any]],
    ) -> Set[str]:
        """
        Check which domains are covered by inputs and RAG.

        Returns:
            Set of covered domain names
        """
        covered = set()

        # Concatenate all available text for keyword matching
        input_text = " ".join(
            str(v).lower()
            for v in inputs.values()
            if v and isinstance(v, (str, int, float))
        )

        rag_text = " ".join(
            chunk.get("content", "").lower()
            for chunk in rag_chunks[:20]  # Check top 20 chunks
        )

        combined_text = f"{input_text} {rag_text}"

        # Check each domain
        for domain in domains:
            keywords = DOMAIN_KEYWORDS.get(domain, [])
            if any(keyword in combined_text for keyword in keywords):
                covered.add(domain)
                logger.debug(f"Domain '{domain}' covered by existing data")

        return covered

    def _is_research_fresh(
        self,
        previous_research: Dict[str, Any],
        threshold_days: int,
    ) -> bool:
        """Check if previous research is still fresh."""
        conducted_at = previous_research.get("conducted_at")
        if not conducted_at:
            return False

        try:
            if isinstance(conducted_at, str):
                conducted_date = datetime.fromisoformat(conducted_at.replace('Z', '+00:00'))
            else:
                conducted_date = conducted_at

            age_days = (datetime.now() - conducted_date.replace(tzinfo=None)).days
            is_fresh = age_days <= threshold_days

            logger.info(
                f"Previous research age: {age_days} days "
                f"(threshold: {threshold_days} days, fresh: {is_fresh})"
            )

            return is_fresh

        except (ValueError, AttributeError) as e:
            logger.warning(f"Could not parse research date: {e}")
            return False

    def _is_rag_stale(
        self,
        rag_chunks: List[Dict[str, Any]],
        threshold_days: int,
    ) -> bool:
        """Check if RAG data is stale (older than threshold)."""
        if not rag_chunks:
            return True

        # Check metadata dates in top chunks
        for chunk in rag_chunks[:5]:
            metadata = chunk.get("metadata", {})
            indexed_at = metadata.get("indexed_at")

            if indexed_at:
                try:
                    if isinstance(indexed_at, str):
                        indexed_date = datetime.fromisoformat(indexed_at.replace('Z', '+00:00'))
                    else:
                        indexed_date = indexed_at

                    age_days = (datetime.now() - indexed_date.replace(tzinfo=None)).days

                    if age_days <= threshold_days:
                        # At least one fresh chunk found
                        return False

                except (ValueError, AttributeError):
                    continue

        # No fresh chunks found or no date metadata
        logger.info("RAG data appears stale or lacks date metadata")
        return True

    # ========================================================================
    # Gap Identification Support
    # ========================================================================

    def identify_missing_domains(
        self,
        analysis_type: str,
        inputs: Dict[str, Any],
        rag_chunks: List[Dict[str, Any]],
    ) -> List[str]:
        """
        Identify which domains are missing for this analysis.

        Returns:
            List of missing domain names
        """
        reqs = RESEARCH_REQUIREMENTS.get(analysis_type, {})
        mandatory = reqs.get("mandatory", [])
        optional = reqs.get("optional", [])

        all_domains = mandatory + optional

        covered = self._check_domain_coverage(all_domains, inputs, rag_chunks)
        missing = [d for d in all_domains if d not in covered]

        return missing

    def get_research_config(
        self,
        analysis_type: str,
        depth: ResearchDepth,
    ) -> Dict[str, Any]:
        """
        Get research configuration for given type and depth.

        Returns:
            Dict with max_queries, max_results, search_depth, etc.
        """
        base_config = {
            ResearchDepth.BASIC: {
                "max_queries": 2,
                "max_results": 5,
                "search_depth": "basic",
                "use_semantic_search": False,
            },
            ResearchDepth.STANDARD: {
                "max_queries": 5,
                "max_results": 10,
                "search_depth": "advanced",
                "use_semantic_search": False,
            },
            ResearchDepth.DEEP: {
                "max_queries": 10,
                "max_results": 20,
                "search_depth": "advanced",
                "use_semantic_search": True,
            },
        }

        config = base_config.get(depth, base_config[ResearchDepth.STANDARD])

        # Add analysis-specific overrides
        reqs = RESEARCH_REQUIREMENTS.get(analysis_type, {})
        config["freshness_requirement_days"] = reqs.get(
            "freshness_requirement_days", 180
        )

        return config


# ============================================================================
# Convenience Functions
# ============================================================================

def should_conduct_research(
    analysis_type: str,
    inputs: Dict[str, Any],
    rag_chunks: List[Dict[str, Any]],
    previous_research: Optional[Dict[str, Any]] = None,
) -> Tuple[bool, str, ResearchDepth]:
    """
    Convenience function for research decision.

    Returns:
        (should_research, reason, recommended_depth)
    """
    strategy = ResearchStrategy()

    should_research, reason = strategy.should_research(
        analysis_type=analysis_type,
        inputs=inputs,
        rag_chunks=rag_chunks,
        previous_research=previous_research,
    )

    if should_research:
        missing_domains = strategy.identify_missing_domains(
            analysis_type, inputs, rag_chunks
        )
        depth = strategy.determine_depth(analysis_type, missing_domains)
    else:
        depth = ResearchDepth.NONE

    return should_research, reason, depth
