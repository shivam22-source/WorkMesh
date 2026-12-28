"""Idempotent, change-only ingestion CLI for WorkMesh spec seed data (D1-D21).

Merges D1-D21 into PostgreSQL WITHOUT deleting any existing data:
- Uses doc_id prefix ``spec:D1`` .. ``spec:D21`` (source_record_id ``spec:D1`` .. ``spec:D21``).
- Stores source_type (JIRA, CONFLUENCE, DRIVE, SLACK, GITHUB), updated_at, status (active/superseded),
  allowed_groups, and allowed_users.
- Re-indexes ONLY documents whose content/metadata/ACL hash changed.
- Deny by default: if allowed_groups and allowed_users are both empty, writes NO acl_references.
- Reports any document that failed to parse/validate.
"""

import argparse
import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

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
logger = logging.getLogger("cli.ingest_spec")

SPEC_GROUPS = [
    ("all", "All Employees", "Spec group: all employees"),
    ("eng", "Engineering", "Spec group: engineering team"),
    ("security", "Security", "Spec group: security team"),
    ("leadership", "Leadership", "Spec group: executive leadership"),
]


def _parse_iso(ts: str) -> datetime:
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _doc_fingerprint(entry: Dict[str, Any]) -> str:
    payload = json.dumps(
        {
            "doc_id": entry["doc_id"],
            "title": entry["title"],
            "source": entry["source"],
            "updated_at": entry["updated_at"],
            "status": entry.get("status", "active"),
            "allowed_groups": sorted(entry.get("allowed_groups", [])),
            "allowed_users": sorted(entry.get("allowed_users", [])),
            "content": entry["content"],
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent.parent.parent
    parser = argparse.ArgumentParser(description="Merge WorkMesh spec D1-D21 seed data into PostgreSQL.")
    parser.add_argument(
        "--file",
        type=str,
        default=str(root_dir / "data" / "enterprise_spec" / "docs_d1_d21.json"),
    )
    parser.add_argument(
        "--env-file",
        type=str,
        default=str(root_dir / ".env"),
    )
    parser.add_argument("--force", action="store_true", help="Re-index even if fingerprint matches.")
    args = parser.parse_args()

    if args.env_file and Path(args.env_file).is_file():
        load_dotenv(args.env_file, override=False)

    data_path = Path(args.file).resolve()
    if not data_path.is_file():
        raise SystemExit(f"Seed file not found: {data_path}")

    raw_entries = json.loads(data_path.read_text(encoding="utf-8"))
    settings = get_settings()
    repo = PostgresKnowledgeRepository(connection_url=settings.database_url)
    embedder = get_embedding_provider()

    existing_hashes: Dict[str, str] = {}
    with psycopg.connect(settings.database_url, connect_timeout=5) as conn:
        with conn.cursor() as cur:
            for gid, name, desc in SPEC_GROUPS:
                cur.execute(
                    "INSERT INTO groups (id, name, description) VALUES (%s, %s, %s) ON CONFLICT (id) DO NOTHING;",
                    (gid, name, desc),
                )
            cur.execute(
                "SELECT id, COALESCE(metadata->>'fingerprint', '') FROM documents WHERE id LIKE 'spec:%';"
            )
            for doc_id, fp in cur.fetchall():
                existing_hashes[doc_id] = fp
        conn.commit()

    docs_to_save: List[CanonicalDocument] = []
    chunks_to_save: List[CanonicalChunk] = []
    acls_to_save: List[AclReference] = []
    source_rows: List[Tuple] = []
    changed_doc_ids: List[str] = []
    changed_src_ids: List[str] = []
    skipped = 0
    failed: List[str] = []
    seen_ids = set()

    for idx, entry in enumerate(raw_entries):
        try:
            short_id = str(entry["doc_id"]).strip()
            if not short_id or short_id in seen_ids:
                if short_id in seen_ids:
                    logger.warning("duplicate_doc_id_skipped doc_id=%s", short_id)
                continue
            seen_ids.add(short_id)

            title = str(entry["title"]).strip()
            content = str(entry["content"]).strip()
            source_type = str(entry["source"]).strip().upper()
            source_url = str(entry.get("source_url") or f"{source_type.lower()}://{short_id}")
            author = str(entry.get("author") or "workmesh@company.internal")
            updated_at = _parse_iso(str(entry["updated_at"]))
            status = str(entry.get("status") or "active").strip().lower()
            allowed_groups = [str(g).strip() for g in (entry.get("allowed_groups") or []) if str(g).strip()]
            allowed_users = [str(u).strip() for u in (entry.get("allowed_users") or []) if str(u).strip()]

            doc_id = f"spec:{short_id}"
            src_rec_id = f"spec:{short_id}"
            fp = _doc_fingerprint(entry)

            if not args.force and existing_hashes.get(doc_id) == fp:
                skipped += 1
                continue

            date_label = updated_at.strftime("%Y-%m-%d")
            chunk_text = f"{title} ({source_type} | {date_label} | status={status})\n\n{content}"
            meta = {
                "spec_id": short_id,
                "status": status,
                "updated_at": updated_at.isoformat(),
                "allowed_groups": allowed_groups,
                "allowed_users": allowed_users,
                "fingerprint": fp,
                "corpus": "enterprise_spec",
            }

            source_rows.append((
                src_rec_id,
                source_type,
                short_id,
                source_url,
                title,
                author,
                content,
                json.dumps(meta),
                updated_at,
                updated_at,
            ))

            docs_to_save.append(
                CanonicalDocument(
                    id=doc_id,
                    source_record_id=src_rec_id,
                    source_type=source_type,
                    title=title,
                    content=content,
                    author=author,
                    url=source_url,
                    metadata=meta,
                    created_at=updated_at,
                    updated_at=updated_at,
                )
            )

            chunks_to_save.append(
                CanonicalChunk(
                    id=f"chunk:{doc_id}:0",
                    document_id=doc_id,
                    chunk_index=0,
                    content=chunk_text,
                    content_hash=hashlib.sha256(chunk_text.encode("utf-8")).hexdigest(),
                    token_count=len(chunk_text.split()),
                    metadata={
                        "spec_id": short_id,
                        "heading": title,
                        "status": status,
                        "updated_at": updated_at.isoformat(),
                        "author": author,
                        "source": source_type,
                        "allowed_groups": allowed_groups,
                        "allowed_users": allowed_users,
                    },
                )
            )

            # Deny by default: if both lists are empty, add NO ACL entries.
            for gid in allowed_groups:
                acls_to_save.append(
                    AclReference(
                        resource_type="SOURCE_RECORD",
                        resource_id=src_rec_id,
                        principal_type=PrincipalType.GROUP,
                        principal_id=gid,
                        permission="READ",
                    )
                )
            for uid in allowed_users:
                acls_to_save.append(
                    AclReference(
                        resource_type="SOURCE_RECORD",
                        resource_id=src_rec_id,
                        principal_type=PrincipalType.USER,
                        principal_id=uid,
                        permission="READ",
                    )
                )

            changed_doc_ids.append(doc_id)
            changed_src_ids.append(src_rec_id)
        except Exception as exc:
            label = entry.get("doc_id", f"index:{idx}") if isinstance(entry, dict) else f"index:{idx}"
            logger.error("spec_doc_parse_failed doc=%s err=%s", label, exc)
            failed.append(str(label))

    if chunks_to_save:
        vecs = embedder.embed_texts([c.content for c in chunks_to_save])
        for c, v in zip(chunks_to_save, vecs):
            c.embedding = v

        with psycopg.connect(settings.database_url, connect_timeout=5) as conn:
            with conn.cursor() as cur:
                # Only clear ACLs and chunks for documents being updated (never touch other data!)
                cur.execute("DELETE FROM acl_references WHERE resource_id = ANY(%s);", (changed_src_ids,))
                cur.execute("DELETE FROM chunks WHERE document_id = ANY(%s);", (changed_doc_ids,))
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
                        created_at = EXCLUDED.created_at,
                        updated_at = EXCLUDED.updated_at;
                    """,
                    source_rows,
                )
            conn.commit()

        repo.save_documents(docs_to_save)
        repo.save_chunks(chunks_to_save)
        if acls_to_save:
            repo.save_acls(acls_to_save)

    print(f"SPEC_DOCS_INDEXED={len(docs_to_save)}")
    print(f"SPEC_DOCS_SKIPPED_UNCHANGED={skipped}")
    print(f"SPEC_ACLS_SAVED={len(acls_to_save)}")
    print(f"SPEC_DOCS_FAILED={len(failed)}")
    if failed:
        print("FAILED_IDS=" + ",".join(failed))


if __name__ == "__main__":
    main()
