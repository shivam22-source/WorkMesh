# WorkMesh

**An internal enterprise search & Q&A engine (like Glean) that guarantees employees only get answers from documents they actually have permission to see.**

[![CI](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml/badge.svg)](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml)

**Demo videos:** [21s launch trailer](brag-output/brag.mp4) · [Full product walkthrough (3m 28s)](docs/assets/workmesh-demo.mp4)

[![WorkMesh ACL Demo](docs/assets/acl.gif)](brag-output/brag.mp4)

### Architecture (5-Step Flow)
1. **Search:** Hybrid lexical (`tsvector` GIN) + vector (`all-MiniLM-L6-v2` HNSW) fused with RRF ($k=60$).
2. **Permission filter:** SQL semi-join ACL pushdown inside PostgreSQL before ranking or `LIMIT` (including `chunk_index + 1` neighbors).
3. **Evidence assembly:** Top chunks + neighbors formatted within configurable snippet and item budgets.
4. **Gemini synthesis:** Grounded generation (`gemini-3.5-flash-lite`) via native JSON mode (`responseMimeType: "application/json"`, `2048` max output tokens) after a `0.45` cosine guard.
5. **Citations & safety:** Strict post-LLM citation verification (1x retry on omitted citations or malformed JSON, safe `ERROR` fallback so raw JSON never leaks) and ungrounded code-identifier flagging.

### At a Glance
- **95.2% File Recall@5** on held-out FastAPI docs (`87.5%` on dev; 158 pages, 1,366 chunks)
- **0 permission leaks** on real restricted docs and **0 / 512** adversarial scale queries (SQL-level ACL pushdown)
- **20 / 20 out-of-scope refusals** (`0` hallucinated answers) via cosine guard (`0.45`) + structured Gemini grounding
- **404 automated tests** passing offline (**396** backend `pytest` [`11` live-Postgres tests skipped offline; `407` total] + **8** frontend `vitest`) and **~204 ms p95** retrieval latency over 10k chunks

---

## Real Docs Results (FastAPI, 158 Pages, 1,366 Chunks)

| Split | n | File R@1 | File R@5 | MRR |
|---|---:|---:|---:|---:|
| **Dev** | 16 | 68.8% | 87.5% | 0.755 |
| **Test (held-out)** | 21 | 38.1% | 95.2% | 0.631 |

Heading-level R@5 on Dev is **50.0%** (stricter section-exact metric). We also evaluated `BAAI/bge-small-en-v1.5` on Dev (**81.2%** File R@5 vs MiniLM **87.5%**), so `all-MiniLM-L6-v2` was kept as the default.

---

## Answer Quality & Grounding

- **Graded Gemini answers** (pre-grounding-v3 single run):
  - **Dev (`n=16`):** 10 correct, 3 partial, 1 wrong, 2 false-refusal
  - **Test (`n=21`):** 18 correct, 2 partial, 0 wrong, 1 false-refusal (plus 2/2 `NONE` correctly refused and 2/2 exec-only `ANSWERED`)
- **Out-of-scope refusal (`n=20`, 2 runs):** **20/20** refused (`0/20 answered-galat`); **10/20** (general knowledge and creative prompts) were blocked by the `0.45` cosine guard before calling Gemini.
- **Run-to-run stability:** **9/37** questions flipped between `ANSWERED` and `INSUFFICIENT_EVIDENCE` before grounding v3; reduced to **1/9** on re-test after structured `sufficient` JSON + 1x citation retry.

---

## Permission Enforcement

Document security is enforced via SQL semi-join pushdown inside PostgreSQL before ranking or `LIMIT`—unauthorized chunks never reach retrieval results, neighbor expansion, or the LLM prompt.

- **Real docs ACL check:** `advanced/settings.md` and `tutorial/security/oauth2-jwt.md` were restricted to `group_executives`: **0 leaks** to `employee_42` (`group_engineering`), and **2/2 answered** for `group_executives`.

---

## Architecture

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

Run the automated test suites (**396 passed, 11 skipped** offline in `rag-python` [`407` total with live `test_knowledge` PostgreSQL] + **8 passed** in `frontend`):

```powershell
# Backend (Windows PowerShell):
cd rag-python; .\.venv\Scripts\python.exe -m pytest tests

# Backend (Linux / macOS):
cd rag-python && pytest tests

# Frontend (Vitest):
cd frontend && npm test
```

### Sample `/ask` Output

**Authorized user (`employee_42`, `group_engineering`):**
```json
{
  "question": "How was NullPointerException fixed in DC-1890?",
  "answer": "To fix the `NullPointerException` in DC-1890, `PaymentValidationService` was updated to validate card tokens defensively and return an HTTP 400 Bad Request instead [1].",
  "citations": [
    {
      "sourceType": "EMAIL",
      "title": "Fix null verification in payment card validation (DC-1890)",
      "url": "https://mail.company.internal/mail/employee_41/inbox/msg-1890"
    }
  ],
  "confidence": "MEDIUM",
  "status": "ANSWERED"
}
```

**Unauthorized user (`employee_42` asking about an executives-only doc):**
```json
{
  "question": "How do I read a database URL from a .env file?",
  "answer": "I do not have sufficient authorized documentation or evidence to answer this question.",
  "citations": [],
  "confidence": "LOW",
  "status": "INSUFFICIENT_EVIDENCE"
}
```

---

## Real vs. Mocked Components

| Component | Status | Details |
|---|---|---|
| **Embeddings & Vector Index** | **Real** | Local `sentence-transformers/all-MiniLM-L6-v2` (384d) + `pgvector` HNSW (`ef_search=200`). |
| **Lexical & Hybrid RRF** | **Real** | PostgreSQL `tsvector` GIN + query-routed RRF ($k=60$) + `chunk_index + 1` neighbor expansion. |
| **Pushdown Security & RBAC** | **Real** | SQL semi-join ACL filtering inside PostgreSQL before `LIMIT`; signed JWTs in `prod` mode. |
| **LLM Provider Layer** | **Real (`gemini`) / Mock default** | `mock-grounded-v1` default for CI (`396` offline / `407` total backend tests); live `gemini-3.5-flash-lite` verified on real docs; `anthropic` implemented. |
| **Web Frontend** | **Real** | React + Vite + Tailwind UI (`frontend/`) + Express JWT demo proxy (`server.mjs`), covered by `8` Vitest tests. |
| **Reranking** | **Graph boost ON / Cross-Encoder OFF** | `DeterministicReranker` (`EXPERIMENTAL_GRAPH_BOOST = True`) runs by default (+0.00 pp R@5 gain); `CrossEncoderReranker` defaults to `off`. |
| **Corpus & Connectors** | **Real Docs + Fixtures** | `app.cli.ingest_docs` (158 FastAPI `.md` files / 1,366 chunks), live GitHub API (`sync_real_github.py`), plus JSON fixtures. |

---

## Scale and Security Benchmark (Synthetic Data)

*10k template data, for speed and security, not quality:*

| Evaluation Dimension | Headline Result | Metric Details & Confidence Intervals | Source File |
|---|:---:|---|---|
| **Headline Retrieval (Pooled 90 Queries)** | **76.1% R@5** | **52.5% R@1**, **76.1% R@5 [67.8%, 83.9%]**, **0.7800 MRR**, **0.7515 nDCG@10**, **p50/p95: 174.8 / 203.9 ms** | [`pooled_90_results.json`](data/evaluation/results/pooled_90_results.json) |
| **Dev vs. Held-Out Generalization** | **Dev 74.2% R@5 / Held-out 80.0% R@5** | Dev (60): **0.7450 MRR**; Held-Out (30): **0.8500 MRR**, **0.7933 nDCG@10** | [`ablation_v2_results.json`](data/evaluation/results/ablation_v2_results.json), [`heldout_v2_results.json`](data/evaluation/results/heldout_v2_results.json) |
| **Permission Leak Rate** | **0.0%** | **0 leaks / 500 adversarial scale queries**; **0 leaks / 12 denied-identity queries** (512 total) | [`scale_benchmark_results.json`](data/evaluation/results/scale_benchmark_results.json) |
| **Multi-Hop Citation Coverage** | **76.7%** *(mock LLM, not a quality measure)* | Single-shot `/ask` (**194.2 ms**) vs `/agent/ask` (**393.7 ms**) on `mock-grounded-v1` | [`agent_eval_results.json`](data/evaluation/results/agent_eval_results.json) |

---

## Limitations & Known Failures

<details>
<summary>Click to expand known limitations and failure modes</summary>

- **Small sample size:** Evaluated on `n=16` dev and `n=21` test queries; the test set was easier than dev and has now been seen.
- **Dev-tuned fixes:** Chunker, snippet limits, and context expansion were tuned on dev, so dev metrics are slightly optimistic.
- **Rank-1 precision:** Retrieval usually finds the right file (`95.2%` R@5 on test) but often not at rank 1 (`38.1%` R@1).
- **Vocabulary mismatch:** MiniLM struggles when phrasing differs from doc headings (e.g., *"share logic"* vs *"dependency"* on dev Row 5, *"startup code"* vs *"lifespan"* on dev Row 7).
- **Chunk truncation & splits:** `714 / 2,293` `DOCS` chunks exceed MiniLM's `256`-token `max_seq_length` (truncated at embedding time), and intro prose vs code examples split across chunks, causing incomplete answers.
- **Single-LLM, single-run grading:** Answer quality was tested only on `gemini-3.5-flash-lite`, and graded counts reflect a single run.
- **Cosine threshold scope:** The `0.45` cosine guard was calibrated on 37 questions; near-docs OOS queries (e.g., *"Django ORM with FastAPI"*) still reach the LLM and rely on prompt refusal.
- **External LLM dependency:** Chunks are sent to the Gemini API; enterprise production deployments require paid/enterprise data terms or a self-hosted model.
- **Connectors & auth:** Slack/Email connectors use local JSON fixtures, PDF attachments are not ingested, and JWT group claims remain stale until token expiry.

</details>

---

## Detailed Documentation

- [`data/evaluation/docs_eval/results/results_final.md`](data/evaluation/docs_eval/results/results_final.md): Dev vs Test retrieval (`MiniLM` vs `bge-small`), Gemini grades, and permission checks.
- [`data/evaluation/docs_eval/results/results_grounding_v3.md`](data/evaluation/docs_eval/results/results_grounding_v3.md): Structured `sufficient` grounding, cosine guard (`0.45`), and 20-query OOS evaluation.
- [`data/evaluation/docs_eval/results/results_docs_v3.md`](data/evaluation/docs_eval/results/results_docs_v3.md): Context expansion (`chunk_index + 1`), file-level vs heading-level retrieval, and Part A sanity checks.
- [`docs/eval_history/README.md`](docs/eval_history/README.md): Intermediate evaluation runs kept for history.
- [`docs/EVALUATION.md`](docs/EVALUATION.md): Full pooled 90-query synthetic ablation and OR vs AND EXPLAIN deep-dive.
- [`docs/LOAD_TEST.md`](docs/LOAD_TEST.md): Concurrency limiter, 503 backpressure, and Locust load test results.
- [`docs/AGENT.md`](docs/AGENT.md): Multi-step agent architecture, security invariants, and tool catalog.
- [`docs/SECURITY.md`](docs/SECURITY.md): Pushdown SQL ACL design, production JWT auth, and leak test results.
- [`docs/performance.md`](docs/performance.md): PostgreSQL query execution plans, HNSW index usage, and EXPLAIN ANALYZE.
- [`docs/experiments.md`](docs/experiments.md): Parameter sweeps, Cross-Encoder latency/recall trade-offs, and graph boost findings.
