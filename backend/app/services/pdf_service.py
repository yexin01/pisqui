"""
PDF Generation Service - Creates professional PDF reports using ReportLab.

Supports multiple analysis types:
- Market Entry (11 sections from MarketEntryReport)
- Legacy (6-section format: executive_decision_summary, etc.)

Converts report content into a clean, professional layout suitable for
executive decision-making.
"""
import re
import logging
from io import BytesIO
from typing import Dict, Any, List, Tuple
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch, cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, ListFlowable, ListItem
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from datetime import datetime, timezone


# Brand colors
PRIMARY_COLOR = HexColor("#1a365d")  # Dark blue
SECONDARY_COLOR = HexColor("#2d3748")  # Dark gray
ACCENT_COLOR = HexColor("#3182ce")  # Blue
SUCCESS_COLOR = HexColor("#38a169")  # Green
WARNING_COLOR = HexColor("#d69e2e")  # Yellow
DANGER_COLOR = HexColor("#e53e3e")  # Red
LIGHT_BG = HexColor("#f7fafc")  # Light gray background


# =========================================================================
# Market Entry section config
# =========================================================================

MARKET_ENTRY_SECTIONS: List[Tuple[str, str]] = [
    ("executive_summary", "Executive Summary"),
    ("market_definition", "Market Definition"),
    ("market_size_and_attractiveness", "Market Size & Attractiveness"),
    ("competitive_landscape", "Competitive Landscape"),
    ("entry_barriers", "Entry Barriers"),
    ("entry_options", "Entry Options"),
    ("recommendation", "Recommendation"),
    ("key_assumptions", "Key Assumptions"),
    ("key_risks", "Key Risks"),
    ("kill_criteria", "Kill Criteria"),
    ("confidence_assessment", "Confidence Assessment"),
]


STRATEGIC_ASSESSMENT_SECTIONS: List[Tuple[str, str]] = [
    ("executive_summary", "Executive Summary"),
    ("current_state_diagnosis", "Current State Diagnosis"),
    ("external_context", "External Context"),
    ("strategic_options", "Strategic Options"),
    ("option_evaluation", "Option Evaluation"),
    ("recommendation", "Recommendation"),
    ("key_assumptions", "Key Assumptions"),
    ("key_risks", "Key Risks"),
    ("kill_criteria", "Kill Criteria"),
    ("confidence_assessment", "Confidence Assessment"),
]


UNIT_ECONOMICS_SECTIONS: List[Tuple[str, str]] = [
    ("executive_summary", "Executive Summary"),
    ("metric_definitions", "Metric Definitions"),
    ("baseline_unit_economics", "Baseline Unit Economics"),
    ("sustainability_assessment", "Sustainability Assessment"),
    ("sensitivity_scenarios", "Sensitivity Scenarios"),
    ("key_levers", "Key Levers"),
    ("recommendation", "Recommendation"),
    ("key_assumptions", "Key Assumptions"),
    ("key_risks", "Key Risks"),
    ("kill_criteria", "Kill Criteria"),
    ("confidence_assessment", "Confidence Assessment"),
]


def get_styles():
    """Define custom paragraph styles for the PDF."""
    styles = getSampleStyleSheet()

    # Title style
    styles.add(ParagraphStyle(
        name='ReportTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=PRIMARY_COLOR,
        spaceAfter=30,
        alignment=TA_CENTER
    ))

    # Section heading
    styles.add(ParagraphStyle(
        name='SectionHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=PRIMARY_COLOR,
        spaceBefore=20,
        spaceAfter=10,
        borderColor=ACCENT_COLOR,
        borderWidth=0,
        borderPadding=5
    ))

    # Subsection heading
    styles.add(ParagraphStyle(
        name='SubsectionHeading',
        parent=styles['Heading3'],
        fontSize=12,
        textColor=SECONDARY_COLOR,
        spaceBefore=15,
        spaceAfter=8
    ))

    # Body text — override the built-in BodyText style
    styles['BodyText'].fontSize = 10
    styles['BodyText'].textColor = SECONDARY_COLOR
    styles['BodyText'].spaceAfter = 8
    styles['BodyText'].alignment = TA_JUSTIFY
    styles['BodyText'].leading = 14

    # Recommendation highlight
    styles.add(ParagraphStyle(
        name='Recommendation',
        parent=styles['Normal'],
        fontSize=12,
        textColor=PRIMARY_COLOR,
        spaceBefore=10,
        spaceAfter=10,
        leftIndent=20,
        rightIndent=20,
        borderColor=ACCENT_COLOR,
        borderWidth=1,
        borderPadding=10,
        backColor=LIGHT_BG
    ))

    # Confidence badge
    styles.add(ParagraphStyle(
        name='ConfidenceBadge',
        parent=styles['Normal'],
        fontSize=10,
        alignment=TA_CENTER,
        spaceAfter=20
    ))

    # Missing-data callout box
    styles.add(ParagraphStyle(
        name='MissingDataCallout',
        parent=styles['Normal'],
        fontSize=9,
        textColor=HexColor("#744210"),
        spaceBefore=8,
        spaceAfter=8,
        leftIndent=15,
        rightIndent=15,
        borderColor=WARNING_COLOR,
        borderWidth=1,
        borderPadding=8,
        backColor=HexColor("#fffff0"),
    ))

    # KB source reference
    styles.add(ParagraphStyle(
        name='KBReference',
        parent=styles['Normal'],
        fontSize=8,
        textColor=HexColor("#4a5568"),
        spaceAfter=4,
        leftIndent=10,
    ))

    return styles


def _escape_xml(text) -> str:
    """Escape XML entities so text is safe inside ReportLab Paragraph."""
    if not text:
        return ""
    if not isinstance(text, str):
        text = str(text)
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")
    return text


def clean_text(text) -> str:
    """Remove markdown artifacts from text and escape XML entities for ReportLab."""
    if not text:
        return ""
    if not isinstance(text, str):
        text = str(text)
    # Strip markdown first
    text = text.replace("**", "").replace("*", "")
    text = text.replace("###", "").replace("##", "").replace("#", "")
    text = text.strip()
    # Escape XML entities (ReportLab Paragraph is XML-based)
    return _escape_xml(text)


def get_confidence_color(confidence: str) -> HexColor:
    """Get color based on confidence level."""
    confidence_lower = (confidence or "medium").lower()
    if confidence_lower == "high":
        return SUCCESS_COLOR
    elif confidence_lower == "medium":
        return WARNING_COLOR
    else:
        return DANGER_COLOR


# =========================================================================
# Shared: title page + footer
# =========================================================================

def _build_title_page(
    story: list,
    styles,
    report: Dict[str, Any],
    inputs: Dict[str, Any],
):
    """Build the title page (shared by all layouts)."""
    analysis_type = report.get("analysis_type", "Strategic Analysis")
    company_name = report.get("company_name", inputs.get("company_name", ""))

    from app.services.analysis_types import get_analysis_type_name
    title = get_analysis_type_name(analysis_type)
    story.append(Spacer(1, 2 * inch))
    story.append(Paragraph(title, styles['ReportTitle']))

    if company_name:
        story.append(Paragraph(f"Prepared for: {_escape_xml(company_name)}", styles['BodyText']))

    generated_at = report.get("generated_at", datetime.now(timezone.utc).isoformat())
    try:
        date_str = datetime.fromisoformat(
            generated_at.replace('Z', '+00:00')
        ).strftime("%B %d, %Y")
    except Exception:
        date_str = datetime.now(timezone.utc).strftime("%B %d, %Y")

    story.append(Spacer(1, 0.5 * inch))
    story.append(Paragraph(f"Date: {date_str}", styles['BodyText']))

    confidence = report.get("confidence_level", "Medium")
    confidence_color = get_confidence_color(confidence)
    story.append(Spacer(1, 0.5 * inch))
    story.append(Paragraph(
        f"<font color='{confidence_color.hexval()}'>Analysis Confidence: {confidence}</font>",
        styles['ConfidenceBadge']
    ))

    story.append(PageBreak())


def _build_footer(story: list, styles):
    """Build the footer disclaimer (shared by all layouts)."""
    story.append(Spacer(1, 1 * inch))
    story.append(Paragraph(
        "<i>This report was generated by PISQUI Strategic Decision Platform. "
        "It is intended as decision support and should be reviewed by qualified "
        "professionals before action is taken.</i>",
        ParagraphStyle(
            name='Disclaimer',
            parent=styles['Normal'],
            fontSize=8,
            textColor=HexColor("#718096"),
            alignment=TA_CENTER
        )
    ))


# =========================================================================
# Market Entry layout (11 sections)
# =========================================================================

def _build_market_entry_sections(
    story: list,
    styles,
    report: Dict[str, Any],
):
    """Build the 11 Market Entry sections + analytical frameworks + appendix."""
    for idx, (key, label) in enumerate(MARKET_ENTRY_SECTIONS, 1):
        story.append(Paragraph(f"{idx}. {label}", styles['SectionHeading']))

        content = clean_text(report.get(key, ""))
        if not content:
            content = "No data available for this section."

        # Split by paragraphs for readability (including recommendation)
        paragraphs = content.split("\n\n")
        if len(paragraphs) <= 1 and len(content) > 400:
            # If no double-newlines, split on single newlines
            paragraphs = content.split("\n")
        # If still a single giant block, split on sentence boundaries
        expanded = []
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            if len(para) < 600:
                expanded.append(para)
                continue
            sentences = re.split(r'(?<=\.)\s+(?=[A-Z])', para)
            if len(sentences) <= 1:
                expanded.append(para)
                continue
            current = ''
            for s in sentences:
                if current and len(current) + len(s) > 500:
                    expanded.append(current)
                    current = s
                else:
                    current = (current + ' ' + s) if current else s
            if current:
                expanded.append(current)
        for para in expanded:
            if para:
                story.append(Paragraph(para, styles['BodyText']))

        story.append(Spacer(1, 10))

    # --- Analytical Frameworks ---
    _build_swot_table(story, styles, report.get("swot_analysis"))
    _build_pestel_table(story, styles, report.get("pestel_analysis"))
    _build_five_forces_table(story, styles, report.get("porters_five_forces"))
    _build_attractiveness_table(story, styles, report.get("market_attractiveness_score"))

    # --- Appendix ---
    _build_appendix(story, styles, report.get("appendix"))


# =========================================================================
# Strategic Assessment section builder
# =========================================================================

def _build_strategic_assessment_sections(
    story: list,
    styles,
    report: Dict[str, Any],
):
    """Build the 10 Strategic Assessment sections + frameworks + appendix."""
    for idx, (key, label) in enumerate(STRATEGIC_ASSESSMENT_SECTIONS, 1):
        story.append(Paragraph(f"{idx}. {label}", styles['SectionHeading']))

        content = clean_text(report.get(key, ""))
        if not content:
            content = "No data available for this section."

        # Split by paragraphs for readability
        paragraphs = content.split("\n\n")
        if len(paragraphs) <= 1 and len(content) > 400:
            paragraphs = content.split("\n")
        expanded = []
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            if len(para) < 600:
                expanded.append(para)
                continue
            sentences = re.split(r'(?<=\.)\s+(?=[A-Z])', para)
            if len(sentences) <= 1:
                expanded.append(para)
                continue
            current = ''
            for s in sentences:
                if current and len(current) + len(s) > 500:
                    expanded.append(current)
                    current = s
                else:
                    current = (current + ' ' + s) if current else s
            if current:
                expanded.append(current)
        for para in expanded:
            if para:
                story.append(Paragraph(para, styles['BodyText']))

        story.append(Spacer(1, 10))

    # --- Analytical Frameworks ---
    _build_swot_table(story, styles, report.get("swot_analysis"))
    _build_pestel_table(story, styles, report.get("pestel_analysis"))
    _build_five_forces_table(story, styles, report.get("porters_five_forces"))
    _build_attractiveness_table(story, styles, report.get("market_attractiveness_score"))

    # --- Appendix ---
    _build_appendix(story, styles, report.get("appendix"))


# =========================================================================
# Unit Economics section builder
# =========================================================================

def _build_unit_economics_sections(
    story: list,
    styles,
    report: Dict[str, Any],
):
    """Build the 11 Unit Economics sections + frameworks + appendix."""
    for idx, (key, label) in enumerate(UNIT_ECONOMICS_SECTIONS, 1):
        story.append(Paragraph(f"{idx}. {label}", styles['SectionHeading']))

        content = clean_text(report.get(key, ""))
        if not content:
            content = "No data available for this section."

        # Split by paragraphs for readability
        paragraphs = content.split("\n\n")
        if len(paragraphs) <= 1 and len(content) > 400:
            paragraphs = content.split("\n")
        expanded = []
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            if len(para) < 600:
                expanded.append(para)
                continue
            sentences = re.split(r'(?<=\.)\s+(?=[A-Z])', para)
            if len(sentences) <= 1:
                expanded.append(para)
                continue
            current = ''
            for s in sentences:
                if current and len(current) + len(s) > 500:
                    expanded.append(current)
                    current = s
                else:
                    current = (current + ' ' + s) if current else s
            if current:
                expanded.append(current)
        for para in expanded:
            if para:
                story.append(Paragraph(para, styles['BodyText']))

        story.append(Spacer(1, 10))

    # --- Analytical Frameworks ---
    _build_swot_table(story, styles, report.get("swot_analysis"))
    _build_pestel_table(story, styles, report.get("pestel_analysis"))
    _build_five_forces_table(story, styles, report.get("porters_five_forces"))
    _build_attractiveness_table(story, styles, report.get("market_attractiveness_score"))

    # --- Appendix ---
    _build_appendix(story, styles, report.get("appendix"))


def _build_swot_table(story, styles, data):
    """Build SWOT analysis as a 2x2 table in the PDF."""
    if not data or not isinstance(data, dict):
        return
    quads = ['strengths', 'weaknesses', 'opportunities', 'threats']
    if not any(data.get(q) for q in quads):
        return

    story.append(PageBreak())
    story.append(Paragraph("12. Analytical Frameworks", styles['SectionHeading']))
    story.append(Paragraph("SWOT Analysis", styles['SubsectionHeading']))

    def fmt_items(items):
        if not items:
            return "—"
        lines = []
        for item in items:
            if isinstance(item, str):
                lines.append(f"\u2022 {_escape_xml(item)}")
            elif isinstance(item, dict):
                point = _escape_xml(item.get("point", item.get("description", "")))
                impact = _escape_xml(item.get("impact", ""))
                line = f"\u2022 {point}"
                if impact:
                    line += f" ({impact})"
                lines.append(line)
        return "\n".join(lines)

    table_data = [
        ["STRENGTHS", "WEAKNESSES"],
        [Paragraph(fmt_items(data.get("strengths", [])).replace("\n", "<br/>"), styles['BodyText']),
         Paragraph(fmt_items(data.get("weaknesses", [])).replace("\n", "<br/>"), styles['BodyText'])],
        ["OPPORTUNITIES", "THREATS"],
        [Paragraph(fmt_items(data.get("opportunities", [])).replace("\n", "<br/>"), styles['BodyText']),
         Paragraph(fmt_items(data.get("threats", [])).replace("\n", "<br/>"), styles['BodyText'])],
    ]

    t = Table(table_data, colWidths=[3.2 * inch, 3.2 * inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), HexColor("#e6f7ef")),
        ('BACKGROUND', (1, 0), (1, 0), HexColor("#fde8e8")),
        ('BACKGROUND', (0, 2), (0, 2), HexColor("#e8f0fe")),
        ('BACKGROUND', (1, 2), (1, 2), HexColor("#fef3cd")),
        ('TEXTCOLOR', (0, 0), (-1, 0), PRIMARY_COLOR),
        ('TEXTCOLOR', (0, 2), (-1, 2), PRIMARY_COLOR),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTNAME', (0, 2), (-1, 2), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor("#d1d5db")),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))


def _build_pestel_table(story, styles, data):
    """Build PESTEL analysis as a table."""
    if not data or not isinstance(data, dict):
        return
    dims = ['political', 'economic', 'social', 'technological', 'environmental', 'legal']
    labels = ['Political', 'Economic', 'Social', 'Technological', 'Environmental', 'Legal']
    has_data = any(data.get(d) for d in dims)
    if not has_data:
        return

    story.append(Paragraph("PESTEL Analysis", styles['SubsectionHeading']))

    table_data = [["Dimension", "Score", "Key Factors"]]
    for dim, label in zip(dims, labels):
        val = data.get(dim, {})
        if isinstance(val, dict):
            score = str(val.get("score", "—"))
            factors = ", ".join(_escape_xml(f) for f in val.get("factors", [])[:3]) or "—"
        elif isinstance(val, (int, float)):
            score = str(val)
            factors = "—"
        else:
            continue
        table_data.append([label, f"{score}/5", Paragraph(factors, styles['BodyText'])])

    t = Table(table_data, colWidths=[1.5 * inch, 0.8 * inch, 4.1 * inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY_COLOR),
        ('TEXTCOLOR', (0, 0), (-1, 0), HexColor("#ffffff")),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('BACKGROUND', (0, 1), (-1, -1), LIGHT_BG),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor("#d1d5db")),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))


def _build_five_forces_table(story, styles, data):
    """Build Porter's Five Forces as a table."""
    if not data or not isinstance(data, dict):
        return
    dims = ['competitive_rivalry', 'supplier_power', 'buyer_power', 'threat_of_substitution', 'threat_of_new_entry']
    labels = ['Competitive Rivalry', 'Supplier Power', 'Buyer Power', 'Threat of Substitution', 'Threat of New Entry']
    has_data = any(data.get(d) for d in dims)
    if not has_data:
        return

    story.append(Paragraph("Porter's Five Forces", styles['SubsectionHeading']))

    table_data = [["Force", "Intensity", "Rationale"]]
    for dim, label in zip(dims, labels):
        val = data.get(dim, {})
        if isinstance(val, dict):
            score = str(val.get("score", "—"))
            rationale = val.get("rationale", "—")
        elif isinstance(val, (int, float)):
            score = str(val)
            rationale = "—"
        else:
            continue
        table_data.append([label, f"{score}/5", Paragraph(_escape_xml(str(rationale)), styles['BodyText'])])

    t = Table(table_data, colWidths=[1.8 * inch, 0.8 * inch, 3.8 * inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY_COLOR),
        ('TEXTCOLOR', (0, 0), (-1, 0), HexColor("#ffffff")),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('BACKGROUND', (0, 1), (-1, -1), LIGHT_BG),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor("#d1d5db")),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))


def _build_attractiveness_table(story, styles, data):
    """Build Market Attractiveness scoring table."""
    if not data or not isinstance(data, dict):
        return
    dims = ['market_size', 'growth_rate', 'profitability', 'competitive_intensity', 'regulatory_ease']
    labels = ['Market Size', 'Growth Rate', 'Profitability', 'Competitive Intensity', 'Regulatory Ease']
    has_data = any(data.get(d) for d in dims)
    if not has_data:
        return

    story.append(Paragraph("Market Attractiveness Scorecard", styles['SubsectionHeading']))
    overall = data.get("overall", "—")
    story.append(Paragraph(f"Overall Score: <b>{_escape_xml(str(overall))}/5</b>", styles['BodyText']))

    table_data = [["Dimension", "Score"]]
    for dim, label in zip(dims, labels):
        score = data.get(dim, "—")
        table_data.append([label, f"{score}/5"])

    t = Table(table_data, colWidths=[3 * inch, 1.2 * inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY_COLOR),
        ('TEXTCOLOR', (0, 0), (-1, 0), HexColor("#ffffff")),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), LIGHT_BG),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor("#d1d5db")),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))


def _build_appendix(story, styles, data):
    """Build the Appendix section."""
    if not data or not isinstance(data, dict):
        return

    frameworks = data.get("frameworks_applied", [])
    not_conducted = data.get("analyses_not_conducted", [])
    sources = data.get("data_sources", [])
    limitations = data.get("key_limitations", [])

    has_content = any([frameworks, not_conducted, sources, limitations])
    if not has_content:
        return

    story.append(PageBreak())
    story.append(Paragraph("Appendix — Analytical Coverage & Limitations", styles['SectionHeading']))

    if frameworks:
        story.append(Paragraph("Frameworks Applied", styles['SubsectionHeading']))
        for f in frameworks:
            name = f if isinstance(f, str) else f.get("name", str(f))
            story.append(Paragraph(f"\u2022 {_escape_xml(name)}", styles['BodyText']))

    if not_conducted:
        story.append(Paragraph("Analyses Not Conducted", styles['SubsectionHeading']))
        for a in not_conducted:
            if isinstance(a, str):
                story.append(Paragraph(f"\u2022 {_escape_xml(a)}", styles['BodyText']))
            elif isinstance(a, dict):
                name = _escape_xml(a.get("name", ""))
                reason = _escape_xml(a.get("reason", ""))
                story.append(Paragraph(f"\u2022 <b>{name}</b>: {reason}", styles['BodyText']))

    if sources:
        story.append(Paragraph("Data Sources", styles['SubsectionHeading']))
        for s in sources:
            story.append(Paragraph(f"\u2022 {_escape_xml(s if isinstance(s, str) else str(s))}", styles['BodyText']))

    if limitations:
        story.append(Paragraph("Key Limitations", styles['SubsectionHeading']))
        for l in limitations:
            story.append(Paragraph(f"\u2022 {_escape_xml(l if isinstance(l, str) else str(l))}", styles['BodyText']))


# =========================================================================
# Legacy layout (6 sections — old ReportContent schema)
# =========================================================================

def _build_legacy_sections(
    story: list,
    styles,
    report: Dict[str, Any],
):
    """Build the legacy 6-section layout."""
    # Section 1: Executive Decision Summary
    story.append(Paragraph("1. Executive Decision Summary", styles['SectionHeading']))
    executive_summary = clean_text(report.get("executive_decision_summary", ""))
    story.append(Paragraph(executive_summary, styles['BodyText']))

    # Section 2: Recommended Option
    story.append(Paragraph("2. Recommended Option", styles['SectionHeading']))
    recommended_option = clean_text(report.get("recommended_option", ""))
    story.append(Paragraph(recommended_option, styles['Recommendation']))
    rationale = clean_text(report.get("recommendation_rationale", ""))
    if rationale:
        story.append(Paragraph("Rationale:", styles['SubsectionHeading']))
        story.append(Paragraph(rationale, styles['BodyText']))

    # Section 3: Alternatives Considered
    story.append(Paragraph("3. Alternatives Considered", styles['SectionHeading']))
    alternatives = report.get("alternatives_considered", [])
    for i, alt in enumerate(alternatives, 1):
        option = clean_text(alt.get("option", ""))
        description = clean_text(alt.get("description", ""))
        story.append(Paragraph(f"Alternative {i}: {option}", styles['SubsectionHeading']))
        if description:
            story.append(Paragraph(description, styles['BodyText']))
        pros = alt.get("pros", [])
        if pros:
            story.append(Paragraph("Pros:", styles['BodyText']))
            for pro in pros:
                story.append(Paragraph(f"\u2022 {clean_text(pro)}", styles['BodyText']))
        cons = alt.get("cons", [])
        if cons:
            story.append(Paragraph("Cons:", styles['BodyText']))
            for con in cons:
                story.append(Paragraph(f"\u2022 {clean_text(con)}", styles['BodyText']))
        story.append(Spacer(1, 10))

    # Section 4: Key Assumptions
    story.append(Paragraph("4. Key Assumptions", styles['SectionHeading']))
    story.append(Paragraph(
        "This analysis is based on the following assumptions. "
        "Changes to these assumptions may materially affect the recommendations.",
        styles['BodyText']
    ))
    assumptions = report.get("key_assumptions", [])
    for assumption in assumptions:
        story.append(Paragraph(f"\u2022 {clean_text(assumption)}", styles['BodyText']))
    story.append(Spacer(1, 20))

    # Section 5: Top 3 Actions
    story.append(Paragraph("5. Top 3 Actions", styles['SectionHeading']))
    actions = report.get("top_actions", [])
    if actions:
        table_data = [["#", "Action", "Owner", "Timeline", "KPI"]]
        for i, action in enumerate(actions[:3], 1):
            table_data.append([
                str(i),
                clean_text(action.get("action", "")),
                clean_text(action.get("owner", "")),
                clean_text(action.get("timeline", "")),
                clean_text(action.get("kpi", ""))
            ])

        table = Table(table_data, colWidths=[0.4 * inch, 2.5 * inch, 1.2 * inch, 1 * inch, 1.5 * inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), PRIMARY_COLOR),
            ('TEXTCOLOR', (0, 0), (-1, 0), HexColor("#ffffff")),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), LIGHT_BG),
            ('GRID', (0, 0), (-1, -1), 0.5, SECONDARY_COLOR),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('WORDWRAP', (0, 0), (-1, -1), True),
        ]))
        story.append(table)
    story.append(Spacer(1, 20))

    # Section 6: Risks & Mitigations
    story.append(Paragraph("6. Risks & Mitigations", styles['SectionHeading']))
    risks = report.get("risks_mitigations", [])
    if risks:
        table_data = [["Risk", "Likelihood", "Impact", "Mitigation"]]
        for risk in risks:
            table_data.append([
                clean_text(risk.get("risk", "")),
                clean_text(risk.get("likelihood", "")),
                clean_text(risk.get("impact", "")),
                clean_text(risk.get("mitigation", ""))
            ])
        table = Table(table_data, colWidths=[2 * inch, 1 * inch, 1 * inch, 2.5 * inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), PRIMARY_COLOR),
            ('TEXTCOLOR', (0, 0), (-1, 0), HexColor("#ffffff")),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), LIGHT_BG),
            ('GRID', (0, 0), (-1, -1), 0.5, SECONDARY_COLOR),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        story.append(table)

    # Missing-data annotations
    missing_annotations = report.get("missing_data_annotations", [])
    if missing_annotations:
        story.append(Spacer(1, 20))
        story.append(Paragraph("Data Coverage Notes", styles['SectionHeading']))
        story.append(Paragraph(
            "The following sections had limited or no external data support. "
            "Results in these areas should be treated with additional caution.",
            styles['BodyText']
        ))
        for annotation in missing_annotations:
            section_name = clean_text(annotation.get("section_name", ""))
            annotation_text = clean_text(annotation.get("annotation", ""))
            impact = annotation.get("impact", "Medium")
            suggested = clean_text(annotation.get("suggested_data", ""))
            callout_text = (
                f"<b>{section_name}</b> (Impact: {impact})<br/>"
                f"{annotation_text}"
            )
            if suggested:
                callout_text += f"<br/><i>Suggestion: {suggested}</i>"
            story.append(Paragraph(callout_text, styles['MissingDataCallout']))

    # References
    references = report.get("references", [])
    if references:
        story.append(Spacer(1, 20))
        story.append(Paragraph("References", styles['SectionHeading']))
        for ref in references:
            num = ref.get("citation_number", "")
            title = clean_text(ref.get("title", "Untitled"))
            source_type = ref.get("source_type", "unknown")
            url = ref.get("url", "")
            pages = ref.get("page_numbers", [])

            if source_type == "document:ckb":
                type_label = "Consulting KB"
            elif source_type == "document:cokb":
                type_label = "Company KB"
            elif source_type == "web":
                type_label = "Web"
            elif source_type == "research":
                type_label = "Research"
            elif source_type == "document":
                type_label = "Document"
            else:
                type_label = source_type

            ref_text = f"[{num}] <b>{type_label}</b> \u2014 \"{title}\""
            if pages:
                pages_formatted = ", ".join(str(p) for p in pages)
                ref_text += f", pp. {pages_formatted}"
            if url:
                ref_text += f"  ({url})"

            story.append(Paragraph(ref_text, styles['KBReference']))


# =========================================================================
# Main entry point
# =========================================================================

def generate_pdf(report: Dict[str, Any], inputs: Dict[str, Any]) -> bytes:
    """
    Generate a professional PDF from report content.

    Automatically detects analysis type and uses the appropriate layout:
    - market_entry → 11-section Market Entry layout
    - (other)      → legacy 6-section layout

    Args:
        report: The structured report content
        inputs: Original analysis inputs

    Returns:
        PDF content as bytes
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm
    )

    styles = get_styles()
    story = []

    # Title page
    _build_title_page(story, styles, report, inputs)

    # Detect layout
    analysis_type = report.get("analysis_type", "")
    if analysis_type == "market_entry":
        _build_market_entry_sections(story, styles, report)
    elif analysis_type == "strategic_assessment":
        _build_strategic_assessment_sections(story, styles, report)
    elif analysis_type == "unit_economics":
        _build_unit_economics_sections(story, styles, report)
    else:
        _build_legacy_sections(story, styles, report)

    # Footer disclaimer
    _build_footer(story, styles)

    # Build PDF
    doc.build(story)

    return buffer.getvalue()


logger = logging.getLogger(__name__)


class PDFService:
    """Service for generating PDF reports."""

    def generate(self, report: Dict[str, Any], inputs: Dict[str, Any]) -> bytes:
        """Generate PDF from report."""
        try:
            return generate_pdf(report, inputs)
        except Exception as e:
            logger.exception("PDF generation failed with traceback:")
            raise


# Singleton instance
pdf_service = PDFService()
