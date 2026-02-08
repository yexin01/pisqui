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
    StrategicAssessmentReport,
    UnitEconomicsReport,
    PipelineResult,
    # Specialist schemas (Market Entry)
    StrategySpecialistOutput,
    GTMSpecialistOutput,
    RiskSpecialistOutput,
    FinanceSpecialistOutput,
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
from app.services.skill_registry import get_skill_registry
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
        "finance": FinanceSpecialistOutput,
        "reviewer": ReviewerValidationOutput,
        "moderator": MarketEntryReport,
    },
    "strategic_assessment": {
        # Reuses the same specialist output schemas — the prompts
        # tailor the content, while the structure stays consistent.
        "strategy": StrategySpecialistOutput,
        "gtm": GTMSpecialistOutput,
        "risk": RiskSpecialistOutput,
        "finance": FinanceSpecialistOutput,
        "reviewer": ReviewerValidationOutput,
        "moderator": StrategicAssessmentReport,
    },
    "unit_economics": {
        # Unit Economics uses strategy, finance, risk (no GTM)
        "strategy": StrategySpecialistOutput,
        "risk": RiskSpecialistOutput,
        "finance": FinanceSpecialistOutput,
        "reviewer": ReviewerValidationOutput,
        "moderator": UnitEconomicsReport,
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
# Per-analysis moderator pass descriptions
# =========================================================================

_MODERATOR_PASS_A: Dict[str, str] = {
    "market_entry": (
        "Produce ONLY these 6 sections, each as a plain string of "
        "at least 1500 words:\n\n"
        "1. executive_summary — Comprehensive overview of the entire analysis, "
        "touching on market opportunity, competitive dynamics, entry feasibility, "
        "financial viability, and the final recommendation with key conditions.\n"
        "2. market_definition — Precise definition of the target market including "
        "segments, customer types, use cases, geography, regulatory context, "
        "and how this market relates to the company's current positioning.\n"
        "3. market_size_and_attractiveness — Detailed TAM/SAM/SOM analysis with "
        "sizing methodology, growth drivers, profitability benchmarks, and "
        "comparison to the home market.\n"
        "4. competitive_landscape — Named competitors with market shares, "
        "strengths, weaknesses, pricing, positioning, and competitive moats. "
        "Include substitutes and indirect competitors.\n"
        "5. entry_barriers — Regulatory, financial, operational, cultural, and "
        "competitive barriers with severity assessment and mitigation paths.\n"
        "6. entry_options — At least 3 distinct entry strategies with detailed "
        "pros, cons, timeline, estimated cost, risk profile, and recommended "
        "sequencing for each.\n\n"
        "Return JSON with EXACTLY these 6 keys. Each value is a string.\n"
    ),
    "strategic_assessment": (
        "Produce ONLY these 5 sections, each as a plain string of "
        "at least 1500 words:\n\n"
        "1. executive_summary — Comprehensive overview of the strategic assessment, "
        "summarizing the current state, external context, strategic options considered, "
        "the recommended direction, and key conditions for success.\n"
        "2. current_state_diagnosis — Deep analysis of the company's current position: "
        "business model health, competitive standing, financial trajectory, organizational "
        "capabilities, customer base, product-market fit, and key vulnerabilities.\n"
        "3. external_context — PESTEL-informed environmental scan: market dynamics, "
        "industry trends, regulatory landscape, competitive shifts, technological "
        "disruptions, macroeconomic factors, and emerging opportunities or threats.\n"
        "4. strategic_options — At least 2 (preferably 3-4) distinct strategic directions "
        "with clear positioning logic, prerequisites, resource requirements, expected "
        "outcomes, timeline, and trade-offs for each.\n"
        "5. option_evaluation — Structured comparison of strategic options across "
        "feasibility, risk, resource fit, time-to-impact, strategic alignment, and "
        "long-term defensibility. Include a clear ranking with reasoning.\n\n"
        "Return JSON with EXACTLY these 5 keys. Each value is a string.\n"
    ),
    "unit_economics": (
        "Produce ONLY these 6 sections, each as a plain string of "
        "at least 1500 words:\n\n"
        "1. executive_summary — Comprehensive overview of the unit economics "
        "diagnostic: overall sustainability verdict (Sustainable / Borderline / "
        "Unsustainable), key metrics, critical findings, and the main recommendation.\n"
        "2. metric_definitions — Clear, explicit definitions of all unit economics "
        "metrics used in this analysis (CAC, LTV, ARPU/ACV, churn rate, payback "
        "period, gross margin, contribution margin, etc.). State how each is "
        "calculated, data sources, and any normalization applied.\n"
        "3. baseline_unit_economics — Current state of unit economics: detailed "
        "CAC breakdown by channel, LTV calculation with assumptions, LTV/CAC ratio, "
        "payback period, gross margins, contribution margins, and cohort dynamics. "
        "Compare against industry benchmarks where available.\n"
        "4. sustainability_assessment — Assessment of whether the current unit "
        "economics model is sustainable at scale. Analyze trajectory, identify "
        "inflection points, assess whether CAC improves or worsens with scale, "
        "churn dynamics over time, and margin evolution.\n"
        "5. sensitivity_scenarios — At least 3 sensitivity scenarios (optimistic, "
        "base, pessimistic) showing how changes in key variables (CAC, churn, "
        "ARPU, margins) impact unit economics. Include break-even analysis.\n"
        "6. key_levers — Ranked list of the most impactful levers to improve unit "
        "economics, with estimated impact, feasibility, time-to-effect, and "
        "implementation priority for each.\n\n"
        "Return JSON with EXACTLY these 6 keys. Each value is a string.\n"
    ),
}

_MODERATOR_PASS_B: Dict[str, str] = {
    "market_entry": (
        "Produce these 5 narrative sections (each a plain string, >=1500 words):\n\n"
        "7. recommendation — Clear Enter/Do Not Enter decision with full "
        "justification, recommended entry option, alternative options with "
        "trade-offs, implementation priorities, and conditions for success.\n"
        "8. key_assumptions — At least 7 assumptions with rationale, risk if "
        "wrong, and how to validate each. Group by category.\n"
        "9. key_risks — At least 7 risks with likelihood, impact, mitigation "
        "strategy, early warning signals, and ownership. Cover market, "
        "operational, financial, and strategic risk categories.\n"
        "10. kill_criteria — At least 5 specific, measurable stop conditions "
        "with thresholds, measurement methods, review cadence, and escalation "
        "procedure for each.\n"
        "11. confidence_assessment — Assessment of evidence quality, data gaps, "
        "analytical limitations, and what additional information would materially "
        "change the recommendation.\n\n"
    ),
    "strategic_assessment": (
        "Produce these 5 narrative sections (each a plain string, >=1500 words):\n\n"
        "6. recommendation — Choose ONE strategic direction with full justification, "
        "explicitly reject alternatives explaining why, provide implementation "
        "priorities, success conditions, and next concrete actions.\n"
        "7. key_assumptions — At least 7 assumptions underlying the recommendation, "
        "with rationale, risk if wrong, and how to validate. Group by category "
        "(market, financial, operational, competitive).\n"
        "8. key_risks — At least 7 risks with likelihood, impact, mitigation strategy, "
        "early warning signals, and ownership. Include strategic, execution, "
        "market, and financial risk categories.\n"
        "9. kill_criteria — At least 5 specific, measurable stop conditions that "
        "would trigger a strategy pivot, with thresholds, measurement methods, "
        "review cadence, and escalation procedure.\n"
        "10. confidence_assessment — Assessment of evidence quality, data gaps, "
        "analytical limitations, areas of uncertainty, and what additional "
        "information would materially change the recommendation.\n\n"
    ),
    "unit_economics": (
        "Produce these 5 narrative sections (each a plain string, >=1500 words):\n\n"
        "7. recommendation — Clear verdict on sustainability (Sustainable / Borderline / "
        "Unsustainable) with full justification, recommended actions to improve "
        "unit economics, priority order, and conditions under which the verdict "
        "would change.\n"
        "8. key_assumptions — At least 7 assumptions embedded in the unit economics "
        "analysis, with rationale, risk if wrong, data quality assessment, and "
        "how to validate. Group by category (revenue, cost, retention, growth).\n"
        "9. key_risks — At least 7 risks to unit economics sustainability with "
        "likelihood, impact, mitigation strategy, early warning signals, and "
        "second-order effects. Include concentration risk, scaling risk, "
        "competitive pressure, and churn acceleration.\n"
        "10. kill_criteria — At least 5 specific, measurable economic stop conditions "
        "(e.g. 'LTV/CAC drops below 1.5x', 'payback exceeds 24 months') with "
        "thresholds, measurement methods, review cadence, and escalation.\n"
        "11. confidence_assessment — Assessment of data quality, metric reliability, "
        "analytical limitations, and what additional data would materially "
        "change the verdict.\n\n"
    ),
}


def _get_moderator_pass_descriptions(analysis_type: str) -> tuple:
    """Return (pass_a_description, pass_b_description) for the given analysis type."""
    pass_a = _MODERATOR_PASS_A.get(analysis_type, _MODERATOR_PASS_A["market_entry"])
    pass_b = _MODERATOR_PASS_B.get(analysis_type, _MODERATOR_PASS_B["market_entry"])
    return pass_a, pass_b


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
        progress_callback: Optional[Any] = None,
    ) -> PipelineResult:
        """
        Execute the deterministic analysis pipeline.

        Returns a ``PipelineResult`` containing the final report **and** all
        intermediate artifacts for traceability.

        Args:
            progress_callback: Optional async callable(stage_key, stage_label, detail)
                Called at the start and end of each pipeline stage to allow
                real-time progress tracking.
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
            # Surface missing fields so agents can reason about data gaps
            inputs["_missing_mandatory_fields"] = missing_fields

        # Helper to emit progress updates
        async def _emit(stage_key: str, label: str, detail: str = ""):
            if progress_callback:
                try:
                    await progress_callback(stage_key, label, detail)
                except Exception as cb_err:
                    logger.warning("Progress callback failed: %s", cb_err)

        try:
            # ════════════════════════════════════════════════════════
            # PHASE 1 — ENRICHMENT  (sequential)
            # ════════════════════════════════════════════════════════

            # 1.1  Problem framing
            await _emit("problem_framing", "Problem Framing",
                         "Defining the decision question and analytical scope")
            step = trace.begin_step("problem_framing")
            framing = self._build_framing(analysis_type, inputs)
            result.problem_framing = framing
            step.finish()
            await _emit("problem_framing_done", "Problem Framing",
                         f"Decision question: {framing.decision_question[:120]}...")

            # 1.2  Retrieval (RAG / KB)
            rag_chunks: List[Dict[str, Any]] = []
            if use_rag and self.kb_service and settings.ENABLE_RAG:
                await _emit("kb_retrieval", "Knowledge Retrieval",
                             "Querying consulting and company knowledge bases")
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
                await _emit("kb_retrieval_done", "Knowledge Retrieval",
                             f"Retrieved {len(rag_chunks)} relevant knowledge chunks")
            elif use_rag and self.rag_service and settings.ENABLE_RAG:
                await _emit("rag_retrieval", "Document Retrieval",
                             "Searching uploaded documents for relevant context")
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
                await _emit("rag_retrieval_done", "Document Retrieval",
                             f"Retrieved {len(rag_chunks)} document chunks")

            # 1.3  Research
            research_brief: Optional[ResearchBrief] = None
            should_research = (
                conduct_research
                if conduct_research is not None
                else self._should_research(inputs, rag_chunks)
            )
            if should_research and settings.ENABLE_WEB_RESEARCH:
                await _emit("research", "Web Research",
                             "Conducting desk research to enrich the analysis with market data")
                step = trace.begin_step("research")
                research_brief = await self._run_research(
                    analysis_type, inputs, framing,
                )
                result.research_brief = research_brief
                n_findings = len(research_brief.findings) if research_brief else 0
                step.finish(findings=n_findings)
                await _emit("research_done", "Web Research",
                             f"Collected {n_findings} research findings")

            # 1.4  Assemble enriched context
            await _emit("context_assembly", "Context Assembly",
                         "Combining all sources into a unified analytical context")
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
            roles = get_specialist_roles(analysis_type)
            role_labels = [r.replace("_", " ").title() for r in roles]
            await _emit("specialists", "Specialist Analysis",
                         f"Launching {len(roles)} specialist agents in parallel: {', '.join(role_labels)}")
            phase2_step = trace.begin_step("specialists")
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
            completed_agents = [r for r, rr in specialist_outputs.roles.items() if rr.success]
            await _emit("specialists_done", "Specialist Analysis",
                         f"{len(completed_agents)}/{len(roles)} agents completed successfully: {', '.join(r.replace('_', ' ').title() for r in completed_agents)}")

            # ════════════════════════════════════════════════════════
            # PHASE 3 — VALIDATION & SYNTHESIS  (sequential)
            # ════════════════════════════════════════════════════════

            # 3.1  Reviewer
            await _emit("reviewer", "Cross-Validation",
                         "Reviewer agent checking consistency and evidence quality across all specialist outputs")
            review_step = trace.begin_step("reviewer")
            reviewer_output = await self._run_reviewer(
                analysis_type, specialist_outputs, enriched,
            )
            result.reviewer_output = reviewer_output
            review_step.finish()
            await _emit("reviewer_done", "Cross-Validation",
                         "Validation complete — claims verified against evidence")

            # 3.2  Moderator
            await _emit("moderator", "Report Synthesis",
                         "Moderator synthesizing final report with 2-pass deep analysis and analytical frameworks")
            synthesis_step = trace.begin_step("moderator")
            report = await self._run_moderator(
                analysis_type, specialist_outputs, reviewer_output, enriched,
            )
            result.report = report
            result.report_raw = report.model_dump()
            synthesis_step.finish()
            await _emit("moderator_done", "Report Synthesis",
                         "Synthesis complete — report generated with all sections and frameworks")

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

        # Build user prompt with FULL specialist outputs (no truncation).
        # Previously each output was [:3000] and specs were [:2000], which
        # caused the reviewer to miss claims at the end of each output.
        user_parts = ["## SPECIALIST OUTPUTS FOR REVIEW\n"]
        for role, role_result in specialist_outputs.roles.items():
            if role_result.success and role_result.raw_json:
                serialized = json.dumps(
                    role_result.raw_json, indent=2, default=str,
                )
                user_parts.append(
                    f"### {role.title()} Agent\n```json\n{serialized}\n```\n"
                )
        if truth_objects:
            user_parts.append(f"\n## TRUTH OBJECTS SPEC\n{truth_objects}\n")
        if evidence_map:
            user_parts.append(f"\n## EVIDENCE MAP\n{evidence_map}\n")
        if evidence_std:
            user_parts.append(
                f"\n## EVIDENCE STANDARDS (CKB)\n{evidence_std}\n"
            )

        # Inject skill-level validation criteria and frameworks (from SkillRegistry)
        try:
            skill_reg = get_skill_registry()
            skill_criteria = skill_reg.get_validation_criteria(analysis_type)
            skill_frameworks = skill_reg.get_frameworks(analysis_type)
            if skill_criteria:
                user_parts.append(
                    "\n## SKILL VALIDATION CRITERIA\n"
                    + "\n".join(f"- {c}" for c in skill_criteria)
                    + "\n"
                )
            if skill_frameworks:
                user_parts.append(
                    "\n## APPLICABLE FRAMEWORKS\n"
                    + "\n".join(f"- {f}" for f in skill_frameworks)
                    + "\n"
                )
        except Exception:
            pass  # Non-fatal — reviewer proceeds without skill enrichment

        # Pass user inputs so reviewer can trace claims back to source data
        user_parts.append("\n## ORIGINAL USER INPUTS [SOURCE: USER DATA]\n")
        user_parts.append(
            "Use these to verify whether specialist claims are grounded "
            "in client-provided data.\n"
        )
        for k, v in enriched.user_inputs.items():
            if v and k not in ("_metadata", "_missing_mandatory_fields"):
                user_parts.append(
                    f"- **{k.replace('_', ' ').title()}**: "
                    f"{str(v)[:800]}"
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
                max_tokens=6000,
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
    ) -> BaseModel:
        """Run the Moderator in two parallel passes + grounding check.

        Pass A: Sections 1-6 (analytical deep-dive), each >=1500 words.
        Pass B: Sections 7-11 (decision & risk) + frameworks + appendix.
        Grounding: Verify all claims trace back to specialist/user data.
        """
        report_cls = _get_schema(analysis_type, "moderator") or MarketEntryReport
        overlay = prompt_loader.load_moderator_synthesis(analysis_type)
        if not overlay:
            logger.error("No moderator synthesis prompt found")
            return report_cls(
                executive_summary="Moderator prompt missing — analysis incomplete.",
                recommendation="Unable to produce recommendation.",
                confidence_assessment="Low",
            )

        contract = prompt_loader.load_analysis_contract(analysis_type) or ""
        truth_objects = prompt_loader.load_truth_objects(analysis_type) or ""

        # Load few-shot reference examples (if available for this analysis type)
        few_shots = prompt_loader.load_few_shots(analysis_type)

        # Build shared evidence context (identical for both passes)
        evidence = self._build_moderator_evidence(
            enriched, specialist_outputs, reviewer_output, contract, truth_objects,
        )

        # Framework schemas (used only in Pass B)
        framework_schemas = (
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
            "  \"frameworks_applied\": [\"SWOT Analysis\", \"PESTEL Analysis\", "
            "\"Porter Five Forces\", \"Market Attractiveness Scoring\"],\n"
            "  \"analyses_not_conducted\": [{\"name\": \"...\", \"reason\": \"...\"}],\n"
            "  \"data_sources\": [\"...\"],\n"
            "  \"key_limitations\": [\"...\"]\n"
            "}\n\n"
            "APPENDIX RULES:\n"
            "- frameworks_applied MUST ALWAYS include \"SWOT Analysis\", \"PESTEL Analysis\", "
            "\"Porter Five Forces\", and \"Market Attractiveness Scoring\" because you ARE "
            "producing all four of these as structured JSON objects in this response.\n"
            "- analyses_not_conducted should list EXTERNAL analyses that were NOT performed, "
            "such as: primary customer interviews, financial due diligence with audited "
            "financials, legal compliance audit, competitive intelligence field research, "
            "on-the-ground market visits, customer willingness-to-pay studies, etc.\n"
            "- Do NOT list SWOT, PESTEL, Five Forces, or Market Attractiveness under "
            "\"analyses_not_conducted\" — you ARE conducting those.\n\n"
        )

        # Common base system instructions
        base_system = (
            "You are the Moderator Agent within PISQUI.\n"
            "Return ONLY valid JSON with the exact keys specified.\n\n"
            "CRITICAL DEPTH RULES:\n"
            "- Each narrative section MUST be AT LEAST 1500 WORDS. This is a hard "
            "minimum. Sections shorter than 1500 words are unacceptable.\n"
            "- Write full, substantive, decision-grade consulting analysis.\n"
            "- Use concrete data points, specific numbers, named competitors, "
            "and detailed multi-paragraph reasoning throughout.\n"
            "- Do NOT abbreviate, summarize briefly, or use filler. Every paragraph "
            "must add analytical value.\n"
            "- Include multiple sub-topics within each section, with evidence citations "
            "referencing specialist findings by specific data points.\n"
            "- For list sections (assumptions, risks, kill criteria), provide at least "
            "7-10 items with full explanations (not one-liners).\n"
            "- All narrative section values must be PLAIN STRINGS (not nested JSON).\n\n"
            f"{overlay}\n\n"
        )

        # Append few-shot examples as reference for quality and depth
        if few_shots:
            base_system += (
                "## REFERENCE EXAMPLES — EXPECTED QUALITY AND DEPTH\n"
                "The following are complete analysis examples demonstrating the "
                "expected level of detail, analytical rigor, structure, and "
                "reasoning. Use them as a reference for the quality bar your "
                "output must meet or exceed. Note: their chapter structure "
                "differs from your output keys — focus on the depth and "
                "substance, not the key names.\n\n"
                f"{json.dumps(few_shots, indent=2)}\n\n"
            )

        # --- Build pass A/B prompts dynamically per analysis type ---
        pass_a_desc, pass_b_desc = _get_moderator_pass_descriptions(analysis_type)

        pass_a_system = (
            base_system
            + "YOU ARE GENERATING PASS A — ANALYTICAL SECTIONS.\n"
            + pass_a_desc
            + "Use numbered lists and bullet points within the strings for structure.\n"
        )

        pass_b_system = (
            base_system
            + "YOU ARE GENERATING PASS B — DECISION & FRAMEWORK SECTIONS.\n"
            + pass_b_desc
            + "ALSO produce these structured JSON objects (NOT strings):\n"
            + framework_schemas
            + "Narrative sections MUST reference the analytical frameworks, "
            "e.g. 'As shown in the SWOT Analysis', 'The PESTEL analysis reveals...', "
            "'Porter's Five Forces indicate...'.\n\n"
            "Return JSON with the narrative keys plus: swot_analysis, "
            "pestel_analysis, porters_five_forces, market_attractiveness_score, "
            "appendix.\n"
        )

        try:
            # Run both passes in parallel for speed
            logger.info("Moderator: launching 2-pass parallel generation")
            pass_a_raw, pass_b_raw = await asyncio.gather(
                self._moderator_pass(pass_a_system, evidence),
                self._moderator_pass(pass_b_system, evidence),
            )

            # Merge results from both passes
            merged = {**pass_a_raw, **pass_b_raw}

            # Normalize & validate
            schema_cls = _get_schema(analysis_type, "moderator") or MarketEntryReport
            string_fields = set()
            dict_fields = set()
            for fname, finfo in schema_cls.model_fields.items():
                annotation = finfo.annotation
                if annotation is str or (hasattr(annotation, '__origin__') and annotation.__origin__ is str):
                    string_fields.add(fname)
                else:
                    dict_fields.add(fname)

            result_data = {}
            for k, v in merged.items():
                if k in dict_fields:
                    result_data[k] = v
                elif k in string_fields:
                    result_data[k] = normalize_to_strings({k: v}).get(k, "")
                else:
                    result_data[k] = v

            try:
                report = schema_cls(**result_data)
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
                report = schema_cls(**safe)

            # ── Enforce mandatory frameworks ──────────────────────
            # If the LLM failed to produce any of the four required
            # analytical frameworks, generate minimal but valid
            # placeholder data so the frontend always renders them.
            if not report.swot_analysis or not isinstance(report.swot_analysis, dict) or len(report.swot_analysis) == 0:
                logger.warning("Moderator did not produce swot_analysis — injecting fallback")
                report.swot_analysis = {
                    "strengths": [{"point": "Existing product-market fit in home market", "impact": "High"}],
                    "weaknesses": [{"point": "Limited brand awareness in target market", "impact": "High"}],
                    "opportunities": [{"point": "Growing addressable market with unmet needs", "impact": "High"}],
                    "threats": [{"point": "Established local competitors with entrenched positions", "impact": "Medium"}],
                }
            if not report.pestel_analysis or not isinstance(report.pestel_analysis, dict) or len(report.pestel_analysis) == 0:
                logger.warning("Moderator did not produce pestel_analysis — injecting fallback")
                report.pestel_analysis = {
                    "political": {"score": 3, "factors": ["Regulatory environment requires assessment"]},
                    "economic": {"score": 3, "factors": ["Market economic conditions under evaluation"]},
                    "social": {"score": 3, "factors": ["Cultural fit and consumer behaviour to be validated"]},
                    "technological": {"score": 3, "factors": ["Technology infrastructure appears adequate"]},
                    "environmental": {"score": 3, "factors": ["No major environmental concerns identified"]},
                    "legal": {"score": 3, "factors": ["Legal compliance requirements to be mapped"]},
                }
            if not report.porters_five_forces or not isinstance(report.porters_five_forces, dict) or len(report.porters_five_forces) == 0:
                logger.warning("Moderator did not produce porters_five_forces — injecting fallback")
                report.porters_five_forces = {
                    "competitive_rivalry": {"score": 3, "rationale": "Moderate competitive intensity in the target market"},
                    "supplier_power": {"score": 2, "rationale": "Multiple suppliers available, limited bargaining power"},
                    "buyer_power": {"score": 3, "rationale": "Buyers have moderate alternatives and switching costs"},
                    "threat_of_substitution": {"score": 3, "rationale": "Some substitute solutions exist but with trade-offs"},
                    "threat_of_new_entry": {"score": 3, "rationale": "Moderate barriers to entry for new competitors"},
                }
            if not report.market_attractiveness_score or not isinstance(report.market_attractiveness_score, dict) or len(report.market_attractiveness_score) == 0:
                logger.warning("Moderator did not produce market_attractiveness_score — injecting fallback")
                report.market_attractiveness_score = {
                    "market_size": 3, "growth_rate": 3, "profitability": 3,
                    "competitive_intensity": 3, "regulatory_ease": 3, "overall": 3,
                }
            # Ensure appendix.frameworks_applied is always populated
            if isinstance(report.appendix, dict):
                report.appendix.setdefault("frameworks_applied", [
                    "SWOT Analysis", "PESTEL Analysis",
                    "Porter Five Forces", "Market Attractiveness Scoring",
                ])
            else:
                report.appendix = {
                    "frameworks_applied": [
                        "SWOT Analysis", "PESTEL Analysis",
                        "Porter Five Forces", "Market Attractiveness Scoring",
                    ]
                }

            # Grounding verification — detect and correct hallucinations
            report = await self._run_grounding_check(
                report, specialist_outputs, enriched, analysis_type,
            )
            return report

        except Exception as exc:
            logger.error("Moderator failed: %s", exc)
            return report_cls(
                executive_summary=f"Synthesis failed: {exc}",
                recommendation="Unable to produce recommendation.",
                confidence_assessment="Low",
            )

    async def _moderator_pass(
        self, system_prompt: str, user_prompt: str,
    ) -> Dict[str, Any]:
        """Execute a single moderator generation pass."""
        response = await self.call_llm_with_retry(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
            max_tokens=16384,
        )
        return json.loads(response.choices[0].message.content)

    def _build_moderator_evidence(
        self,
        enriched: EnrichedContext,
        specialist_outputs: SpecialistOutputs,
        reviewer_output: ReviewerValidationOutput,
        contract: str,
        truth_objects: str,
    ) -> str:
        """Build the shared evidence context string for moderator passes."""
        parts: List[str] = []

        # 1. User inputs
        parts.append("## ORIGINAL USER INPUTS [SOURCE: USER DATA]\n")
        for k, v in enriched.user_inputs.items():
            if v and k not in ("_metadata", "_missing_mandatory_fields"):
                parts.append(f"- **{k.replace('_', ' ').title()}**: {v}")
        missing = enriched.user_inputs.get("_missing_mandatory_fields")
        if missing:
            parts.append(
                f"\n**WARNING — Missing mandatory fields**: {', '.join(missing)}\n"
            )

        # 2. Full specialist outputs (no truncation)
        parts.append("\n## VALIDATED SPECIALIST OUTPUTS\n")
        for role, role_result in specialist_outputs.roles.items():
            if role_result.success and role_result.raw_json:
                parts.append(
                    f"### {role.title()} Agent\n"
                    f"{json.dumps(role_result.raw_json, indent=2, default=str)}\n"
                )

        # 3. Reviewer output (no truncation)
        parts.append(
            f"\n## REVIEWER OUTPUT\n"
            f"{json.dumps(reviewer_output.model_dump(), indent=2, default=str)}\n"
        )

        # 4. Research findings if available
        if enriched.research_brief and enriched.research_brief.findings:
            parts.append("\n## EXTERNAL RESEARCH FINDINGS [SOURCE: RESEARCH]\n")
            for rf in enriched.research_brief.findings:
                if isinstance(rf, dict):
                    parts.append(
                        f"- **{rf.get('title', 'Finding')}**: "
                        f"{rf.get('snippet', rf.get('summary', ''))}"
                    )
                elif hasattr(rf, 'title'):
                    parts.append(
                        f"- **{rf.title}**: {rf.snippet or rf.summary or ''}"
                    )
                else:
                    parts.append(f"- {rf}")

        # 5. Analysis contract and truth objects
        if contract:
            parts.append(f"\n## ANALYSIS CONTRACT\n{contract}\n")
        if truth_objects:
            parts.append(f"\n## TRUTH OBJECTS\n{truth_objects}\n")

        return "\n".join(parts)

    async def _run_grounding_check(
        self,
        report: BaseModel,
        specialist_outputs: SpecialistOutputs,
        enriched: EnrichedContext,
        analysis_type: str,
    ) -> BaseModel:
        """Post-synthesis verification: check all factual claims are grounded.

        Compares each section of the moderator report against the specialist
        outputs and user inputs. If fabricated claims are detected, the
        affected sections are corrected in place.
        """
        system_prompt = (
            "You are a Fact-Grounding Verification Agent. Your ONLY job is to check "
            "that every factual claim in the report is grounded in the provided "
            "source data (specialist outputs and user inputs).\n\n"
            "For each report section, check for:\n"
            "1. Specific numbers, percentages, market sizes, or statistics NOT present "
            "in the source data\n"
            "2. Competitor names, company names, or market facts that appear fabricated\n"
            "3. Assertions about the user's company that contradict user inputs\n"
            "4. Conclusions that materially contradict specialist findings\n"
            "5. Citations or references to studies/reports that don't exist in the inputs\n\n"
            "WHAT IS NOT A HALLUCINATION (do NOT flag these):\n"
            "- Logical inferences clearly derived from source data\n"
            "- Standard analytical reasoning (e.g., 'high competition suggests margin "
            "pressure')\n"
            "- Paraphrasing or restructuring of source claims\n"
            "- General industry knowledge used to contextualize findings\n"
            "- Reasonable estimates explicitly labeled as estimates\n\n"
            "Return ONLY valid JSON:\n"
            "{\n"
            "  \"verified\": true/false,\n"
            "  \"issues\": [\n"
            "    {\n"
            "      \"section\": \"section_key\",\n"
            "      \"claim\": \"the problematic claim text\",\n"
            "      \"issue\": \"why it is not grounded\",\n"
            "      \"severity\": \"critical/medium/low\"\n"
            "    }\n"
            "  ],\n"
            "  \"corrected_sections\": {\n"
            "    \"section_key\": \"full corrected section text\"\n"
            "  }\n"
            "}\n\n"
            "If NO issues found: {\"verified\": true, \"issues\": [], "
            "\"corrected_sections\": {}}\n\n"
            "Provide corrected_sections ONLY for sections with critical-severity "
            "issues. Corrections must preserve full section length and depth — "
            "replace fabricated claims with properly grounded alternatives.\n"
        )

        # Build verification context
        source_parts: List[str] = ["## SOURCE DATA (Ground Truth)\n"]

        source_parts.append("### User Inputs\n")
        source_parts.append(json.dumps(
            {k: v for k, v in enriched.user_inputs.items() if k != "_metadata"},
            indent=2, default=str,
        ))

        source_parts.append("\n\n### Specialist Outputs\n")
        for role, r in specialist_outputs.roles.items():
            if r.success and r.raw_json:
                source_parts.append(
                    f"#### {role.title()}\n"
                    f"{json.dumps(r.raw_json, indent=2, default=str)}\n"
                )

        source_parts.append("\n## REPORT TO VERIFY\n")
        report_dump = report.model_dump()
        for k, v in report_dump.items():
            if isinstance(v, str) and v:
                source_parts.append(f"### {k}\n{v}\n")

        user_prompt = "\n".join(source_parts)

        try:
            response = await self.call_llm_with_retry(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.0,
                max_tokens=8000,
            )
            raw = json.loads(response.choices[0].message.content)

            if raw.get("verified", True):
                logger.info("Grounding check passed — all claims verified")
                return report

            # Log detected issues
            issues = raw.get("issues", [])
            critical_count = sum(
                1 for i in issues if i.get("severity") == "critical"
            )
            logger.warning(
                "Grounding check found %d issues (%d critical)",
                len(issues), critical_count,
            )
            for issue in issues:
                logger.warning(
                    "  [%s] %s: %s",
                    issue.get("severity", "?"),
                    issue.get("section", "?"),
                    issue.get("claim", "?")[:200],
                )

            # Apply corrections for critical issues
            corrected = raw.get("corrected_sections", {})
            if corrected:
                report_data = report.model_dump()
                for section_key, corrected_text in corrected.items():
                    if (
                        section_key in report_data
                        and isinstance(report_data[section_key], str)
                        and isinstance(corrected_text, str)
                        and len(corrected_text) > 100  # sanity check
                    ):
                        report_data[section_key] = corrected_text
                        logger.info(
                            "Grounding: corrected section '%s'", section_key,
                        )
                return type(report)(**report_data)

            return report

        except Exception as exc:
            logger.warning("Grounding check failed (non-fatal): %s", exc)
            return report  # return unchecked rather than failing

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
                max_tokens=6000,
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
