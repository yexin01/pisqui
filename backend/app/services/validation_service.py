"""
Validation Service - Hallucination detection and claim validation.

Responsibilities:
- Validate claims against available sources
- Detect unsupported assertions (hallucinations)
- Assign confidence scores to claims
- Classify facts vs opinions
- Detect hedging/uncertainty language
- Cross-validate information across sources
"""

import re
from typing import Dict, Any, List, Optional, Tuple
import logging
import json

# OpenAI for claim validation
import openai

from app.config import settings

logger = logging.getLogger(__name__)


class ClaimValidation:
    """
    Validation result for a single claim.

    Represents the outcome of validating a factual claim against sources.
    """

    def __init__(
        self,
        claim: str,
        validation_status: str,
        confidence_score: float,
        supporting_sources: List[str] = None,
        contradicting_sources: List[str] = None,
        recommendation: str = "keep"
    ):
        self.claim = claim
        self.validation_status = validation_status  # Verified, Partially_Verified, Unsupported, Contradicted
        self.confidence_score = confidence_score  # 0-1
        self.supporting_sources = supporting_sources or []
        self.contradicting_sources = contradicting_sources or []
        self.recommendation = recommendation  # keep, flag, remove
        self.is_opinion = False
        self.has_hedging = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "claim": self.claim,
            "validation_status": self.validation_status,
            "confidence_score": self.confidence_score,
            "supporting_sources": self.supporting_sources,
            "contradicting_sources": self.contradicting_sources,
            "recommendation": self.recommendation,
            "is_opinion": self.is_opinion,
            "has_hedging": self.has_hedging
        }


class ValidationService:
    """
    Validates claims and detects hallucinations.

    Used by Reviewer Agent to ensure factual accuracy in reports.
    """

    # Hedging language patterns that indicate uncertainty
    HEDGING_PATTERNS = [
        r'\b(might|possibly|likely|unclear|uncertain)\b',
        r'\b(appears|seems|suggests|indicates)\b',
        r'\b(probably|perhaps|maybe|potentially)\b',
        r'\b(limited|insufficient|scarce)\s+(information|data|evidence)\b',
        r'\b(could be|may be|might be)\b',
        r'\b(it is believed|it is thought)\b'
    ]

    # Opinion indicators — only match genuinely subjective language.
    # Consulting outputs legitimately use "recommend", "should", "important"
    # etc., so those are NOT opinion markers.
    OPINION_PATTERNS = [
        r'\b(I think|I believe|in my opinion|in my view)\b',
        r'\b(I feel|I suspect|personally)\b',
        r'\b(arguably|it seems to me)\b',
    ]

    # Critical business metrics that require sources
    CRITICAL_METRICS = [
        r'\$[\d,]+\.?\d*\s*(million|billion|M|B|k)?',  # Dollar amounts
        r'\b\d+\.?\d*%',  # Percentages
        r'\bmarket size\b',
        r'\brevenue\b',
        r'\bgrowth rate\b',
        r'\bCAC\b',
        r'\bLTV\b',
        r'\bchurn\b',
        r'\bvaluation\b'
    ]

    def __init__(self):
        """Initialize validation service with OpenAI client."""
        self.openai_client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    async def validate_claim(
        self,
        claim: str,
        sources: List[Dict[str, Any]]
    ) -> ClaimValidation:
        """
        Validate a single claim against available sources.

        Args:
            claim: The claim to validate
            sources: List of available sources (RAG + research)

        Returns:
            ClaimValidation object with results
        """
        try:
            # Check if claim is opinion
            is_opinion = self.is_opinion_statement(claim)

            # Check for hedging language
            has_hedging = self.detect_hedging(claim)

            # If opinion, mark as such and skip source validation
            if is_opinion:
                validation = ClaimValidation(
                    claim=claim,
                    validation_status="Opinion",
                    confidence_score=1.0,  # Opinions don't need source validation
                    recommendation="keep"
                )
                validation.is_opinion = True
                validation.has_hedging = has_hedging
                return validation

            # Use LLM to validate claim against sources
            validation_result = await self._llm_validate_claim(claim, sources)

            validation = ClaimValidation(
                claim=claim,
                validation_status=validation_result["status"],
                confidence_score=validation_result["confidence"],
                supporting_sources=validation_result.get("supporting_sources", []),
                contradicting_sources=validation_result.get("contradicting_sources", []),
                recommendation=self._determine_recommendation(
                    validation_result["confidence"],
                    self.has_critical_metric(claim)
                )
            )
            validation.has_hedging = has_hedging

            return validation

        except Exception as e:
            logger.error(f"Error validating claim: {e}")
            return ClaimValidation(
                claim=claim,
                validation_status="Error",
                confidence_score=0.0,
                recommendation="flag"
            )

    async def _llm_validate_claim(
        self,
        claim: str,
        sources: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Use LLM to validate claim against sources.

        Args:
            claim: The claim to validate
            sources: Available sources

        Returns:
            Validation result dictionary
        """
        # Format sources for prompt
        sources_text = self._format_sources_for_validation(sources)

        prompt = f"""Validate this claim against the provided sources:

CLAIM: {claim}

SOURCES:
{sources_text}

Determine:
1. Is this claim directly supported by the sources?
2. Is it partially supported or can be inferred?
3. Is it contradicted by any sources?
4. Is there no evidence either way?

Return JSON with:
- status: "Verified" | "Partially_Verified" | "Unsupported" | "Contradicted"
- confidence: 0.0-1.0 (how confident in this validation)
- supporting_sources: List of source indices that support the claim
- contradicting_sources: List of source indices that contradict
- explanation: Brief explanation of the validation

Be strict: only mark as "Verified" if there is direct, explicit support."""

        try:
            response = await self.openai_client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are a fact-checking analyst validating claims against sources."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1,  # Very low for consistent validation
                max_tokens=500
            )

            result = json.loads(response.choices[0].message.content)
            return result

        except Exception as e:
            logger.error(f"Error in LLM validation: {e}")
            return {
                "status": "Error",
                "confidence": 0.0,
                "supporting_sources": [],
                "contradicting_sources": [],
                "explanation": str(e)
            }

    def _format_sources_for_validation(self, sources: List[Dict[str, Any]]) -> str:
        """
        Format sources into text for LLM validation.

        Args:
            sources: List of source dictionaries

        Returns:
            Formatted sources text
        """
        formatted = []
        for i, source in enumerate(sources[:10]):  # Limit to first 10 sources
            text = source.get("text", "")
            title = source.get("title") or source.get("source_title", f"Source {i+1}")
            formatted.append(f"[{i}] {title}\n{text[:500]}...\n")  # First 500 chars

        return "\n".join(formatted)

    def _determine_recommendation(
        self,
        confidence: float,
        is_critical: bool
    ) -> str:
        """
        Determine what to do with a claim based on confidence.

        Args:
            confidence: Confidence score (0-1)
            is_critical: Whether this is a critical business metric

        Returns:
            Recommendation: "keep", "flag", or "remove"
        """
        # Critical metrics need higher confidence
        threshold = settings.FLAG_CONFIDENCE_THRESHOLD if not is_critical else 0.7

        if confidence < settings.MIN_CLAIM_CONFIDENCE:
            return "remove"
        elif confidence < threshold:
            return "flag"
        else:
            return "keep"

    def detect_hedging(self, text: str) -> bool:
        """
        Detect hedging/uncertainty language in text.

        Args:
            text: Text to analyze

        Returns:
            True if hedging detected
        """
        text_lower = text.lower()
        for pattern in self.HEDGING_PATTERNS:
            if re.search(pattern, text_lower, re.IGNORECASE):
                return True
        return False

    def get_hedging_phrases(self, text: str) -> List[str]:
        """
        Extract specific hedging phrases from text.

        Args:
            text: Text to analyze

        Returns:
            List of hedging phrases found
        """
        phrases = []
        text_lower = text.lower()

        for pattern in self.HEDGING_PATTERNS:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                phrases.append(match.group())

        return phrases

    def is_opinion_statement(self, text: str) -> bool:
        """
        Classify text as opinion vs fact.

        Args:
            text: Text to classify

        Returns:
            True if opinion
        """
        text_lower = text.lower()
        for pattern in self.OPINION_PATTERNS:
            if re.search(pattern, text_lower, re.IGNORECASE):
                return True
        return False

    def has_critical_metric(self, text: str) -> bool:
        """
        Check if text contains critical business metrics.

        Args:
            text: Text to check

        Returns:
            True if contains critical metrics
        """
        for pattern in self.CRITICAL_METRICS:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False

    def calculate_claim_confidence(
        self,
        source_support_score: float,
        cross_agent_agreement: float,
        specificity_score: float,
        source_credibility: float
    ) -> float:
        """
        Calculate overall confidence score for a claim.

        Formula from plan:
        confidence = (
            source_support * 0.4 +
            cross_agent_agreement * 0.3 +
            specificity * 0.2 +
            source_credibility * 0.1
        )

        Args:
            source_support_score: How well sources support claim (0-1)
            cross_agent_agreement: Agreement across agents (0-1)
            specificity_score: How specific the claim is (0-1)
            source_credibility: Average credibility of sources (0-1)

        Returns:
            Overall confidence score (0-1)
        """
        confidence = (
            source_support_score * 0.4 +
            cross_agent_agreement * 0.3 +
            specificity_score * 0.2 +
            source_credibility * 0.1
        )

        return min(max(confidence, 0.0), 1.0)  # Clamp to [0, 1]

    def assess_source_support(self, validation_status: str) -> float:
        """
        Convert validation status to source support score.

        Args:
            validation_status: Validation status

        Returns:
            Source support score (0-1)
        """
        status_scores = {
            "Verified": 1.0,
            "Partially_Verified": 0.7,
            "Opinion": 1.0,  # Opinions don't need sources
            "Unsupported": 0.0,
            "Contradicted": 0.0,
            "Error": 0.0
        }

        return status_scores.get(validation_status, 0.0)

    def assess_specificity(self, claim: str) -> float:
        """
        Assess how specific a claim is.

        More specific claims (with numbers, dates, names) get higher scores.

        Args:
            claim: The claim text

        Returns:
            Specificity score (0-1)
        """
        score = 0.0

        # Contains specific numbers
        if re.search(r'\d+', claim):
            score += 0.3

        # Contains percentages or dollar amounts
        if re.search(r'\d+%|\$\d+', claim):
            score += 0.3

        # Contains dates or time references
        if re.search(r'\b(20\d{2}|Q[1-4]|\d{1,2}/\d{1,2}/\d{2,4})\b', claim):
            score += 0.2

        # Contains proper nouns (capitalized words)
        proper_nouns = len(re.findall(r'\b[A-Z][a-z]+\b', claim))
        if proper_nouns >= 2:
            score += 0.2

        # Penalize vague language
        vague_terms = ['approximately', 'roughly', 'about', 'around', 'several', 'many', 'various']
        if any(term in claim.lower() for term in vague_terms):
            score -= 0.2

        return min(max(score, 0.0), 1.0)

    async def detect_contradictions(
        self,
        claims: List[str]
    ) -> List[Tuple[str, str, str]]:
        """
        Detect contradictions between claims.

        Args:
            claims: List of claims to check

        Returns:
            List of (claim1, claim2, explanation) tuples for contradictions
        """
        if len(claims) < 2:
            return []

        contradictions = []

        try:
            # Use LLM to detect contradictions
            prompt = f"""Analyze these claims for contradictions:

CLAIMS:
{chr(10).join(f"{i+1}. {claim}" for i, claim in enumerate(claims))}

Identify any claims that contradict each other. Return JSON:
{{
    "contradictions": [
        {{
            "claim1_index": 0,
            "claim2_index": 1,
            "explanation": "why they contradict"
        }}
    ]
}}

Only report clear, direct contradictions."""

            response = await self.openai_client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are a logical consistency analyst."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=1000
            )

            result = json.loads(response.choices[0].message.content)

            for contradiction in result.get("contradictions", []):
                idx1 = contradiction.get("claim1_index", 0)
                idx2 = contradiction.get("claim2_index", 0)
                explanation = contradiction.get("explanation", "")

                if idx1 < len(claims) and idx2 < len(claims):
                    contradictions.append((
                        claims[idx1],
                        claims[idx2],
                        explanation
                    ))

            return contradictions

        except Exception as e:
            logger.error(f"Error detecting contradictions: {e}")
            return []

    def should_flag_claim(self, validation: ClaimValidation) -> bool:
        """
        Determine if a claim should be flagged for review.

        Args:
            validation: ClaimValidation object

        Returns:
            True if should be flagged
        """
        return validation.recommendation in ["flag", "remove"]

    def get_validation_summary(
        self,
        validations: List[ClaimValidation]
    ) -> Dict[str, Any]:
        """
        Get summary statistics for a set of validations.

        Args:
            validations: List of ClaimValidation objects

        Returns:
            Summary statistics
        """
        if not validations:
            return {
                "total_claims": 0,
                "verified": 0,
                "flagged": 0,
                "avg_confidence": 0.0
            }

        return {
            "total_claims": len(validations),
            "verified": sum(1 for v in validations if v.validation_status == "Verified"),
            "partially_verified": sum(1 for v in validations if v.validation_status == "Partially_Verified"),
            "unsupported": sum(1 for v in validations if v.validation_status == "Unsupported"),
            "contradicted": sum(1 for v in validations if v.validation_status == "Contradicted"),
            "opinions": sum(1 for v in validations if v.is_opinion),
            "flagged": sum(1 for v in validations if self.should_flag_claim(v)),
            "avg_confidence": sum(v.confidence_score for v in validations) / len(validations),
            "with_hedging": sum(1 for v in validations if v.has_hedging)
        }
