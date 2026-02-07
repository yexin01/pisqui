"""
Reviewer Agent - Validates claims and detects hallucinations.

Responsibilities:
- Extract factual claims from specialist agent outputs
- Validate each claim against available sources (RAG + research)
- Identify unsupported assertions
- Flag contradictions between agents
- Assign confidence scores
- Provide recommendations (keep, flag, remove)
"""

import asyncio
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
import logging
import json
import re

import openai
from app.config import settings, get_model_for_task
from app.agents.base_with_retry import RetryMixin
from app.services.validation_service import ValidationService, ClaimValidation

logger = logging.getLogger(__name__)


# ============================================================================
# Output Models
# ============================================================================

class AgentConflict(BaseModel):
    """A conflict between agent recommendations."""
    agent1: str = Field(description="First agent name")
    agent2: str = Field(description="Second agent name")
    claim1: str = Field(description="Claim from agent1")
    claim2: str = Field(description="Conflicting claim from agent2")
    explanation: str = Field(description="Why these conflict")


class ReviewerOutput(BaseModel):
    """Output from Reviewer Agent."""
    agent_name: str = Field(default="Reviewer Agent")
    claims_reviewed: int = Field(description="Total claims reviewed")
    claims_verified: int = Field(description="Claims with strong source support")
    claims_flagged: int = Field(description="Claims needing attention")
    claims_unsupported: int = Field(description="Claims with no source support")
    cross_agent_conflicts: List[AgentConflict] = Field(
        default=[],
        description="Conflicts between agents"
    )
    validation_details: List[Dict[str, Any]] = Field(
        default=[],
        description="Detailed validation for each claim"
    )
    overall_confidence: str = Field(description="High, Medium, or Low")
    recommendations: List[str] = Field(
        default=[],
        description="Actions to improve report quality"
    )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "agent_name": self.agent_name,
            "claims_reviewed": self.claims_reviewed,
            "claims_verified": self.claims_verified,
            "claims_flagged": self.claims_flagged,
            "claims_unsupported": self.claims_unsupported,
            "cross_agent_conflicts": [c.model_dump() for c in self.cross_agent_conflicts],
            "validation_details": self.validation_details,
            "overall_confidence": self.overall_confidence,
            "recommendations": self.recommendations
        }


# ============================================================================
# Reviewer Agent
# ============================================================================

class ReviewerAgent(RetryMixin):
    """
    Reviewer Agent validates all claims and detects hallucinations.

    Acts as final quality control before Moderator synthesis.
    """

    def __init__(self):
        """Initialize Reviewer Agent with ValidationService."""
        self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.openai_client = self.client  # backward compat
        self.validation_service = ValidationService()

    async def review(
        self,
        agent_outputs: List[Dict[str, Any]],
        rag_context: List[Dict[str, Any]] = None,
        research_findings: List[Dict[str, Any]] = None
    ) -> ReviewerOutput:
        """
        Review all agent outputs for accuracy and consistency.

        Args:
            agent_outputs: Outputs from Strategy, Finance, GTM agents
            rag_context: RAG-retrieved document chunks (optional)
            research_findings: Web research findings (optional)

        Returns:
            ReviewerOutput with validation results
        """
        try:
            logger.info(f"Reviewer Agent starting review of {len(agent_outputs)} agent outputs")

            # Combine all available sources
            all_sources = self._combine_sources(rag_context, research_findings)
            logger.info(f"Total sources available for validation: {len(all_sources)}")

            # Step 1: Extract claims from all agent outputs
            all_claims = await self._extract_claims(agent_outputs)
            logger.info(f"Extracted {len(all_claims)} claims from agents")

            # Limit claims if too many
            if len(all_claims) > settings.MAX_CLAIMS_TO_VALIDATE:
                logger.warning(f"Limiting validation to {settings.MAX_CLAIMS_TO_VALIDATE} claims")
                all_claims = all_claims[:settings.MAX_CLAIMS_TO_VALIDATE]

            # Step 2: Validate claims in batches using asyncio.gather
            BATCH_SIZE = 10  # Validate up to 10 claims concurrently
            validations = []
            for batch_start in range(0, len(all_claims), BATCH_SIZE):
                batch = all_claims[batch_start : batch_start + BATCH_SIZE]

                async def _validate_one(claim_info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
                    try:
                        validation = await self.validation_service.validate_claim(
                            claim=claim_info["claim"],
                            sources=all_sources,
                        )
                        validation_dict = validation.to_dict()
                        validation_dict["agent_source"] = claim_info["agent"]
                        validation_dict["section"] = claim_info.get("section", "")
                        return validation_dict
                    except Exception as e:
                        logger.error(f"Error validating claim: {e}")
                        return None

                results = await asyncio.gather(
                    *[_validate_one(ci) for ci in batch],
                    return_exceptions=False,
                )
                validations.extend(r for r in results if r is not None)

            logger.info(f"Validated {len(validations)} claims")

            # Step 3: Detect cross-agent conflicts
            conflicts = await self._detect_conflicts(agent_outputs)
            logger.info(f"Found {len(conflicts)} cross-agent conflicts")

            # Step 4: Calculate statistics
            verified = sum(1 for v in validations if v.get("validation_status") == "Verified")
            flagged = sum(1 for v in validations if v.get("recommendation") in ["flag", "remove"])
            unsupported = sum(1 for v in validations if v.get("validation_status") == "Unsupported")

            # Step 5: Determine overall confidence
            overall_confidence = self._calculate_overall_confidence(validations, conflicts)

            # Step 6: Generate recommendations
            recommendations = self._generate_recommendations(
                validations,
                conflicts,
                len(all_sources)
            )

            return ReviewerOutput(
                claims_reviewed=len(validations),
                claims_verified=verified,
                claims_flagged=flagged,
                claims_unsupported=unsupported,
                cross_agent_conflicts=conflicts,
                validation_details=validations,
                overall_confidence=overall_confidence,
                recommendations=recommendations
            )

        except Exception as e:
            logger.error(f"Error in Reviewer Agent: {e}", exc_info=True)
            return ReviewerOutput(
                claims_reviewed=0,
                claims_verified=0,
                claims_flagged=0,
                claims_unsupported=0,
                cross_agent_conflicts=[],
                validation_details=[],
                overall_confidence="Low",
                recommendations=["Review failed - manual validation required"]
            )

    def _combine_sources(
        self,
        rag_context: List[Dict[str, Any]] = None,
        research_findings: List[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Combine RAG context and research findings into unified source list.

        Each source is tagged with kb_type so validation results carry
        KB provenance (ckb / cokb / research).
        """
        sources = []

        # Add RAG context — distinguish CKB from CoKB via kb_type field
        if rag_context:
            for chunk in rag_context:
                kb_type = chunk.get("kb_type", "cokb")
                sources.append({
                    "text": chunk.get("text", ""),
                    "title": chunk.get("source_filename", chunk.get("filename", "Document")),
                    "source_type": f"document:{kb_type}",
                    "kb_type": kb_type,
                    "document_id": chunk.get("document_id", ""),
                    "chunk_id": chunk.get("chunk_id", 0),
                    "pages": chunk.get("pages", []),
                    "credibility_score": 1.0 if kb_type == "ckb" else 0.9,
                })

        # Add research findings
        if research_findings:
            for finding in research_findings:
                sources.append({
                    "text": finding.get("claim", "") + " " + finding.get("excerpt", ""),
                    "title": finding.get("source_title", "Web Source"),
                    "source_type": "research",
                    "kb_type": "research",
                    "url": finding.get("source_url", ""),
                    "credibility_score": finding.get("credibility_score", 0.5),
                })

        return sources

    async def _extract_claims(
        self,
        agent_outputs: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Extract factual claims from all agent outputs.

        Args:
            agent_outputs: List of agent output dictionaries

        Returns:
            List of claims with metadata
        """
        all_claims = []

        for agent_output in agent_outputs:
            agent_name = agent_output.get("agent_name", "Unknown Agent")

            try:
                # Build text from agent output
                output_text = self._agent_output_to_text(agent_output)

                # Extract claims using LLM
                claims = await self._extract_claims_llm(output_text, agent_name)

                all_claims.extend(claims)

            except Exception as e:
                logger.error(f"Error extracting claims from {agent_name}: {e}")
                continue

        return all_claims

    def _agent_output_to_text(self, agent_output: Dict[str, Any]) -> str:
        """Convert agent output to text for claim extraction."""
        sections = []

        # Findings (AgentOutput uses 'findings' as Dict[str, Any])
        findings = agent_output.get("findings", agent_output.get("key_findings", {}))
        if findings:
            sections.append("KEY FINDINGS:")
            if isinstance(findings, dict):
                for key, value in findings.items():
                    sections.append(f"- {key}: {value}")
            elif isinstance(findings, list):
                for finding in findings:
                    sections.append(f"- {finding}")

        # Analysis section text
        if "analysis_section" in agent_output and agent_output["analysis_section"]:
            sections.append(f"\nANALYSIS SECTION: {agent_output['analysis_section']}")

        # Recommendations
        if "recommendations" in agent_output:
            sections.append("\nRECOMMENDATIONS:")
            for rec in agent_output.get("recommendations", []):
                if isinstance(rec, dict):
                    sections.append(f"- {rec.get('recommendation', '')}")
                else:
                    sections.append(f"- {rec}")

        # Concerns/Risks
        if "concerns" in agent_output:
            sections.append("\nCONCERNS:")
            for concern in agent_output.get("concerns", []):
                sections.append(f"- {concern}")

        # Analysis (if present)
        if "analysis" in agent_output:
            sections.append(f"\nANALYSIS: {agent_output['analysis']}")

        return "\n".join(sections)

    async def _extract_claims_llm(
        self,
        text: str,
        agent_name: str
    ) -> List[Dict[str, Any]]:
        """
        Use LLM to extract factual claims from agent output.

        Args:
            text: Agent output text
            agent_name: Name of the agent

        Returns:
            List of claim dictionaries
        """
        try:
            prompt = f"""Extract all FACTUAL claims from this agent's output. Focus on:
- Specific metrics (revenue, market size, growth rates, etc.)
- Business facts (company has X employees, serves Y market, etc.)
- Market conditions (industry is growing at Z%, competitor has A% share, etc.)
- Strategic assertions that can be verified

Skip:
- Opinions or recommendations (unless they contain factual support)
- Vague statements without specifics
- Forward-looking predictions (future plans)

AGENT OUTPUT:
{text[:3000]}

Return JSON: {{
    "claims": [
        {{
            "claim": "specific factual statement",
            "section": "key_findings | recommendations | concerns | analysis"
        }}
    ]
}}

Extract up to 20 most important factual claims."""

            response = await self.call_llm_with_retry(
                model=get_model_for_task("claim_extraction"),
                messages=[
                    {
                        "role": "system",
                        "content": "You are a fact-checker extracting verifiable claims from consulting analysis."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=1500
            )

            result = json.loads(response.choices[0].message.content)
            claims = result.get("claims", [])

            # Add agent name to each claim
            for claim in claims:
                claim["agent"] = agent_name

            return claims

        except Exception as e:
            logger.error(f"Error in LLM claim extraction: {e}")
            # Fallback: extract simple factual statements
            return self._extract_claims_simple(text, agent_name)

    def _extract_claims_simple(
        self,
        text: str,
        agent_name: str
    ) -> List[Dict[str, Any]]:
        """
        Simple fallback claim extraction using regex.

        Args:
            text: Text to extract from
            agent_name: Agent name

        Returns:
            List of claim dictionaries
        """
        claims = []

        # Pattern 1: Sentences with numbers (metrics)
        metric_pattern = r'[^.!?]*\d+[^.!?]*[.!?]'
        metric_matches = re.findall(metric_pattern, text)

        for match in metric_matches[:10]:  # Limit to 10
            clean = match.strip()
            if len(clean) > 20:  # Meaningful length
                claims.append({
                    "claim": clean,
                    "agent": agent_name,
                    "section": "unknown"
                })

        return claims

    async def _detect_conflicts(
        self,
        agent_outputs: List[Dict[str, Any]]
    ) -> List[AgentConflict]:
        """
        Detect contradictions between agent outputs.

        Args:
            agent_outputs: All agent outputs

        Returns:
            List of detected conflicts
        """
        if len(agent_outputs) < 2:
            return []

        try:
            # Build summary of each agent's key points
            agent_summaries = []
            for output in agent_outputs:
                agent_name = output.get("agent_name", "Unknown")
                text = self._agent_output_to_text(output)
                agent_summaries.append({
                    "agent": agent_name,
                    "summary": text[:1000]
                })

            # Use LLM to detect conflicts
            prompt = f"""Analyze these agent outputs for contradictions or conflicts.

AGENT OUTPUTS:
{chr(10).join(f"{s['agent']}:{chr(10)}{s['summary']}{chr(10)}" for s in agent_summaries)}

Identify any clear contradictions where agents make conflicting recommendations or statements.

Return JSON: {{
    "conflicts": [
        {{
            "agent1": "Agent Name 1",
            "agent2": "Agent Name 2",
            "claim1": "what agent1 said",
            "claim2": "conflicting statement from agent2",
            "explanation": "why these conflict"
        }}
    ]
}}

Only report CLEAR contradictions, not just different emphases."""

            response = await self.call_llm_with_retry(
                model=get_model_for_task("conflict_detection"),
                messages=[
                    {
                        "role": "system",
                        "content": "You are a logical consistency analyst detecting contradictions."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=1000
            )

            result = json.loads(response.choices[0].message.content)
            conflicts_data = result.get("conflicts", [])

            # Convert to AgentConflict objects
            conflicts = []
            for c in conflicts_data:
                conflict = AgentConflict(
                    agent1=c.get("agent1", ""),
                    agent2=c.get("agent2", ""),
                    claim1=c.get("claim1", ""),
                    claim2=c.get("claim2", ""),
                    explanation=c.get("explanation", "")
                )
                conflicts.append(conflict)

            return conflicts

        except Exception as e:
            logger.error(f"Error detecting conflicts: {e}")
            return []

    def _calculate_overall_confidence(
        self,
        validations: List[Dict[str, Any]],
        conflicts: List[AgentConflict]
    ) -> str:
        """
        Calculate overall confidence in the analysis.

        Args:
            validations: All claim validations
            conflicts: Agent conflicts detected

        Returns:
            Confidence level: High, Medium, Low
        """
        if not validations:
            return "Medium"

        # Calculate verification ratio
        verified = sum(1 for v in validations if v.get("validation_status") == "Verified")
        verification_ratio = verified / len(validations)

        # Calculate average confidence score
        avg_confidence = sum(v.get("confidence_score", 0) for v in validations) / len(validations)

        # Penalize for conflicts
        conflict_penalty = min(len(conflicts) * 0.1, 0.3)

        # Combined score
        score = (
            verification_ratio * 0.5 +
            avg_confidence * 0.5 -
            conflict_penalty
        )

        if score >= 0.7:
            return "High"
        elif score >= 0.4:
            return "Medium"
        else:
            return "Low"

    def _generate_recommendations(
        self,
        validations: List[Dict[str, Any]],
        conflicts: List[AgentConflict],
        source_count: int
    ) -> List[str]:
        """
        Generate recommendations to improve report quality.

        Args:
            validations: Claim validations
            conflicts: Agent conflicts
            source_count: Number of sources available

        Returns:
            List of recommendations
        """
        recommendations = []

        # Check for unsupported claims
        unsupported = [v for v in validations if v.get("validation_status") == "Unsupported"]
        if len(unsupported) > len(validations) * 0.3:  # More than 30% unsupported
            recommendations.append(
                f"High proportion of unsupported claims ({len(unsupported)}/{len(validations)}). "
                "Consider conducting additional research or removing unsupported statements."
            )

        # Check for conflicts
        if conflicts:
            recommendations.append(
                f"Found {len(conflicts)} conflicts between agents. "
                "Moderator should resolve these contradictions in final synthesis."
            )

        # Check source availability
        if source_count == 0:
            recommendations.append(
                "No external sources available for validation. "
                "Claims rely entirely on agent reasoning - consider web research."
            )
        elif source_count < 5:
            recommendations.append(
                f"Limited sources available ({source_count}). "
                "Additional research could improve confidence."
            )

        # Check for critical metrics without sources
        critical_unsupported = [
            v for v in unsupported
            if self.validation_service.has_critical_metric(v.get("claim", ""))
        ]
        if critical_unsupported:
            recommendations.append(
                f"Found {len(critical_unsupported)} critical business metrics without source support. "
                "These should be flagged or removed."
            )

        # Check for hedging language
        with_hedging = sum(1 for v in validations if v.get("has_hedging", False))
        if with_hedging > len(validations) * 0.4:  # More than 40%
            recommendations.append(
                f"High use of hedging language ({with_hedging}/{len(validations)} claims). "
                "Consider finding more definitive sources or marking as assumptions."
            )

        # If no issues, positive recommendation
        if not recommendations:
            recommendations.append(
                "Analysis shows strong source support and consistency across agents. "
                "Report quality is high."
            )

        return recommendations
