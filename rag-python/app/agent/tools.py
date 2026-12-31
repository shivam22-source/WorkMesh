"""Read-only agent tools with strict SQL ACL middleware and caller identity propagation.

Invariants:
- All tools are strictly READ-ONLY.
- Every tool call passes through SqlAclMiddleware bound to the authenticated caller's identity.
- Caller identity (user_id and group_ids) cannot be overridden by tool arguments.
- ACL filtering is enforced at the database/repository boundary for every tool.
- Unauthorized entities, documents, or threads return empty/denied results without leaking metadata.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from app.indexing.repository import KnowledgeRepository
from app.retrieval.hybrid import HybridRetriever
from app.security.acl import SqlAclMiddleware

logger = logging.getLogger(__name__)

ALLOWED_SEARCH_MODES = ("lexical", "vector", "hybrid")


class AgentTools:
    """Read-only toolset gated by SqlAclMiddleware bound to an authenticated caller."""

    def __init__(
        self,
        retriever: HybridRetriever,
        repository: KnowledgeRepository,
        user_id: str,
        group_ids: List[str],
        acl_middleware: Optional[SqlAclMiddleware] = None,
    ):
        self.retriever = retriever
        self.repository = repository
        self.acl_middleware = acl_middleware or SqlAclMiddleware(
            user_id=user_id,
            group_ids=group_ids,
        )
        self.user_id = self.acl_middleware.user_id
        self.group_ids = list(self.acl_middleware.group_ids)

    def rag_search(
        self,
        query: str,
        mode: str = "hybrid",
        limit: int = 5,
        source_types: Optional[List[str]] = None,
        **extra_kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """Search enterprise knowledge via SQL ACL middleware using lexical, vector, or hybrid mode."""
        clean_mode = (mode or "hybrid").strip().lower()
        if clean_mode not in ALLOWED_SEARCH_MODES:
            raise ValueError(
                f"Unsupported search mode '{mode}'. Expected one of {ALLOWED_SEARCH_MODES}."
            )
        clean_limit = min(max(1, limit), 20)

        def _run_search(
            *,
            user_id: str,
            group_ids: List[str],
        ) -> List[Any]:
            if clean_mode == "lexical":
                return self.retriever.lexical_retriever.search(
                    query=query,
                    limit=clean_limit,
                    source_types=source_types,
                    user_id=user_id,
                    group_ids=group_ids,
                )
            if clean_mode == "vector":
                return self.retriever.vector_retriever.search(
                    query=query,
                    limit=clean_limit,
                    source_types=source_types,
                    user_id=user_id,
                    group_ids=group_ids,
                )
            return self.retriever.search(
                query=query,
                limit=clean_limit,
                source_types=source_types,
                user_id=user_id,
                group_ids=group_ids,
            )

        candidates = self.acl_middleware.execute("rag_search", _run_search, **extra_kwargs)
        return [
            {
                "chunk_id": c.chunk_id,
                "document_id": c.document_id,
                "source_type": c.source_type,
                "title": c.title,
                "snippet": c.snippet,
                "url": c.source_url,
                "score": round(c.score, 4),
                "search_mode": clean_mode,
            }
            for c in candidates
        ]

    def search(
        self,
        query: str,
        limit: int = 5,
        source_types: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Backwards-compatible alias for hybrid rag_search."""
        return self.rag_search(
            query=query,
            mode="hybrid",
            limit=limit,
            source_types=source_types,
        )

    def get_document(self, document_id: str, **extra_kwargs: Any) -> Dict[str, Any]:
        """Retrieve a document by ID with SQL ACL middleware enforcement."""
        clean_id = (document_id or "").strip()
        if not clean_id:
            return {"found": False, "error": "document_id cannot be blank"}

        def _fetch_doc(*, user_id: str, group_ids: List[str]) -> Any:
            return self.repository.get_document(
                document_id=clean_id,
                user_id=user_id,
                group_ids=group_ids,
            )

        doc = self.acl_middleware.execute("get_document", _fetch_doc, **extra_kwargs)
        if not doc:
            return {"found": False, "error": "Document not found or access denied"}

        return {
            "found": True,
            "id": doc.id,
            "source_record_id": doc.source_record_id,
            "source_type": doc.source_type,
            "title": doc.title,
            "content": doc.content,
            "author": doc.author,
            "url": doc.url,
            "metadata": doc.metadata,
        }

    def get_related(
        self,
        entity_id: str,
        relationship_type: Optional[str] = None,
        **extra_kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """Retrieve related entities and relationships with SQL ACL middleware projection."""
        clean_id = (entity_id or "").strip()
        if not clean_id:
            return []

        def _fetch_related(*, user_id: str, group_ids: List[str]) -> List[Any]:
            return self.repository.get_relationships_for_entity(
                entity_id=clean_id,
                relationship_type=relationship_type,
                user_id=user_id,
                group_ids=group_ids,
            )

        rel_tuples = self.acl_middleware.execute("get_related", _fetch_related, **extra_kwargs)

        return [
            {
                "relationship_type": rel.relationship_type,
                "source_entity_id": rel.source_entity_id,
                "target_entity_id": ent.id,
                "target_entity_type": ent.entity_type,
                "metadata": ent.metadata,
            }
            for rel, ent in rel_tuples
        ]

    def get_thread(
        self,
        channel_id: str,
        thread_ts: str,
        **extra_kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """Retrieve Slack thread messages with SQL ACL middleware enforcement."""
        clean_channel = (channel_id or "").strip()
        clean_ts = (thread_ts or "").strip()
        if not clean_channel or not clean_ts:
            return []

        def _fetch_thread(*, user_id: str, group_ids: List[str]) -> List[Any]:
            return self.repository.get_thread(
                channel_id=clean_channel,
                thread_ts=clean_ts,
                user_id=user_id,
                group_ids=group_ids,
            )

        chunks = self.acl_middleware.execute("get_thread", _fetch_thread, **extra_kwargs)

        return [
            {
                "chunk_id": c.id,
                "document_id": c.document_id,
                "chunk_index": c.chunk_index,
                "content": c.content,
                "metadata": c.metadata,
            }
            for c in chunks
        ]
