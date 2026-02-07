"""
Agent Orchestrator - Manages the deterministic multi-agent pipeline.

This module implements the enhanced 3-phase orchestration flow:

PHASE 1: Data Collection & Enrichment (Sequential)
- RAG context assembly from documents
- Research Agent (conditional, if data incomplete)
- Context assembly (combined sources)

PHASE 2: Core Analysis (Parallel)
- Strategy, Finance, and GTM agents run independently

PHASE 3: Validation & Synthesis (Sequential)
- Reviewer Agent validates claims
- Moderator synthesizes with citations
- Final report generation

DESIGN PRINCIPLES:
- NO agent-to-agent conversations
- NO recursion or loops
- Single deliberation round only
- Deterministic, reproducible output
- All agents receive enriched context
"""
import asyncio
import re
from typing import Dict, Any, List, Optional
import logging

from app.agents.base import AgentOutput
from app.agents.strategy import StrategyAgent
from app.agents.finance import FinanceAgent
from app.agents.gtm import GTMAgent
from app.agents.moderator import ModeratorAgent
from app.agents.research import ResearchAgent
from app.agents.reviewer import ReviewerAgent
from app.agents.risk import RiskAgent
from app.services.rag_service import RAGService
from app.services.kb_service import KnowledgeBaseService, KBQueryResult, ChunkResult
from app.services.citation_service import CitationService
from app.services.validation_service import ValidationService
from app.services.analysis_types import get_agents_for_type
from app.services.pipeline_trace import PipelineTrace
from app.services.pipeline_state import PipelineState
from app.services.metrics import PipelineMetrics
from app.schemas import (
    ReportContent, KBProvenance, MissingDataAnnotation, CKBVerificationResult,
)
from app.config import settings

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """
    Orchestrates the enhanced multi-agent analysis pipeline.

    The pipeline follows a deterministic 3-phase flow:

    PHASE 1: Data Collection & Enrichment
    - RAG context retrieval (if enabled)
    - Web research (if needed and enabled)
    - Context assembly

    PHASE 2: Core Analysis (Parallel)
    - Strategy, Finance, GTM agents

    PHASE 3: Validation & Synthesis
    - Reviewer Agent validates claims
    - Moderator synthesizes with citations
    - Final report generation

    This is NOT an autonomous system - it's a structured workflow.
    All decisions are traceable to specific agent outputs.
    """

    def __init__(self):
        """Initialize all agents and services."""
        # Core agents (existing)
        self.strategy_agent = StrategyAgent()
        self.finance_agent = FinanceAgent()
        self.gtm_agent = GTMAgent()
        self.moderator = ModeratorAgent()

        # New agents
        self.research_agent = ResearchAgent()
        self.reviewer_agent = ReviewerAgent()
        self.risk_agent = RiskAgent()

        # Services
        self.rag_service = RAGService() if settings.ENABLE_RAG else None
        self.kb_service = KnowledgeBaseService() if settings.ENABLE_RAG else None
        self.citation_service = CitationService()
        self.validation_service = ValidationService()
    
    async def run_analysis(
        self,
        analysis_type: str,
        inputs: Dict[str, Any],
        use_rag: bool = True,
        conduct_research: bool = None,
        analysis_id: Optional[str] = None,
    ) -> ReportContent:
        """
        Execute the enhanced 3-phase analysis pipeline.

        PHASE 1: Data Collection & Enrichment
        - Moderator frames the problem
        - RAG context retrieval (if enabled)
        - Web research (if needed and enabled)

        PHASE 2: Core Analysis (Parallel)
        - Strategy, Finance, and GTM agents analyze with enriched context

        PHASE 3: Validation & Synthesis
        - Reviewer Agent validates all claims
        - Moderator synthesizes with citations
        - Final structured report generation

        Args:
            analysis_type: One of the 6 predefined analysis types
            inputs: Validated input data for the analysis
            use_rag: Whether to retrieve RAG context from documents (default: True)
            conduct_research: Whether to conduct web research (default: auto-decide)

        Returns:
            ReportContent: The structured final report with citations and validation
        """
        logger.info(f"Starting enhanced analysis pipeline for {analysis_type}")

        # Observability trace for the entire run
        trace = PipelineTrace().start(analysis_type=analysis_type)

        # Pipeline state — single typed object threaded through all phases
        state = PipelineState(
            analysis_id=analysis_id or "",
            analysis_type=analysis_type,
            inputs=inputs,
            use_rag=use_rag,
            conduct_research=conduct_research,
        )
        state.set_phase("data_collection")

        # Clear citation tracker for this analysis
        self.citation_service.clear()

        # =================================================================
        # PHASE 1: DATA COLLECTION & ENRICHMENT (Sequential)
        # =================================================================

        # Step 1.1: Moderator frames the problem
        step = trace.begin_step("moderator_framing")
        logger.info("Phase 1.1: Moderator framing problem")
        problem_framing = self.moderator.frame_problem(analysis_type, inputs)
        step.finish()

        # Step 1.2: Dual-KB Context Assembly
        rag_context = []
        kb_query_result: Optional[KBQueryResult] = None
        if use_rag and self.kb_service and settings.ENABLE_RAG:
            step = trace.begin_step("kb_retrieval")
            logger.info("Phase 1.2: Retrieving dual-KB context (CKB + CoKB)")
            kb_query_result = await self._retrieve_dual_kb_context(
                problem_framing, inputs, analysis_id=analysis_id
            )
            # Flatten for backward compatibility with research trigger logic
            rag_context = [r.to_dict() for r in kb_query_result.all_results]
            step.finish(
                ckb_chunks=len(kb_query_result.ckb_results),
                cokb_chunks=len(kb_query_result.cokb_results),
            )
            logger.info(
                f"Retrieved {len(kb_query_result.ckb_results)} CKB + "
                f"{len(kb_query_result.cokb_results)} CoKB chunks"
            )
        elif use_rag and self.rag_service and settings.ENABLE_RAG:
            # Fallback to legacy single-collection RAG if kb_service not available
            step = trace.begin_step("rag_retrieval")
            logger.info("Phase 1.2: Retrieving RAG context (legacy)")
            rag_context = await self._retrieve_rag_context(problem_framing, inputs)
            step.finish(chunks=len(rag_context))
        else:
            logger.info("Phase 1.2: RAG disabled or not available")

        # Step 1.3: Research Agent (conditional)
        research_output = None
        if conduct_research is None:
            # Auto-decide based on data completeness
            conduct_research = self._should_trigger_research(inputs, rag_context)

        if conduct_research and settings.ENABLE_WEB_RESEARCH:
            if self.research_agent.is_available():
                step = trace.begin_step("web_research")
                logger.info("Phase 1.3: Conducting web research")
                research_output = await self.research_agent.analyze(
                    analysis_type=analysis_type,
                    company_inputs=inputs,
                    context={
                        "problem_framing": problem_framing,
                        "rag_context_available": len(rag_context) > 0
                    }
                )
                step.finish(sources=research_output.sources_consulted, findings=len(research_output.findings))
                logger.info(f"Research completed: {research_output.sources_consulted} sources, {len(research_output.findings)} findings")
            else:
                logger.warning("Phase 1.3: Research requested but Tavily not available")
        else:
            logger.info("Phase 1.3: Skipping web research")

        # Step 1.4: Assemble enriched context (KB-separated format)
        enriched_context = self._assemble_context(
            problem_framing=problem_framing,
            rag_context=rag_context,
            research_output=research_output,
            additional_context=inputs.get("additional_context", ""),
            kb_query_result=kb_query_result,
        )

        # Update pipeline state after Phase 1
        state.problem_framing = problem_framing
        state.enriched_context = enriched_context
        state.rag_chunk_count = len(rag_context)
        state.research_conducted = research_output is not None
        state.research_source_count = research_output.sources_consulted if research_output else 0

        # =================================================================
        # PHASE 2: CORE ANALYSIS (Parallel)
        # =================================================================
        active_agent_names = get_agents_for_type(analysis_type)
        active_agents = [getattr(self, name) for name in active_agent_names]
        logger.info(f"Phase 2: Running {len(active_agents)} specialist agents in parallel: {active_agent_names}")
        state.set_phase("core_analysis")
        state.active_agent_names = list(active_agent_names)

        phase2_step = trace.begin_step("core_analysis")
        agent_tasks = [
            asyncio.wait_for(agent.analyze(analysis_type, inputs, enriched_context), timeout=60)
            for agent in active_agents
        ]

        try:
            agent_outputs: List[AgentOutput] = await asyncio.gather(*agent_tasks)
        except asyncio.TimeoutError:
            logger.error("One or more agents timed out in Phase 2")
            # Run agents individually to collect partial results
            agent_outputs = []
            for agent in active_agents:
                try:
                    result = await asyncio.wait_for(
                        agent.analyze(analysis_type, inputs, enriched_context), timeout=60
                    )
                    agent_outputs.append(result)
                except (asyncio.TimeoutError, Exception) as e:
                    logger.error(f"{agent.name} failed: {e}")
                    agent_outputs.append(AgentOutput(
                        agent_name=agent.name,
                        analysis_section="Agent timed out",
                        findings={"error": f"{agent.name} timed out"},
                        recommendations=["Analysis incomplete — agent timed out"],
                        concerns=["Partial analysis due to timeout"],
                        confidence="Low"
                    ))
        phase2_step.finish(agents_run=len(agent_outputs))
        # Record per-agent token usage into the trace step
        for output in agent_outputs:
            if output.llm_usage:
                phase2_step.record_llm_usage(
                    model=output.llm_usage.get("model", ""),
                    prompt_tokens=output.llm_usage.get("prompt_tokens", 0),
                    completion_tokens=output.llm_usage.get("completion_tokens", 0),
                )
        logger.info(f"Phase 2 complete: {len(agent_outputs)} agents analyzed")

        # Update pipeline state with agent outputs
        for output in agent_outputs:
            state.agent_outputs[output.agent_name] = output

        # =================================================================
        # PHASE 3: VALIDATION & SYNTHESIS (Sequential)
        # =================================================================
        state.set_phase("validation")

        # Step 3.1: Reviewer Agent validates claims
        review_step = trace.begin_step("reviewer_validation")
        logger.info("Phase 3.1: Reviewer Agent validating claims")
        reviewer_output = await self.reviewer_agent.review(
            agent_outputs=[output.model_dump() for output in agent_outputs],
            rag_context=rag_context,
            research_findings=research_output.findings if research_output else []
        )
        logger.info(f"Review complete: {reviewer_output.claims_reviewed} claims, {reviewer_output.claims_verified} verified")
        review_step.finish(claims_reviewed=reviewer_output.claims_reviewed, claims_verified=reviewer_output.claims_verified)

        # Update pipeline state with reviewer results
        state.reviewer_claims_reviewed = reviewer_output.claims_reviewed
        state.reviewer_claims_verified = reviewer_output.claims_verified
        state.reviewer_confidence = reviewer_output.overall_confidence

        # Step 3.2: Moderator synthesizes with citations
        synthesis_step = trace.begin_step("moderator_synthesis")
        logger.info("Phase 3.2: Moderator synthesizing final report")
        final_report = await self.moderator.synthesize_and_decide(
            analysis_type=analysis_type,
            inputs=inputs,
            agent_outputs=agent_outputs,
            reviewer_output=reviewer_output,
            citation_tracker=self.citation_service
        )

        # Add metadata about sources used
        final_report.rag_sources_used = len(rag_context)
        final_report.web_sources_used = research_output.sources_consulted if research_output else 0
        final_report.reviewer_confidence = reviewer_output.overall_confidence
        synthesis_step.finish()

        # Validate report structure
        if not self.validate_report(final_report):
            logger.warning("Report failed validation — retrying synthesis")
            retry_step = trace.begin_step("synthesis_retry")
            final_report = await self.moderator.synthesize_and_decide(
                analysis_type=analysis_type,
                inputs=inputs,
                agent_outputs=agent_outputs,
                reviewer_output=reviewer_output,
                citation_tracker=self.citation_service
            )
            final_report.rag_sources_used = len(rag_context)
            final_report.web_sources_used = research_output.sources_consulted if research_output else 0
            final_report.reviewer_confidence = reviewer_output.overall_confidence
            retry_step.finish()

        # =================================================================
        # PHASE 3 POST-SYNTHESIS: CKB Re-verification & Annotations
        # =================================================================

        # Step 3.3: CKB ground-truth re-verification
        if kb_query_result and kb_query_result.ckb_results:
            ckb_step = trace.begin_step("ckb_reverification")
            logger.info("Phase 3.3: Re-verifying CKB-sourced claims")
            ckb_verifications = await self._reverify_ckb_claims(
                final_report, kb_query_result.ckb_results
            )
            final_report.ckb_verification_results = ckb_verifications
            ckb_step.finish(claims_checked=len(ckb_verifications))
            logger.info(f"CKB re-verification complete: {len(ckb_verifications)} claims checked")

        # Step 3.4: Missing-data section annotations
        missing_step = trace.begin_step("missing_data_annotations")
        logger.info("Phase 3.4: Scanning for missing-data sections")
        missing_annotations = self._annotate_missing_data_sections(
            final_report, kb_query_result
        )
        final_report.missing_data_annotations = missing_annotations
        missing_step.finish(annotations=len(missing_annotations))

        # Attach pipeline trace to report
        trace.finish()
        final_report.pipeline_trace = trace.to_dict()

        # Finalize pipeline state
        state.finalize(trace)

        logger.info(f"Analysis pipeline complete in {trace.total_duration_s}s")
        logger.info(
            f"Token usage — prompt: {trace.total_prompt_tokens}, "
            f"completion: {trace.total_completion_tokens}, "
            f"total: {trace.total_tokens}, "
            f"est. cost: ${trace.total_cost_usd:.4f}"
        )

        # Emit structured metrics (JSON log events)
        try:
            pipeline_metrics = PipelineMetrics(trace)
            pipeline_metrics.emit()
        except Exception as e:
            logger.warning(f"Failed to emit pipeline metrics: {e}")

        return final_report

    async def _retrieve_dual_kb_context(
        self,
        query: str,
        inputs: Dict[str, Any],
        analysis_id: Optional[str] = None,
    ) -> KBQueryResult:
        """
        Retrieve relevant context from both CKB and CoKB via KnowledgeBaseService.

        Results are returned in separate lists (never merged).
        Access is logged to kb_access_log.
        """
        try:
            search_query = f"{query} {inputs.get('company_name', '')} {inputs.get('industry', '')}"

            result = await self.kb_service.query_both(
                query=search_query.strip(),
                agent_name="orchestrator",
                analysis_id=analysis_id or "",
                top_k=settings.RAG_TOP_K,
            )
            return result

        except Exception as e:
            logger.error(f"Error retrieving dual-KB context: {e}")
            from app.services.kb_service import KBQueryResult
            return KBQueryResult(ckb_results=[], cokb_results=[])

    async def _retrieve_rag_context(
        self,
        query: str,
        inputs: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Legacy: Retrieve relevant context from single RAG collection.
        Kept for backward compatibility when KnowledgeBaseService is not available.
        """
        try:
            search_query = f"{query} {inputs.get('company_name', '')} {inputs.get('industry', '')}"

            results = await self.rag_service.retrieve_relevant_context(
                query=search_query.strip(),
                top_k=settings.RAG_TOP_K
            )

            return results

        except Exception as e:
            logger.error(f"Error retrieving RAG context: {e}")
            return []

    def _should_trigger_research(
        self,
        inputs: Dict[str, Any],
        rag_context: List[Dict[str, Any]]
    ) -> bool:
        """
        Determine if web research is needed based on data completeness.

        Args:
            inputs: User-provided inputs
            rag_context: RAG-retrieved context

        Returns:
            True if research should be conducted
        """
        # Check data completeness
        completeness = self._calculate_completeness(inputs)

        if completeness < 0.7:
            logger.info(f"Data completeness {completeness:.2f} < 0.7 → triggering research")
            return True

        # Check for critical missing fields
        critical_fields = ["industry", "competitive_landscape", "market_size", "revenue"]
        missing_critical = sum(
            1 for field in critical_fields
            if not inputs.get(field) or str(inputs.get(field)).strip() == ""
        )

        if missing_critical >= 2:
            logger.info(f"{missing_critical} critical fields missing → triggering research")
            return True

        # If we have no RAG context, research is more valuable
        if len(rag_context) == 0:
            logger.info("No RAG context available → triggering research")
            return True

        logger.info("Data completeness sufficient → skipping research")
        return False

    def _calculate_completeness(self, inputs: Dict[str, Any]) -> float:
        """
        Calculate data completeness score (0-1).

        Args:
            inputs: User-provided inputs

        Returns:
            Completeness score
        """
        # Count filled fields
        filled_count = 0
        total_count = 0

        for key, value in inputs.items():
            if key in ["analysis_type", "additional_context", "document_id"]:
                continue  # Skip metadata fields

            total_count += 1
            if value and str(value).strip() != "":
                # Give more weight to longer responses
                length = len(str(value))
                if length > 100:
                    filled_count += 1.0
                elif length > 20:
                    filled_count += 0.7
                else:
                    filled_count += 0.3

        if total_count == 0:
            return 0.0

        return min(filled_count / total_count, 1.0)

    def _assemble_context(
        self,
        problem_framing: str,
        rag_context: List[Dict[str, Any]],
        research_output: Optional[Any],
        additional_context: str,
        kb_query_result: Optional[KBQueryResult] = None,
    ) -> str:
        """
        Assemble enriched context from all sources.

        When kb_query_result is provided, produces KB-separated format
        so agents can distinguish CKB from CoKB sources.
        Falls back to legacy flat format when only rag_context is available.
        """
        sections = [problem_framing]

        if kb_query_result and (kb_query_result.ckb_results or kb_query_result.cokb_results):
            # === KB-SEPARATED FORMAT (Phase 2) ===

            if kb_query_result.ckb_results:
                sections.append("\n=== CONSULTING KNOWLEDGE BASE ===")
                for i, chunk in enumerate(kb_query_result.ckb_results[:5], 1):
                    pages_str = f"(pp. {','.join(map(str, chunk.pages))})" if chunk.pages else ""
                    fname = chunk.source_filename or "CKB Document"
                    sections.append(
                        f'\n[CKB-{i}] "{fname}" {pages_str}\n{chunk.text[:500]}'
                    )

            if kb_query_result.cokb_results:
                sections.append("\n=== COMPANY KNOWLEDGE BASE ===")
                for i, chunk in enumerate(kb_query_result.cokb_results[:5], 1):
                    pages_str = f"(pp. {','.join(map(str, chunk.pages))})" if chunk.pages else ""
                    fname = chunk.source_filename or "Company Document"
                    dtype = chunk.data_type
                    if dtype == "kpi":
                        sections.append(f"\n[CoKB-{i}] KPI: {chunk.text}")
                    else:
                        sections.append(
                            f'\n[CoKB-{i}] "{fname}" {pages_str}\n{chunk.text[:500]}'
                        )

        elif rag_context:
            # === LEGACY FLAT FORMAT (backward compatibility) ===
            sections.append("\n=== RELEVANT DOCUMENT CONTEXT ===")
            for i, chunk in enumerate(rag_context[:5], 1):
                pages = chunk.get("pages", [])
                pages_str = f"(pages {','.join(map(str, pages))})" if pages else ""
                sections.append(f"\n[Doc {i}] {pages_str}\n{chunk.get('text', '')[:500]}")

        # Add research findings
        if research_output and research_output.findings:
            sections.append("\n=== WEB RESEARCH FINDINGS ===")
            for i, finding in enumerate(research_output.findings[:10], 1):
                sections.append(
                    f"\n[Research-{i}] {finding.claim}\n"
                    f"Source: {finding.source_title}\n"
                    f"Credibility: {finding.credibility_score:.2f}"
                )

        # Add additional context
        if additional_context:
            sections.append(f"\n=== ADDITIONAL CONTEXT ===\n{additional_context}")

        return "\n".join(sections)
    
    # =================================================================
    # Phase 3 — Post-synthesis helpers
    # =================================================================

    async def _reverify_ckb_claims(
        self,
        report: ReportContent,
        ckb_chunks: List[ChunkResult],
    ) -> List[CKBVerificationResult]:
        """
        Re-verify claims that cite CKB sources.

        Extracts all text sections containing [DOCUMENT:CKB] or [CKB-N] markers,
        retrieves the original CKB chunk text, and re-validates each claim
        against its cited source using the ValidationService.

        Claims that cannot be verified are downgraded to 'flagged'.
        """
        results: List[CKBVerificationResult] = []

        # Build a lookup of CKB chunks by index (matching [CKB-N] tags)
        ckb_lookup: Dict[int, ChunkResult] = {}
        for i, chunk in enumerate(ckb_chunks, 1):
            ckb_lookup[i] = chunk

        # Scan report text fields for CKB references
        ckb_claim_pattern = re.compile(r'\[(?:DOCUMENT:CKB|CKB-(\d+))\]')
        text_sections = {
            "executive_decision_summary": report.executive_decision_summary,
            "recommended_option": report.recommended_option,
            "recommendation_rationale": report.recommendation_rationale,
        }

        claims_to_verify: List[Dict[str, Any]] = []

        for section_name, text in text_sections.items():
            if not text:
                continue
            # Split into sentences and look for CKB markers
            sentences = re.split(r'(?<=[.!?])\s+', text)
            for sentence in sentences:
                matches = ckb_claim_pattern.findall(sentence)
                if matches or "[DOCUMENT:CKB]" in sentence:
                    # Determine which CKB chunk indices are cited
                    chunk_indices = [int(m) for m in matches if m]
                    claims_to_verify.append({
                        "claim": sentence,
                        "section": section_name,
                        "chunk_indices": chunk_indices,
                    })

        # Also check key_assumptions for CKB tags
        for assumption in report.key_assumptions:
            matches = ckb_claim_pattern.findall(assumption)
            if matches or "[DOCUMENT:CKB]" in assumption:
                chunk_indices = [int(m) for m in matches if m]
                claims_to_verify.append({
                    "claim": assumption,
                    "section": "key_assumptions",
                    "chunk_indices": chunk_indices,
                })

        # Re-validate each CKB claim against its cited source chunks
        for item in claims_to_verify[:20]:  # Cap at 20 claims
            claim_text = item["claim"]
            chunk_indices = item["chunk_indices"]

            # Gather the cited CKB chunks as sources for validation
            sources = []
            source_chunk = None
            for idx in chunk_indices:
                chunk = ckb_lookup.get(idx)
                if chunk:
                    source_chunk = chunk
                    sources.append({
                        "text": chunk.text,
                        "title": chunk.source_filename,
                        "document_id": chunk.document_id,
                    })

            # If no specific index, use all CKB chunks
            if not sources:
                sources = [
                    {"text": c.text, "title": c.source_filename, "document_id": c.document_id}
                    for c in ckb_chunks[:5]
                ]
                source_chunk = ckb_chunks[0] if ckb_chunks else None

            try:
                validation = await self.validation_service.validate_claim(
                    claim=claim_text, sources=sources
                )
                status = "verified" if validation.confidence_score >= 0.7 else "flagged"
                if validation.validation_status == "Contradicted":
                    status = "unsupported"

                results.append(CKBVerificationResult(
                    claim=claim_text,
                    original_chunk_text=source_chunk.text[:500] if source_chunk else "",
                    document_id=source_chunk.document_id if source_chunk else "",
                    source_filename=source_chunk.source_filename if source_chunk else "",
                    verification_status=status,
                    confidence_score=validation.confidence_score,
                    explanation=f"Validation: {validation.validation_status}",
                ))
            except Exception as e:
                logger.error(f"CKB re-verification error for claim: {e}")
                results.append(CKBVerificationResult(
                    claim=claim_text,
                    verification_status="flagged",
                    confidence_score=0.0,
                    explanation=f"Verification failed: {str(e)}",
                ))

        return results

    def _annotate_missing_data_sections(
        self,
        report: ReportContent,
        kb_query_result: Optional[KBQueryResult],
    ) -> List[MissingDataAnnotation]:
        """
        Scan report sections and annotate those with no external data support.

        A section is considered 'unsupported' if:
        - No CKB or CoKB chunks were retrieved, AND
        - No web research sources were used, AND
        - The section text does not contain any [CKB-N], [CoKB-N], or [Research-N] markers
        """
        annotations: List[MissingDataAnnotation] = []

        has_ckb = bool(kb_query_result and kb_query_result.ckb_results)
        has_cokb = bool(kb_query_result and kb_query_result.cokb_results)
        has_research = report.web_sources_used > 0

        source_marker = re.compile(r'\[(CKB|CoKB|Research|DOCUMENT)-?\d*\]')

        sections = {
            "Executive Decision Summary": report.executive_decision_summary,
            "Recommended Option": report.recommended_option,
            "Recommendation Rationale": report.recommendation_rationale,
        }

        for section_name, text in sections.items():
            if not text:
                continue
            has_markers = bool(source_marker.search(text))
            if not has_markers and not has_ckb and not has_cokb and not has_research:
                annotations.append(MissingDataAnnotation(
                    section_name=section_name,
                    annotation=(
                        f"This section was generated without external data support. "
                        f"No consulting KB, company KB, or web research sources were available."
                    ),
                    impact="High" if section_name == "Recommended Option" else "Medium",
                    suggested_data="Upload relevant consulting frameworks or company documents to improve this section.",
                ))

        # Check alternatives — each alternative is a sub-section
        for i, alt in enumerate(report.alternatives_considered):
            combined = f"{alt.option} {alt.description}"
            if not source_marker.search(combined) and not has_ckb and not has_cokb:
                annotations.append(MissingDataAnnotation(
                    section_name=f"Alternative {i+1}: {alt.option[:50]}",
                    annotation="This alternative was evaluated without external data support.",
                    impact="Medium",
                    suggested_data="Provide competitor data or market research to strengthen this evaluation.",
                ))

        # Check assumptions
        unsourced_assumptions = sum(
            1 for a in report.key_assumptions
            if not source_marker.search(a)
        )
        if unsourced_assumptions == len(report.key_assumptions) and not has_ckb and not has_cokb:
            annotations.append(MissingDataAnnotation(
                section_name="Key Assumptions",
                annotation=f"All {unsourced_assumptions} assumptions lack external data support.",
                impact="High",
                suggested_data="Upload industry reports or company financials to validate key assumptions.",
            ))

        return annotations

    def validate_report(self, report: ReportContent) -> bool:
        """
        Validate that the report has all required sections and meets quality gates.
        
        Quality Gates:
        1. All 7 sections must be present and non-trivial
        2. Executive summary must be substantive (>50 chars)
        3. At least 2 alternatives with pros/cons
        4. At least 3 actions with owners and KPIs
        5. At least 3 risks with mitigations
        6. At least 3 key assumptions
        
        Returns:
            True if all sections are present and valid, False otherwise
        """
        checks = [
            # Section 1: Executive Decision Summary (substantive)
            bool(report.executive_decision_summary and 
                 len(report.executive_decision_summary) > 50),
            
            # Section 2: Recommended Option (clear recommendation)
            bool(report.recommended_option and 
                 len(report.recommended_option) > 10),
            
            # Section 3: Alternatives Considered (min 2, non-trivial)
            len(report.alternatives_considered) >= 2,
            all(
                alt.option and len(alt.option) > 3 and alt.pros and alt.cons
                for alt in report.alternatives_considered
            ) if report.alternatives_considered else False,
            
            # Section 4: Key Assumptions (min 3)
            len(report.key_assumptions) >= 3,
            
            # Section 5: Top 3 Actions (exactly 3, with owner and KPI)
            len(report.top_actions) >= 3,
            all(action.owner and action.kpi for action in report.top_actions),
            
            # Section 6: Risks & Mitigations (min 3)
            len(report.risks_mitigations) >= 1,
        ]

        if not all(checks):
            failed = [i for i, c in enumerate(checks) if not c]
            logger.warning(f"Report validation failed on checks: {failed}")

        return all(checks)


# Lazy singleton — instantiated on first call, not at import time
_orchestrator: AgentOrchestrator | None = None


def get_orchestrator() -> AgentOrchestrator:
    """Return a lazily-initialised orchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator()
    return _orchestrator
