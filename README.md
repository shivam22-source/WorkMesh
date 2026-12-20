# WorkMesh

**An internal enterprise search & Q&A engine (like Glean) that guarantees employees only get answers from documents they actually have permission to see.**

[![CI](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml/badge.svg)](https://github.com/shivam22-source/WorkMesh/actions/workflows/ci.yml)

**Live demo:** coming soon
<!-- GIF placeholder: ![WorkMesh Demo](docs/assets/demo.gif) -->

### At a Glance
- **95.2% File Recall@5** on held-out FastAPI docs (`87.5%` on dev; 159 pages, 2,293 chunks)
- **0 permission leaks** on real restricted docs and **0 / 512** adversarial scale queries (SQL-level ACL pushdown)
- **20 / 20 out-of-scope refusals** (`0` hallucinated answers) via cosine guard (`0.45`) + structured Gemini grounding
- **398 automated tests** (`ruff` + `pytest`, 0 skipped) and **~204 ms p95** retrieval latency over 10k chunks

---

## What It Does

WorkMesh indexes multi-source engineering knowledge (Markdown docs, GitHub, Slack, Email) into PostgreSQL 16 + pgvector and answers user questions strictly from authorized evidence. Every query runs through a 5-step pipeline:

1. **Search:** Hybrid lexical (`tsvector` GIN) + dense vector (`all-MiniLM-L6-v2` HNSW) fused with RRF ($k=60$).
2. **Permission filter:** SQL semi-join ACL pushdown inside PostgreSQL before ranking or `LIMIT` (including `chunk_index + 1` neighbor expansion).
3. **Evidence assembly:** Top chunks + neighbors formatted within configurable snippet and item budgets.
4. **Gemini synthesis:** Grounded generation (`gemini-3.5-flash-lite`) returning structured JSON (`sufficient`, `answer`, `cited_chunk_ids`) after a `0.45` cosine guard.
5. **Citations:** Strict post-LLM citation verification (with 1x retry on omitted citations) and backticked code-identifier flagging.

---

## Real Docs Results (FastAPI, 159 Pages, 2,293 Chunks)

| Split | n | File R@1 | File R@5 | MRR |
|---|---:|---:|---:|---:|
| **Dev** | 16 | 68.8% | 87.5% | 0.755 |
| **Test (held-out)** | 21 | 38.1% | 95.2% | 0.631 |

Heading-level R@5 on Dev is **50.0%** (stricter section-exact metric). We also evaluated `BAAI/bge-small-en-v1.5` on Dev (**81.2%** File R@5 vs MiniLM **87.5%**), so `all-MiniLM-L6-v2` was kept as the default.

---

## Answer Quality & Grounding

- **Graded Gemini answers** (pre-grounding-v3 single run):
  - **Dev (`n=16`):** 10 sahi, 3 adhoora, 1 galat, 2 refused-galat
  - **Test (`n=21`):** 18 sahi, 2 adhoora, 0 galat, 1 refused-galat (plus 2/2 `NONE` `refused-sahi` and 2/2 exec-only `ANSWERED`)
- **Out-of-scope refusal (`n=20`, 2 runs):** **20/20** refused (`0/20 answered-galat`); **10/20** (general knowledge and creative prompts) were blocked by the `0.45` cosine guard before calling Gemini.
- **Run-to-run stability:** **9/37** questions flipped between `ANSWERED` and `INSUFFICIENT_EVIDENCE` before grounding v3; reduced to **1/9** on re-test after structured `sufficient` JSON + 1x citation retry.

---

## Permission Enforcement

Document security is enforced via SQL semi-join pushdown inside PostgreSQL before ranking or `LIMIT`—unauthorized chunks never reach retrieval results, neighbor expansion, or the LLM prompt.

- **Real docs ACL check:** `advanced/settings.md` and `tutorial/security/oauth2-jwt.md` were restricted to `group_executives`: **0 leaks** to `employee_42` (`group_engineering`), and **2/2 answered** for `group_executives`.

---

## Architecture

```mermaid
flowchart TD
    U["Employee / Client"] -->|"Bearer JWT :8000"| A["WorkMesh API (FastAPI)"]
    G["Connectors (GitHub, Slack, Email, Docs)"] -->|"Ingest"| A
    A --> L["Grounded LLM (Mock / Gemini / Anthropic)"]
    A --> D[("PostgreSQL 16 + pgvector<br/>Lexical GIN + Dense HNSW + Pushdown ACLs + Audit")]
```

---

## Quick Start

```bash
# 1. Start PostgreSQL and WorkMesh API
docker compose -f docker-compose.demo.yml up --build -d

# 2. Ingest a Markdown docs folder into PostgreSQL (source_type=DOCS)
cd rag-python && python -m app.cli.ingest_docs --dir /path/to/docs --env-file ../.env

# 3. Enable live Gemini in .env
# LLM_PROVIDER=gemini
# LLM_MODEL=gemini-3.5-flash-lite
# GEMINI_API_KEY=your_api_key

# 4. Query with Bearer token (or dev mode simulation header)
curl -s -X POST http://localhost:8000/api/v1/ask \
  -H "Content-Type: application/json" -H "X-User-Id: employee_42" \
  -d '{"question": "How do I run background tasks?"}'
```

Run the test suite (**398 passed** with live `test_knowledge` PostgreSQL, 4 deselected with `-m "not real_model"`):

```bash
# Linux / macOS:
cd rag-python && pytest -m "not real_model" tests

# Windows (PowerShell):
cd rag-python; .\.venv\Scripts\python.exe -m pytest -m "not real_model" tests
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
| **LLM Provider Layer** | **Real (`gemini`) / Mock default** | `mock-grounded-v1` default for CI (`398` tests); live `gemini-3.5-flash-lite` verified on real docs; `anthropic` implemented. |
| **Corpus & Connectors** | **Real Docs + Fixtures** | `app.cli.ingest_docs` (159 FastAPI `.md` files / 2,293 chunks), live GitHub API (`sync_real_github.py`), plus JSON fixtures. |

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
