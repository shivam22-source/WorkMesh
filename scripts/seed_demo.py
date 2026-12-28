"""Seed a clean WorkMesh demo database (4 fixture sources + optional DOCS without release-notes.md).

Does NOT ingest the 10k synthetic scale corpus or injection fixtures.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAG_PYTHON = ROOT / "rag-python"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Seed WorkMesh demo DB with fixtures + Markdown docs (no scale corpus)."
    )
    parser.add_argument(
        "--docs-dir",
        type=str,
        default=os.environ.get("FASTAPI_DOCS_DIR", ""),
        help="Optional path to FastAPI docs/en/docs folder for DOCS ingestion.",
    )
    parser.add_argument(
        "--env-file",
        type=str,
        default=str(ROOT / ".env"),
        help="Optional path to .env file.",
    )
    args = parser.parse_args()

    py = sys.executable

    print("1/3 Ingesting 4 fixture sources (GitHub PRs, GitHub Commits, Slack, Email)...")
    subprocess.run(
        [py, "-m", "app.cli.ingest", "--source", "all", "--fixture"],
        cwd=str(RAG_PYTHON),
        check=True,
    )

    ent_dir = ROOT / "data" / "enterprise"
    if ent_dir.is_dir():
        print("2/3 Ingesting WorkMesh enterprise org/exec/security/engineering docs...")
        ent_cmd = [py, "-m", "app.cli.ingest_enterprise", "--dir", str(ent_dir)]
        if args.env_file and Path(args.env_file).is_file():
            ent_cmd.extend(["--env-file", args.env_file])
        subprocess.run(ent_cmd, cwd=str(RAG_PYTHON), check=True)
    else:
        print("2/3 Skipping enterprise docs (data/enterprise directory not found).")

    if args.docs_dir:
        docs_path = Path(args.docs_dir).resolve()
        if not docs_path.is_dir():
            raise SystemExit(f"Docs directory not found: {docs_path}")
        print(
            f"3/3 Ingesting Markdown DOCS from {docs_path} "
            "(skipping release-notes.md; exec-only ACL on settings.md & oauth2-jwt.md)..."
        )
        cmd = [py, "-m", "app.cli.ingest_docs", "--dir", str(docs_path)]
        if args.env_file and Path(args.env_file).is_file():
            cmd.extend(["--env-file", args.env_file])
        subprocess.run(cmd, cwd=str(RAG_PYTHON), check=True)
    else:
        print("3/3 Skipping DOCS ingestion (--docs-dir / FASTAPI_DOCS_DIR not provided).")

    print("Demo seed complete.")


if __name__ == "__main__":
    main()
