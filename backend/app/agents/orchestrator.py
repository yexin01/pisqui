"""
Deterministic Pipeline Orchestrator — Market Entry v1

Executes a fixed 3-phase pipeline that matches ``architecture.md``:

  Phase 1  — Enrichment (sequential)
    1) Gate check  (analysis must be in the registry)
    2) Problem framing
    3) Retrieval   (RAG / KB context)
    4) Research    (ResearchBrief — evidence only)

  Phase 2  — Core Analysis (parallel)
    5) Specialist agents  (Strategy / GTM / Risk for Market Entry)

  Phase 3  — Validation & Synthesis (sequential)
    6) Reviewer   (claim validation, confidence signals)
    7) Moderator  (final report synthesis)

Key principles:
  • No prompts hardcoded — everything loaded from overlay files.
  • Structured artifacts passed between phases (Pydantic models).
  • JSON outputs validated at every boundary.
  • Extensible: add a new analysis by registering spec + prompts.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional

import openai

from app.agents.registry import (
    is_supported,
    get_registry_entry,
    get_specialist_roles,
    normalize_analysis_type,
)
from app.agents import prompt_loader
from app.agents.artifacts import (
    ProblemFraming,
    EnrichedContext,
    ResearchBrief,
    ResearchSource,
    ResearchFindingItem,
    SpecialistOutputs,
    StrategySpecialistOutput,
    GTMSpecialistOutput,
    RiskSpecialistOutput,
    ReviewerValidationOutput,
    MarketEntryReport,
    PipelineResult,
)
from app.agents.specialist import SpecialistRunner
from app.agents.base_with_retry import RetryMixin
from app.services.pipeline_trace import PipelineTrace
from app.config import settings

logger = logging.getLogger(__name__)


# =========================================================================
# Helper: normalise raw LLM output so every value is a plain string
# =========================================================================

def _value_to_string(value) -> str:
    """
    Convert any JSON value to a readable plain-text string.

    The LLM often returns lists or objects for fields that our Pydantic model
    defines as ``str``.  This function gracefully flattens them:
    - str  → returned as-is
    - list of str → bullet list
    - list of dicts → numbered paragraphs with key–value pairs
    - dict → key–value lines
    - other → json.dumps fallback
    """
    if isinstance(value, str):
        return value
    if value is None:
        return ""

    if isinstance(value, list):
        parts = []
        for i, item in enumerate(value, 1):
            if isinstance(item, str):
                parts.append(f"- {item}")
            elif isinstance(item, dict):
                lines = []
                for k, v in item.items():
                    label = k.replace("_", " ").title()
                    lines.append(f"{label}: {v}")
                parts.append(f"{i}. " + " | ".join(lines))
            else:
                parts.append(f"- {item}")
        return "\n".join(parts)

    if isinstance(value, dict):
        lines = []
        for k, v in value.items():
            label = k.replace("_", " ").title()
            lines.append(f"{label}: {v}")
        return "\n".join(lines)

    return json.dumps(value, default=str)


def _normalize_report_fields(raw: Dict[str, Any]) -> Dict[str, str]:
    """
    Convert all values in *raw* to strings so they can be passed to
    ``MarketEntryReport(**normalized)`` without validation errors.
    """
    return {k: _value_to_string(v) for k, v in raw.items()}


# Schema classes per specialist role (for JSON validation)
_SPECIALIST_SCHEMAS = {
    "strategy": StrategySpecialistOutput,
    "gtm": GTMSpecialistOutput,
    "risk": RiskSpecialistOutput,
}


class AgentOrchestrator(RetryMixin):
    """
    Deterministic orchestrator for the analysis pipeline.

    Currently supports Market Entry.  Extending to other types requires
    only adding registry entries and corresponding spec / prompt files.
    """

    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL

        # Optional services (may be unavailable in lightweight environments)
        self.kb_service = None
        self.rag_service = None
        if settings.ENABLE_RAG:
            try:
                from app.services.kb_service import KnowledgeBaseService
                self.kb_service = KnowledgeBaseService()
            except Exception:
                pass
            if self.kb_service is None:
                try:
                    from app.services.rag_service import RAGService
                    self.rag_service = RAGService()
                except Exception:
                    pass

    # ================================================================
    # Main entry point
    # ================================================================

    async def run_analysis(
        self,
        analysis_type: str,
        inputs: Dict[str, Any],
        use_rag: bool = True,
        conduct_research: Optional[bool] = None,
        analysis_id: Optional[str] = None,
    ) -> PipelineResult:
        """
        Execute the deterministic analysis pipeline.

        Returns a ``PipelineResult`` containing the final report **and** all
        intermediate artifacts for traceability.

        Raises ``ValueError`` if *analysis_type* is not supported.
        """
        # Normalise legacy IDs (e.g. market_entry_scan → market_entry)
        analysis_type = normalize_analysis_type(analysis_type)

        # ── Gate check ──────────────────────────────────────────────
        if not is_supported(analysis_type):
            raise ValueError(
                f"Analysis type '{analysis_type}' is not supported. "
                f"Missing spec or prompt files."
            )

        entry = get_registry_entry(analysis_type)
        trace = PipelineTrace().start(analysis_type=analysis_type)
        result = PipelineResult(
            analysis_type=analysis_type,
            analysis_id=analysis_id or "",
        )

        try:
            # ════════════════════════════════════════════════════════
            # PHASE 1 — ENRICHMENT  (sequential)
            # ════════════════════════════════════════════════════════

            # 1.1  Problem framing
            step = trace.begin_step("problem_framing")
            framing = self._build_framing(analysis_type, inputs)
            result.problem_framing = framing
            step.finish()

            # 1.2  Retrieval (RAG / KB)
            rag_chunks: List[Dict[str, Any]] = []
            if use_rag and self.kb_service and settings.ENABLE_RAG:
                step = trace.begin_step("kb_retrieval")
                try:
                    kb_result = await self.kb_service.query_both(
                        query=(
                            f"{framing.decision_question} "
                            f"{inputs.get('company_name', '')} "
                            f"{inputs.get('industry', '')}"
                        ).strip(),
                        agent_name="orchestrator",
                        analysis_id=analysis_id or "",
                        top_k=settings.RAG_TOP_K,
                    )
                    rag_chunks = [r.to_dict() for r in kb_result.all_results]
                except Exception as exc:
                    logger.error("KB retrieval failed: %s", exc)
                step.finish(chunks=len(rag_chunks))
            elif use_rag and self.rag_service and settings.ENABLE_RAG:
                step = trace.begin_step("rag_retrieval")
                try:
                    rag_chunks = await self.rag_service.retrieve_relevant_context(
                        query=(
                            f"{framing.decision_question} "
                            f"{inputs.get('company_name', '')}"
                        ).strip(),
                        top_k=settings.RAG_TOP_K,
                    )
                except Exception as exc:
                    logger.error("RAG retrieval failed: %s", exc)
                step.finish(chunks=len(rag_chunks))

            # 1.3  Research
            research_brief: Optional[ResearchBrief] = None
            should_research = (
                conduct_research
                if conduct_research is not None
                else self._should_research(inputs, rag_chunks)
            )
            if should_research and settings.ENABLE_WEB_RESEARCH:
                step = trace.begin_step("research")
                research_brief = await self._run_research(
                    analysis_type, inputs, framing,
                )
                result.research_brief = research_brief
                step.finish(
                    findings=len(research_brief.findings) if research_brief else 0,
                )

            # 1.4  Assemble enriched context
            ckb_content = prompt_loader.load_all_ckb_modules(analysis_type)
            enriched = EnrichedContext(
                problem_framing=framing,
                user_inputs=inputs,
                ckb_content=ckb_content,
                rag_chunks=rag_chunks,
                research_brief=research_brief,
                additional_context=inputs.get("additional_context", ""),
            )
            context_text = enriched.to_prompt_text()
            result.enriched_context_summary = context_text[:500]

            # ════════════════════════════════════════════════════════
            # PHASE 2 — SPECIALISTS IN PARALLEL
            # ════════════════════════════════════════════════════════
            phase2_step = trace.begin_step("specialists")
            roles = get_specialist_roles(analysis_type)
            runners = {
                role: SpecialistRunner(
                    role_name=role,
                    display_name=f"{role.title()} Agent",
                    schema_class=_SPECIALIST_SCHEMAS.get(role),
                )
                for role in roles
            }

            coros = [
                self._safe_specialist(
                    role,
                    asyncio.wait_for(
                        runner.run(analysis_type, context_text),
                        timeout=120,
                    ),
                )
                for role, runner in runners.items()
            ]
            raw_pairs = await asyncio.gather(*coros)
            raw_outputs: Dict[str, Dict[str, Any]] = dict(raw_pairs)

            specialist_outputs = SpecialistOutputs(
                strategy=raw_outputs.get("strategy"),
                gtm=raw_outputs.get("gtm"),
                risk=raw_outputs.get("risk"),
            )
            # Attempt typed parsing (non-fatal)
            for role, schema_cls in _SPECIALIST_SCHEMAS.items():
                raw = raw_outputs.get(role)
                if raw and "error" not in raw:
                    try:
                        parsed = schema_cls(**raw)
                        setattr(specialist_outputs, f"{role}_parsed", parsed)
                    except Exception:
                        pass

            result.specialist_outputs = specialist_outputs
            phase2_step.finish(agents=len(raw_outputs))

            # ════════════════════════════════════════════════════════
            # PHASE 3 — VALIDATION & SYNTHESIS  (sequential)
            # ════════════════════════════════════════════════════════

            # 3.1  Reviewer
            review_step = trace.begin_step("reviewer")
            reviewer_output = await self._run_reviewer(
                analysis_type, specialist_outputs, enriched,
            )
            result.reviewer_output = reviewer_output
            review_step.finish()

            # 3.2  Moderator
            synthesis_step = trace.begin_step("moderator")
            report = await self._run_moderator(
                analysis_type, specialist_outputs, reviewer_output, enriched,
            )
            result.report = report
            result.report_raw = report.model_dump()
            synthesis_step.finish()

        except Exception as exc:
            logger.error("Pipeline error: %s", exc, exc_info=True)
            result.success = False
            result.errors.append(str(exc))

        # Finalise trace & metrics
        trace.finish()
        result.pipeline_trace = trace.to_dict()

        try:
            from app.services.metrics import PipelineMetrics
            PipelineMetrics(trace).emit()
        except Exception:
            pass

        logger.info(
            "Pipeline complete in %.1fs  (tokens=%d, cost=$%.4f)",
            trace.total_duration_s,
            trace.total_tokens,
            trace.total_cost_usd,
        )
        return result

    # ================================================================
    # Phase 1 helpers
    # ================================================================

    def _build_framing(
        self, analysis_type: str, inputs: Dict[str, Any],
    ) -> ProblemFraming:
        company = inputs.get("company_name", "Unknown Company")
        target_market = inputs.get("target_market", "the target market")
        product = inputs.get("product_service", "the product/service")

        decision_question = (
            f"Should {company} enter {target_market} with {product}?"
        )
        scope_hypothesis = (
            f"{company} is evaluating entry into {target_market}. "
            f"Product/service: {product}. "
            f"Home market: {inputs.get('home_market', 'not specified')}."
        )

        constraints: List[str] = []
        if inputs.get("available_budget"):
            constraints.append(f"Budget: {inputs['available_budget']}")
        if inputs.get("timeline"):
            constraints.append(f"Timeline: {inputs['timeline']}")
        if inputs.get("regulatory_concerns"):
            constraints.append(f"Regulatory: {inputs['regulatory_concerns']}")

        unknowns: List[str] = []
        for field in ("market_knowledge", "potential_partners"):
            val = inputs.get(field, "")
            if not val or str(val).strip().lower() in ("", "unknown", "none", "n/a"):
                unknowns.append(field.replace("_", " ").title())

        return ProblemFraming(
            analysis_type=analysis_type,
            company_name=company,
            decision_question=decision_question,
            scope_hypothesis=scope_hypothesis,
            constraints=constraints,
            unknowns=unknowns,
            raw_inputs=inputs,
        )

    def _should_research(
        self, inputs: Dict[str, Any], rag_chunks: list,
    ) -> bool:
        filled = sum(1 for v in inputs.values() if v and str(v).strip())
        total = max(len(inputs), 1)
        if filled / total < 0.6:
            return True
        if not rag_chunks:
            return True
        return False

    async def _run_research(
        self,
        analysis_type: str,
        inputs: Dict[str, Any],
        framing: ProblemFraming,
    ) -> ResearchBrief:
        """Delegate to the existing ResearchAgent and map to ResearchBrief."""
        try:
            from app.agents.research import ResearchAgent

            agent = ResearchAgent()
            if not agent.is_available():
                return ResearchBrief(gaps=["Research service not available"])

            output = await agent.analyze(
                analysis_type=analysis_type,
                company_inputs=inputs,
                context={
                    "problem_framing": framing.decision_question,
                    "scope": framing.scope_hypothesis,
                },
            )

            sources = [
                ResearchSource(
                    title=f.source_title,
                    url=f.source_url,
                    date=f.source_date,
                    credibility_notes=f"Score: {f.credibility_score:.2f}",
                )
                for f in output.findings
            ]
            findings = [
                ResearchFindingItem(
                    claim=f.claim,
                    snippet=f.excerpt,
                    source_reference=f.source_title,
                )
                for f in output.findings
            ]
            return ResearchBrief(
                sources=sources,
                findings=findings,
                gaps=output.gaps_remaining,
                queries_executed=output.queries_executed,
                confidence=output.confidence,
            )
        except Exception as exc:
            logger.error("Research step failed: %s", exc)
            return ResearchBrief(gaps=[f"Research failed: {exc}"])

    # ================================================================
    # Phase 2 helpers
    # ================================================================

    @staticmethod
    async def _safe_specialist(role: str, coro) -> tuple:
        """Run a specialist coroutine; return (role, dict) even on failure."""
        try:
            output = await coro
            return (role, output)
        except Exception as exc:
            logger.error("%s specialist failed: %s", role, exc)
            return (role, {"error": str(exc), "partial": True})

    # ================================================================
    # Phase 3 helpers
    # ================================================================

    async def _run_reviewer(
        self,
        analysis_type: str,
        specialist_outputs: SpecialistOutputs,
        enriched: EnrichedContext,
    ) -> ReviewerValidationOutput:
        """Run the Reviewer using its overlay prompt."""
        overlay = prompt_loader.load_reviewer_rules(analysis_type)
        if not overlay:
            logger.warning("No reviewer rules found — skipping validation")
            return ReviewerValidationOutput(
                overall_confidence_recommendation="Low",
                reviewer_notes="Reviewer rules not available.",
            )

        truth_objects = prompt_loader.load_truth_objects(analysis_type) or ""
        evidence_map = prompt_loader.load_evidence_map(analysis_type) or ""
        evidence_std = (
            prompt_loader.load_ckb_module(analysis_type, "ME_07_Evidence_Standards.md")
            or ""
        )

        system_prompt = (
            "You are the Reviewer Agent within PISQUI. "
            "Return ONLY valid JSON matching the schema in your instructions.\n\n"
            f"{overlay}"
        )

        user_parts = ["## SPECIALIST OUTPUTS FOR REVIEW\n"]
        for label, data in [
            ("Strategy Agent", specialist_outputs.strategy),
            ("GTM Agent", specialist_outputs.gtm),
            ("Risk Agent", specialist_outputs.risk),
        ]:
            if data:
                user_parts.append(
                    f"### {label}\n```json\n"
                    f"{json.dumps(data, indent=2, default=str)[:3000]}\n```\n"
                )
        if truth_objects:
            user_parts.append(f"\n## TRUTH OBJECTS SPEC\n{truth_objects[:2000]}\n")
        if evidence_map:
            user_parts.append(f"\n## EVIDENCE MAP\n{evidence_map[:2000]}\n")
        if evidence_std:
            user_parts.append(
                f"\n## EVIDENCE STANDARDS (CKB)\n{evidence_std[:2000]}\n"
            )

        user_prompt = "\n".join(user_parts)

        try:
            response = await self.call_llm_with_retry(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=3000,
            )
            raw = json.loads(response.choices[0].message.content)
            try:
                return ReviewerValidationOutput(**raw)
            except Exception:
                return ReviewerValidationOutput(
                    overall_confidence_recommendation=raw.get(
                        "overall_confidence_recommendation", "Medium"
                    ),
                    reviewer_notes=raw.get(
                        "reviewer_notes", json.dumps(raw, default=str)[:500]
                    ),
                )
        except Exception as exc:
            logger.error("Reviewer failed: %s", exc)
            return ReviewerValidationOutput(
                overall_confidence_recommendation="Low",
                reviewer_notes=f"Reviewer error: {exc}",
            )

    async def _run_moderator(
        self,
        analysis_type: str,
        specialist_outputs: SpecialistOutputs,
        reviewer_output: ReviewerValidationOutput,
        enriched: EnrichedContext,
    ) -> MarketEntryReport:
        """Run the Moderator using its synthesis overlay prompt."""
        overlay = prompt_loader.load_moderator_synthesis(analysis_type)
        if not overlay:
            logger.error("No moderator synthesis prompt found")
            return MarketEntryReport(
                executive_summary="Moderator prompt missing — analysis incomplete.",
                recommendation="Unable to produce recommendation.",
                confidence_assessment="Low",
            )

        contract = prompt_loader.load_analysis_contract(analysis_type) or ""
        truth_objects = prompt_loader.load_truth_objects(analysis_type) or ""

        system_prompt = (
            "You are the Moderator Agent within PISQUI. "
            "Return ONLY valid JSON matching the schema in your instructions.\n\n"
            "CRITICAL FORMAT RULES:\n"
            "1. Every value in your JSON output must be a PLAIN STRING.\n"
            "2. Do NOT use arrays or nested objects as values.\n"
            "3. If a section contains multiple items (e.g. assumptions, risks, "
            "options), format them as a single multi-line string using markdown-"
            "style formatting: numbered lists (1. 2. 3.) or bullet points (- ).\n\n"
            "CRITICAL DEPTH RULES:\n"
            "- Each section MUST be substantive: at least 3-5 paragraphs or "
            "equivalent detail for narrative sections.\n"
            "- 'entry_options' must describe at least 3 distinct options with "
            "pros, cons, timeline, and cost for each.\n"
            "- 'key_assumptions' must list at least 5 assumptions with brief "
            "rationale for each.\n"
            "- 'key_risks' must list at least 5 risks with likelihood, impact, "
            "and mitigation for each.\n"
            "- 'kill_criteria' must list at least 3 specific, measurable "
            "conditions that would halt market entry.\n"
            "- 'competitive_landscape' must name specific competitors with "
            "their strengths, weaknesses, and market share estimates.\n"
            "- Use concrete data, numbers, and specifics from the specialist "
            "outputs — avoid vague generalities.\n\n"
            f"{overlay}"
        )

        user_parts = ["## VALIDATED SPECIALIST OUTPUTS\n"]
        for label, data in [
            ("Strategy Agent", specialist_outputs.strategy),
            ("GTM Agent", specialist_outputs.gtm),
            ("Risk Agent", specialist_outputs.risk),
        ]:
            if data:
                user_parts.append(
                    f"### {label}\n"
                    f"{json.dumps(data, indent=2, default=str)[:3000]}\n"
                )

        user_parts.append(
            f"\n## REVIEWER OUTPUT\n"
            f"{json.dumps(reviewer_output.model_dump(), indent=2, default=str)[:2000]}\n"
        )

        if contract:
            user_parts.append(f"\n## ANALYSIS CONTRACT\n{contract[:1500]}\n")
        if truth_objects:
            user_parts.append(f"\n## TRUTH OBJECTS\n{truth_objects[:1500]}\n")

        user_prompt = "\n".join(user_parts)

        try:
            response = await self.call_llm_with_retry(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
                max_tokens=8000,
            )
            raw = json.loads(response.choices[0].message.content)

            # Normalise: LLM often returns lists/dicts for fields that the
            # Pydantic model defines as plain strings.
            normalized = _normalize_report_fields(raw)

            try:
                return MarketEntryReport(**normalized)
            except Exception as ve:
                logger.warning("MarketEntryReport validation after normalize: %s", ve)
                # Last-resort fallback: pick only known fields
                return MarketEntryReport(
                    **{
                        k: normalized.get(k, "")
                        for k in MarketEntryReport.model_fields
                    }
                )
        except Exception as exc:
            logger.error("Moderator failed: %s", exc)
            return MarketEntryReport(
                executive_summary=f"Synthesis failed: {exc}",
                recommendation="Unable to produce recommendation.",
                confidence_assessment="Low",
            )

    # ================================================================
    # Report validation (kept for backward compat with analysis_service)
    # ================================================================

    @staticmethod
    def validate_report(result: PipelineResult) -> bool:
        """Return True if the pipeline result looks complete."""
        if not result.success:
            return False
        report = result.report
        return bool(report.executive_summary and report.recommendation)


# ====================================================================
# Lazy singleton (same interface as before for analysis_service.py)
# ====================================================================

_orchestrator: Optional[AgentOrchestrator] = None


def get_orchestrator() -> AgentOrchestrator:
    """Return a lazily-initialised orchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator()
    return _orchestrator
