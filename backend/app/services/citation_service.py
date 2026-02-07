"""
Citation Service - Manages citation tracking and reference formatting.

Responsibilities:
- Track claim-to-source mappings
- Generate citation numbers
- Format inline citations ([1], [2], etc.)
- Build bibliography/references section
- Handle multiple citation styles
"""

from typing import Dict, Any, List, Optional, Set
from datetime import datetime, timezone
import uuid
import logging

logger = logging.getLogger(__name__)


class Citation:
    """
    A single citation reference.

    Represents one source that can be cited multiple times in a report.
    """

    def __init__(
        self,
        citation_id: str,
        citation_number: int,
        source_type: str,
        title: str,
        url: Optional[str] = None,
        published_date: Optional[str] = None,
        author: Optional[str] = None,
        page_numbers: Optional[List[int]] = None,
        credibility_score: float = 0.0,
        kb_type: Optional[str] = None,
        document_id: Optional[str] = None,
    ):
        self.citation_id = citation_id
        self.citation_number = citation_number
        # Extended source types: 'document:ckb', 'document:cokb', 'document', 'web', 'research'
        self.source_type = source_type
        self.title = title
        self.url = url
        self.published_date = published_date
        self.author = author
        self.page_numbers = page_numbers or []
        self.credibility_score = credibility_score
        self.accessed_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        # KB provenance
        self.kb_type = kb_type  # 'ckb', 'cokb', or None for web/research
        self.document_id = document_id  # Source document ID in DB

        # Track which claims use this citation
        self.cited_in_claims: Set[str] = set()
        self.cited_in_sections: Set[str] = set()

    def to_dict(self) -> Dict[str, Any]:
        """Convert citation to dictionary."""
        return {
            "citation_id": self.citation_id,
            "citation_number": self.citation_number,
            "source_type": self.source_type,
            "title": self.title,
            "url": self.url,
            "published_date": self.published_date,
            "author": self.author,
            "page_numbers": sorted(self.page_numbers) if self.page_numbers else None,
            "credibility_score": self.credibility_score,
            "accessed_date": self.accessed_date,
            "kb_type": self.kb_type,
            "document_id": self.document_id,
        }


class CitationService:
    """
    Manages citation tracking and formatting for analysis reports.

    Provides methods to add citations, track usage, and generate
    formatted references sections.
    """

    def __init__(self):
        """Initialize citation service."""
        self.citations: Dict[str, Citation] = {}  # Key: source_key, Value: Citation
        self.next_citation_num = 1

        # Track which claims cite which sources
        self.claim_citations: Dict[str, List[int]] = {}  # Key: claim_text, Value: [citation_nums]

    def _generate_source_key(self, source: Dict[str, Any]) -> str:
        """
        Generate unique key for a source.

        Same source (same URL or title) gets same key to avoid duplicates.

        Args:
            source: Source metadata

        Returns:
            Unique source key
        """
        # For web sources, use URL as key
        if source.get("source_url") or source.get("url"):
            url = source.get("source_url") or source.get("url")
            return f"url:{url}"

        # For document sources, use document_id + pages
        if source.get("document_id"):
            pages = source.get("pages") or source.get("page_numbers") or []
            pages_str = ",".join(map(str, sorted(pages)))
            return f"doc:{source['document_id']}:pages:{pages_str}"

        # Fallback: use title
        title = source.get("source_title") or source.get("title") or "unknown"
        return f"title:{title.lower().replace(' ', '_')}"

    def add_citation(
        self,
        source: Dict[str, Any],
        claim_text: Optional[str] = None,
        section: Optional[str] = None
    ) -> int:
        """
        Add a citation and return its number.

        If this source is already cited, returns existing citation number.
        Otherwise, creates new citation and assigns next available number.

        Args:
            source: Source metadata dictionary
            claim_text: The claim this citation supports (optional)
            section: Report section this appears in (optional)

        Returns:
            Citation number (e.g., 1 for [1])
        """
        source_key = self._generate_source_key(source)

        # Check if this source is already cited
        if source_key in self.citations:
            citation = self.citations[source_key]

            # Update usage tracking
            if claim_text:
                citation.cited_in_claims.add(claim_text)
            if section:
                citation.cited_in_sections.add(section)

            logger.debug(f"Reusing citation [{citation.citation_number}] for {source_key}")
            return citation.citation_number

        # Determine KB-typed source_type
        raw_source_type = source.get("source_type", "unknown")
        kb_type = source.get("kb_type")
        if kb_type and raw_source_type == "document":
            # Expand to document:ckb or document:cokb
            raw_source_type = f"document:{kb_type}"

        # Create new citation
        citation = Citation(
            citation_id=str(uuid.uuid4()),
            citation_number=self.next_citation_num,
            source_type=raw_source_type,
            title=source.get("source_title") or source.get("title") or "Untitled",
            url=source.get("source_url") or source.get("url"),
            published_date=source.get("published_date"),
            author=source.get("author"),
            page_numbers=source.get("pages") or source.get("page_numbers"),
            credibility_score=source.get("credibility_score", 0.0),
            kb_type=kb_type,
            document_id=source.get("document_id"),
        )

        # Track usage
        if claim_text:
            citation.cited_in_claims.add(claim_text)
        if section:
            citation.cited_in_sections.add(section)

        # Store citation
        self.citations[source_key] = citation
        self.next_citation_num += 1

        logger.info(f"Added citation [{citation.citation_number}]: {citation.title}")
        return citation.citation_number

    def add_claim_citations(self, claim_text: str, citation_numbers: List[int]):
        """
        Track which citations support a specific claim.

        Args:
            claim_text: The claim text
            citation_numbers: List of citation numbers supporting this claim
        """
        if claim_text not in self.claim_citations:
            self.claim_citations[claim_text] = []

        # Add citation numbers (avoiding duplicates)
        for num in citation_numbers:
            if num not in self.claim_citations[claim_text]:
                self.claim_citations[claim_text].append(num)

    def get_citations_for_claim(self, claim_text: str) -> List[int]:
        """
        Get citation numbers for a specific claim.

        Args:
            claim_text: The claim text

        Returns:
            List of citation numbers
        """
        return self.claim_citations.get(claim_text, [])

    def format_inline_citation(self, citation_nums: List[int]) -> str:
        """
        Format inline citation text.

        Examples:
        - [1]
        - [2, 3]
        - [1-5]

        Args:
            citation_nums: List of citation numbers

        Returns:
            Formatted citation string
        """
        if not citation_nums:
            return ""

        # Sort numbers
        sorted_nums = sorted(set(citation_nums))

        if len(sorted_nums) == 1:
            return f"[{sorted_nums[0]}]"

        # Check for consecutive numbers
        if self._is_consecutive(sorted_nums):
            return f"[{sorted_nums[0]}-{sorted_nums[-1]}]"

        # Otherwise, list them
        return f"[{', '.join(map(str, sorted_nums))}]"

    def _is_consecutive(self, nums: List[int]) -> bool:
        """Check if numbers are consecutive."""
        if len(nums) < 2:
            return False
        return all(nums[i] + 1 == nums[i + 1] for i in range(len(nums) - 1))

    def generate_references_section(self) -> List[Dict[str, Any]]:
        """
        Generate formatted references section.

        Returns:
            List of formatted citations sorted by number
        """
        sorted_citations = sorted(
            self.citations.values(),
            key=lambda c: c.citation_number
        )

        references = []
        for citation in sorted_citations:
            formatted = self._format_reference(citation)
            references.append({
                "citation_number": citation.citation_number,
                "formatted": formatted,
                "credibility_score": citation.credibility_score,
                "source_type": citation.source_type,
                "url": citation.url,
                "title": citation.title,
                "page_numbers": citation.page_numbers
            })

        logger.info(f"Generated references section with {len(references)} citations")
        return references

    def _format_reference(self, citation: Citation) -> str:
        """
        Format a single reference entry.

        Uses different formats based on source type.
        Supports KB-typed source types: document:ckb, document:cokb.

        Args:
            citation: Citation object

        Returns:
            Formatted reference string
        """
        if citation.source_type == "web" or citation.source_type == "research":
            return self._format_web_reference(citation)
        elif citation.source_type == "document:ckb":
            return self._format_ckb_reference(citation)
        elif citation.source_type == "document:cokb":
            return self._format_cokb_reference(citation)
        elif citation.source_type == "document":
            return self._format_document_reference(citation)
        else:
            return self._format_generic_reference(citation)

    def _format_web_reference(self, citation: Citation) -> str:
        """Format reference for web source."""
        parts = []

        # Author (if available)
        if citation.author:
            parts.append(f"{citation.author}.")

        # Title
        parts.append(f'"{citation.title}"')

        # Date (if available)
        if citation.published_date:
            parts.append(f"({citation.published_date}).")

        # URL
        if citation.url:
            parts.append(f"Available at: {citation.url}")

        # Accessed date
        parts.append(f"[Accessed: {citation.accessed_date}]")

        return " ".join(parts)

    def _format_document_reference(self, citation: Citation) -> str:
        """Format reference for uploaded document (legacy, no KB type)."""
        parts = []

        # Title (filename)
        parts.append(f'"{citation.title}"')

        # Page numbers
        if citation.page_numbers:
            pages_str = self._format_page_numbers(citation.page_numbers)
            parts.append(f"pp. {pages_str}")

        # Note that it's an uploaded document
        parts.append("(Uploaded document)")

        return " ".join(parts) + "."

    def _format_ckb_reference(self, citation: Citation) -> str:
        """Format reference for Consulting Knowledge Base document."""
        parts = []

        parts.append("Source: Consulting KB")

        # Title (filename)
        parts.append(f'\u2014 "{citation.title}"')

        # Page numbers
        if citation.page_numbers:
            pages_str = self._format_page_numbers(citation.page_numbers)
            parts.append(f"pp. {pages_str}")

        return " ".join(parts) + "."

    def _format_cokb_reference(self, citation: Citation) -> str:
        """Format reference for Company Knowledge Base document."""
        parts = []

        parts.append("Source: Company KB")

        # Title (filename)
        parts.append(f'\u2014 "{citation.title}"')

        # Page numbers
        if citation.page_numbers:
            pages_str = self._format_page_numbers(citation.page_numbers)
            parts.append(f"pp. {pages_str}")

        parts.append("(Company-provided data)")

        return " ".join(parts) + "."

    def _format_generic_reference(self, citation: Citation) -> str:
        """Format reference for unknown source type."""
        if citation.author:
            return f'{citation.author}. "{citation.title}".'
        return f'"{citation.title}".'

    def _format_page_numbers(self, pages: List[int]) -> str:
        """
        Format page numbers intelligently.

        Examples:
        - [5] -> "5"
        - [5, 6, 7] -> "5-7"
        - [5, 7, 10] -> "5, 7, 10"
        - [5, 6, 7, 10, 11] -> "5-7, 10-11"

        Args:
            pages: List of page numbers

        Returns:
            Formatted page string
        """
        if not pages:
            return ""

        pages = sorted(set(pages))  # Remove duplicates and sort

        ranges = []
        start = pages[0]
        end = pages[0]

        for page in pages[1:]:
            if page == end + 1:
                # Consecutive, extend range
                end = page
            else:
                # Gap, finalize current range
                if start == end:
                    ranges.append(str(start))
                else:
                    ranges.append(f"{start}-{end}")
                start = end = page

        # Finalize last range
        if start == end:
            ranges.append(str(start))
        else:
            ranges.append(f"{start}-{end}")

        return ", ".join(ranges)

    def get_citation_by_number(self, citation_num: int) -> Optional[Citation]:
        """
        Get citation by its number.

        Args:
            citation_num: Citation number

        Returns:
            Citation object or None if not found
        """
        for citation in self.citations.values():
            if citation.citation_number == citation_num:
                return citation
        return None

    def get_all_citations(self) -> List[Citation]:
        """
        Get all citations sorted by number.

        Returns:
            List of Citation objects
        """
        return sorted(self.citations.values(), key=lambda c: c.citation_number)

    def get_citation_count(self) -> int:
        """
        Get total number of citations.

        Returns:
            Number of unique citations
        """
        return len(self.citations)

    def get_citations_by_section(self, section: str) -> List[Citation]:
        """
        Get all citations used in a specific section.

        Args:
            section: Section name

        Returns:
            List of citations
        """
        return [
            c for c in self.citations.values()
            if section in c.cited_in_sections
        ]

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get citation statistics.

        Returns:
            Statistics dictionary
        """
        citations = list(self.citations.values())

        return {
            "total_citations": len(citations),
            "by_type": {
                "document": sum(1 for c in citations if c.source_type == "document"),
                "document:ckb": sum(1 for c in citations if c.source_type == "document:ckb"),
                "document:cokb": sum(1 for c in citations if c.source_type == "document:cokb"),
                "web": sum(1 for c in citations if c.source_type == "web"),
                "research": sum(1 for c in citations if c.source_type == "research"),
            },
            "avg_credibility": (
                sum(c.credibility_score for c in citations) / len(citations)
                if citations else 0.0
            ),
            "high_credibility": sum(1 for c in citations if c.credibility_score >= 0.8),
            "medium_credibility": sum(
                1 for c in citations
                if 0.5 <= c.credibility_score < 0.8
            ),
            "low_credibility": sum(1 for c in citations if c.credibility_score < 0.5)
        }

    def clear(self):
        """Clear all citations (useful for new analysis)."""
        self.citations.clear()
        self.claim_citations.clear()
        self.next_citation_num = 1
        logger.info("Cleared all citations")
