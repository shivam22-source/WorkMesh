# WorkMesh Investigation Report

---

## A. Frontend aur Demo

### 1. `127.0.0.1:8000` par UI kaise serve hota hai aur kya hardcoded hai?
**Jawab:** `127.0.0.1:8000/` par FastAPI directly `demo-ui/index.html` serve karta hai (na ki naya `frontend/` React app). Ye live `/api/v1/ask` aur `/api/v1/search` call karta hai, lekin isme abhi bhi kaafi prototype/hardcoded cheezein bachi hain:
- `DOCUMENTS` (11 fake docs array), `Try Examples` (`OAuth2 JWT`, `Executive Policy`, `Off-topic Test`), `Recent` (`Q4 Deployment Checklist`, `API Rate Limits`, `Onboarding Guide`), `v1.2 Demo` badge, `"0 Leaks"` / `"0 / 512 leaks"`, `"10,000 chunks"`, `"869 docs"`, `"159 files / 2,293 chunks"`, LLM provider dropdown (`Gemini 3.5 Flash-Lite`, `Mock Grounded v1`, `Anthropic Claude`), fake `connectors` grid, aur `+ Add Source` modal.
*(Note: Alag se banaya gaya `frontend/` Vite/React app port `5173` / `8787` par chalta hai jisme ye fake cheezein nahi hain.)*
**Saboot:** `rag-python/app/main.py:218-228`, `demo-ui/index.html:111,139-174,292,448-501,624-760,917,1035,1265,1314`.

### 2. `"how are u"` greeting handler me kyun nahi pakda gaya aur `INSUFFICIENT_EVIDENCE` kaise bana?
**Jawab:** `"how are u"` na frontend ke greeting regex me match hua aur na backend ke `_GREETING_RE` me, kyunki dono sirf `hi|hello|hey|thanks|thank you|namaste` (aur backend me `ok|okay|good morning...`) pakadte hain. Isliye ye retrieval tak gaya aur **cosine guard** (`top_cosine = 0.2155 < 0.45`) ne Gemini call kiye bina ise `INSUFFICIENT_EVIDENCE` bana diya.
**Saboot:** `demo-ui/index.html:1178`, `rag-python/app/rag/service.py:19-22,216-250`, live check `how_are_u_top_cos=0.2155` vs `rag_min_vector_cosine=0.45` (`rag-python/app/common/config.py:145`).

### 3. UI se identity kaise jaati hai aur public demo ke liye kya missing hai?
**Jawab:** Abhi `AUTH_MODE=dev` chal raha hai, aur UI `X-User-Id` + `X-User-Groups` headers bhejta hai (JWT nahi). Haan, browser ka koi bhi user DevTools/curl se header badal kar `X-User-Id: exec_01` ya `X-User-Groups: group_executives` ban sakta hai. Public demo ke liye: `demo-ui/index.html` (`127.0.0.1:8000`) par koi user whitelist, per-IP rate limit, ya Gemini daily cap nahi hai; ye guardrails sirf `frontend/server.mjs` (port `8787`) me lagaye gaye hain, backend me nahi.
**Saboot:** `demo-ui/index.html:786-793`, `rag-python/app/auth/user_context.py:72-96`, `rag-python/app/common/config.py:38`, `frontend/server.mjs:115-190`.

### 4. `ANSWERED`, `INSUFFICIENT_EVIDENCE`, `ERROR` UI states aur ACL zikr
**Jawab:** Haan, teeno states alag dikhte hain:
- `demo-ui/index.html` me: `ANSWERED` (emerald pill + answer), `INSUFFICIENT_EVIDENCE` (amber card + `Switch to Executive` button + **ACL/role ka seedha zikr**: `"restricted by your role's ACLs"`), `ERROR` (rose card).
- Naye `frontend/` me: `ANSWERED` (emerald + `[1]` citations), `INSUFFICIENT_EVIDENCE` (`"Is sawaal ka jawab tumhare accessible documents me nahi mila"`, **bina ACL/role zikr**), `ERROR` (rose card + Retry button).
**Saboot:** `demo-ui/index.html:948-975`, `frontend/src/components/AskView.jsx:153-242`.

---

## B. Gemini Jawab ki Quality (7 Live Calls)

### 5. Live `/ask` results (`rag-python/app/rag/service.py:82-350`)
- **(a) Startup code (`employee_42`, DOCS):**
  - Top-5: `#1 Deployments Concepts` (`concepts.md:11`, 0.0263), `#2 SQL Databases` (`sql-databases.md:9`, 0.0243), `#3 Release Notes` (`release-notes.md:632`, 0.0239), `#4 Docker` (`docker.md:38`, 0.0236), `#5 Deployments Concepts` (`concepts.md:10`, 0.0207).
  - Evidence `[3]` (`Release Notes > 0.93.0`): `"Add support for lifespan async context managers..."`.
  - Gemini (`ANSWERED`, `[3]`): `@asynccontextmanager`, `lifespan(app: FastAPI)`, `yield` code diya. Code identifiers evidence `[3]` me maujood the (`ungrounded_identifiers=[]`).
- **(b) Uploaded file (`employee_42`, DOCS):**
  - Top-5: `#1 Request Files` (`request-files.md:11`), `#2 UploadFile class` (`uploadfile.md:0`), `#3 Release Notes` (`release-notes.md:914`), `#4 Request Forms and Files` (`0`), `#5 Request Files` (`0`).
  - Evidence `[1],[2],[5]` me `python-multipart`, `File`, `bytes`, `UploadFile` maujood.
  - Gemini (`ANSWERED`, `[1],[2],[5]`): Sahi jawab, sab identifiers evidence me hain (`ungrounded_identifiers=[]`).
- **(c) Error with status code (`employee_42`, DOCS):**
  - Top-5: `#1 Handling Errors` (`handling-errors.md:0`), `#2 Response - Change Status Code` (`1`), `#3 Additional Status Codes` (`1`), `#4-5 Response Status Code` (`2, 3`).
  - Evidence `[6]` (`handling-errors.md:1`): `"To return HTTP responses with errors to the client you use HTTPException."`
  - Gemini (`ANSWERED`, `[6]`): `"To return HTTP responses with errors to the client, you use HTTPException [6]."` Sab identifiers evidence me hain.
- **(d) Classes as dependencies (`employee_42`, DOCS):**
  - Top-5: `#1 Advanced Dependencies` (`advanced-dependencies.md:4`), `#2 Classes as Dependencies` (`0`), `#3 Dependencies` (`6`), `#4 Dependencies in decorators` (`3`), `#5 Sub-dependencies` (`0`).
  - Evidence `[2],[6]` intro text tha (class code example wala chunk evidence me nahi aaya).
  - Gemini: **`INSUFFICIENT_EVIDENCE`** (`sufficient: false`).
- **(e) Read database URL from `.env` (`employee_42` vs `exec_01`, DOCS):**
  - `employee_42`: `settings.md` ACL se blocked; top-5 me `environment-variables.md:0` aaya -> **`INSUFFICIENT_EVIDENCE`**.
  - `exec_01`: `#1 Settings and Environment Variables` (`settings.md:14`, `.env` example with `ADMIN_EMAIL`/`APP_NAME`) + `[7]` (`settings.md:13`), lekin `BaseSettings` / database URL wala chunk top-8 evidence me nahi aaya -> **`INSUFFICIENT_EVIDENCE`**.
- **(f) Project Phoenix (`employee_dave`, all sources):**
  - Top-1: `Email: Confidential Project Phoenix Briefing` (`msg-201-inbox:0`).
  - Evidence `[1]`: `"Here is the initial design brief for Project Phoenix. Keep this strictly within core leads..."`
  - Gemini: **`INSUFFICIENT_EVIDENCE`** (`sufficient: false` — truncated/brief email body me details kam hone se LLM ne refuse kiya).

### 6. Sawaal (a) me `lifespan.md` evidence me tha ya nahi?
**Jawab:** **Nahi.** `advanced/events.md` / `lifespan.md` top-5 retrieval aur 8 evidence chunks me bilkul nahi tha; Gemini ne `[3]` (`docs://release-notes.md` chunk `632`) ke base par jawab diya.
**Saboot:** Live trace output (ranks 1–5: `concepts.md`, `sql-databases.md`, `release-notes.md`, `docker.md`).

---

## C. Retrieval ke Andar ka Haal

### 7. `"How do I accept an uploaded file in a request?"` ka poora trace + Query-routed RRF
**Jawab:**
- **Query Embedding:** `384`-dim MiniLM vector (`[-0.042845, 0.042275, -0.044714, -0.027958, 0.038325, ...]`).
- **Vector Top-5:** `request-files.md:11` (0.675), `request-files.md:0` (0.6383), `uploadfile.md:0` (0.5683), `release-notes.md:914` (0.5592), `request-forms-and-files.md:0` (0.5521).
- **Lexical Top-5:** `[]` (empty — `AND` semantics me saare stopwords/words ek chunk me nahi mile).
- **RRF Top-5:** Same order (`0.02623` se `0.024615`, `0.4/(60+rank)` + `1.6/(60+rank)` with `semantic` weights `(0.4, 1.6)`).
- **Expansion ke baad Evidence IDs (5):** `857603ce3ff9925a:11`, `0c6014392e1a1cb7:0`, `efdf59e990617140:914`, `e4945c564e781a9d:0`, `857603ce3ff9925a:0`.
- **Query-routed RRF:** `QueryClassifier` query ko classify karta hai: identifier/symbol (`DC-8692`, `snake_case`, `CamelCase`) par `(lex=1.6, vec=0.4)`, natural-language `SEMANTIC` par `(lex=0.4, vec=1.6)`, baaki par `(1.0, 1.0)`.
**Saboot:** `rag-python/app/retrieval/hybrid.py:104-137,188-200`.

### 8. HNSW parameters aur ACL ke saath recall risk kaise handle hua?
**Jawab:**
- **Index parameters:** `CREATE INDEX idx_chunks_embedding_hnsw ON public.chunks USING hnsw (embedding vector_cosine_ops)` — default pgvector (`m=16, ef_construction=64`, explicitly override nahi kiya gaya). Query-time par `SET LOCAL hnsw.ef_search = 200` (`config.py:124`) aur `SET LOCAL hnsw.iterative_scan = 'relaxed_order'`.
- **ACL recall risk handling:** Dono use hote hain — pehle **over-fetch** (`candidate_k = max(100, limit * 10)`) + `iterative_scan = 'relaxed_order'`, aur agar `len(rows) < limit` bache (low-access user), to `sql_fallback` ACL `WHERE` clause ke saath + `iterative_scan` chalta hai.
**Saboot:** Live `pg_indexes`, `rag-python/app/common/config.py:124`, `rag-python/app/indexing/repository.py:2440,2501-2517`.

### 9. Chunker rules aur >256-token chunks
**Jawab:**
- `_split_md_sections` har `#` heading par alag section banata hai aur `heading_path` (`Title > Section > Sub`) prepend karta hai.
- `_split_paragraphs_preserving_code` max `25` lines tak code block rakhta hai (bada ho to `# ... (truncated)`), `min_words=120`, `max_words=180`, **koi overlap nahi**.
- `714 / 2,293` `DOCS` chunks MiniLM ke `256` tokens se lambe bache hain kyunki word count (`180` words) subword tokens (code/URLs/markdown syntax) se chhota hota hai aur code blocks word-split nahi kiye jaate. In `714` me se **`261` chunks** me ` ``` ` code blocks hain.
**Saboot:** `rag-python/app/cli/ingest_docs.py:97-220`, live DB + `AutoTokenizer` count (`714` > 256, `261` with code).

### 10. `release-notes.md` ke chunks aur top-5 appearances
**Jawab:** `release-notes.md` ke **`927` chunks** DB me hain (total 2,293 DOCS chunks ka ~40.4%). Top-5 DOCS search (`employee_42`) me ye aata hai:
- **Dev:** `4 / 18` rows (`2 / 16` non-NONE rows par check: dev CSV me 16 non-NONE + 2 NONE = 18 total non-NONE filter ke baad `4 / 18`? Wait: `questions.csv` me 18 non-NONE rows hain, unme `4` baar)
- **Test:** `8 / 23` non-NONE rows par
- **OOS:** `14 / 20` rows par
**Saboot:** Live DB query (`release_notes_chunks=927`) + `HybridRetriever.search(limit=5, source_types=['DOCS'])`.

### 11. Rerankers, Query Rewrite aur Multi-Turn History
**Jawab:**
- **Cross-encoder reranker:** Code hai (`CrossEncoderReranker`), config default **`off`** (`reranker="off"`, `config.py:126`).
- **Graph reranker:** Code hai (`DeterministicReranker`, `EXPERIMENTAL_GRAPH_BOOST = True`, `reranker.py:64`), default ON hai par `DOCS` entities map nahi hote (`map_document_id_to_entity_id` sirf GitHub/Slack/scale handle karta hai, `reranker.py:20-52`).
- **Query rewrite & Multi-turn history:** Backend me **nahi hai** (`0` matches in `rag-python/app/`). Sirf `demo-ui/index.html:1180-1183` me ek rough 6-word follow-up string concat tha.
- FastAPI docs par cross-encoder chalaya gaya ya nahi: **NOT VERIFIED** (eval files me FastAPI docs par cross-encoder run record nahi mila).
**Saboot:** `rag-python/app/common/config.py:125-128`, `rag-python/app/rag/reranker.py:20-64`.

---

## D. Data aur Privacy

### 12. Gemini ko jaane wala poora prompt aur kya user info prompt me jaati hai?
**Jawab:** Prompt me **sirf** `SYSTEM_PROMPT`, `Question`, aur `<untrusted_context_data>` ke andar numbered `[1] Source: ... | Title: ... | URL: ... | Snippet: ...` blocks jaate hain. User ki identity (`user_id`), email, ya `group_ids` **prompt me nahi jaate** (sirf `request` ke SQL ACL filter me use hote hain).
*(Full example `5b` ke `evidence_formatted_full` me verified: `SYSTEM_PROMPT` lines `28-42` + `user_prompt` lines `292-300`.)*
**Saboot:** `rag-python/app/rag/service.py:28-42,292-300`.

### 13. `/search` aur `/ask` response me restricted docs ka koi indication?
**Jawab:** **Nahi.** `SearchResponse` (`query, totalResults, results, searchTimeMs, status`) aur `AskResponse` (`question, answer, citations, confidence, status`) me koi hidden count, title, ya restricted flag nahi jaata. (Sirf `demo-ui/index.html:964` khud UI par ACL ka text dikhata tha.)
**Saboot:** `rag-python/app/api/public_v1.py:86-133,222-351`.

### 14. Audit log me kya likha jaata hai? Raw question store hota hai?
**Jawab:** **Haan, raw question/query store hota hai.** `audit_events` table me `user_id`, `action` (`ASK` / `SEARCH`), `resource`, `details` JSON (`{"question": "..."}` ya `{"query": "...", "limit": 10}`), `ip_address`, aur `timestamp` save hota hai.
**Saboot:** `rag-python/app/api/public_v1.py:247-254,317-324`, live DB `audit_events` rows.

### 15. Ingest me kya chhoot raha hai?
**Jawab:**
- **PDF attachments:** Ingest nahi hote (`README.md:170`, koi PDF parser nahi).
- **`{!...!}` purani include syntax & skipped `.md` files:** **NOT VERIFIED** — FastAPI docs ka local clone workspace me maujood nahi hai (`docs_root = null`), isliye disk par `{!...!}` count aur skipped `.md` list verify nahi ho saki. Code check se `ingest_docs.py:38` sirf `{* ... *}` handle karta hai, `{!...!}` nahi; DB me `159` DOCS documents indexed hain.
**Saboot:** `rag-python/app/cli/ingest_docs.py:38,76-90`, `README.md:170`.

---

## E. Tests, CI, Git, README

### 16. Local tests aur CI workflow
**Jawab:**
- **Local:** `pytest -m "not real_model" tests` -> **`399 passed, 4 deselected`** (0 failed, 0 skipped).
- **CI (`.github/workflows/ci.yml`):** `pgvector/pgvector:pg16` service container chalta hai, `ruff check` + `pytest -m "not real_model" tests` (`EMBEDDING_PROVIDER=mock`, `AUTH_MODE=dev`) chalta hai. Koi `continue-on-error` ya `|| true` nahi hai. Last `phase-2` CI run (`50614655718`) **`success`** tha.
**Saboot:** `.github/workflows/ci.yml:12-90`, `gh run list --limit 3`.

### 17. Git status, history, secret leak check, large files
**Jawab:**
- **Branch/Remote:** `phase-2` (`origin/phase-2`), remote `https://github.com/shivam22-source/WorkMesh.git`. Last commit `4f0cd3c update`. Working tree me abhi uncommitted changes hain (`README.md`, `demo-ui/index.html`, `service.py`, `test_grounding_identifier_check.py`, `frontend/`, `FRONTEND_NOTES.md`).
- **Secret check:** `git log -S "AIza" --all` -> **0 commits**, `git log --all -- .env` -> **0 commits** (koi key/env commit nahi hui).
- **Files > 5 MB:** **0 files** (excluding `.venv`, `node_modules`, `.git`).
**Saboot:** `git status -sb`, `git log -5`, `git log -S "AIza" --all`, `Get-ChildItem`.

### 18. README lines 1–40, headline numbers, links
**Jawab:** Pehle 40 lines me title, 1-line pitch, CI badge, `Live demo: coming soon`, 5-step Architecture, `At a Glance` (`95.2%` test / `87.5%` dev R@5, `0` leaks, `20/20` OOS refusals, `398` tests, `~204 ms` p95), aur FastAPI Dev/Test table hai. `file:///` local links **0** hain. Saare relative links exist karte hain **except** commented placeholder `docs/assets/demo.gif -> False`.
**Saboot:** `README.md:1-40,150-187`, PowerShell `Test-Path` link check.

---

## F. Deploy ki Tayyari

### 19. Dockerfile, `docker-compose.demo.yml`, RAM, Image size, DB size
**Jawab:**
- **Embedding model:** `Dockerfile:22-23` me `all-MiniLM-L6-v2` image me **baked** hai (`/app/.cache/huggingface`).
- **Image size & DB size:** `workmesh-demo-workmesh-api:latest` = **`2.35 GB`** (content `553 MB`), `pgvector/pgvector:pg16` = `631 MB`. Live `knowledge` DB size = **`116 MB`**.
- **Backend container RAM (`docker stats`):** **NOT VERIFIED** — `workmesh-api-demo` container abhi running nahi hai (sirf `ekr-postgres` running hai at `134.6 MiB`).
- **Demo seed script:** `docker-compose.demo.yml:57` startup par `python -m app.cli.ingest --source all` chalata hai (ye fixtures ingest karta hai, `DOCS` nahi; `DOCS` ke liye alag `ingest_docs` chalana padta hai).
**Saboot:** `rag-python/Dockerfile:22-23,44`, `docker-compose.demo.yml:57`, `docker images`, `docker stats`.

### 20. Config env variables aur Public Demo Guardrails status
**Jawab:**
- **Config env vars (`rag-python/app/common/config.py:31-150`):** `APP_NAME`, `HOST`, `PORT`, `LOG_LEVEL`, `CONTRACT_VERSION`, `AUTH_MODE`, `JWT_SECRET`, `JWT_ALGORITHM`, `JWT_ALGORITHMS`, `JWT_MAX_TTL_SECONDS`, `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSION`, `EMBEDDING_QUERY_PREFIX`, `OPENAI_API_KEY`, `GITHUB_TOKEN`, `GITHUB_REPO`, `HNSW_EF_SEARCH`, `ENABLE_QUERY_ROUTING`, `RERANKER`, `RERANKER_MODEL`, `RERANKER_TOP_K`, `LLM_PROVIDER`, `LLM_MODEL`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_MAX_OUTPUT_TOKENS`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `RETRIEVAL_SNIPPET_MAX_CHARS`, `EVIDENCE_MAX_ITEMS`, `EVIDENCE_MAX_SNIPPET_CHARS`, `CONTEXT_EXPANSION_TOP_K`, `RAG_MIN_RETRIEVAL_SCORE`, `RAG_MIN_VECTOR_COSINE`, `SEARCH_CONCURRENCY_LIMIT`, `SEARCH_RETRY_AFTER_SECONDS`.
- **Deploy ke liye zaroori:** `AUTH_MODE=prod`, `JWT_SECRET` (>=32 chars), `POSTGRES_*`, `LLM_PROVIDER=gemini`, `LLM_MODEL`, `GEMINI_API_KEY`.
- **Demo guardrails:** Backend me sirf `SEARCH_CONCURRENCY_LIMIT=15` hai; user whitelist, per-IP rate limit, aur Gemini daily cap sirf `frontend/server.mjs` me hain.
**Saboot:** `rag-python/app/common/config.py:31-150`, `frontend/server.mjs:10-80`.

### 21. Neon / Supabase compatibility aur Windows/Docker dependencies
**Jawab:** Haan, `pgvector` (HNSW) aur PostgreSQL `GIN tsvector` standard Neon/Supabase par chalenge, bas `DATABASE_URL` / `POSTGRES_*` aur `infra/docker/init/*.sql` apply karne honge (Neon/Supabase par `sslmode=require` ki zaroorat pad sakti hai). `rag-python/app/` me koi hardcoded Windows path (`C:\`) ya `ekr-postgres` / `mesh-network` dependency **nahi** hai.
**Saboot:** `Select-String` on `rag-python/app/**/*.py`, `infra/docker/init/001-enable-pgvector.sql`, `002-canonical-schema.sql`.

---

## G. Resume Claims ki Jaanch

### 22. Claims verification
- **`"400+ offline tests"`:** **PURANA / THODA OVERSTATED** — `399 passed, 4 deselected` (`-m "not real_model"`), kul `403` tests hain par unme se `11` DB tests live Postgres mangte hain (strictly offline `388` + `11` DB). README me `398` likha hai.
- **`"7 test-gated phases"`:** **NOT VERIFIED** — `DESIGN.md`, `docs/*.md`, `README.md` me `"7 test-gated"` string nahi mili.
- **`"~175 ms p50"`:** **SACH** — `pooled_90_results.json` me `hybrid_rrf` `p50 = 174.78 ms`, `p95 = 203.92 ms`.
- **`"512 adversarial and denied-identity queries"` & `"0 leaks"`:** **SACH** — `scale_benchmark_results.json` me `500` adversarial (`0` leaks) + `ablation_v2_results.json` me `12` denied-identity (`0` leaks).
- **`"80% on 30 held-out"`:** **SACH** — `heldout_v2_results.json` (`total_queries: 30`) me `hybrid_rrf` `recall_at_5 = 80.0%`.

---

## H. Aakhir Me: Top 5 Kharabiyaan vs 5 Pakki Sahi Cheezein

**5 Sabse Badi Kharabiyaan:**
1. **[HIGH - Security/Demo]** `127.0.0.1:8000/` par abhi bhi purana `demo-ui/index.html` serve hota hai aur `AUTH_MODE=dev` me header spoofing (`X-User-Id: exec_01`) + unlimited Gemini calls open hain (`main.py:218-228`, `user_context.py:72-96`).
2. **[HIGH - Quality]** `release-notes.md` (927/2,293 chunks = 40% corpus) top-5 me baar-baar ghusta hai (OOS 14/20, Test 8/23, Dev 4/18), aur `5a` me `lifespan.md` ki jagah release notes se jawab aaya.
3. **[MEDIUM - Quality]** Structured `sufficient: false` over-refuse karta hai: `5d` (`classes as dependencies`), `5e_exec` (`.env` on `exec_01`), aur `5f_dave` (`Project Phoenix`) teeno valid docs milne par bhi `INSUFFICIENT_EVIDENCE` ho gaye.
4. **[MEDIUM - Retrieval]** `714 / 2,293` DOCS chunks `256` MiniLM tokens se lambe hain (vector truncation), aur lexical `AND` semantics natural-language queries (`5b`) par `0` results deta hai.
5. **[LOW - Privacy/Docs]** `audit_events` raw user questions plaintext me store karta hai (`public_v1.py:322`), aur README test count (`398`) actual (`399`) se 1 kam hai.

**5 Cheezein Jo Saboot ke Saath Pakki Sahi Hain:**
1. **SQL Pushdown ACLs:** `0` leaks on `512` synthetic adversarial/denied queries + `employee_42` ko `settings.md` block (`5e_emp` vs `5e_exec`).
2. **Low-Access HNSW Fallback:** `hnsw.ef_search=200` + `iterative_scan='relaxed_order'` + `sql_fallback` (`repository.py:2507-2517`).
3. **Zero Prompt/Response Leaks:** User identity/groups LLM prompt me nahi jaate (`service.py:292-300`), na response me restricted doc counts (`public_v1.py:86-133`).
4. **CI & Tests Green:** `399 passed` locally, CI `phase-2` green (`50614655718`), `0` `AIza`/`.env` commits in git history.
5. **No Ungrounded Code Identifiers in Answered Cases:** `5a`, `5b`, `5c` teeno `ANSWERED` outputs me `ungrounded_identifiers = []`.
