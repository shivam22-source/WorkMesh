# WorkMesh Final Notes & Assumptions

## 1. Post-Hoc Corpus Cleanup (`release-notes.md`)

- `rag-python/app/cli/ingest_docs.py` now skips `release-notes.md` (`SKIP_FILES = {"release-notes.md"}`).
- Deleted `docs://release-notes.md` from PostgreSQL (`927` chunks, `1` document, `1` source_record, `1` ACL row removed; `2,293 -> 1,366` DOCS chunks).
- **Post-hoc corpus cleanup** file-level retrieval comparison (`employee_42`, `source_types=["DOCS"]`):

| Split | n | Before R@1 | Before R@5 | Before MRR | After R@1 | After R@5 | After MRR |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Dev** | 16 | 68.8% | 87.5% | 0.7552 | 68.8% | 87.5% | **0.7604** |
| **Test** | 21 | 38.1% | 95.2% | 0.6230 | 38.1% | 95.2% | 0.6230 |

## 2. Structured Refusal Prompt Experiment (Reverted)

- Tested relaxing `SYSTEM_PROMPT` so partial evidence would set `sufficient=true` and state what was missing (`15` Gemini calls total across `9` main cases + `20` OOS).
- Main cases improved (`classes-as-dep` and `env-exec` became `ANSWERED`; `5/5` prior answered cases stayed `ANSWERED`; `phoenix-dave` & `phoenix-carol` stayed `INSUFFICIENT_EVIDENCE`).
- **However, `1/20` OOS (`"How do I schedule periodic jobs with Celery Beat in FastAPI?"`) became `ANSWERED` (`oos_answered_galat = 1`).**
- Per the strict `0/20` OOS rule, the `SYSTEM_PROMPT` edit in `rag-python/app/rag/service.py` was **reverted**.

## 3. Frontend Thread Chat & Root Route Cleanup

- Removed the legacy `demo-ui/index.html` root route from `rag-python/app/main.py`.
- Updated `frontend/src/App.jsx` and `frontend/src/components/AskView.jsx` to keep a **thread-style scrollable Q&A list** while preserving the single-turn backend notice (`"Har sawaal alag hai, pichli baat yaad nahi rehti."`).
- Added `"Ask the same question as: <other user>"` chips under each completed turn.

## 4. Security: Short-Expiry JWTs + `AUTH_MODE=prod`

- `frontend/server.mjs` mints short-expiry (`300s`, configurable via `DEMO_JWT_TTL_SECONDS`) `HS256` JWTs (`mintDemoJwt`) for the 4 whitelisted demo users (`employee_42`, `exec_01`, `employee_dave`, `employee_carol`) using `JWT_SECRET` and forwards `Authorization: Bearer <token>` (no `X-User-Id` / `X-User-Groups` headers).
- Verified via `rag-python/tests/test_prod_spoof_401.py`: in `AUTH_MODE=prod`, spoofed `X-User-Id: exec_01` without a valid JWT returns **401 Unauthorized**, while a valid signed JWT returns **200 OK**.

## 5. Rate Limit & Gemini Daily Cap Status

- **`frontend/server.mjs`:** Per-IP sliding-window rate limit (`DEMO_RATE_LIMIT_PER_MIN=20`, HTTP `429`), UTC-day `/api/v1/ask` cap (`DEMO_DAILY_ASK_CAP=200`, HTTP `429`), and user whitelist (`403`).
- **Backend (`rag-python/`):** Added `GEMINI_DAILY_CAP` (`gemini_daily_cap: int = 200` in `app/common/config.py`), enforced in `GeminiLlmProvider._consume_daily_quota()` (`app/rag/llm.py`) and mapped to HTTP `429 TOO_MANY_REQUESTS` in `app/main.py`. Concurrency limiter (`SEARCH_CONCURRENCY_LIMIT=15`, HTTP `503`) remains active.

## 6. Demo Seed Script & Container RAM

- Added `scripts/seed_demo.py`: runs `app.cli.ingest --source all --fixture` (4 fixture sources: GitHub PRs, GitHub Commits, Slack, Email — no 10k scale corpus, no injection fixtures) and optionally `app.cli.ingest_docs --dir <path>` (which skips `release-notes.md` and applies exec-only ACL to `advanced/settings.md` & `tutorial/security/oauth2-jwt.md`).
- `docker stats --no-stream workmesh-api-ram` after 1 `/api/v1/search` query on `workmesh-demo-workmesh-api:latest`: **`481.8 MiB / 7.616 GiB (6.18%)`**.

## 7. README & Tests

- Updated `README.md` test count to `399` and added the `Reranking` row accurately reflecting `DeterministicReranker` (`EXPERIMENTAL_GRAPH_BOOST = True`, default ON) and `CrossEncoderReranker` (`off` by default).
- Note: Adding `test_prod_spoof_401.py` brings the live `pytest -m "not real_model" tests` count to **400 passed, 4 deselected**.

## Assumptions

- `frontend/server.mjs` requires `JWT_SECRET` (>= 32 chars) in its environment matching the backend's `JWT_SECRET` when running against `AUTH_MODE=prod`.
- `GeminiLlmProvider` daily cap is in-memory per backend worker process (resets on restart / new UTC day).

---

## 8. English UI, Citation Mapping (`[3, 4]` vs 2 Sources), Latency Trace & Demo Matrix

### Why `[3, 4]` appeared with only 2 `citations`
- Gemini sees numbered **evidence items** `[1]..[8]` (`evidence_max_items=8`). When it cites evidence items 3 and 4 (e.g. `"[3, 4]"`), `CitationExtractor` (`rag-python/app/rag/citations.py`) compacts only the cited items into a 2-element `citations` array (`1..2`), leaving the original evidence numbers `[3, 4]` in `answer`.
- `AskView.jsx` now parses both `[3, 4]` and `[3][4]`, hides any chip whose index exceeds `citations.length`, renders inline code / fenced code / bold, and opens the clicked message's chunk modal + Sources panel.

### 3-Run Latency Trace (`"How do I accept an uploaded file in a request?"`, `employee_42`)
- **Run 1:** `wall=2237.12 ms` (`embed=19.85 ms`, `retrieval=388.47 ms`, `rerank=0.31 ms`, `evidence=0.12 ms`, `llm=1806.41 ms`, `llm_calls=1`, 0 retries)
- **Run 2:** `wall=1995.70 ms` (`embed=0.01 ms`, `retrieval=218.90 ms`, `rerank=0.10 ms`, `evidence=0.16 ms`, `llm=1736.12 ms`, `llm_calls=1`, 0 retries)
- **Run 3:** `wall=2203.43 ms` (`embed=0.00 ms`, `retrieval=160.28 ms`, `rerank=0.09 ms`, `evidence=0.09 ms`, `llm=2014.80 ms`, `llm_calls=1`, 0 retries)
- Normal warm latency is **~2.0–2.2 s** (`0` citation retries, `0` HTTP retries). An `~18.9 s` outlier occurs only on cold start (model/DB init) or Gemini `429`/transient backoff retries.

### Demo Candidate Matrix (4 Questions x 4 Users x 2 Runs, `18` Gemini calls)

| Question | `employee_42` | `employee_dave` | `employee_carol` | `exec_01` |
|---|---|---|---|---|
| What did Alex send to Bob about Project Phoenix? | answered (2/2) | answered (2/2) | refused (2/2) | refused (2/2) |
| Who gave the security approval for DC-8692? | answered (2/2) | refused (2/2) | answered (2/2) | answered (2/2) |
| How do I create a JWT access token that expires? | refused (2/2) | refused (2/2) | refused (2/2) | answered (2/2) |
| How do I accept an uploaded file in a request? | answered (2/2) | refused (2/2) | refused (2/2) | answered (2/2) |

### Post-Cleanup File-Level Eval (No Gemini)
- **Dev (`n=16`):** `R@1 = 68.8%`, `R@5 = 87.5%`, `MRR = 0.7604`
- **Test (`n=21`):** `R@1 = 38.1%`, `R@5 = 95.2%`, `MRR = 0.6230` (158 DOCS pages, 1,366 chunks)
