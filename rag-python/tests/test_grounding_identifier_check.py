"""Unit test for post-answer code-identifier grounding check."""

from unittest.mock import MagicMock

from app.contracts.rag_ask import RagAskRequest
from app.contracts.rag_search import RagSearchResultItem
from app.rag.llm import LlmProvider, LlmResponse
from app.rag.service import GroundedRagService


class _FakeLlm(LlmProvider):
    def __init__(self, content: str):
        self._content = content

    def generate(self, system_prompt: str, user_prompt: str) -> LlmResponse:
        return LlmResponse(content=self._content, model="fake-llm")


def test_ungrounded_code_identifier_flags_apirouce_and_normalizes_parens():
    cand = RagSearchResultItem(
        chunk_id="c1",
        document_id="doc1",
        source_type="DOCS",
        title="Middleware",
        snippet="Use `APIRoute` and `get_openapi(` to customize OpenAPI [1].",
        source_url="docs://tutorial/middleware.md",
        score=0.03,
    )
    retriever = MagicMock()
    retriever.search.return_value = [cand]
    retriever.repository = None

    llm = _FakeLlm(
        "Use `APIRource`, `get_openapi()`, and `for example, using` in your app [1]."
    )
    service = GroundedRagService(
        retriever=retriever,
        llm_provider=llm,
        context_expansion_top_k=0,
        min_retrieval_score=0.015,
    )

    resp = service.ask(
        RagAskRequest(question="How to customize routes?", user_id="employee_42", group_ids=["group_engineering"])
    )

    assert resp.status == "ANSWERED"
    assert service.last_ungrounded_code_identifiers == ["APIRource"]


def test_greeting_returns_conversational_reply_without_calling_llm():
    retriever = MagicMock()
    llm = MagicMock()
    service = GroundedRagService(
        retriever=retriever,
        llm_provider=llm,
        context_expansion_top_k=0,
    )

    resp = service.ask(
        RagAskRequest(question="Hi!", user_id="exec_01", group_ids=["group_executives"])
    )

    assert resp.status == "ANSWERED"
    assert "cite every source" in resp.answer
    retriever.search.assert_not_called()
    llm.generate.assert_not_called()
