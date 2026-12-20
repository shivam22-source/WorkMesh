"""Standalone CLI to ingest a folder of Markdown (.md) files into WorkMesh PostgreSQL.

Chunks each file by Markdown headings/paragraphs (target 200-400 words),
prepends the heading path (file title > section > subsection), strips
{ #anchor } tags and /// admonition markers, inlines {* ... *} code includes,
embeds with MiniLM, and writes to source_records, documents, chunks, and acl_references
with source_type='DOCS'.
"""

import argparse
import hashlib
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Set, Tuple

import psycopg
from dotenv import load_dotenv

from app.chunking.models import CanonicalChunk
from app.common.config import get_settings
from app.connectors.common.models import AclReference, PrincipalType
from app.embeddings.factory import get_embedding_provider
from app.indexing.repository import PostgresKnowledgeRepository
from app.normalization.models import CanonicalDocument

logging.basicConfig(
    level=logging.INFO,
    format='{"ts":"%(asctime)s","level":"%(levelname)s","message":"%(message)s"}',
)
logger = logging.getLogger("cli.ingest_docs")

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")
ANCHOR_RE = re.compile(r"\s*\{\s*#[^}]+\s*\}")
ADMONITION_RE = re.compile(r"^\s*///(?:\s+(?:tip|note|warning|info|danger|details|example|check|seealso|abstract|todo|bug|quote|success|question|failure).*|\s*)$", re.IGNORECASE)
INCLUDE_RE = re.compile(r"^\s*\{\*\s+(\S+)(?:\s+[^*]*)?\*\}\s*$")

EXEC_ONLY_FILES = {
    "advanced/settings.md",
    "tutorial/security/oauth2-jwt.md",
}

SKIP_FILES = {
    "release-notes.md",
}


def _clean_heading_text(raw: str) -> str:
    return ANCHOR_RE.sub("", raw).strip()


def _resolve_include(rel_inc: str, md_path: Path, docs_dir: Path) -> Path | None:
    cand1 = (md_path.parent / rel_inc).resolve()
    if cand1.is_file():
        return cand1
    stripped = re.sub(r"^(?:\.\./)+", "", rel_inc)
    for base in (docs_dir, docs_dir.parent, docs_dir.parent.parent, docs_dir.parent.parent.parent):
        cand = (base / stripped).resolve()
        if cand.is_file():
            return cand
    return None


def _preprocess_markdown(raw_text: str, md_path: Path, docs_dir: Path) -> Tuple[str, int, int]:
    """Strip anchors/admonitions and inline {* ... *} code includes.

    Returns (cleaned_text, includes_inlined, includes_deduped).
    """
    out_lines: List[str] = []
    seen_includes: Set[Path] = set()
    inlined_count = 0
    deduped_count = 0

    for line in raw_text.splitlines():
        if ADMONITION_RE.match(line):
            continue

        inc_m = INCLUDE_RE.match(line)
        if inc_m:
            rel_inc = inc_m.group(1)
            target = _resolve_include(rel_inc, md_path, docs_dir)
            if target is not None:
                if target not in seen_includes:
                    seen_includes.add(target)
                    code = target.read_text(encoding="utf-8", errors="replace").strip()
                    lang = target.suffix.lstrip(".") or "python"
                    out_lines.append(f"```{lang}\n{code}\n```")
                    inlined_count += 1
                else:
                    deduped_count += 1
            continue

        cleaned = ANCHOR_RE.sub("", line)
        out_lines.append(cleaned)

    return "\n".join(out_lines), inlined_count, deduped_count


def _split_md_sections(text: str, file_title: str) -> List[Tuple[str, str]]:
    """Split Markdown text into (heading_path, body) sections."""
    sections: List[Tuple[str, List[str]]] = []
    heading_stack: List[Tuple[int, str]] = [(1, file_title)]
    current_path = file_title
    current_lines: List[str] = []
    in_code_block = False

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code_block = not in_code_block
            current_lines.append(line)
            continue

        if not in_code_block:
            m = HEADING_RE.match(stripped)
            if m:
                if current_lines and "\n".join(current_lines).strip():
                    sections.append((current_path, current_lines))
                level = len(m.group(1))
                h_text = _clean_heading_text(m.group(2))
                while heading_stack and heading_stack[-1][0] >= level:
                    heading_stack.pop()
                if not heading_stack and level > 1:
                    heading_stack.append((1, file_title))
                heading_stack.append((level, h_text))
                current_path = " > ".join(h for _, h in heading_stack)
                current_lines = [line]
                continue

        current_lines.append(line)

    if current_lines and "\n".join(current_lines).strip():
        sections.append((current_path, current_lines))

    return [(h, "\n".join(lines).strip()) for h, lines in sections if "\n".join(lines).strip()]


def _split_paragraphs_preserving_code(body: str, max_code_lines: int = 25) -> List[str]:
    """Split markdown body into paragraphs without breaking fenced code blocks.

    Code blocks longer than max_code_lines are clipped to the first max_code_lines lines.
    """
    units: List[str] = []
    buf: List[str] = []
    in_code = False
    code_lines: List[str] = []
    code_fence = ""

    for line in body.splitlines():
        stripped = line.strip()
        if not in_code and stripped.startswith("```"):
            if buf and "\n".join(buf).strip():
                units.append("\n".join(buf).strip())
                buf = []
            in_code = True
            code_fence = line
            code_lines = []
        elif in_code and stripped.startswith("```"):
            in_code = False
            if len(code_lines) > max_code_lines:
                clipped = code_lines[:max_code_lines] + ["# ... (truncated)"]
                units.append(f"{code_fence}\n" + "\n".join(clipped) + "\n```")
            else:
                units.append(f"{code_fence}\n" + "\n".join(code_lines) + "\n```")
            code_lines = []
        elif in_code:
            code_lines.append(line)
        else:
            if not stripped:
                if buf and "\n".join(buf).strip():
                    units.append("\n".join(buf).strip())
                    buf = []
            else:
                buf.append(line)

    if buf and "\n".join(buf).strip():
        units.append("\n".join(buf).strip())
    if in_code and code_lines:
        clipped = code_lines[:max_code_lines]
        units.append(f"{code_fence}\n" + "\n".join(clipped) + "\n```")
    return units


def chunk_markdown_file(
    text: str,
    file_title: str,
    min_words: int = 120,
    max_words: int = 180,
) -> List[Tuple[str, str]]:
    """Chunk each Markdown section independently (~150-200 tokens) with its own heading path."""
    sections = _split_md_sections(text, file_title)
    if not sections:
        return []

    final_chunks: List[Tuple[str, str]] = []
    for heading_path, body in sections:
        # Remove the raw leading heading line from body since heading_path is prepended
        body_lines = body.splitlines()
        if body_lines and HEADING_RE.match(body_lines[0].strip()):
            body_clean = "\n".join(body_lines[1:]).strip()
        else:
            body_clean = body.strip()
        if not body_clean:
            continue

        paras = _split_paragraphs_preserving_code(body_clean, max_code_lines=25)
        if not paras:
            continue

        buf_parts: List[str] = []
        buf_words = 0
        for para in paras:
            p_words = len(para.split())
            if p_words > max_words and not para.strip().startswith("```"):
                if buf_parts:
                    final_chunks.append((heading_path, f"{heading_path}\n\n" + "\n\n".join(buf_parts)))
                    buf_parts = []
                    buf_words = 0
                words = para.split()
                for i in range(0, len(words), max_words):
                    piece = " ".join(words[i : i + max_words])
                    final_chunks.append((heading_path, f"{heading_path}\n\n{piece}"))
                continue

            if buf_parts and buf_words + p_words > max_words:
                final_chunks.append((heading_path, f"{heading_path}\n\n" + "\n\n".join(buf_parts)))
                buf_parts = [para]
                buf_words = p_words
            else:
                buf_parts.append(para)
                buf_words += p_words

        if buf_parts:
            final_chunks.append((heading_path, f"{heading_path}\n\n" + "\n\n".join(buf_parts)))

    return final_chunks


def _extract_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        m = re.match(r"^#\s+(.+)$", line.strip())
        if m:
            return _clean_heading_text(m.group(1))
    return fallback


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest a folder of Markdown (.md) files into WorkMesh.")
    parser.add_argument("--dir", required=True, help="Directory containing .md files")
    parser.add_argument("--env-file", default=None, help="Optional .env file path")
    parser.add_argument("--min-words", type=int, default=120)
    parser.add_argument("--max-words", type=int, default=180)
    args = parser.parse_args()

    if args.env_file:
        load_dotenv(args.env_file)

    docs_dir = Path(args.dir).resolve()
    if not docs_dir.is_dir():
        raise SystemExit(f"Directory not found: {docs_dir}")

    md_files = sorted(docs_dir.rglob("*.md"))
    if not md_files:
        raise SystemExit(f"No .md files found under: {docs_dir}")

    settings = get_settings()
    repo = PostgresKnowledgeRepository(connection_url=settings.database_url)
    embedder = get_embedding_provider()

    now = datetime.now(timezone.utc)
    docs: List[CanonicalDocument] = []
    chunks: List[CanonicalChunk] = []
    acls: List[AclReference] = []
    source_rows: List[Tuple] = []
    total_inlined = 0
    total_deduped = 0

    for md_path in md_files:
        rel_path = md_path.relative_to(docs_dir).as_posix()
        if rel_path in SKIP_FILES or md_path.name.lower() in SKIP_FILES:
            continue
        raw_text = md_path.read_text(encoding="utf-8", errors="replace").strip()
        if not raw_text:
            continue

        cleaned_text, inc_cnt, dedup_cnt = _preprocess_markdown(raw_text, md_path, docs_dir)
        total_inlined += inc_cnt
        total_deduped += dedup_cnt

        file_hash = hashlib.sha1(rel_path.encode("utf-8")).hexdigest()[:16]
        source_rec_id = f"docs:{file_hash}"
        doc_id = f"doc:docs:{file_hash}"
        title = _extract_title(cleaned_text, rel_path)
        source_url = f"docs://{rel_path}"

        acl_group = "group_executives" if rel_path in EXEC_ONLY_FILES else "group_engineering"

        meta: Dict[str, str] = {"file_path": rel_path, "acl_group": acl_group}
        source_rows.append((
            source_rec_id,
            "DOCS",
            rel_path,
            source_url,
            title,
            "docs-ingestor",
            cleaned_text,
            json.dumps(meta),
            now,
            now,
        ))

        docs.append(
            CanonicalDocument(
                id=doc_id,
                source_record_id=source_rec_id,
                source_type="DOCS",
                title=title,
                content=cleaned_text,
                author="docs-ingestor",
                url=source_url,
                metadata=meta,
                created_at=now,
                updated_at=now,
            )
        )

        acls.append(
            AclReference(
                resource_type="SOURCE_RECORD",
                resource_id=source_rec_id,
                principal_type=PrincipalType.GROUP,
                principal_id=acl_group,
                permission="READ",
            )
        )

        file_chunks = chunk_markdown_file(
            cleaned_text, title, min_words=args.min_words, max_words=args.max_words
        )
        for c_idx, (heading_path, c_text) in enumerate(file_chunks):
            chunks.append(
                CanonicalChunk(
                    id=f"chunk:{doc_id}:{c_idx}",
                    document_id=doc_id,
                    chunk_index=c_idx,
                    content=c_text,
                    content_hash=hashlib.sha256(c_text.encode("utf-8")).hexdigest(),
                    token_count=len(c_text.split()),
                    metadata={"file_path": rel_path, "heading": heading_path},
                )
            )

    logger.info("embedding_docs_chunks count=%d", len(chunks))
    batch_size = 128
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        vecs = embedder.embed_texts([c.content for c in batch])
        for c, v in zip(batch, vecs):
            c.embedding = v

    with psycopg.connect(settings.database_url) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO groups (id, name, description) VALUES (%s, %s, %s) ON CONFLICT (id) DO NOTHING;",
                ("group_executives", "Group Executives", "Executives-only access group"),
            )
            cur.execute("DELETE FROM chunks WHERE document_id LIKE 'doc:docs:%';")
            cur.executemany(
                """
                INSERT INTO source_records (
                    id, source_type, source_id, source_url, title, author_id,
                    raw_content, metadata, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    title = EXCLUDED.title,
                    raw_content = EXCLUDED.raw_content,
                    metadata = EXCLUDED.metadata,
                    updated_at = EXCLUDED.updated_at;
                """,
                source_rows,
            )
        conn.commit()

    repo.save_documents(docs)
    repo.save_chunks(chunks)
    repo.save_acls(acls)

    print(f"DOCS_INGESTED={len(docs)}")
    print(f"CHUNKS_INGESTED={len(chunks)}")
    print(f"INCLUDES_INLINED={total_inlined} INCLUDES_DEDUPED={total_deduped}")


if __name__ == "__main__":
    main()
