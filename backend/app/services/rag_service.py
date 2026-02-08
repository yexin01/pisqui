"""
RAG Service - Vector database operations and semantic search.

Responsibilities:
- Embed and store document chunks in Qdrant
- Semantic search over document corpus
- Context retrieval for agents
- Citation tracking with page numbers
"""

import re
import os
from typing import List, Dict, Any, Optional
import logging

# Vector database (optional — only if ENABLE_RAG=true)
try:
    from qdrant_client import AsyncQdrantClient
    from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
    HAS_QDRANT = True
except ImportError:
    HAS_QDRANT = False

# OpenAI for embeddings
import openai

# Text processing
try:
    import nltk
    from nltk.tokenize import sent_tokenize as _sent_tokenize

    # Ensure NLTK data directory is writable (critical for Vercel / Lambda)
    _nltk_data = os.environ.get("NLTK_DATA", "")
    if _nltk_data:
        nltk.data.path.insert(0, _nltk_data)
        os.makedirs(_nltk_data, exist_ok=True)

    # Download punkt tokenizer if missing
    try:
        nltk.data.find("tokenizers/punkt_tab")
    except LookupError:
        try:
            nltk.download("punkt_tab", quiet=True)
        except Exception:
            pass
    # Fallback to legacy punkt
    try:
        nltk.data.find("tokenizers/punkt")
    except LookupError:
        try:
            nltk.download("punkt", quiet=True)
        except Exception:
            pass

    HAS_NLTK = True
except Exception:
    HAS_NLTK = False
    logging.warning("NLTK not available — falling back to simple sentence splitting.")

try:
    import tiktoken
except ImportError:
    tiktoken = None

from app.config import settings
from app.services.pdf_processor import PageContent

logger = logging.getLogger(__name__)


class RAGService:
    """
    Retrieval-Augmented Generation service.

    Manages vector database operations and semantic search for document analysis.
    """

    def __init__(self):
        """
        Initialize RAG service with Qdrant client and OpenAI.

        Requires qdrant-client package. Raises RuntimeError if not installed.
        """
        if not HAS_QDRANT:
            raise RuntimeError(
                "qdrant-client is not installed. Install it with: "
                "pip install qdrant-client  (only needed if ENABLE_RAG=true)"
            )

        # Support Qdrant Cloud or local
        if hasattr(settings, 'QDRANT_CLOUD_URL') and settings.QDRANT_CLOUD_URL:
            # Use Qdrant Cloud (production)
            self.client = AsyncQdrantClient(
                url=settings.QDRANT_CLOUD_URL,
                api_key=settings.QDRANT_API_KEY,
                timeout=30,
                https=True
            )
            logger.info("Using Qdrant Cloud")
        else:
            # Use local Qdrant (development)
            self.client = AsyncQdrantClient(
                host=settings.QDRANT_HOST,
                port=settings.QDRANT_PORT,
                api_key=settings.QDRANT_API_KEY if settings.QDRANT_API_KEY else None
            )
            logger.info(f"Using local Qdrant at {settings.QDRANT_HOST}:{settings.QDRANT_PORT}")

        self.openai_client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        self.collection_name = settings.QDRANT_COLLECTION_NAME
        self.embedding_model = settings.EMBEDDING_MODEL
        self.embedding_dim = settings.EMBEDDING_DIMENSION

        # Token encoder for chunking
        if tiktoken is not None:
            try:
                self.encoder = tiktoken.encoding_for_model("gpt-4")
            except KeyError:
                self.encoder = tiktoken.get_encoding("cl100k_base")
        else:
            self.encoder = None

    async def initialize_collection(self):
        """
        Create vector collection if it doesn't exist.

        Creates collection with cosine distance metric.
        """
        try:
            collections = await self.client.get_collections()
            collection_names = [c.name for c in collections.collections]

            if self.collection_name not in collection_names:
                await self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.embedding_dim,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created Qdrant collection: {self.collection_name}")
            else:
                logger.info(f"Qdrant collection already exists: {self.collection_name}")

        except Exception as e:
            logger.error(f"Error initializing Qdrant collection: {e}")
            raise

    async def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for text using OpenAI.

        Args:
            text: Text to embed

        Returns:
            Embedding vector (1536-dimensional for text-embedding-3-small)
        """
        try:
            response = await self.openai_client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding

        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise

    def _count_tokens(self, text: str) -> int:
        """
        Count tokens in text.

        Args:
            text: Text to count

        Returns:
            Token count
        """
        if self.encoder is not None:
            return len(self.encoder.encode(text))
        # Fallback: approximate 1 token ≈ 4 chars
        return len(text) // 4

    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences using NLTK.

        Args:
            text: Text to split

        Returns:
            List of sentences
        """
        try:
            if HAS_NLTK:
                return _sent_tokenize(text)
            # Simple fallback when NLTK is unavailable
            return [s.strip() + '.' for s in text.split('.') if s.strip()]
        except Exception as e:
            logger.warning(f"Error in sentence tokenization: {e}")
            # Fallback to simple split
            return [s.strip() + '.' for s in text.split('.') if s.strip()]

    async def chunk_document(
        self,
        text: str,
        pages: List[PageContent],
        chunk_size: int = None,
        overlap: int = None
    ) -> List[Dict[str, Any]]:
        """
        Chunk document with semantic boundaries and overlap.

        Strategy:
        - Split into sentences
        - Accumulate sentences until chunk_size reached
        - Add overlap from previous chunk
        - Track page numbers for citations

        Args:
            text: Full document text
            pages: List of PageContent for page tracking
            chunk_size: Target chunk size in tokens (default from settings)
            overlap: Overlap size in tokens (default from settings)

        Returns:
            List of chunks with metadata
        """
        chunk_size = chunk_size or settings.CHUNK_SIZE
        overlap = overlap or settings.CHUNK_OVERLAP

        # Create page-to-text mapping
        page_texts = {p.page_num: p.text for p in pages}

        # Split into sentences
        sentences = self._split_into_sentences(text)

        # Track which sentence belongs to which page
        sentence_pages = []
        char_position = 0
        for sentence in sentences:
            # Find which page this sentence is on
            sentence_start = text.find(sentence, char_position)
            if sentence_start == -1:
                sentence_start = char_position

            # Determine page number
            current_page = 1
            cumulative_chars = 0
            for page_num in sorted(page_texts.keys()):
                page_text = page_texts[page_num]
                if cumulative_chars + len(page_text) > sentence_start:
                    current_page = page_num
                    break
                cumulative_chars += len(page_text)

            sentence_pages.append(current_page)
            char_position = sentence_start + len(sentence)

        # Create chunks
        chunks = []
        current_chunk_text = ""
        current_chunk_pages = set()
        overlap_text = ""

        for sentence, page_num in zip(sentences, sentence_pages):
            # Add sentence to current chunk
            test_text = current_chunk_text + " " + sentence if current_chunk_text else sentence
            token_count = self._count_tokens(test_text)

            if token_count < chunk_size:
                current_chunk_text = test_text
                current_chunk_pages.add(page_num)
            else:
                # Finalize current chunk
                if current_chunk_text:
                    chunks.append({
                        "text": current_chunk_text.strip(),
                        "pages": sorted(list(current_chunk_pages)),
                        "tokens": self._count_tokens(current_chunk_text),
                        "chunk_id": len(chunks)
                    })

                    # Calculate overlap
                    overlap_sentences = []
                    overlap_tokens = 0
                    for s in reversed(current_chunk_text.split('.')):
                        s = s.strip()
                        if s:
                            s_tokens = self._count_tokens(s)
                            if overlap_tokens + s_tokens <= overlap:
                                overlap_sentences.insert(0, s)
                                overlap_tokens += s_tokens
                            else:
                                break
                    overlap_text = '. '.join(overlap_sentences) + '.' if overlap_sentences else ""

                # Start new chunk with overlap
                current_chunk_text = (overlap_text + " " + sentence).strip() if overlap_text else sentence
                current_chunk_pages = {page_num}

        # Add final chunk
        if current_chunk_text:
            chunks.append({
                "text": current_chunk_text.strip(),
                "pages": sorted(list(current_chunk_pages)),
                "tokens": self._count_tokens(current_chunk_text),
                "chunk_id": len(chunks)
            })

        logger.info(f"Created {len(chunks)} chunks with avg {sum(c['tokens'] for c in chunks) / len(chunks):.1f} tokens")

        return chunks

    async def ingest_document(
        self,
        document_id: str,
        text: str,
        pages: List[PageContent],
        metadata: Dict[str, Any]
    ) -> int:
        """
        Ingest document into vector database.

        Args:
            document_id: Unique document identifier
            text: Full document text
            pages: List of PageContent objects
            metadata: Document metadata (filename, company, industry, etc.)

        Returns:
            Number of chunks ingested
        """
        logger.info(f"Ingesting document {document_id}")

        # Ensure collection exists
        await self.initialize_collection()

        # Chunk document
        chunks = await self.chunk_document(text, pages)

        # Embed and store each chunk
        points = []
        for chunk in chunks:
            try:
                # Generate embedding
                embedding = await self.embed_text(chunk["text"])

                # Create point with metadata
                point = PointStruct(
                    id=f"{document_id}_{chunk['chunk_id']}",
                    vector=embedding,
                    payload={
                        "document_id": document_id,
                        "chunk_id": chunk["chunk_id"],
                        "text": chunk["text"],
                        "pages": chunk["pages"],
                        "tokens": chunk["tokens"],
                        **metadata  # Include all metadata
                    }
                )
                points.append(point)

            except Exception as e:
                logger.error(f"Error processing chunk {chunk['chunk_id']}: {e}")
                continue

        # Upsert to Qdrant in batches (to avoid timeout)
        batch_size = 10
        for i in range(0, len(points), batch_size):
            batch = points[i:i + batch_size]
            try:
                await self.client.upsert(
                    collection_name=self.collection_name,
                    points=batch
                )
            except Exception as e:
                logger.error(f"Error upserting batch {i // batch_size}: {e}")

        logger.info(f"Ingested {len(points)} chunks for document {document_id}")
        return len(points)

    async def retrieve_relevant_context(
        self,
        query: str,
        top_k: int = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve most relevant document chunks for query.

        Args:
            query: Search query
            top_k: Number of results to return (default from settings)
            filters: Optional filters (e.g., {"document_id": "123"})

        Returns:
            List of chunks with text, metadata, and relevance score
        """
        top_k = top_k or settings.RAG_TOP_K

        try:
            # Generate query embedding
            query_vector = await self.embed_text(query)

            # Build filter if provided
            query_filter = None
            if filters:
                conditions = []
                for key, value in filters.items():
                    conditions.append(
                        FieldCondition(
                            key=key,
                            match=MatchValue(value=value)
                        )
                    )
                query_filter = Filter(must=conditions)

            # Search vector database
            search_result = await self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=top_k,
                query_filter=query_filter
            )

            # Format results
            results = []
            for hit in search_result:
                results.append({
                    "text": hit.payload["text"],
                    "document_id": hit.payload["document_id"],
                    "chunk_id": hit.payload["chunk_id"],
                    "pages": hit.payload.get("pages", []),
                    "score": hit.score,
                    "metadata": {
                        k: v for k, v in hit.payload.items()
                        if k not in ["text", "document_id", "chunk_id", "pages", "tokens"]
                    }
                })

            logger.info(f"Retrieved {len(results)} relevant chunks for query")
            return results

        except Exception as e:
            logger.error(f"Error retrieving context: {e}")
            return []

    async def delete_document(self, document_id: str):
        """
        Remove all chunks for a document from vector database.

        Args:
            document_id: Document ID to delete
        """
        try:
            # Delete all points with this document_id
            await self.client.delete(
                collection_name=self.collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=document_id)
                        )
                    ]
                )
            )
            logger.info(f"Deleted document {document_id} from vector database")

        except Exception as e:
            logger.error(f"Error deleting document: {e}")
            raise

    async def get_collection_info(self) -> Dict[str, Any]:
        """
        Get information about the vector collection.

        Returns:
            Collection statistics
        """
        try:
            collection_info = await self.client.get_collection(self.collection_name)
            return {
                "name": collection_info.name,
                "vectors_count": collection_info.vectors_count,
                "points_count": collection_info.points_count,
                "status": collection_info.status
            }
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            return {}
