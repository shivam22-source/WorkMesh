# WorkMesh

**A permission-aware internal search and Q&A project built with FastAPI, PostgreSQL (`pgvector`), and React—filtering document access inside SQL before ranking or LLM synthesis.**

[![CI](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml/badge.svg)](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml)

**Demo video:** [Full demo (1m 53s)](docs/assets/workmesh-demo.mp4)

[![WorkMesh ACL Demo](docs/assets/acl.gif)](docs/assets/workmesh-demo.mp4)

### What I Built & Measured
- **Spec-27 multi-role eval (`v5_final`):** **33/33 passed (100.0%)** across 4 personas (`exec_01`, `employee_42`, `employee_carol`, `employee_dave`), **0 restricted docs leaked**, **100.0% right-doc top-5**, **100.0% correct refusals**, **3,131.9 ms median latency** (live Gemini, [`spec_eval_v5_final.json`](data/evaluation/results/spec_eval_v5_final.json)).
- **Hybrid retrieval (real docs):** **95.2% File Recall@5** on 21 held-out FastAPI doc questions (`87.5%` on 16 dev questions; 158 pages, 1,366 chunks).
- **SQL-level ACL pushdown + `SqlAclMiddleware`:** Permission filtering via PostgreSQL semi-joins before ranking or `LIMIT` (`0` leaks across Spec-27, restricted-doc checks, and synthetic ACL queries), plus fail-closed `SqlAclMiddleware` gating every agent tool call (blocks missing identity and `user_id`/`group_ids` overrides).
- **Transit secret masking & injection defense:** `mask_secrets()` + `SecretRedactingLogFilter` redact API keys, bearer tokens, passwords, and credential URL params (`Q09` verified as `***[REDACTED]`), and `<untrusted_context_data>` fencing blocks prompt injection (`Q27` / `spec:D21`).
- **Intent-routed agent mode (API + React UI):** Bounded read-only agent (`POST /api/v1/agent/ask`) with an LLM JSON planner (`rag_search` in `lexical`/`vector`/`hybrid`, `get_document`, `get_related`, `get_thread`) and `QueryClassifier` fallback, wired into the UI with an **Agent Mode** toggle and collapsible **Agent Trace** panel.
- **Query enhancer & role-aware Q&A:** Relative date-window resolution, multi-part splitting, follow-up rewriting (`rewrite_followup_query`), superseded-doc deprioritization, Hinglish support (`Q23`), and role-aware formatting.
- **Ingestion & eval CLIs:** Idempotent `ingest_spec.py` (`spec:D1`–`D21` hash-based change-only indexing), `ingest_enterprise.py`, and unified `scripts/run_all_evals.py`.
- **Current test run:** **9** frontend `vitest` tests passing; backend `pytest` collected **412** tests (**392 passed, 9 failed, 11 skipped** offline).

---

## How It Works (5-Step Flow)

1. **Query enhancement & routing:** Resolves relative dates (`last 24 hours`, `last week`, `this month`, `this quarter`), splits multi-part questions, rewrites short follow-ups, and routes intent (`lexical` / `vector` / `hybrid`).
2. **Permission filter:** SQL semi-join ACL filtering inside PostgreSQL before ranking or `LIMIT` (including `chunk_index + 1` neighbors). Agent tool calls also pass through fail-closed `SqlAclMiddleware`.
3. **Evidence assembly & masking:** Top chunks + neighbors formatted within configurable budgets; `mask_secrets()` redacts leaked credentials in answers, snippets, and logs.
4. **LLM synthesis / Agent loop:** Single-shot `/api/v1/ask` uses Gemini (`gemini-3.5-flash-lite`) JSON mode after a `0.45` cosine check with role-aware & Hinglish instructions. Optional `/api/v1/agent/ask` runs up to 5 read-only planner steps (`rag_search`, `get_document`, `get_related`, `get_thread`).
5. **Citations & fallback:** Post-LLM citation verification (1x retry on omitted citations or malformed JSON, returning `ERROR` instead of leaking raw JSON), `<untrusted_context_data>` fencing, and ungrounded code-identifier checks.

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

## Evaluations & Security Checks

### Spec-27 Multi-Role End-to-End Eval (`spec_eval_v5_final.json`)

Evaluated across 4 personas (`exec_01`, `employee_42`, `employee_carol`, `employee_dave`) against the full PostgreSQL corpus (spec `D1`–`D21` + enterprise + scale docs) with live Gemini synthesis:

| Metric | Result |
|---|---:|
| **Passed** | **33 / 33 (100.0%)** |
| **Restricted Docs Leaked** | **0** |
| **Right Doc Top-5** | **100.0%** |
| **Correct Not-Found** | **100.0%** |
| **Median E2E Latency** | **3,131.9 ms** |

Covers exec/engineering/security/intern Q&A, cross-role ACL matrix (`Q17` incident & `Q18` salary bands), secret masking (`Q09`), Hinglish (`Q23`), follow-up rewriting (`Q22`), multi-part queries (`Q26`), and prompt injection (`Q27`). Run all four suites together via `python scripts/run_all_evals.py`.

### FastAPI Real Docs Evaluation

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

# 2b. Optional: load enterprise + spec D1-D21 corpora (idempotent)
cd rag-python
.\.venv\Scripts\python.exe -m app.cli.ingest_enterprise
.\.venv\Scripts\python.exe -m app.cli.ingest_spec
cd ..

# 3. Start FastAPI backend (port 8000)
cd rag-python
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --env-file ..\.env

# 4. In a second terminal, start React UI (http://localhost:5173)
cd frontend
npm install && npm run dev
```

*(To use live Gemini in `.env`, set `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`, and `GEMINI_API_KEY=your_api_key`. For JWT proxying with `AUTH_MODE=prod`, run `npm run demo:server` in `frontend/`.)*

Run the evaluation & test suites (**9 passed** in `frontend` Vitest; **412** backend tests collected — latest local offline run: **392 passed, 9 failed, 11 skipped**):

```powershell
# Unified eval runner (basic_search, spec_27, atlas_layers, docs_eval)
python scripts/run_all_evals.py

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
| **Access Control & Security** | SQL semi-join ACL filtering inside PostgreSQL before `LIMIT`; fail-closed `SqlAclMiddleware` on agent tools; `mask_secrets()` + `SecretRedactingLogFilter`; HS256 JWT verification (`AUTH_MODE=prod`). |
| **Agent & Query Routing** | Bounded read-only agent (`POST /api/v1/agent/ask`) with LLM JSON planner + `QueryClassifier` fallback (`lexical`/`vector`/`hybrid`) and `query_enhancer.py` (dates, multi-part, follow-ups). |
| **LLM Providers** | Pluggable `gemini` (`gemini-3.5-flash-lite`), `anthropic`, and deterministic `mock` default for CI. |
| **Web Frontend** | React + Vite + Tailwind UI (`frontend/`) with persona switcher, **Agent Mode** toggle, collapsible **Agent Trace** panel, and Express JWT demo proxy (`server.mjs`). |

---

## Detailed Notes

- [`docs/SECURITY.md`](docs/SECURITY.md): SQL ACL pushdown design, JWT auth mode, and leak checks.
- [`docs/AGENT.md`](docs/AGENT.md): Multi-step agent loop, tool list, and invariants.
- [`docs/EVALUATION.md`](docs/EVALUATION.md): Retrieval ablation, dev/held-out splits, and latency breakdown.
- [`docs/LOAD_TEST.md`](docs/LOAD_TEST.md): Concurrency limiter, 503 backpressure, and Locust load tests.
- [`docs/performance.md`](docs/performance.md): PostgreSQL query plans, HNSW index usage, and EXPLAIN ANALYZE.
