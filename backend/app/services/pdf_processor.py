"""
PDF Processing Service - Enhanced PDF ingestion with OCR support.

Handles:
- Native text extraction from PDFs
- OCR fallback for scanned PDFs
- Table extraction
- Business metadata extraction using LLM
- Page-level tracking for citations
- Confidence scoring
"""

import io
import re
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import logging

# PDF processing libraries
import pypdf
import pdfplumber
from PIL import Image

# OCR libraries (with graceful fallback if not installed)
try:
    import pytesseract
    from pdf2image import convert_from_bytes
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    logging.warning("OCR libraries not available. Install pytesseract and pdf2image for OCR support.")

# LLM for metadata extraction
import openai
import json

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class PageContent:
    """Content from a single PDF page with metadata."""
    page_num: int
    text: str
    has_tables: bool
    tables: List[List[List[str]]]  # List of tables (rows of cells)
    confidence: float  # Extraction confidence (0-1)
    extraction_method: str  # 'native', 'ocr', 'hybrid'


@dataclass
class PDFMetadata:
    """Extracted PDF metadata including business context."""
    filename: str
    page_count: int
    author: Optional[str]
    creation_date: Optional[datetime]
    title: Optional[str]
    # Business metadata (extracted by LLM)
    company_name: Optional[str]
    industry: Optional[str]
    document_type: Optional[str]  # 'financial_report', 'business_plan', 'pitch_deck', etc.
    confidence_score: float  # Overall extraction confidence


class PDFProcessor:
    """
    Advanced PDF processing with OCR fallback and metadata extraction.

    Features:
    - Native text extraction (fast, high quality)
    - OCR fallback for scanned PDFs
    - Table extraction
    - Business metadata extraction via LLM
    - Page-level confidence tracking
    """

    def __init__(self):
        """Initialize PDF processor with OpenAI client for metadata extraction."""
        self.openai_client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.tesseract_config = '--psm 6 --oem 3'  # OCR configuration
        self.ocr_available = OCR_AVAILABLE

    def extract_basic_metadata(self, pdf_bytes: bytes, filename: str) -> PDFMetadata:
        """
        Extract basic PDF metadata (not business context).

        Args:
            pdf_bytes: Raw PDF bytes
            filename: Original filename

        Returns:
            PDFMetadata with basic info (business fields will be None)
        """
        try:
            reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))

            # Extract basic metadata
            metadata_dict = reader.metadata or {}
            author = metadata_dict.get('/Author')
            title = metadata_dict.get('/Title')
            creation_date_str = metadata_dict.get('/CreationDate')

            # Parse creation date if available
            creation_date = None
            if creation_date_str:
                try:
                    # PDF dates are in format D:YYYYMMDDHHmmSS
                    date_str = creation_date_str.replace('D:', '').split('+')[0].split('-')[0]
                    if len(date_str) >= 8:
                        creation_date = datetime.strptime(date_str[:14], '%Y%m%d%H%M%S')
                except Exception as e:
                    logger.debug(f"Could not parse creation date: {e}")

            return PDFMetadata(
                filename=filename,
                page_count=len(reader.pages),
                author=author,
                creation_date=creation_date,
                title=title,
                company_name=None,
                industry=None,
                document_type=None,
                confidence_score=1.0  # Will be updated after extraction
            )

        except Exception as e:
            logger.error(f"Error extracting PDF metadata: {e}")
            return PDFMetadata(
                filename=filename,
                page_count=0,
                author=None,
                creation_date=None,
                title=None,
                company_name=None,
                industry=None,
                document_type=None,
                confidence_score=0.0
            )

    def extract_text_native(self, pdf_bytes: bytes) -> List[PageContent]:
        """
        Extract text using native PDF text extraction (pypdf).

        Args:
            pdf_bytes: Raw PDF bytes

        Returns:
            List of PageContent objects
        """
        try:
            reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
            pages = []

            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                pages.append(PageContent(
                    page_num=i + 1,
                    text=text,
                    has_tables=False,
                    tables=[],
                    confidence=1.0 if len(text) > 50 else 0.3,
                    extraction_method='native'
                ))

            return pages

        except Exception as e:
            logger.error(f"Error in native text extraction: {e}")
            return []

    def extract_text_ocr(self, pdf_bytes: bytes) -> List[PageContent]:
        """
        Extract text using OCR (for scanned PDFs).

        Args:
            pdf_bytes: Raw PDF bytes

        Returns:
            List of PageContent objects

        Raises:
            RuntimeError: If OCR libraries are not available
        """
        if not self.ocr_available:
            raise RuntimeError("OCR libraries (pytesseract, pdf2image) are not installed")

        try:
            # Convert PDF to images
            images = convert_from_bytes(pdf_bytes)
            pages = []

            for i, image in enumerate(images):
                # Run OCR with confidence data
                data = pytesseract.image_to_data(
                    image,
                    config=self.tesseract_config,
                    output_type=pytesseract.Output.DICT
                )

                # Calculate average confidence
                confidences = [int(c) for c in data['conf'] if c != '-1']
                avg_confidence = sum(confidences) / len(confidences) if confidences else 0

                # Extract text
                text = pytesseract.image_to_string(image, config=self.tesseract_config)

                pages.append(PageContent(
                    page_num=i + 1,
                    text=text,
                    has_tables=False,
                    tables=[],
                    confidence=avg_confidence / 100,  # Convert to 0-1 scale
                    extraction_method='ocr'
                ))

            return pages

        except Exception as e:
            logger.error(f"Error in OCR extraction: {e}")
            return []

    def extract_tables(self, pdf_bytes: bytes) -> List[PageContent]:
        """
        Extract tables using pdfplumber.

        Args:
            pdf_bytes: Raw PDF bytes

        Returns:
            List of PageContent objects with table data
        """
        try:
            pages = []

            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for i, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    tables = page.extract_tables()

                    pages.append(PageContent(
                        page_num=i + 1,
                        text=text,
                        has_tables=len(tables) > 0,
                        tables=tables,
                        confidence=1.0,
                        extraction_method='native'
                    ))

            return pages

        except Exception as e:
            logger.error(f"Error extracting tables: {e}")
            return []

    def _calculate_text_density(self, pages: List[PageContent]) -> float:
        """
        Calculate average text density (characters per page).

        Args:
            pages: List of PageContent objects

        Returns:
            Average characters per page
        """
        if not pages:
            return 0.0

        total_chars = sum(len(p.text) for p in pages)
        return total_chars / len(pages)

    def _normalize_text(self, text: str) -> str:
        """
        Normalize and clean extracted text.

        Preserves paragraph structure (double newlines) while
        collapsing excessive spaces within lines.

        Args:
            text: Raw extracted text

        Returns:
            Cleaned text
        """
        # Remove page numbers (simple heuristic)
        text = re.sub(r'^\s*\d+\s*$', '', text, flags=re.MULTILINE)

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

    async def extract_business_metadata(
        self,
        text_sample: str,
        basic_metadata: PDFMetadata
    ) -> PDFMetadata:
        """
        Extract business metadata using LLM.

        Args:
            text_sample: Sample text from document (first few pages)
            basic_metadata: Basic PDF metadata to enhance

        Returns:
            Enhanced PDFMetadata with business context
        """
        try:
            prompt = f"""Analyze this document excerpt and extract business metadata.

DOCUMENT EXCERPT (first 2000 characters):
{text_sample[:2000]}

Extract the following information:
1. Company name (if mentioned)
2. Industry/sector
3. Document type (choose from: business_plan, financial_report, pitch_deck, market_analysis, strategic_plan, other)

Return JSON with this exact structure:
{{
    "company_name": "string or null",
    "industry": "string or null",
    "document_type": "string",
    "confidence": 0.0-1.0
}}

If information is not found, use null. Be conservative with confidence scores."""

            response = await self.openai_client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are a document analysis expert. Extract structured metadata from business documents."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
                max_tokens=500
            )

            result = json.loads(response.choices[0].message.content)

            # Update basic metadata with extracted business info
            basic_metadata.company_name = result.get('company_name')
            basic_metadata.industry = result.get('industry')
            basic_metadata.document_type = result.get('document_type', 'other')
            basic_metadata.confidence_score = result.get('confidence', 0.5)

            return basic_metadata

        except Exception as e:
            logger.error(f"Error extracting business metadata: {e}")
            basic_metadata.confidence_score = 0.0
            return basic_metadata

    async def process_pdf(
        self,
        pdf_bytes: bytes,
        filename: str,
        extract_tables: bool = True,
        extract_business_meta: bool = True
    ) -> Tuple[PDFMetadata, List[PageContent]]:
        """
        Main entry point for PDF processing.

        Strategy:
        1. Try native text extraction
        2. If text is sparse or garbled, use OCR (if available)
        3. Extract tables if requested
        4. Extract business metadata via LLM if requested

        Args:
            pdf_bytes: Raw PDF bytes
            filename: Original filename
            extract_tables: Whether to extract tables
            extract_business_meta: Whether to extract business metadata

        Returns:
            Tuple of (PDFMetadata, List[PageContent])
        """
        logger.info(f"Processing PDF: {filename}")

        # Extract basic metadata
        metadata = self.extract_basic_metadata(pdf_bytes, filename)

        # Try native extraction first
        pages = self.extract_text_native(pdf_bytes)

        # Check if native extraction worked
        avg_text_density = self._calculate_text_density(pages)

        if avg_text_density < 100 and self.ocr_available:
            # Likely scanned PDF - use OCR
            logger.info(f"Low text density ({avg_text_density:.1f} chars/page), using OCR")
            pages = self.extract_text_ocr(pdf_bytes)

        # Normalize text
        for page in pages:
            page.text = self._normalize_text(page.text)

        # Extract tables if needed
        if extract_tables:
            table_pages = self.extract_tables(pdf_bytes)
            # Merge table information
            for i, page in enumerate(pages):
                if i < len(table_pages):
                    page.has_tables = table_pages[i].has_tables
                    page.tables = table_pages[i].tables

        # Calculate overall confidence
        if pages:
            metadata.confidence_score = sum(p.confidence for p in pages) / len(pages)
        else:
            metadata.confidence_score = 0.0

        # Extract business metadata if requested
        if extract_business_meta and pages:
            # Use first 5 pages for metadata extraction
            text_sample = "\n".join(p.text for p in pages[:5])
            metadata = await self.extract_business_metadata(text_sample, metadata)

        logger.info(
            f"PDF processed: {metadata.page_count} pages, "
            f"confidence={metadata.confidence_score:.2f}, "
            f"company={metadata.company_name}"
        )

        return metadata, pages
