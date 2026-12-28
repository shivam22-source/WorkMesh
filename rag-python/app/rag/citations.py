"""Citation extractor and metadata mapper parsing answer text against EvidenceContext."""

import re
from typing import Dict, List, Optional, Set, Tuple

from app.contracts.rag_ask import CitationItem
from app.rag.evidence import EvidenceContext, EvidenceItem

_MARKER_GROUP_RE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
_SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([.,;:!?])")
_DOUBLE_SPACE_RE = re.compile(r"[ \t]{2,}")


class CitationExtractor:
    """Extracts inline citation markers [i] from answer text and maps to CitationItem records."""

    CITATION_PATTERN = re.compile(r"\[(\d+)\]")

    def extract_citations(
        self,
        answer_text: str,
        context: EvidenceContext,
    ) -> List[CitationItem]:
        """Parse all [i] markers and resolve to deduplicated CitationItem records.

        Invariants:
        - Resolves 1-based index i strictly against context.items.
        - Drops out-of-bounds indices (e.g. [99]) safely without error.
        - Preserves order of first appearance in the answer text.
        - Deduplicates repeated references to the same evidence index.
        """
        citations, _ = self._extract_with_map(answer_text, context)
        return citations

    def extract_citations_and_rewrite(
        self,
        answer_text: str,
        context: EvidenceContext,
    ) -> Tuple[str, List[CitationItem]]:
        """Extract citations and rewrite inline [i] markers to match 1..N final citation order.

        Drops out-of-bounds markers cleanly and removes orphan spaces before punctuation
        (e.g. ``"form data [4]."`` -> ``"form data."``).
        """
        citations, idx_remap = self._extract_with_map(answer_text, context)
        rewritten = self._rewrite_inline_markers(answer_text, idx_remap)
        return rewritten, citations

    def extract_citations_from_ids(
        self,
        chunk_ids: List[str],
        context: EvidenceContext,
    ) -> List[CitationItem]:
        """Validate and resolve explicit chunk IDs strictly against context.items.

        Invariants:
        - Drops any chunk ID not present in context.items (strips ungrounded/unauthorized citations).
        - Preserves ordering of first appearance.
        - Deduplicates repeated chunk IDs.
        """
        citations, _ = self._extract_from_ids_with_map(chunk_ids, context)
        return citations

    def extract_citations_from_ids_and_rewrite(
        self,
        answer_text: str,
        chunk_ids: List[str],
        context: EvidenceContext,
    ) -> Tuple[str, List[CitationItem]]:
        """Resolve explicit chunk IDs and align inline [i] markers in answer_text to 1..N.

        If the answer references a valid context index that was omitted from ``chunk_ids``,
        that valid marker is dropped cleanly rather than mispointing to the wrong source card.
        """
        citations, idx_remap = self._extract_from_ids_with_map(chunk_ids, context)
        if not citations:
            return answer_text, []
        rewritten = self._rewrite_inline_markers(answer_text, idx_remap)
        return rewritten, citations

    def _extract_with_map(
        self,
        answer_text: str,
        context: EvidenceContext,
    ) -> Tuple[List[CitationItem], Dict[int, int]]:
        if not answer_text or not context or not context.items:
            return [], {}

        evidence_by_index: Dict[int, EvidenceItem] = {
            item.index: item for item in context.items
        }

        seen_indices: Set[int] = set()
        citations: List[CitationItem] = []
        idx_remap: Dict[int, int] = {}

        for match in _MARKER_GROUP_RE.finditer(answer_text):
            raw_nums = [int(tok.strip()) for tok in match.group(1).split(",") if tok.strip().isdigit()]
            for idx in raw_nums:
                if idx in seen_indices:
                    continue

                item = evidence_by_index.get(idx)
                if item is None:
                    continue

                seen_indices.add(idx)
                new_idx = len(citations) + 1
                idx_remap[idx] = new_idx
                citations.append(
                    CitationItem(
                        source_type=item.source_type,
                        title=item.title,
                        url=item.source_url,
                        snippet=item.content,
                    )
                )

        return citations, idx_remap

    def _extract_from_ids_with_map(
        self,
        chunk_ids: List[str],
        context: EvidenceContext,
    ) -> Tuple[List[CitationItem], Dict[int, int]]:
        if not chunk_ids or not context or not context.items:
            return [], {}

        evidence_by_chunk_id: Dict[str, EvidenceItem] = {
            item.chunk_id: item for item in context.items
        }
        evidence_by_index: Dict[int, EvidenceItem] = {
            item.index: item for item in context.items
        }

        seen_ids: Set[str] = set()
        citations: List[CitationItem] = []
        idx_remap: Dict[int, int] = {}

        for cid in chunk_ids:
            clean_id = str(cid).strip()
            if not clean_id:
                continue

            # Support LLMs returning either chunk_id or 1-based evidence index string ("1")
            item: Optional[EvidenceItem] = evidence_by_chunk_id.get(clean_id)
            if item is None and clean_id.isdigit():
                item = evidence_by_index.get(int(clean_id))
            if item is None or item.chunk_id in seen_ids:
                continue

            seen_ids.add(item.chunk_id)
            new_idx = len(citations) + 1
            idx_remap[item.index] = new_idx
            citations.append(
                CitationItem(
                    source_type=item.source_type,
                    title=item.title,
                    url=item.source_url,
                    snippet=item.content,
                )
            )

        return citations, idx_remap

    @staticmethod
    def _rewrite_inline_markers(answer_text: str, idx_remap: Dict[int, int]) -> str:
        """Replace inline [i] or [i, j] markers using idx_remap; drop unmapped markers cleanly."""
        if not answer_text:
            return ""

        def _replace_group(match: re.Match) -> str:
            raw_nums = [int(tok.strip()) for tok in match.group(1).split(",") if tok.strip().isdigit()]
            mapped: List[int] = []
            seen: Set[int] = set()
            for num in raw_nums:
                new_num = idx_remap.get(num)
                if new_num is not None and new_num not in seen:
                    mapped.append(new_num)
                    seen.add(new_num)
            if not mapped:
                return ""
            return "".join(f"[{n}]" for n in mapped)

        rewritten = _MARKER_GROUP_RE.sub(_replace_group, answer_text)
        # Clean stray spaces before punctuation on each line without collapsing code indentation
        lines = []
        in_fence = False
        for line in rewritten.splitlines():
            stripped = line.lstrip()
            if stripped.startswith("```"):
                in_fence = not in_fence
                lines.append(line)
                continue
            if in_fence:
                lines.append(line)
                continue
            cleaned = _SPACE_BEFORE_PUNCT_RE.sub(r"\1", line)
            cleaned = _DOUBLE_SPACE_RE.sub(" ", cleaned).rstrip()
            lines.append(cleaned)
        return "\n".join(lines).strip()
