"""
Deterministic Pipeline Orchestrator — analysis-agnostic runtime.

Executes a fixed 3-phase pipeline matching ``architecture.md``:

  Phase 1  — Enrichment (sequential)
    1) Gate check  (analysis must be discovered by the registry)
    2) Input gating  (mandatory fields check from input_schema.md)
    3) Problem framing
    4) Retrieval   (RAG / KB context — if available)
    5) Research    (ResearchBrief — evidence only)

  Phase 2  — Core Analysis (parallel)
    6) Specialist agents  (roles discovered from *_overlay.md files)

  Phase 3  — Validation & Synthesis (sequential)
    7) Reviewer   (claim validation, confidence signals)
    8) Moderator  (final report synthesis)

Design principles:
  - ZERO analysis-specific logic in this module.
  - Roles discovered by registry; schemas resolved via _SCHEMA_REGISTRY.
  - JSON validation + repair retry for every role output.
  - Extensible: add analyses by creating spec + prompt files only.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, Type

import openai
from pydantic import BaseModel

from app.agents.registry import (
    is_supported,
    get_analysis_bundle,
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
    RoleResult,
    SpecialistOutputs,
    ReviewerValidationOutput,
    MarketEntryReport,
    PipelineResult,
    # Specialist schemas (Market Entry)
    StrategySpecialistOutput,
    GTMSpecialistOutput,
    RiskSpecialistOutput,
)
from app.agents.specialist import SpecialistRunner
from app.agents.json_validator import (
    validate_json_keys,
    validate_with_schema,
    build_repair_prompt,
    normalize_to_strings,
)
from app.agents.base_with_retry import RetryMixin
from app.services.pipeline_trace import PipelineTrace
from app.config import settings

logger = logging.getLogger(__name__)


# =========================================================================
# Schema registry — maps (analysis_type, role) → Pydantic schema class.
# New analyses register their schemas here.
# =========================================================================

_SCHEMA_REGISTRY: Dict[str, Dict[str, Type[BaseModel]]] = {
    "market_entry": {
        "strategy": StrategySpecialistOutput,
        "gtm": GTMSpecialistOutput,
        "risk": RiskSpecialistOutput,
        "reviewer": ReviewerValidationOutput,
        "moderator": MarketEntryReport,
    },
}


def _get_schema(analysis_type: str, role: str) -> Optional[Type[BaseModel]]:
    """Look up the Pydantic schema for a (type, role) pair."""
    return _SCHEMA_REGISTRY.get(analysis_type, {}).get(role)


# =========================================================================
# Input gating — generic mandatory field extraction from input_schema.md
# =========================================================================

# Mapping from input_schema.md field names → common user input field names
_INPUT_FIELD_ALIASES: Dict[str, List[str]] = {
    "product_description": ["product_service", "product_description"],
    "target_customer_type": ["target_customer_type", "target_market"],
    "target_geography": ["target_geography", "target_market"],
    "entry_objective": ["entry_objective", "entry_motivation"],
    "key_constraints": ["key_constraints", "available_budget", "timeline", "regulatory_concerns"],
}

_MANDATORY_LABELS = [
    "product_description",
    "target_customer_type",
    "target_geography",
    "entry_objective",
]


def _check_mandatory_inputs(
    inputs: Dict[str, Any],
    analysis_type: str,
) -> List[str]:
    """
    Return list of missing mandatory field labels.

    Uses input_schema.md field names and checks against aliases in user inputs.
    """
    missing: List[str] = []
    for label in _MANDATORY_LABELS:
        aliases = _INPUT_FIELD_ALIASES.get(label, [label])
        found = any(
            inputs.get(alias) and str(inputs[alias]).strip()
            for alias in aliases
        )
        if not found:
            missing.append(label)

    # "at least one constraint"
    constraint_aliases = _INPUT_FIELD_ALIASES.get("key_constraints", [])
    has_constraint = any(
        inputs.get(alias) and str(inputs[alias]).strip()
        for alias in constraint_aliases
    )
    if not has_constraint:
        missing.append("key_constraints (at least one)")

    return missing


# =========================================================================
# Orchestrator
# =========================================================================

class AgentOrchestrator(RetryMixin):
    """
    Analysis-agnostic orchestrator.

    Discovers roles and prompts at runtime via the registry;
    no analysis-specific logic beyond the schema registry mapping.
    """

    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL

        # Optional services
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
        """
        analysis_type = normalize_analysis_type(analysis_type)

        # ── Gate check ──────────────────────────────────────────────
        if not is_supported(analysis_type):
            raise ValueError(
                f"Analysis type '{analysis_type}' is not supported. "
                f"Missing spec or prompt files."
            )

        bundle = get_analysis_bundle(analysis_type)
        trace = PipelineTrace().start(analysis_type=analysis_type)
        result = PipelineResult(
            analysis_type=analysis_type,
            analysis_id=analysis_id or "",
        )

        # ── Input gating ───────────────────────────────────────────
        missing_fields = _check_mandatory_inputs(inputs, analysis_type)
        if missing_fields:
            logger.warning("Missing mandatory fields: %s", missing_fields)
            # Continue with degraded confidence rather than blocking
            result.errors.append(
                f"Missing mandatory inputs: {', '.join(missing_fields)}. "
                f"Analysis will proceed with reduced confidence."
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
                    schema_class=_get_schema(analysis_type, role),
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

            specialist_outputs = SpecialistOutputs()
            for role, raw_json in raw_pairs:
                schema_cls = _get_schema(analysis_type, role)
                is_error = "error" in raw_json
                role_result = RoleResult(
                    role=role,
                    raw_json=raw_json,
                    success=not is_error,
                )
                # Try typed parsing
                if not is_error and schema_cls:
                    ok, err = validate_with_schema(raw_json, schema_cls)
                    if ok:
                        role_result.parsed = schema_cls(**raw_json)
                    else:
                        role_result.errors.append(err or "Schema validation failed")
                specialist_outputs.roles[role] = role_result

            result.specialist_outputs = specialist_outputs
            phase2_step.finish(agents=len(roles))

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

        # Finalise trace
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
        """Build problem framing from user inputs — generic approach."""
        company = inputs.get("company_name", "Unknown Company")
        target = inputs.get("target_market", inputs.get("target_geography", "the target market"))
        product = inputs.get("product_service", inputs.get("product_description", "the product/service"))

        decision_question = (
            f"Should {company} enter {target} with {product}?"
        )
        scope_hypothesis = (
            f"{company} is evaluating entry into {target}. "
            f"Product/service: {product}. "
            f"Home market: {inputs.get('home_market', 'not specified')}."
        )

        constraints: List[str] = []
        for field_name in ("available_budget", "timeline", "regulatory_concerns", "key_constraints"):
            val = inputs.get(field_name)
            if val and str(val).strip():
                label = field_name.replace("_", " ").title()
                constraints.append(f"{label}: {val}")

        unknowns: List[str] = []
        for field_name in ("market_knowledge", "potential_partners"):
            val = inputs.get(field_name, "")
            if not val or str(val).strip().lower() in ("", "unknown", "none", "n/a"):
                unknowns.append(field_name.replace("_", " ").title())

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

        # Build user prompt with ALL specialist outputs (generic)
        user_parts = ["## SPECIALIST OUTPUTS FOR REVIEW\n"]
        for role, role_result in specialist_outputs.roles.items():
            if role_result.success and role_result.raw_json:
                user_parts.append(
                    f"### {role.title()} Agent\n```json\n"
                    f"{json.dumps(role_result.raw_json, indent=2, default=str)[:3000]}\n```\n"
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

            # Validate + repair
            schema_cls = _get_schema(analysis_type, "reviewer") or ReviewerValidationOutput
            ok, err = validate_with_schema(raw, schema_cls)
            if ok:
                return schema_cls(**raw)

            # Repair attempt
            logger.warning("Reviewer output validation failed: %s — retrying", err)
            repair = await self._repair_json(raw, err or "", schema_cls)
            if repair is not None:
                ok2, _ = validate_with_schema(repair, schema_cls)
                if ok2:
                    return schema_cls(**repair)

            # Fallback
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
            "1. The 11 narrative sections (executive_summary through confidence_assessment) "
            "must be PLAIN STRINGS. Format multi-item sections as multi-line strings "
            "with numbered lists or bullet points.\n"
            "2. The 4 analytical framework fields (swot_analysis, pestel_analysis, "
            "porters_five_forces, market_attractiveness_score) must be JSON OBJECTS "
            "following the exact schemas below.\n"
            "3. The appendix field must be a JSON OBJECT.\n\n"
            "CRITICAL DEPTH RULES:\n"
            "- Each narrative section MUST be substantive: at least 3-5 paragraphs.\n"
            "- 'entry_options' must describe at least 3 distinct options with "
            "pros, cons, timeline, and cost for each.\n"
            "- 'key_assumptions' must list at least 5 assumptions with rationale.\n"
            "- 'key_risks' must list at least 5 risks with likelihood, impact, mitigation.\n"
            "- 'kill_criteria' must list at least 3 specific, measurable conditions.\n"
            "- 'competitive_landscape' must name specific competitors with strengths, "
            "weaknesses, and market share estimates.\n"
            "- Narrative sections MUST reference the analytical frameworks explicitly, "
            "e.g. 'As shown in the SWOT Analysis (see Appendix)', "
            "'The PESTEL analysis reveals...', 'Porter's Five Forces indicate...'.\n\n"
            "ANALYTICAL FRAMEWORK SCHEMAS (return as JSON objects, NOT strings):\n\n"
            "\"swot_analysis\": {\n"
            "  \"strengths\": [{\"point\": \"...\", \"impact\": \"High/Medium/Low\"}],\n"
            "  \"weaknesses\": [{\"point\": \"...\", \"impact\": \"High/Medium/Low\"}],\n"
            "  \"opportunities\": [{\"point\": \"...\", \"impact\": \"High/Medium/Low\"}],\n"
            "  \"threats\": [{\"point\": \"...\", \"impact\": \"High/Medium/Low\"}]\n"
            "}\n\n"
            "\"pestel_analysis\": {\n"
            "  \"political\": {\"score\": 1-5, \"factors\": [\"...\"]},\n"
            "  \"economic\": {\"score\": 1-5, \"factors\": [\"...\"]},\n"
            "  \"social\": {\"score\": 1-5, \"factors\": [\"...\"]},\n"
            "  \"technological\": {\"score\": 1-5, \"factors\": [\"...\"]},\n"
            "  \"environmental\": {\"score\": 1-5, \"factors\": [\"...\"]},\n"
            "  \"legal\": {\"score\": 1-5, \"factors\": [\"...\"]}\n"
            "}\n\n"
            "\"porters_five_forces\": {\n"
            "  \"competitive_rivalry\": {\"score\": 1-5, \"rationale\": \"...\"},\n"
            "  \"supplier_power\": {\"score\": 1-5, \"rationale\": \"...\"},\n"
            "  \"buyer_power\": {\"score\": 1-5, \"rationale\": \"...\"},\n"
            "  \"threat_of_substitution\": {\"score\": 1-5, \"rationale\": \"...\"},\n"
            "  \"threat_of_new_entry\": {\"score\": 1-5, \"rationale\": \"...\"}\n"
            "}\n\n"
            "\"market_attractiveness_score\": {\n"
            "  \"market_size\": 1-5,\n"
            "  \"growth_rate\": 1-5,\n"
            "  \"profitability\": 1-5,\n"
            "  \"competitive_intensity\": 1-5,\n"
            "  \"regulatory_ease\": 1-5,\n"
            "  \"overall\": 1-5\n"
            "}\n\n"
            "\"appendix\": {\n"
            "  \"frameworks_applied\": [\"SWOT\", \"PESTEL\", \"Porter Five Forces\", ...],\n"
            "  \"analyses_not_conducted\": [{\"name\": \"...\", \"reason\": \"...\"}],\n"
            "  \"data_sources\": [\"...\"],\n"
            "  \"key_limitations\": [\"...\"]\n"
            "}\n\n"
            "Use concrete data, numbers, and specifics from specialist outputs.\n\n"
            f"{overlay}"
        )

        # Build user prompt with ALL specialist outputs (generic)
        user_parts = ["## VALIDATED SPECIALIST OUTPUTS\n"]
        for role, role_result in specialist_outputs.roles.items():
            if role_result.success and role_result.raw_json:
                user_parts.append(
                    f"### {role.title()} Agent\n"
                    f"{json.dumps(role_result.raw_json, indent=2, default=str)[:3000]}\n"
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

            # Separate string fields from structured (dict/list) fields
            schema_cls = _get_schema(analysis_type, "moderator") or MarketEntryReport
            string_fields = set()
            dict_fields = set()
            for fname, finfo in schema_cls.model_fields.items():
                annotation = finfo.annotation
                if annotation is str or (hasattr(annotation, '__origin__') and annotation.__origin__ is str):
                    string_fields.add(fname)
                else:
                    dict_fields.add(fname)

            # Normalize only string fields; preserve dicts as-is
            result_data = {}
            for k, v in raw.items():
                if k in dict_fields:
                    result_data[k] = v  # keep structured data
                elif k in string_fields:
                    result_data[k] = normalize_to_strings({k: v}).get(k, "")
                else:
                    # Unknown field from LLM — try to keep
                    result_data[k] = v

            try:
                return schema_cls(**result_data)
            except Exception as ve:
                logger.warning("Moderator validation after normalize: %s", ve)
                safe = {}
                for k in schema_cls.model_fields:
                    if k in result_data:
                        safe[k] = result_data[k]
                    elif k in string_fields:
                        safe[k] = ""
                    else:
                        safe[k] = {}
                return schema_cls(**safe)
        except Exception as exc:
            logger.error("Moderator failed: %s", exc)
            return MarketEntryReport(
                executive_summary=f"Synthesis failed: {exc}",
                recommendation="Unable to produce recommendation.",
                confidence_assessment="Low",
            )

    # ================================================================
    # JSON repair helper
    # ================================================================

    async def _repair_json(
        self,
        raw: Dict[str, Any],
        error: str,
        schema_cls: Type[BaseModel],
    ) -> Optional[Dict[str, Any]]:
        """Attempt one repair retry for a failed JSON output."""
        required_keys = list(schema_cls.model_fields.keys())
        repair_prompt = build_repair_prompt(error, required_keys, raw)
        if not repair_prompt:
            return None

        try:
            response = await self.call_llm_with_retry(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Fix the JSON output as instructed. Return ONLY valid JSON."},
                    {"role": "user", "content": repair_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.0,
                max_tokens=3000,
            )
            return json.loads(response.choices[0].message.content)
        except Exception as exc:
            logger.error("JSON repair failed: %s", exc)
            return None

    # ================================================================
    # Report validation (backward compat)
    # ================================================================

    @staticmethod
    def validate_report(result: PipelineResult) -> bool:
        """Return True if the pipeline result looks complete."""
        if not result.success:
            return False
        report = result.report
        return bool(report.executive_summary and report.recommendation)


# ====================================================================
# Lazy singleton
# ====================================================================

_orchestrator: Optional[AgentOrchestrator] = None


def get_orchestrator() -> AgentOrchestrator:
    """Return a lazily-initialised orchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator()
    return _orchestrator
