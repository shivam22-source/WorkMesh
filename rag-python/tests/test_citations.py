"""Unit tests for CitationExtractor: extraction, deduplication, and out-of-bounds safety."""

from app.rag.citations import CitationExtractor
from app.rag.evidence import EvidenceContext, EvidenceItem


def test_citation_extractor_resolves_bracketed_markers():
    """Extracts [1] and [2] and maps to CitationItem records with exact URL and metadata."""
    extractor = CitationExtractor()
    item1 = EvidenceItem(index=1, chunk_id="c1", document_id="d1", source_type="GITHUB", title="PR 101", source_url="https://github.com/101", content="Snippet 1", score=0.03)
    item2 = EvidenceItem(index=2, chunk_id="c2", document_id="d2", source_type="SLACK", title="Thread C01", source_url="https://slack.com/C01", content="Snippet 2", score=0.02)
    context = EvidenceContext(items=[item1, item2], formatted_context="")

    answer = "According to PR 101 [1], changes were verified. Discussion in Slack confirmed [2]."
    citations = extractor.extract_citations(answer, context)

    assert len(citations) == 2
    assert citations[0].source_type == "GITHUB"
    assert citations[0].title == "PR 101"
    assert citations[0].url == "https://github.com/101"
    assert citations[0].snippet == "Snippet 1"

    assert citations[1].source_type == "SLACK"
    assert citations[1].title == "Thread C01"
    assert citations[1].url == "https://slack.com/C01"
    assert citations[1].snippet == "Snippet 2"


def test_citation_extractor_deduplicates_repeated_markers_in_order_of_first_appearance():
    """Repeated occurrences of [1] produce a single CitationItem preserved at first appearance."""
    extractor = CitationExtractor()
    item1 = EvidenceItem(index=1, chunk_id="c1", document_id="d1", source_type="GITHUB", title="PR 101", source_url="https://github.com/101", content="Snippet 1", score=0.03)
    item2 = EvidenceItem(index=2, chunk_id="c2", document_id="d2", source_type="SLACK", title="Thread C01", source_url="https://slack.com/C01", content="Snippet 2", score=0.02)
    context = EvidenceContext(items=[item1, item2], formatted_context="")

    answer = "PR 101 stated this [1], then PR 101 confirmed that [1], and Slack agreed [2], with PR 101 again [1]."
    citations = extractor.extract_citations(answer, context)

    assert len(citations) == 2
    assert [c.title for c in citations] == ["PR 101", "Thread C01"]


def test_citation_extractor_safely_ignores_out_of_bounds_and_hallucinated_markers():
    """Markers referencing indices outside the supplied context (e.g. [99]) are safely dropped."""
    extractor = CitationExtractor()
    item1 = EvidenceItem(index=1, chunk_id="c1", document_id="d1", source_type="GITHUB", title="PR 101", source_url="https://github.com/101", content="Snippet 1", score=0.03)
    context = EvidenceContext(items=[item1], formatted_context="")

    answer = "Claim from PR [1], but also claim from [99] and [0]."
    citations = extractor.extract_citations(answer, context)

    assert len(citations) == 1
    assert citations[0].title == "PR 101"


def test_citation_extractor_rewrites_and_drops_dangling_markers():
    """Rewrites out-of-order markers to 1..N and strips out-of-bounds [4] cleanly."""
    extractor = CitationExtractor()
    items = [
        EvidenceItem(index=1, chunk_id="c1", document_id="d1", source_type="DOCS", title="Doc 1", source_url="docs://1", content="S1", score=0.9),
        EvidenceItem(index=2, chunk_id="c2", document_id="d2", source_type="DOCS", title="Doc 2", source_url="docs://2", content="S2", score=0.8),
        EvidenceItem(index=3, chunk_id="c3", document_id="d3", source_type="DOCS", title="Doc 3", source_url="docs://3", content="S3", score=0.7),
    ]
    context = EvidenceContext(items=items, formatted_context="")

    raw = "Install multipart for form data [4]. Use UploadFile [3] and File [1, 4]."
    rewritten, citations = extractor.extract_citations_and_rewrite(raw, context)

    assert [c.title for c in citations] == ["Doc 3", "Doc 1"]
    assert rewritten == "Install multipart for form data. Use UploadFile [1] and File [2]."


def test_citation_extractor_from_numeric_ids_rewrites_inline_markers():
    """Supports LLM returning 1-based evidence index strings in cited_chunk_ids."""
    extractor = CitationExtractor()
    items = [
        EvidenceItem(index=1, chunk_id="c1", document_id="d1", source_type="EMAIL", title="Email 1", source_url="mail://1", content="S1", score=0.9),
        EvidenceItem(index=2, chunk_id="c2", document_id="d2", source_type="SLACK", title="Slack 2", source_url="slack://2", content="S2", score=0.8),
        EvidenceItem(index=3, chunk_id="c3", document_id="d3", source_type="GITHUB", title="PR 3", source_url="gh://3", content="S3", score=0.7),
    ]
    context = EvidenceContext(items=items, formatted_context="")

    raw = "PR fixed it [3] after security approval [1] and extra note [4]."
    rewritten, citations = extractor.extract_citations_from_ids_and_rewrite(raw, ["3", "1"], context)

    assert [c.title for c in citations] == ["PR 3", "Email 1"]
    assert rewritten == "PR fixed it [1] after security approval [2] and extra note."
