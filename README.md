# WorkMesh

**An internal enterprise search & Q&A engine (like Glean) that guarantees employees only get answers from documents they actually have permission to see.**

[![CI](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml/badge.svg)](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml)

**Demo videos:** [21s vertical launch demo (9:16)](brag-output/brag.mp4) · [Full product walkthrough (3m 28s)](docs/assets/workmesh-demo.mp4)

[![WorkMesh ACL Demo](docs/assets/acl.gif)](brag-output/brag.mp4)

### At a Glance
- **95.2% File Recall@5** on held-out FastAPI docs (`87.5%` on dev; 158 pages, 1,366 chunks)
- **0 permission leaks** on real restricted docs and **0 / 512** adversarial scale queries (SQL-level ACL pushdown)
- **20 / 20 out-of-scope refusals** (`0` hallucinations) via cosine guard (`0.45`) + structured Gemini JSON grounding
- **~204 ms p95** search latency over 10k chunks and **404 automated tests** passing offline (**396** backend `pytest` + **8** frontend `vitest`)

---

## How It Works (5-Step Flow)

1. **Search:** Hybrid lexical (`tsvector` GIN) + vector (`all-MiniLM-L6-v2` HNSW) fused with RRF ($k=60$).
2. **Permission filter:** SQL semi-join ACL pushdown inside PostgreSQL before ranking or `LIMIT` (including `chunk_index + 1` neighbors).
3. **Evidence assembly:** Top chunks + neighbors formatted within configurable snippet and item budgets.
4. **Gemini synthesis:** Grounded generation (`gemini-3.5-flash-lite`) via native JSON mode (`responseMimeType: "application/json"`, `2048` max output tokens) after a `0.45` cosine guard.
5. **Citations & safety:** Strict post-LLM citation verification (1x retry on omitted citations or malformed JSON, safe `ERROR` fallback so raw JSON never leaks) and ungrounded code-identifier flagging.

```mermaid
flowchart LR
    U[Employee / Client] -->|Bearer JWT :8000| API["WorkMesh API<br/>(FastAPI · Local MiniLM · RRF)"]
    C["Connectors<br/>(GitHub, Slack, Email, Docs)"] -->|Ingest & ACLs| API

    API -->|1. SQL Pushdown ACL<br/>+ Hybrid Search| DB[("PostgreSQL 16 + pgvector<br/>GIN · HNSW · ACLs · Audit")]
    DB -->|2. Authorized Chunks| API

    API -->|3. Grounded Context| LLM["Grounded LLM<br/>(Gemini / Anthropic / Mock)"]
    LLM -->|4. Cited Answer / Refusal| API
```

---

## Real Docs Evaluation & ACL Enforcement

Evaluated on **158 FastAPI Markdown docs (1,366 chunks)** with live Gemini synthesis and SQL pushdown ACL enforcement:

| Split | n | File R@1 | File R@5 | MRR |
|---|---:|---:|---:|---:|
| **Dev** | 16 | 68.8% | 87.5% | 0.755 |
| **Test (held-out)** | 21 | 38.1% | 95.2% | 0.631 |

- **ACL isolation:** `advanced/settings.md` and `tutorial/security/oauth2-jwt.md` restricted to `group_executives` produced **0 leaks** to `employee_42` (`group_engineering`) and **2/2 answered** for `group_executives`.
- **Out-of-scope protection:** **20/20** out-of-scope queries cleanly refused (`0` hallucinations).

---

## Interactive Demo UI (`frontend/`)

WorkMesh includes a **React + Vite + Tailwind** workspace in [`frontend/`](frontend/) wired directly to `/api/v1/ask` and `/api/v1/search`:
- **Ask AI & Search views:** Inline clickable `[n]` citation chips, expandable **Sources** drawer with chunk snippets, and measured latency + status badges (`ANSWERED`, `INSUFFICIENT_EVIDENCE`, `ERROR`).
- **Role-switching & ACL comparison:** Built-in persona switcher (`employee_42`, `exec_01`, `employee_dave`, `employee_carol`), per-user recent history, and *"Ask the same question as"* comparison chips.
- **Production-mode demo proxy (`frontend/server.mjs`):** Mints short-lived HS256 JWTs for whitelisted demo users when `AUTH_MODE=prod` (with per-IP rate limiting and daily Gemini caps; API keys stay server-side).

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

*(To enable live Gemini in `.env`, set `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`, and `GEMINI_API_KEY=your_api_key`. For production-mode JWT proxying, run `npm run demo:server` in `frontend/`.)*

Run the automated test suites (**396 passed, 11 skipped** offline in `rag-python` + **8 passed** in `frontend`):

```powershell
# Backend (Windows PowerShell):
cd rag-python; .\.venv\Scripts\python.exe -m pytest tests

# Backend (Linux / macOS):
cd rag-python && pytest tests

# Frontend (Vitest):
cd frontend && npm test
```

---

## Architecture Stack

| Component | Implementation |
|---|---|
| **Embeddings & Vector Index** | Local `sentence-transformers/all-MiniLM-L6-v2` (384d) + `pgvector` HNSW (`ef_search=200`). |
| **Lexical & Hybrid RRF** | PostgreSQL `tsvector` GIN + query-routed RRF ($k=60$) + `chunk_index + 1` neighbor expansion. |
| **Pushdown Security & RBAC** | SQL semi-join ACL filtering inside PostgreSQL before `LIMIT`; signed HS256 JWTs in `prod` mode. |
| **LLM Provider Layer** | Pluggable `gemini` (`gemini-3.5-flash-lite`), `anthropic`, and deterministic `mock` default for CI. |
| **Web Frontend** | React + Vite + Tailwind UI (`frontend/`) + Express JWT demo proxy (`server.mjs`). |

---

## Detailed Documentation

- [`docs/SECURITY.md`](docs/SECURITY.md): Pushdown SQL ACL design, production JWT auth, and leak test results.
- [`docs/AGENT.md`](docs/AGENT.md): Multi-step agent architecture, security invariants, and tool catalog.
- [`docs/EVALUATION.md`](docs/EVALUATION.md): Retrieval ablation, dev/held-out splits, and latency analysis.
- [`docs/LOAD_TEST.md`](docs/LOAD_TEST.md): Concurrency limiter, 503 backpressure, and Locust load test results.
- [`docs/performance.md`](docs/performance.md): PostgreSQL query execution plans, HNSW index usage, and EXPLAIN ANALYZE.
