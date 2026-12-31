# WorkMesh

**A permission-aware internal search and Q&A project built with FastAPI, PostgreSQL (`pgvector`), and React—enforcing access control inside PostgreSQL with cited answers.**

[![CI](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml/badge.svg)](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml)

**Demo video:** [Full demo (1m 53s)](docs/assets/workmesh-demo.mp4)

[![WorkMesh ACL Demo](docs/assets/acl.gif)](docs/assets/workmesh-demo.mp4)

---

## Key Results

- **FastAPI real docs retrieval (held-out, n=21):** **95.2% File R@5**, **38.1% File R@1**, **0.631 MRR** (dev n=16: **87.5% R@5**, **68.8% R@1**, **0.755 MRR**; 158 pages, 1,366 chunks; **20/20** out-of-scope questions refused on Gemini).
- **Spec-27 regression suite (`v5_final`):** **33/33 checks passed** across 4 personas (`exec_01`, `employee_42`, `employee_carol`, `employee_dave`), **0 restricted docs leaked**, **3,131.9 ms median E2E latency** on live Gemini ([`spec_eval_v5_final.json`](data/evaluation/results/spec_eval_v5_final.json)). *(Fixed regression suite over synthetic fixtures, not a general accuracy benchmark.)*
- **ACL isolation & offline tests:** **0 leaks** observed in lexical pre-filter and vector candidate-CTE + fallback ACL checks (plus `SqlAclMiddleware` on agent tools). **401** backend `pytest` + **9** frontend `vitest` tests passing offline.

---

## Architecture

```mermaid
flowchart LR
    U[User / Client] -->|Bearer JWT :8000| API["WorkMesh API<br/>(FastAPI · Query Enhancer · MiniLM · RRF)"]
    C["Synthetic Fixtures<br/>(Slack, GitHub, Email, Spec D1-D21)<br/>+ FastAPI Docs"] -->|Ingest & ACLs| API

    API -->|Lexical: SQL ACL pre-filter<br/>Vector: CTE LIMIT 100 + ACL post-filter<br/>+ exact SQL fallback| DB[("PostgreSQL 16 + pgvector<br/>GIN · HNSW · 3x EXISTS ACL")]
    DB -->|Authorized Chunks| API

    API -->|Evidence + Untrusted Fencing| LLM["LLM Provider<br/>(Gemini / Anthropic / Mock)"]
    LLM -->|Cited Answer / Output Secret Masking| API
```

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

# 2b. Optional: load enterprise + spec D1-D21 synthetic fixtures (idempotent)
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

*(For live Gemini, set `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`, and `GEMINI_API_KEY` in `.env`. For JWT proxying with `AUTH_MODE=prod`, run `npm run demo:server` in `frontend/`.)*

```powershell
# Unified eval runner (basic_search, spec_27, atlas_layers, docs_eval)
python scripts/run_all_evals.py

# Backend tests (Windows PowerShell) / (Linux/macOS: pytest tests)
cd rag-python; .\.venv\Scripts\python.exe -m pytest tests

# Frontend tests (Vitest)
cd frontend && npm test
```

---

## Limitations

- **Vector ACL is post-filter + fallback (not pre-ranking pushdown):** Lexical search applies the 3-`EXISTS` SQL ACL clause before ranking and `LIMIT`. Vector search pulls a `candidates` CTE (`max(100, limit * 10)`) via HNSW first, filters ACLs outside the CTE, and runs an exact single-stage SQL fallback (`sql_fallback`) when surviving rows `< limit`.
- **Secrets are masked on output/logs, not before LLM calls:** `mask_secrets()` runs on the final answer, citation snippets, and log records (`SecretRedactingLogFilter`), **not** on `context.formatted_context` before calling `llm_provider.generate()`.
- **Synthetic enterprise data:** Slack, GitHub, email, and Spec `D1`–`D21` corpora are synthetic fixtures; only the FastAPI Markdown evaluation uses real external docs.
- **Mock-only agent benchmark:** The multi-hop agent benchmark in [`docs/AGENT.md`](docs/AGENT.md) ran on `mock-grounded-v1` (not a live LLM). Prompt injection is **mitigated** via `<untrusted_context_data>` fencing, not guaranteed blocked.
- **Pending re-benchmark after config changes:** Runtime config defaults to `hnsw_ef_search = 200` (`rag-python/app/common/config.py`), while captured `EXPLAIN` plans (`scripts/explain.py`) and the `2026-11-05` Locust load test used `ef_search = 100`. Docker/PostgreSQL was offline during this doc update, so fresh plans/load numbers have not been re-run yet.

---

## Detailed Notes

- [`docs/SECURITY.md`](docs/SECURITY.md): 3-`EXISTS` ACL SQL, vector post-filter + fallback, `SqlAclMiddleware`, output secret masking, JWT auth mode, and leak checks.
- [`docs/AGENT.md`](docs/AGENT.md): Read-only agent loop, LLM JSON planner + fallback, React UI trace panel, and mock benchmark.
- [`docs/EVALUATION.md`](docs/EVALUATION.md): Spec-27 regression suite, FastAPI dev/held-out metrics, and historical retrieval ablations.
- [`docs/LOAD_TEST.md`](docs/LOAD_TEST.md): Concurrency limiter, 503 backpressure, and `ef_search=100` Locust tests.
- [`docs/performance.md`](docs/performance.md): Captured `EXPLAIN (ANALYZE, BUFFERS)` plans and why lexical `844 ms` differs from `~175 ms` hybrid p50.
