"""
PDF Generation Service - Creates professional PDF reports using ReportLab.

Converts report content into a clean, professional layout suitable for
executive decision-making.
"""
from io import BytesIO
from typing import Dict, Any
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
    
    # Body text
    styles.add(ParagraphStyle(
        name='BodyText',
        parent=styles['Normal'],
        fontSize=10,
        textColor=SECONDARY_COLOR,
        spaceAfter=8,
        alignment=TA_JUSTIFY,
        leading=14
    ))
    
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


def clean_text(text: str) -> str:
    """Remove markdown artifacts from text."""
    if not text:
        return ""
    # Remove markdown bold/italic
    text = text.replace("**", "").replace("*", "")
    # Remove markdown headers
    text = text.replace("###", "").replace("##", "").replace("#", "")
    return text.strip()


def get_confidence_color(confidence: str) -> HexColor:
    """Get color based on confidence level."""
    confidence_lower = confidence.lower()
    if confidence_lower == "high":
        return SUCCESS_COLOR
    elif confidence_lower == "medium":
        return WARNING_COLOR
    else:
        return DANGER_COLOR


def generate_pdf(report: Dict[str, Any], inputs: Dict[str, Any]) -> bytes:
    """
    Generate a professional PDF from report content.
    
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
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )
    
    styles = get_styles()
    story = []
    
    # =========================================================================
    # TITLE PAGE
    # =========================================================================
    analysis_type = report.get("analysis_type", "Strategic Analysis")
    company_name = report.get("company_name", inputs.get("company_name", ""))
    
    # Title - Use proper display name
    from app.services.analysis_types import get_analysis_type_name
    title = get_analysis_type_name(analysis_type)
    story.append(Spacer(1, 2*inch))
    story.append(Paragraph(title, styles['ReportTitle']))
    
    if company_name:
        story.append(Paragraph(f"Prepared for: {company_name}", styles['BodyText']))
    
    # Date
    generated_at = report.get("generated_at", datetime.now(timezone.utc).isoformat())
    try:
        date_str = datetime.fromisoformat(generated_at.replace('Z', '+00:00')).strftime("%B %d, %Y")
    except:
        date_str = datetime.now(timezone.utc).strftime("%B %d, %Y")
    
    story.append(Spacer(1, 0.5*inch))
    story.append(Paragraph(f"Date: {date_str}", styles['BodyText']))
    
    # Confidence indicator
    confidence = report.get("confidence_level", "Medium")
    confidence_color = get_confidence_color(confidence)
    story.append(Spacer(1, 0.5*inch))
    story.append(Paragraph(
        f"<font color='{confidence_color.hexval()}'>Analysis Confidence: {confidence}</font>",
        styles['ConfidenceBadge']
    ))
    
    story.append(PageBreak())
    
    # =========================================================================
    # SECTION 1: EXECUTIVE DECISION SUMMARY
    # =========================================================================
    story.append(Paragraph("1. Executive Decision Summary", styles['SectionHeading']))
    
    executive_summary = clean_text(report.get("executive_decision_summary", ""))
    story.append(Paragraph(executive_summary, styles['BodyText']))
    
    # =========================================================================
    # SECTION 2: RECOMMENDED OPTION
    # =========================================================================
    story.append(Paragraph("2. Recommended Option", styles['SectionHeading']))
    
    recommended_option = clean_text(report.get("recommended_option", ""))
    story.append(Paragraph(recommended_option, styles['Recommendation']))
    
    rationale = clean_text(report.get("recommendation_rationale", ""))
    if rationale:
        story.append(Paragraph("Rationale:", styles['SubsectionHeading']))
        story.append(Paragraph(rationale, styles['BodyText']))
    
    # =========================================================================
    # SECTION 3: ALTERNATIVES CONSIDERED
    # =========================================================================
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
                story.append(Paragraph(f"• {clean_text(pro)}", styles['BodyText']))
        
        cons = alt.get("cons", [])
        if cons:
            story.append(Paragraph("Cons:", styles['BodyText']))
            for con in cons:
                story.append(Paragraph(f"• {clean_text(con)}", styles['BodyText']))
        
        story.append(Spacer(1, 10))
    
    # =========================================================================
    # SECTION 4: KEY ASSUMPTIONS
    # =========================================================================
    story.append(Paragraph("4. Key Assumptions", styles['SectionHeading']))
    story.append(Paragraph(
        "This analysis is based on the following assumptions. "
        "Changes to these assumptions may materially affect the recommendations.",
        styles['BodyText']
    ))
    
    assumptions = report.get("key_assumptions", [])
    for assumption in assumptions:
        story.append(Paragraph(f"• {clean_text(assumption)}", styles['BodyText']))
    
    story.append(Spacer(1, 20))
    
    # =========================================================================
    # SECTION 5: TOP 3 ACTIONS (with Owner + KPI)
    # =========================================================================
    story.append(Paragraph("5. Top 3 Actions", styles['SectionHeading']))
    
    actions = report.get("top_actions", [])
    if actions:
        # Create action plan table with Owner and KPI columns
        table_data = [["#", "Action", "Owner", "Timeline", "KPI"]]
        for i, action in enumerate(actions[:3], 1):
            table_data.append([
                str(i),
                clean_text(action.get("action", "")),
                clean_text(action.get("owner", "")),
                clean_text(action.get("timeline", "")),
                clean_text(action.get("kpi", ""))
            ])
        
        table = Table(table_data, colWidths=[0.4*inch, 2.5*inch, 1.2*inch, 1*inch, 1.5*inch])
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
    
    # =========================================================================
    # SECTION 6: RISKS & MITIGATIONS
    # =========================================================================
    story.append(Paragraph("6. Risks & Mitigations", styles['SectionHeading']))
    
    risks = report.get("risks_mitigations", [])
    if risks:
        # Create risk table
        table_data = [["Risk", "Likelihood", "Impact", "Mitigation"]]
        for risk in risks:
            table_data.append([
                clean_text(risk.get("risk", "")),
                clean_text(risk.get("likelihood", "")),
                clean_text(risk.get("impact", "")),
                clean_text(risk.get("mitigation", ""))
            ])
        
        table = Table(table_data, colWidths=[2*inch, 1*inch, 1*inch, 2.5*inch])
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
    
    # =========================================================================
    # SECTION 7: MISSING-DATA ANNOTATIONS (Phase 3)
    # =========================================================================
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

    # =========================================================================
    # SECTION 8: REFERENCES (with KB-typed sources — Phase 3)
    # =========================================================================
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

            # Determine KB-type label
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
    # FOOTER DISCLAIMER
    # =========================================================================
    story.append(Spacer(1, 1*inch))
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
    
    # Build PDF
    doc.build(story)
    
    return buffer.getvalue()


class PDFService:
    """Service for generating PDF reports."""
    
    def generate(self, report: Dict[str, Any], inputs: Dict[str, Any]) -> bytes:
        """Generate PDF from report."""
        return generate_pdf(report, inputs)


# Singleton instance
pdf_service = PDFService()
