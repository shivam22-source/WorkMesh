"""Idempotent CLI to ingest WorkMesh Corp enterprise knowledge docs (data/enterprise/**/*.md).

Each Markdown file supports lightweight YAML-style frontmatter:
  title: ...
  source_type: DOCS
  author: ...
  url: docs://enterprise/...
  acl_groups: group_a,group_b
  acl_users: user_a,user_b

Reuses PostgresKnowledgeRepository, MiniLM embeddings, and heading-aware chunking
without modifying or deleting FastAPI docs or benchmark corpus records.
"""

import argparse
import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

import psycopg
from dotenv import load_dotenv

from app.chunking.models import CanonicalChunk
from app.cli.ingest_docs import chunk_markdown_file
from app.common.config import get_settings
from app.connectors.common.models import AclReference, PrincipalType
from app.embeddings.factory import get_embedding_provider
from app.indexing.repository import PostgresKnowledgeRepository
from app.normalization.models import CanonicalDocument

logging.basicConfig(
    level=logging.INFO,
    format='{"ts":"%(asctime)s","level":"%(levelname)s","message":"%(message)s"}',
)
logger = logging.getLogger("cli.ingest_enterprise")

DEFAULT_GROUPS_METADATA = [
    ("group_all_staff", "All Staff", "Company-wide onboarding and org directory access"),
    ("group_engineering", "Engineering", "Core engineering documentation and discussions"),
    ("group_backend", "Backend Engineering", "Backend services, payments, and database docs"),
    ("group_security", "Security & Compliance", "SOC2 audits, security approvals, and incident reviews"),
    ("group_finance", "Finance", "Departmental financial summaries and vendor budgets"),
    ("group_executives", "Executives", "Executive leadership briefs and board memos"),
]


def parse_frontmatter(raw_text: str) -> Tuple[Dict[str, str], str]:
    """Parse simple ``key: value`` YAML-like frontmatter delimited by ``---`` lines."""
    lines = raw_text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, raw_text.strip()

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break

    if end_idx is None:
        return {}, raw_text.strip()

    meta: Dict[str, str] = {}
    for line in lines[1:end_idx]:
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        meta[k.strip().lower()] = v.strip()

    body = "\n".join(lines[end_idx + 1 :]).strip()
    return meta, body


def chunk_by_char_budget(body: str, title: str, max_chars: int = 1250) -> List[Tuple[str, str]]:
    """Group paragraphs under a shared title prefix into chunks that fit within max_chars.

    Prevents both tiny fragmented heading chunks and evidence-snippet truncation.
    """
    blocks = [b.strip() for b in body.split("\n\n") if b.strip()]
    if not blocks:
        return []

    prefix = f"{title}\n\n"
    budget = max(400, max_chars - len(prefix))
    chunks: List[Tuple[str, str]] = []
    current: List[str] = []
    current_len = 0

    for block in blocks:
        add_len = len(block) + (2 if current else 0)
        if current and current_len + add_len > budget:
            chunks.append((title, prefix + "\n\n".join(current)))
            current = [block]
            current_len = len(block)
        else:
            current.append(block)
            current_len += add_len

    if current:
        chunks.append((title, prefix + "\n\n".join(current)))
    return chunks


def _split_csv(value: str) -> List[str]:
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent.parent.parent
    parser = argparse.ArgumentParser(description="Ingest WorkMesh enterprise Markdown docs into PostgreSQL.")
    parser.add_argument(
        "--dir",
        type=str,
        default=str(root_dir / "data" / "enterprise"),
        help="Path to enterprise Markdown directory (default: data/enterprise).",
    )
    parser.add_argument(
        "--env-file",
        type=str,
        default=str(root_dir / ".env"),
        help="Optional path to .env file.",
    )
    parser.add_argument("--min-words", type=int, default=450)
    parser.add_argument("--max-words", type=int, default=750)
    args = parser.parse_args()

    if args.env_file and Path(args.env_file).is_file():
        load_dotenv(args.env_file, override=False)

    ent_dir = Path(args.dir).resolve()
    if not ent_dir.is_dir():
        raise SystemExit(f"Enterprise directory not found: {ent_dir}")

    md_files = sorted(ent_dir.rglob("*.md"))
    if not md_files:
        raise SystemExit(f"No .md files found under: {ent_dir}")

    settings = get_settings()
    repo = PostgresKnowledgeRepository(connection_url=settings.database_url)
    embedder = get_embedding_provider()

    now = datetime.now(timezone.utc)
    docs: List[CanonicalDocument] = []
    chunks: List[CanonicalChunk] = []
    acls: List[AclReference] = []
    source_rows: List[Tuple] = []

    for md_path in md_files:
        rel_path = md_path.relative_to(ent_dir).as_posix()
        raw_text = md_path.read_text(encoding="utf-8", errors="replace").strip()
        if not raw_text:
            continue

        fm, body = parse_frontmatter(raw_text)
        if not body:
            continue

        file_hash = hashlib.sha1(rel_path.encode("utf-8")).hexdigest()[:16]
        source_rec_id = f"ent:{file_hash}"
        doc_id = f"doc:ent:{file_hash}"
        source_type = fm.get("source_type", "DOCS").upper()
        title = fm.get("title") or rel_path
        author = fm.get("author") or "workmesh-ops@company.internal"
        source_url = fm.get("url") or f"docs://enterprise/{rel_path}"
        acl_groups = _split_csv(fm.get("acl_groups", ""))
        acl_users = _split_csv(fm.get("acl_users", ""))

        if not acl_groups and not acl_users:
            acl_groups = ["group_all_staff"]

        meta = {
            "file_path": rel_path,
            "corpus": "enterprise_demo",
            "acl_groups": acl_groups,
        }
        source_rows.append((
            source_rec_id,
            source_type,
            rel_path,
            source_url,
            title,
            author,
            body,
            json.dumps(meta),
            now,
            now,
        ))

        docs.append(
            CanonicalDocument(
                id=doc_id,
                source_record_id=source_rec_id,
                source_type=source_type,
                title=title,
                content=body,
                author=author,
                url=source_url,
                metadata=meta,
                created_at=now,
                updated_at=now,
            )
        )

        for gid in acl_groups:
            acls.append(
                AclReference(
                    resource_type="SOURCE_RECORD",
                    resource_id=source_rec_id,
                    principal_type=PrincipalType.GROUP,
                    principal_id=gid,
                    permission="READ",
                )
            )
        for uid in acl_users:
            acls.append(
                AclReference(
                    resource_type="SOURCE_RECORD",
                    resource_id=source_rec_id,
                    principal_type=PrincipalType.USER,
                    principal_id=uid,
                    permission="READ",
                )
            )

        # Pack coherent paragraphs into <= 1250-char chunks so EvidenceBuilder (1500 chars)
        # never truncates people, risks, or renewals off the bottom of a chunk.
        file_chunks = chunk_by_char_budget(body, title, max_chars=1250)
        for c_idx, (heading_path, c_text) in enumerate(file_chunks):
            chunks.append(
                CanonicalChunk(
                    id=f"chunk:{doc_id}:{c_idx}",
                    document_id=doc_id,
                    chunk_index=c_idx,
                    content=c_text,
                    content_hash=hashlib.sha256(c_text.encode("utf-8")).hexdigest(),
                    token_count=len(c_text.split()),
                    metadata={
                        "file_path": rel_path,
                        "heading": heading_path,
                        "corpus": "enterprise_demo",
                    },
                )
            )

    logger.info("embedding_enterprise_chunks docs=%d chunks=%d", len(docs), len(chunks))
    vecs = embedder.embed_texts([c.content for c in chunks])
    for c, v in zip(chunks, vecs):
        c.embedding = v

    with psycopg.connect(settings.database_url, connect_timeout=5) as conn:
        with conn.cursor() as cur:
            for gid, name, desc in DEFAULT_GROUPS_METADATA:
                cur.execute(
                    "INSERT INTO groups (id, name, description) VALUES (%s, %s, %s) ON CONFLICT (id) DO NOTHING;",
                    (gid, name, desc),
                )
            cur.execute("DELETE FROM acl_references WHERE resource_id LIKE 'ent:%';")
            cur.execute("DELETE FROM chunks WHERE document_id LIKE 'doc:ent:%';")
            cur.executemany(
                """
                INSERT INTO source_records (
                    id, source_type, source_id, source_url, title, author_id,
                    raw_content, metadata, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    source_type = EXCLUDED.source_type,
                    source_url = EXCLUDED.source_url,
                    title = EXCLUDED.title,
                    author_id = EXCLUDED.author_id,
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

    print(f"ENTERPRISE_DOCS_INGESTED={len(docs)}")
    print(f"ENTERPRISE_CHUNKS_INGESTED={len(chunks)}")
    print(f"ENTERPRISE_ACLS_INGESTED={len(acls)}")


if __name__ == "__main__":
    main()
