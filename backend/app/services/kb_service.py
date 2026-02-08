"""
Knowledge Base Service - Unified access layer for dual knowledge bases.

Wraps the existing RAGService to provide:
- Separate CKB (Consulting KB) and CoKB (Company KB) Qdrant collections
- Audit logging of all KB access by agents
- Ingestion pipelines for both KB types
- Per-analysis CoKB collection lifecycle management

All agent KB access MUST go through this service — never directly to Qdrant.
"""

import hashlib
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

try:
    from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
    HAS_QDRANT = True
except ImportError:
    HAS_QDRANT = False
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import KBAccessLog, ConsultingDocument, CompanyDocument
from app.services.rag_service import RAGService
from app.services.pdf_processor import PageContent

logger = logging.getLogger(__name__)


class ChunkResult:
    """A single chunk returned from a KB query."""

    def __init__(
        self,
        text: str,
        document_id: str,
        chunk_id: int,
        pages: List[int],
        score: float,
        kb_type: str,
        source_filename: str = "",
        data_type: str = "pdf",
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.text = text
        self.document_id = document_id
        self.chunk_id = chunk_id
        self.pages = pages
        self.score = score
        self.kb_type = kb_type
        self.source_filename = source_filename
        self.data_type = data_type
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "document_id": self.document_id,
            "chunk_id": self.chunk_id,
            "pages": self.pages,
            "score": self.score,
            "kb_type": self.kb_type,
            "source_filename": self.source_filename,
            "data_type": self.data_type,
            "metadata": self.metadata,
        }


class KBQueryResult:
    """Combined result from querying both KBs."""

    def __init__(
        self,
        ckb_results: List[ChunkResult],
        cokb_results: List[ChunkResult],
    ):
        self.ckb_results = ckb_results
        self.cokb_results = cokb_results

    @property
    def all_results(self) -> List[ChunkResult]:
        return self.ckb_results + self.cokb_results

    @property
    def total_count(self) -> int:
        return len(self.ckb_results) + len(self.cokb_results)


class KnowledgeBaseService:
    """
    Unified access layer for dual knowledge bases (CKB + CoKB).

    All agent KB access goes through this service. Every query is logged
    to kb_access_log for audit and traceability.
    """

    def __init__(self):
        self._rag = RAGService()
        self._ckb_collection = settings.CKB_COLLECTION_NAME
        self._cokb_prefix = settings.COKB_COLLECTION_PREFIX

    # ------------------------------------------------------------------
    # Collection management
    # ------------------------------------------------------------------

    def _cokb_collection_name(self, analysis_id: str) -> str:
        """Return the Qdrant collection name for a specific analysis."""
        return f"{self._cokb_prefix}{analysis_id}"

    async def initialize_ckb_collection(self) -> None:
        """Create the CKB Qdrant collection if it doesn't exist."""
        await self._ensure_collection(self._ckb_collection)

    async def initialize_cokb_collection(self, analysis_id: str) -> None:
        """Create a per-analysis CoKB Qdrant collection."""
        collection_name = self._cokb_collection_name(analysis_id)
        await self._ensure_collection(collection_name)

    async def delete_cokb_collection(self, analysis_id: str) -> None:
        """Delete the per-analysis CoKB collection (lifecycle cleanup)."""
        collection_name = self._cokb_collection_name(analysis_id)
        try:
            await self._rag.client.delete_collection(collection_name)
            logger.info(f"Deleted CoKB collection: {collection_name}")
        except Exception as e:
            logger.error(f"Error deleting CoKB collection {collection_name}: {e}")

    async def _ensure_collection(self, collection_name: str) -> None:
        """Create a Qdrant collection if it doesn't already exist."""
        try:
            collections = await self._rag.client.get_collections()
            existing = [c.name for c in collections.collections]
            if collection_name not in existing:
                await self._rag.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(
                        size=self._rag.embedding_dim,
                        distance=Distance.COSINE,
                    ),
                )
                logger.info(f"Created Qdrant collection: {collection_name}")
        except Exception as e:
            logger.error(f"Error ensuring collection {collection_name}: {e}")
            raise

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------

    async def ingest_consulting_document(
        self,
        document_id: str,
        text: str,
        pages: List[PageContent],
        metadata: Dict[str, Any],
    ) -> int:
        """
        Ingest a consulting document into the CKB Qdrant collection.

        Returns the number of chunks ingested.
        """
        await self.initialize_ckb_collection()
        chunks = await self._rag.chunk_document(text, pages)
        return await self._upsert_chunks(
            collection_name=self._ckb_collection,
            document_id=document_id,
            chunks=chunks,
            kb_type="ckb",
            metadata=metadata,
        )

    async def ingest_company_document(
        self,
        analysis_id: str,
        document_id: str,
        text: str,
        pages: List[PageContent],
        metadata: Dict[str, Any],
    ) -> int:
        """
        Ingest a company document into the per-analysis CoKB collection.

        Returns the number of chunks ingested.
        """
        collection_name = self._cokb_collection_name(analysis_id)
        await self.initialize_cokb_collection(analysis_id)
        chunks = await self._rag.chunk_document(text, pages)
        return await self._upsert_chunks(
            collection_name=collection_name,
            document_id=document_id,
            chunks=chunks,
            kb_type="cokb",
            metadata=metadata,
        )

    async def ingest_kpi_sentences(
        self,
        analysis_id: str,
        document_id: str,
        sentences: List[str],
        metadata: Dict[str, Any],
    ) -> int:
        """
        Ingest KPI natural-language sentences into the CoKB collection.

        Each sentence is embedded as a single chunk (no splitting needed).
        """
        collection_name = self._cokb_collection_name(analysis_id)
        await self.initialize_cokb_collection(analysis_id)

        chunks = [
            {
                "text": sentence,
                "pages": [],
                "tokens": self._rag._count_tokens(sentence),
                "chunk_id": i,
            }
            for i, sentence in enumerate(sentences)
        ]

        return await self._upsert_chunks(
            collection_name=collection_name,
            document_id=document_id,
            chunks=chunks,
            kb_type="cokb",
            metadata={**metadata, "data_type": "kpi"},
        )

    async def _upsert_chunks(
        self,
        collection_name: str,
        document_id: str,
        chunks: List[Dict[str, Any]],
        kb_type: str,
        metadata: Dict[str, Any],
    ) -> int:
        """Embed and upsert chunks to the specified Qdrant collection."""
        points = []
        for chunk in chunks:
            try:
                embedding = await self._rag.embed_text(chunk["text"])
                point = PointStruct(
                    id=f"{document_id}_{chunk['chunk_id']}",
                    vector=embedding,
                    payload={
                        "document_id": document_id,
                        "chunk_id": chunk["chunk_id"],
                        "text": chunk["text"],
                        "pages": chunk.get("pages", []),
                        "tokens": chunk.get("tokens", 0),
                        "kb_type": kb_type,
                        "source_filename": metadata.get("filename", ""),
                        "data_type": metadata.get("data_type", "pdf"),
                        **{k: v for k, v in metadata.items() if k not in ("filename", "data_type")},
                    },
                )
                points.append(point)
            except Exception as e:
                logger.error(f"Error processing chunk {chunk['chunk_id']}: {e}")
                continue

        batch_size = 10
        for i in range(0, len(points), batch_size):
            batch = points[i : i + batch_size]
            try:
                await self._rag.client.upsert(
                    collection_name=collection_name,
                    points=batch,
                )
            except Exception as e:
                logger.error(f"Error upserting batch {i // batch_size}: {e}")

        logger.info(f"Ingested {len(points)} chunks into {collection_name}")
        return len(points)

    # ------------------------------------------------------------------
    # Querying
    # ------------------------------------------------------------------

    async def query_consulting_kb(
        self,
        query: str,
        agent_name: str,
        analysis_id: str,
        top_k: int = None,
        db: Optional[AsyncSession] = None,
    ) -> List[ChunkResult]:
        """
        Query the Consulting Knowledge Base.

        Logs access to kb_access_log if a db session is provided.
        """
        top_k = top_k or settings.RAG_TOP_K
        results = await self._search_collection(
            collection_name=self._ckb_collection,
            query=query,
            top_k=top_k,
            kb_type="ckb",
        )

        if db:
            await self._log_access(
                db=db,
                analysis_id=analysis_id,
                agent_name=agent_name,
                kb_type="ckb",
                query_text=query,
                results=results,
            )

        return results

    async def query_company_kb(
        self,
        query: str,
        agent_name: str,
        analysis_id: str,
        top_k: int = None,
        db: Optional[AsyncSession] = None,
    ) -> List[ChunkResult]:
        """
        Query the Company Knowledge Base for a specific analysis.

        CoKB is scoped by analysis_id — agents cannot access another analysis's data.
        Logs access to kb_access_log if a db session is provided.
        """
        top_k = top_k or settings.RAG_TOP_K
        collection_name = self._cokb_collection_name(analysis_id)
        results = await self._search_collection(
            collection_name=collection_name,
            query=query,
            top_k=top_k,
            kb_type="cokb",
        )

        if db:
            await self._log_access(
                db=db,
                analysis_id=analysis_id,
                agent_name=agent_name,
                kb_type="cokb",
                query_text=query,
                results=results,
            )

        return results

    async def query_both(
        self,
        query: str,
        agent_name: str,
        analysis_id: str,
        top_k: int = None,
        db: Optional[AsyncSession] = None,
    ) -> KBQueryResult:
        """
        Query both CKB and CoKB. Results are returned in separate lists,
        never merged into a single undifferentiated context.
        """
        top_k = top_k or settings.RAG_TOP_K

        ckb_results = await self.query_consulting_kb(
            query=query,
            agent_name=agent_name,
            analysis_id=analysis_id,
            top_k=top_k,
            db=db,
        )
        cokb_results = await self.query_company_kb(
            query=query,
            agent_name=agent_name,
            analysis_id=analysis_id,
            top_k=top_k,
            db=db,
        )

        return KBQueryResult(ckb_results=ckb_results, cokb_results=cokb_results)

    async def _search_collection(
        self,
        collection_name: str,
        query: str,
        top_k: int,
        kb_type: str,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[ChunkResult]:
        """Search a specific Qdrant collection and return typed results."""
        try:
            query_vector = await self._rag.embed_text(query)

            query_filter = None
            if filters:
                conditions = [
                    FieldCondition(key=k, match=MatchValue(value=v))
                    for k, v in filters.items()
                ]
                query_filter = Filter(must=conditions)

            search_result = await self._rag.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=top_k,
                query_filter=query_filter,
            )

            results = []
            for hit in search_result:
                results.append(
                    ChunkResult(
                        text=hit.payload.get("text", ""),
                        document_id=hit.payload.get("document_id", ""),
                        chunk_id=hit.payload.get("chunk_id", 0),
                        pages=hit.payload.get("pages", []),
                        score=hit.score,
                        kb_type=kb_type,
                        source_filename=hit.payload.get("source_filename", ""),
                        data_type=hit.payload.get("data_type", "pdf"),
                        metadata={
                            k: v
                            for k, v in hit.payload.items()
                            if k not in ("text", "document_id", "chunk_id", "pages", "tokens", "kb_type", "source_filename", "data_type")
                        },
                    )
                )

            logger.info(f"Retrieved {len(results)} chunks from {collection_name}")
            return results

        except Exception as e:
            logger.error(f"Error searching {collection_name}: {e}")
            return []

    # ------------------------------------------------------------------
    # Access logging
    # ------------------------------------------------------------------

    async def _log_access(
        self,
        db: AsyncSession,
        analysis_id: str,
        agent_name: str,
        kb_type: str,
        query_text: str,
        results: List[ChunkResult],
    ) -> None:
        """Write an entry to kb_access_log for audit."""
        try:
            log_entry = KBAccessLog(
                analysis_id=analysis_id,
                agent_name=agent_name,
                kb_type=kb_type,
                query_text=query_text,
                chunk_ids=[r.chunk_id for r in results],
                result_count=len(results),
                document_id=results[0].document_id if results else None,
            )
            db.add(log_entry)
            await db.flush()
        except Exception as e:
            logger.error(f"Error logging KB access: {e}")

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def compute_content_hash(content: bytes) -> str:
        """Compute SHA-256 hash of file content for dedup."""
        return hashlib.sha256(content).hexdigest()
