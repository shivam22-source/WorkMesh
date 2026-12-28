# WorkMesh

**A permission-aware internal search and Q&A project built with FastAPI, PostgreSQL (`pgvector`), and React—filtering document access inside SQL before ranking or LLM synthesis.**

[![CI](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml/badge.svg)](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml)

**Demo videos:** [Full demo (1m 53s)](docs/assets/workmesh-demo.mp4) · [21s vertical demo (9:16)](brag-output/brag.mp4)

[![WorkMesh ACL Demo](docs/assets/acl.gif)](docs/assets/workmesh-demo.mp4)

### What I Built & Measured
- **Hybrid retrieval:** **95.2% File Recall@5** on 21 held-out FastAPI doc questions (`87.5%` on 16 dev questions; 158 pages, 1,366 chunks).
- **SQL-level ACL pushdown:** Permission filtering via PostgreSQL semi-joins before ranking or `LIMIT` (`0` leaks observed on restricted-doc checks and synthetic ACL test queries).
- **Grounded Q&A & refusal handling:** `0.45` vector cosine threshold + structured JSON output with inline `[n]` citations (`20/20` out-of-scope test queries refused on Gemini).
- **Local latency & tests:** **~204 ms p95** search latency over 10k synthetic chunks, with **396** backend `pytest` + **8** frontend `vitest` tests passing offline.

---

## How It Works (5-Step Flow)

1. **Search:** Hybrid lexical (`tsvector` GIN) + vector (`all-MiniLM-L6-v2` HNSW) fused with RRF ($k=60$).
2. **Permission filter:** SQL semi-join ACL filtering inside PostgreSQL before ranking or `LIMIT` (including `chunk_index + 1` neighbors).
3. **Evidence assembly:** Top chunks + neighbors formatted within configurable snippet and item budgets.
4. **LLM synthesis:** Gemini (`gemini-3.5-flash-lite`) via JSON mode (`responseMimeType: "application/json"`, `2048` max output tokens) after a `0.45` cosine check.
5. **Citations & fallback:** Post-LLM citation verification (1x retry on omitted citations or malformed JSON, returning `ERROR` instead of leaking raw JSON) and ungrounded code-identifier checks.

```mermaid
flowchart LR
    U[User / Client] -->|Bearer JWT :8000| API["WorkMesh API<br/>(FastAPI · Local MiniLM · RRF)"]
    C["Connectors<br/>(GitHub, Slack, Email, Docs)"] -->|Ingest & ACLs| API

    API -->|1. SQL ACL Filter<br/>+ Hybrid Search| DB[("PostgreSQL 16 + pgvector<br/>GIN · HNSW · ACLs · Audit")]
    DB -->|2. Authorized Chunks| API

    API -->|3. Context Window| LLM["LLM Provider<br/>(Gemini / Anthropic / Mock)"]
    LLM -->|4. Cited Answer / Refusal| API
```

---

## Real Docs Evaluation & ACL Checks

Tested on **158 FastAPI Markdown docs (1,366 chunks)** with Gemini synthesis and SQL ACL filtering:

| Split | n | File R@1 | File R@5 | MRR |
|---|---:|---:|---:|---:|
| **Dev** | 16 | 68.8% | 87.5% | 0.755 |
| **Test (held-out)** | 21 | 38.1% | 95.2% | 0.631 |

- **ACL isolation check:** `advanced/settings.md` and `tutorial/security/oauth2-jwt.md` restricted to `group_executives` showed **0 leaks** to `employee_42` (`group_engineering`) and **2/2 answered** for `group_executives`.
- **Out-of-scope check:** **20/20** out-of-scope test questions were refused on Gemini.

---

## Quick Start

### Option A: Docker (API + PostgreSQL)

```bash
docker compose -f docker-compose.demo.yml up --build -d
```

### Option B: Local Dev (PostgreSQL + Backend + React UI)

```powershell
# 1. Start PostgreSQL (pgvector + GIN)
docker compose up -d

# 2. Seed fixtures (+ optional FastAPI docs, excluding release-notes.md)
python scripts/seed_demo.py --docs-dir /path/to/fastapi/docs/en/docs

# 3. Start FastAPI backend (port 8000)
cd rag-python
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --env-file ..\.env

# 4. In a second terminal, start React UI (http://localhost:5173)
cd frontend
npm install && npm run dev
```

*(To use live Gemini in `.env`, set `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`, and `GEMINI_API_KEY=your_api_key`. For JWT proxying with `AUTH_MODE=prod`, run `npm run demo:server` in `frontend/`.)*

Run the test suites (**396 passed, 11 skipped** offline in `rag-python` + **8 passed** in `frontend`):

```powershell
# Backend (Windows PowerShell):
cd rag-python; .\.venv\Scripts\python.exe -m pytest tests

# Backend (Linux / macOS):
cd rag-python && pytest tests

# Frontend (Vitest):
cd frontend && npm test
```

---

## Tech Stack

| Component | Implementation |
|---|---|
| **Embeddings & Vector Index** | Local `sentence-transformers/all-MiniLM-L6-v2` (384d) + `pgvector` HNSW (`ef_search=200`). |
| **Lexical & Hybrid RRF** | PostgreSQL `tsvector` GIN + query-routed RRF ($k=60$) + `chunk_index + 1` neighbor expansion. |
| **Access Control & Auth** | SQL semi-join ACL filtering inside PostgreSQL before `LIMIT`; HS256 JWT verification when `AUTH_MODE=prod`. |
| **LLM Providers** | Pluggable `gemini` (`gemini-3.5-flash-lite`), `anthropic`, and deterministic `mock` default for CI. |
| **Web Frontend** | React + Vite + Tailwind UI (`frontend/`) + Express JWT demo proxy (`server.mjs`). |

---

## Detailed Notes

- [`docs/SECURITY.md`](docs/SECURITY.md): SQL ACL pushdown design, JWT auth mode, and leak checks.
- [`docs/AGENT.md`](docs/AGENT.md): Multi-step agent loop, tool list, and invariants.
- [`docs/EVALUATION.md`](docs/EVALUATION.md): Retrieval ablation, dev/held-out splits, and latency breakdown.
- [`docs/LOAD_TEST.md`](docs/LOAD_TEST.md): Concurrency limiter, 503 backpressure, and Locust load tests.
- [`docs/performance.md`](docs/performance.md): PostgreSQL query plans, HNSW index usage, and EXPLAIN ANALYZE.
