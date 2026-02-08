"""
Document Processing Service - Handles PDF upload and text extraction.

This service:
1. Accepts PDF files or raw text input
2. Extracts text content from PDFs
3. Structures the extracted data into JSON format
4. Prepares data for analysis agents
"""
import io
import json
import re
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
import openai
from app.config import settings


class DocumentProcessor:
    """
    Processes documents (PDF or text) and extracts structured data.
    
    The extraction pipeline:
    1. Parse raw content (PDF → text, or use provided text)
    2. Clean and normalize the text
    3. Extract key entities and information using LLM
    4. Structure into analysis-ready JSON format
    """
    
    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
    
    def extract_text_from_pdf(self, pdf_content: bytes) -> str:
        """
        Extract text content from a PDF file.
        Delegates to pypdf (same library as PDFProcessor) for consistent extraction.
        
        Args:
            pdf_content: Raw PDF bytes
            
        Returns:
            Extracted text content
        """
        try:
            import pypdf
            pdf_file = io.BytesIO(pdf_content)
            reader = pypdf.PdfReader(pdf_file)
            
            text_content = []
            for page_num, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text_content.append(f"--- Page {page_num + 1} ---\n{page_text}")
            
            return "\n\n".join(text_content)
            
        except Exception as e:
            raise ValueError(f"Failed to extract text from PDF: {str(e)}")
    
    def clean_text(self, text: str) -> str:
        """
        Clean and normalize extracted text.

        Preserves paragraph structure while collapsing excessive
        whitespace within lines.
        """
        # Normalise line endings
        text = text.replace('\r\n', '\n').replace('\r', '\n')

        # Collapse 3+ consecutive newlines into 2 (keep paragraph breaks)
        text = re.sub(r'\n{3,}', '\n\n', text)

        # Collapse runs of spaces/tabs within a line (but NOT newlines)
        text = re.sub(r'[^\S\n]+', ' ', text)

        # Fix punctuation spacing
        text = re.sub(r'\s+([.,;:!?])', r'\1', text)

        # Trim each line
        text = '\n'.join(line.strip() for line in text.split('\n'))

        return text.strip()
    
    async def extract_structured_data(
        self,
        raw_text: str,
        analysis_type: str,
        additional_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Use LLM to extract structured data from raw text.
        
        This transforms unstructured document content into a structured
        JSON format ready for analysis agents.
        """
        
        extraction_prompts = {
            # Mapped to actual AnalysisTypeEnum values
            "market_entry": self._get_market_entry_input_extraction_prompt(),
            "strategic_assessment": self._get_strategic_assessment_extraction_prompt(),
            "unit_economics": self._get_unit_economics_extraction_prompt(),
            "gtm_channel_audit": self._get_market_entry_extraction_prompt(),
            "pricing_packaging_review": self._get_competitive_positioning_extraction_prompt(),
            "cash_runway_plan": self._get_investment_decision_extraction_prompt(),
            "acquisition_retention_diagnostic": self._get_product_launch_extraction_prompt(),
            "market_entry_scan": self._get_market_entry_extraction_prompt(),
            # Legacy names kept for backward compatibility
            "market_entry_strategy": self._get_market_entry_extraction_prompt(),
            "product_launch_analysis": self._get_product_launch_extraction_prompt(),
            "growth_strategy_assessment": self._get_growth_strategy_extraction_prompt(),
            "competitive_positioning": self._get_competitive_positioning_extraction_prompt(),
            "investment_decision_analysis": self._get_investment_decision_extraction_prompt(),
            "digital_transformation_strategy": self._get_digital_transformation_extraction_prompt()
        }
        
        system_prompt = extraction_prompts.get(analysis_type, self._get_generic_extraction_prompt())
        
        # Market entry may receive 7+ concatenated documents (~40-60K chars).
        # Previous limit of 30K silently dropped the last 1-2 documents.
        text_limit = 60000 if analysis_type == "market_entry" else 15000
        truncated = len(raw_text) > text_limit
        user_prompt = f"""Extract structured information from the following document for a {analysis_type.replace('_', ' ')} analysis.

DOCUMENT CONTENT:
{raw_text[:text_limit]}

{f"ADDITIONAL CONTEXT: {additional_context}" if additional_context else ""}
{"NOTE: The source text was " + str(len(raw_text)) + " characters but was truncated to " + str(text_limit) + ". Some information may be missing from later sections." if truncated else ""}

Extract all relevant information and return as a valid JSON object. If information is not found, use null or provide your best inference marked as "[Inferred]"."""

        try:
            # Increased from 4000 to 6000 for market_entry to capture rich
            # multi-document detail (pricing tables, CAC analysis, etc.)
            max_tok = 6000 if analysis_type == "market_entry" else 2000
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
                max_tokens=max_tok
            )
            
            extracted_data = json.loads(response.choices[0].message.content)
            
            # Add metadata
            extracted_data["_metadata"] = {
                "extraction_timestamp": datetime.now(timezone.utc).isoformat(),
                "source_type": "document",
                "analysis_type": analysis_type,
                "character_count": len(raw_text)
            }
            
            return extracted_data
            
        except Exception as e:
            return {
                "error": f"Extraction failed: {str(e)}",
                "raw_text_preview": raw_text[:500],
                "_metadata": {
                    "extraction_timestamp": datetime.now(timezone.utc).isoformat(),
                    "source_type": "document",
                    "analysis_type": analysis_type,
                    "status": "failed"
                }
            }
    
    def _get_market_entry_input_extraction_prompt(self) -> str:
        """Extraction prompt that outputs EXACTLY the MarketEntryInput fields."""
        return """You are a senior due diligence analyst extracting structured data for a Market Entry analysis.

You MUST return a flat JSON object with EXACTLY these keys (all values are strings):

{
    "company_name": "Name of the company considering market entry",
    "home_market": "Detailed description of the company's current/home market, including industry, years of operation, revenue, employees, geographic presence, competitive position, and any relevant context about the home market",
    "target_market": "Detailed description of the target market being considered for entry, including market size (TAM/SAM/SOM if available), growth rates, key segments, demand drivers, regulatory environment, and regional breakdown",
    "product_service": "Detailed description of the product or service for the new market, including technical specifications, unique features, value proposition, revenue model, performance guarantees, and any differentiation vs competitors",
    "entry_motivation": "Why the company is considering this market — list all strategic, financial, customer-driven, and competitive reasons with supporting data",
    "available_budget": "Total budget allocated for market entry, broken down by category if available (legal, personnel, marketing, pilots, technology, operations). Include funding sources and contingency",
    "timeline": "Phased entry timeline with specific milestones, activities per phase, and key decision gates",
    "market_knowledge": "Honest assessment of what the company knows and doesn't know about the target market — strengths in knowledge, gaps, and how they plan to fill those gaps",
    "potential_partners": "Identified potential partners with their role, what they bring, what the company offers them, current relationship status, and any risks",
    "regulatory_concerns": "All regulatory, legal, compliance, and certification requirements for the target market — grid codes, product certifications, labor law, data protection, insurance, tax structure",
    "additional_context": "Any other relevant information: CEO background, competitive intelligence, technology adaptations needed, financial resilience, scenario analysis, key risk concerns, kill criteria"
}

CRITICAL RULES:
- Output ONLY these 11 keys at the top level. No nesting, no sub-objects.
- Each value must be a SINGLE STRING (not an array or object).
- Be comprehensive: each field should contain multiple paragraphs of detail drawn from across all source documents.
- Include specific numbers, names, dates, and data points — avoid vague summaries.
- If multiple source documents contribute to a single field, synthesize them coherently.
- If information for a field is truly not found, set the value to "Not provided in source documents."
"""

    def _get_strategic_assessment_extraction_prompt(self) -> str:
        """Extraction prompt that outputs EXACTLY the StrategicAssessmentInput fields."""
        return """You are a senior strategy consultant extracting structured data for a Strategic Assessment.

You MUST return a flat JSON object with EXACTLY these keys (all values are strings):

{
    "company_name": "Name of the company",
    "company_description": "Comprehensive company description: industry, stage, business model, key products/services, number of employees, annual revenue, geographic presence, and any relevant context",
    "target_customers": "Detailed description of target customer segments, profiles, buying behavior, pain points, and segment sizing where available",
    "current_gtm": "Current go-to-market strategy: channels, partnerships, sales model, marketing approach, pricing model, and performance metrics",
    "strategic_question": "The core strategic question or decision the company needs to make — synthesize from the documents if not explicitly stated",
    "time_horizon": "Time horizon for the strategic assessment (e.g. '12-24 months'). Infer from context if not stated.",
    "success_criteria": "How success will be measured: KPIs, targets, milestones, or qualitative criteria",
    "constraints": "Known constraints: budget limitations, team capacity, regulatory requirements, technology limitations, timeline pressures",
    "revenue_range": "Current revenue range or financial metrics if available",
    "growth_signals": "Growth signals, trends, market dynamics, and momentum indicators",
    "known_competitors": "Known competitors, their positioning, strengths, weaknesses, and market share estimates",
    "additional_context": "Any other relevant information: CEO vision, board priorities, recent events, M&A activity, technology landscape, risk factors"
}

CRITICAL RULES:
- Output ONLY these 12 keys at the top level. No nesting, no sub-objects.
- Each value must be a SINGLE STRING (not an array or object).
- Be comprehensive: each field should contain multiple paragraphs of detail drawn from across all source documents.
- Include specific numbers, names, dates, and data points — avoid vague summaries.
- If multiple source documents contribute to a single field, synthesize them coherently.
- If information for a field is truly not found, set the value to "Not provided in source documents."
"""

    def _get_unit_economics_extraction_prompt(self) -> str:
        """Extraction prompt that outputs EXACTLY the UnitEconomicsInput fields."""
        return """You are a senior financial analyst extracting structured data for a Unit Economics Diagnostic.

You MUST return a flat JSON object with EXACTLY these keys (all values are strings):

{
    "company_name": "Name of the company",
    "pricing_model": "Detailed description of the pricing model: subscription tiers, usage-based pricing, one-time fees, freemium mechanics, upsell paths, enterprise vs self-serve pricing, discounts, and any pricing changes history",
    "customer_type": "Detailed description of customer segments: B2B/B2C/hybrid, enterprise/SMB/consumer, ideal customer profile, segment sizes, buying behavior, decision-making process, and segment-level economics if available",
    "gross_margin": "Gross margin estimate or range with breakdown: COGS components, infrastructure costs, delivery costs, support costs, and how margins vary by segment, product, or geography",
    "acquisition_channels": "Customer acquisition channels with relative importance: paid (SEM, social, display), organic (SEO, content, referral), sales-led (outbound, inbound), partnerships, and channel-level performance metrics",
    "cac_range": "Customer acquisition cost range by channel: blended CAC, channel-specific CAC, trend over time, and any seasonality. Include sales cycle costs if applicable",
    "arpu_acv": "Average revenue per user or average contract value: by segment, by product, trend over time, expansion revenue, and net revenue retention if available",
    "churn_retention": "Churn and retention data: monthly/annual churn rate, logo churn vs revenue churn, retention by cohort, reasons for churn, and any seasonal patterns",
    "sales_cycle": "Average sales cycle length: by segment, by channel, conversion rates at each stage, and factors that lengthen or shorten the cycle",
    "additional_context": "Any other relevant information: LTV estimates, payback period data, cohort analysis, unit economics trends, competitive pricing intelligence, planned changes to pricing or acquisition strategy, financial constraints"
}

CRITICAL RULES:
- Output ONLY these 10 keys at the top level. No nesting, no sub-objects.
- Each value must be a SINGLE STRING (not an array or object).
- Be comprehensive: each field should contain multiple paragraphs of detail drawn from across all source documents.
- Include specific numbers, names, dates, and data points — avoid vague summaries.
- If multiple source documents contribute to a single field, synthesize them coherently.
- If information for a field is truly not found, set the value to "Not provided in source documents."
"""

    def _get_market_entry_extraction_prompt(self) -> str:
        return """You are a senior due diligence analyst specializing in market entry analysis.

Extract the following information from the provided document and return as JSON:

{
    "company_profile": {
        "company_name": "string",
        "industry": "string",
        "current_markets": "string",
        "company_size": "string (revenue or employees)",
        "founding_year": "string or null",
        "headquarters": "string or null"
    },
    "target_market": {
        "market_name": "string",
        "market_size": "string (estimated TAM/SAM/SOM if available)",
        "growth_rate": "string or null",
        "key_segments": ["list of segments"],
        "regulatory_environment": "string or null"
    },
    "competitive_landscape": {
        "key_competitors": ["list of competitor names"],
        "market_leaders": ["list of market leaders"],
        "competitive_intensity": "Low/Medium/High"
    },
    "company_capabilities": {
        "core_strengths": ["list of strengths"],
        "relevant_experience": "string",
        "available_resources": "string",
        "budget_indication": "string or null"
    },
    "entry_considerations": {
        "timeline": "string or null",
        "entry_barriers": ["list of barriers"],
        "success_factors": ["list of factors"],
        "risks_identified": ["list of risks"]
    },
    "additional_notes": "string - any other relevant information"
}

Be thorough and extract all available information. Mark inferred data with [Inferred]."""

    def _get_product_launch_extraction_prompt(self) -> str:
        return """You are a senior due diligence analyst specializing in product launch analysis.

Extract the following information from the provided document and return as JSON:

{
    "company_profile": {
        "company_name": "string",
        "industry": "string",
        "existing_products": ["list of current products"],
        "market_position": "string"
    },
    "product_details": {
        "product_name": "string",
        "product_description": "string",
        "product_category": "string",
        "unique_features": ["list of features"],
        "development_stage": "string",
        "intellectual_property": "string or null"
    },
    "target_market": {
        "target_audience": "string",
        "customer_segments": ["list of segments"],
        "market_size": "string or null",
        "customer_pain_points": ["list of pain points"]
    },
    "commercial_strategy": {
        "pricing_strategy": "string",
        "price_point": "string or null",
        "distribution_channels": ["list of channels"],
        "marketing_approach": "string or null"
    },
    "launch_plan": {
        "launch_timeline": "string",
        "launch_budget": "string or null",
        "key_milestones": ["list of milestones"],
        "go_to_market_strategy": "string"
    },
    "competitive_analysis": {
        "competing_products": ["list of competing products"],
        "competitive_advantages": ["list of advantages"],
        "competitive_threats": ["list of threats"]
    },
    "additional_notes": "string"
}

Be thorough and extract all available information. Mark inferred data with [Inferred]."""

    def _get_growth_strategy_extraction_prompt(self) -> str:
        return """You are a senior due diligence analyst specializing in growth strategy analysis.

Extract the following information from the provided document and return as JSON:

{
    "company_profile": {
        "company_name": "string",
        "industry": "string",
        "current_revenue": "string",
        "employee_count": "string or null",
        "years_in_business": "string or null"
    },
    "current_state": {
        "business_model": "string",
        "market_position": "string",
        "key_products_services": ["list"],
        "geographic_presence": "string",
        "customer_base": "string"
    },
    "growth_objectives": {
        "growth_target": "string (percentage or absolute)",
        "time_horizon": "string",
        "priority_areas": ["list of focus areas"],
        "strategic_vision": "string"
    },
    "resources_constraints": {
        "available_capital": "string or null",
        "human_resources": "string or null",
        "technology_capabilities": "string or null",
        "key_constraints": ["list of constraints"]
    },
    "growth_options": {
        "options_considered": ["list of growth options"],
        "organic_opportunities": ["list"],
        "inorganic_opportunities": ["list - M&A, partnerships"],
        "market_expansion_options": ["list"]
    },
    "risk_factors": {
        "internal_risks": ["list"],
        "external_risks": ["list"],
        "market_risks": ["list"]
    },
    "additional_notes": "string"
}

Be thorough and extract all available information. Mark inferred data with [Inferred]."""

    def _get_competitive_positioning_extraction_prompt(self) -> str:
        return """You are a senior due diligence analyst specializing in competitive positioning analysis.

Extract the following information from the provided document and return as JSON:

{
    "company_profile": {
        "company_name": "string",
        "industry": "string",
        "market_share": "string or null",
        "brand_perception": "string or null"
    },
    "current_positioning": {
        "value_proposition": "string",
        "target_segments": ["list of customer segments"],
        "key_differentiators": ["list"],
        "positioning_statement": "string or null"
    },
    "competitive_landscape": {
        "direct_competitors": [
            {
                "name": "string",
                "market_share": "string or null",
                "strengths": ["list"],
                "weaknesses": ["list"]
            }
        ],
        "indirect_competitors": ["list"],
        "new_entrants": ["list or null"],
        "substitute_products": ["list or null"]
    },
    "competitive_analysis": {
        "competitive_advantages": ["list"],
        "competitive_weaknesses": ["list"],
        "opportunities": ["list"],
        "threats": ["list"]
    },
    "market_dynamics": {
        "market_trends": ["list"],
        "customer_preferences": ["list"],
        "technology_shifts": ["list or null"],
        "regulatory_changes": ["list or null"]
    },
    "strategic_options": {
        "positioning_options": ["list of potential positions"],
        "differentiation_opportunities": ["list"],
        "defensive_strategies": ["list"]
    },
    "additional_notes": "string"
}

Be thorough and extract all available information. Mark inferred data with [Inferred]."""

    def _get_investment_decision_extraction_prompt(self) -> str:
        return """You are a senior due diligence analyst specializing in investment decision analysis.

Extract the following information from the provided document and return as JSON:

{
    "company_profile": {
        "company_name": "string",
        "industry": "string",
        "current_financial_position": "string",
        "credit_rating": "string or null"
    },
    "investment_overview": {
        "investment_description": "string",
        "investment_type": "string (CapEx, M&A, R&D, etc.)",
        "investment_amount": "string",
        "investment_timeline": "string"
    },
    "financial_projections": {
        "expected_returns": "string",
        "payback_period": "string",
        "npv_estimate": "string or null",
        "irr_estimate": "string or null",
        "revenue_impact": "string or null",
        "cost_savings": "string or null"
    },
    "strategic_rationale": {
        "strategic_fit": "string",
        "synergies": ["list of expected synergies"],
        "competitive_impact": "string",
        "market_opportunity": "string"
    },
    "risk_assessment": {
        "financial_risks": ["list"],
        "operational_risks": ["list"],
        "market_risks": ["list"],
        "execution_risks": ["list"]
    },
    "alternatives": {
        "alternative_uses_of_capital": ["list"],
        "opportunity_cost": "string or null",
        "do_nothing_scenario": "string"
    },
    "funding_structure": {
        "funding_source": "string",
        "debt_equity_mix": "string or null",
        "financial_constraints": ["list"]
    },
    "additional_notes": "string"
}

Be thorough and extract all available information. Mark inferred data with [Inferred]."""

    def _get_digital_transformation_extraction_prompt(self) -> str:
        return """You are a senior due diligence analyst specializing in digital transformation analysis.

Extract the following information from the provided document and return as JSON:

{
    "company_profile": {
        "company_name": "string",
        "industry": "string",
        "company_size": "string",
        "geographic_scope": "string"
    },
    "current_digital_state": {
        "digital_maturity_level": "string (Beginner/Developing/Mature/Advanced)",
        "current_technology_stack": ["list of technologies"],
        "legacy_systems": ["list"],
        "digital_capabilities": ["list"],
        "data_infrastructure": "string"
    },
    "transformation_objectives": {
        "transformation_goals": ["list of goals"],
        "priority_areas": ["list"],
        "success_metrics": ["list of KPIs"],
        "timeline": "string"
    },
    "operational_context": {
        "key_pain_points": ["list of current challenges"],
        "process_inefficiencies": ["list"],
        "customer_experience_gaps": ["list"],
        "employee_experience_gaps": ["list"]
    },
    "resources_constraints": {
        "available_budget": "string",
        "internal_capabilities": "string",
        "external_support_needed": ["list"],
        "organizational_readiness": "string"
    },
    "technology_considerations": {
        "target_technologies": ["list"],
        "integration_requirements": ["list"],
        "security_requirements": ["list"],
        "compliance_requirements": ["list"]
    },
    "change_management": {
        "stakeholder_alignment": "string",
        "training_needs": ["list"],
        "cultural_barriers": ["list"],
        "change_readiness": "string"
    },
    "additional_notes": "string"
}

Be thorough and extract all available information. Mark inferred data with [Inferred]."""

    def _get_generic_extraction_prompt(self) -> str:
        return """You are a senior due diligence analyst.

Extract all relevant business information from the provided document and return as a structured JSON object.

Include:
- Company information (name, industry, size, etc.)
- Financial data (revenue, budget, investments, etc.)
- Strategic information (goals, plans, market position, etc.)
- Competitive information (competitors, market share, etc.)
- Risk factors and challenges
- Any other relevant business intelligence

Structure the JSON logically based on the content found."""

    async def process_document(
        self,
        content: bytes | str,
        analysis_type: str,
        is_pdf: bool = False,
        additional_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Main entry point for document processing.
        
        Args:
            content: PDF bytes or raw text string
            analysis_type: The type of analysis to prepare for
            is_pdf: Whether the content is a PDF file
            additional_context: Any additional context from the user
            
        Returns:
            Structured JSON data ready for analysis
        """
        # Step 1: Extract raw text
        if is_pdf:
            raw_text = self.extract_text_from_pdf(content)
        else:
            raw_text = content if isinstance(content, str) else content.decode('utf-8')
        
        # Step 2: Clean the text
        cleaned_text = self.clean_text(raw_text)
        
        # Step 3: Extract structured data
        structured_data = await self.extract_structured_data(
            cleaned_text,
            analysis_type,
            additional_context
        )
        
        # Add raw text for reference
        structured_data["_raw_text_preview"] = cleaned_text[:2000]
        
        return structured_data


# Singleton instance
document_processor = DocumentProcessor()
