# WorkMesh FastAPI DOCS & Live Gemini Evaluation

## 1. Verdict

Retrieval par `employee_42` ke 16 engineering-accessible questions par **R@1 = 31.2% (5/16)**, **R@5 = 68.8% (11/16)**, aur **MRR = 0.4578** mila.
Permission isolation (`settings.md`, `oauth2-jwt.md` sirf `group_executives`) aur Part A ke teeno sanity tests (`DC-8692` approval, `employee_dave`, `employee_carol`) 100% pass hue.
Live Gemini ne `BackgroundTasks`, `CORS`, `UploadFile`, `TestClient`, `Docker`, aur `WebSockets` par clean, grounded answers diye aur `scikit-learn` par sahi refusal diya.
Lekin 9 engineering questions par Gemini ne `INSUFFICIENT_EVIDENCE` diya aur `APIRouter` adhoora raha, kyunki `HybridRetriever` har chunk ke snippet ko ~300 chars par trim karta hai jisse heading path ke baad ka code/text kat gaya.
Saath hi, `all-MiniLM-L6-v2` ka `max_seq_length` **256 tokens** hai jisse **797/853 `DOCS` chunks** embedding ke waqt truncate hue, aur Row 19 (`rate limiting`) ne `DOCS` filter na hone se synthetic GitHub/Slack corpus se answer utha liya.

---

## 2. Summary Table

| Metric / Check | Result | Notes |
|---|---:|---|
| **R@1** (`n=16` eng gold) | **31.2% (5/16)** | Top-1 exact hit |
| **R@5** (`n=16` eng gold) | **68.8% (11/16)** | Top-5 hit (`;` multi-file supported) |
| **MRR** (`n=16` eng gold) | **0.4578** | Mean Reciprocal Rank |
| **Out-of-scope refusal** (`NONE` rows 19–20) | **Partial (1/2)** | Row 20 (`scikit-learn`) refused; Row 19 (`rate limiting`) synthetic GitHub/Slack corpus se answer ho gaya |
| **Permission test** (`settings.md`, `oauth2-jwt.md`) | **PASS (2/2)** | `employee_42`: 0 leaks; `group_executives`: dono `ANSWERED` |

---

## 3. Part A Sanity Tests

- **`DC-8692 me kisne approve kiya?` (`employee_42`):** **Sahi** — Evidence [3] (`Carol`) aur [5] (`sam-reviewer`, PR #123) dono chunks mile aur Gemini ne dono approvers sahi cite kiye.
- **`Project Phoenix kya hai?` (`employee_dave`):** **Sahi** — Email body-first fix ke baad poori body Gemini tak pahunchi; email mein sirf *"initial design brief... Keep this strictly within core leads"* tha aur Gemini ne bina invent kiye wahi bataya.
- **`Project Phoenix kya hai?` (`employee_carol`):** **Sahi** — `employee_carol` ke retrieved chunks mein Project Phoenix doc nahi tha (sirf DC-8692 emails), aur Gemini ne `INSUFFICIENT_EVIDENCE` diya.

---

## 4. Galat ya Adhoore Gemini Jawab

- **Row 3 (`How do I return an error with a specific status code from an endpoint?`):**
  - **Gemini ka jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun galat:** `tutorial/handling-errors.md` retrieve nahi hua / ~300-char snippet trim ki wajah se `HTTPException` example LLM tak nahi pahuncha.
- **Row 5 (`How can I share logic like pagination parameters across many endpoints?`):**
  - **Gemini ka jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun galat:** `tutorial/dependencies/index.md` top-5 evidence mein nahi aaya, isliye Gemini ko `Depends` ki jaankari nahi mili.
- **Row 6 (`How do I make sure a database session is closed after the request finishes?`):**
  - **Gemini ka jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun galat:** `dependencies-with-yield.md` ke chunks top-5 mein nahi aaye (generic `scale:doc` chunks aa gaye).
- **Row 7 (`How do I run startup code once when the app starts, such as loading a model?`):**
  - **Gemini ka jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun galat:** `advanced/lifespan.md` top-5 evidence mein retrieve nahi hua.
- **Row 9 (`How do I split a large app into multiple files?`):**
  - **Gemini ka jawab:** `To split a large application into multiple files, FastAPI provides convenience tools... organize your code into a Python package with multiple modules...`
  - **Kyun adhoora:** `tutorial/bigger-applications.md` mila, par ~300-char snippet trim ki wajah se `APIRouter` wala code/section cut gaya aur answer mein `APIRouter` missing raha.
- **Row 10 (`How do I stop a response from including a user's password field?`):**
  - **Gemini ka jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun galat:** `tutorial/response-model.md` chunk `[1]` par mila, par ~300-char snippet trim ne `UserOut` / `response_model` wala hissa kaat diya.
- **Row 12 (`When should I use async def versus plain def for my endpoints?`):**
  - **Gemini ka jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun galat:** `async.md` ke chunks `[1]`, `[4]`, `[5]` par mile, par ~300-char snippet trim ki wajah se `async def` vs `def` rule wala paragraph cut gaya.
- **Row 14 (`How do I protect an endpoint so only logged-in users with a bearer token can call it?`):**
  - **Gemini ka jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun galat:** `first-steps.md` / `get-current-user.md` ki jagah `scale:doc` aur `tutorial/security/index.md` ke generic chunks top-5 mein aaye.
- **Row 15 (`How do I serve my app behind a reverse proxy with HTTPS and a path prefix?`):**
  - **Gemini ka jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun galat:** `behind-a-proxy.md` aur `https.md` chunks aaye, par ~300-char snippet trim ne `root_path` / HTTPS setup details kaat din.
- **Row 16 (`How do I keep my app restarting after a crash and use several CPU cores?`):**
  - **Gemini ka jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun galat:** `deployment/concepts.md` / `server-workers.md` top-5 mein nahi aaye.
- **Row 19 (`How do I add rate limiting to my endpoints?` — `NONE`):**
  - **Gemini ka jawab:** `Based on the provided evidence, rate limiting can be added using a SlidingWindowRateLimiter...`
  - **Kyun galat:** FastAPI docs mein rate limiting nahi hai, lekin `source_types=["DOCS"]` filter na hone se WorkMesh ne synthetic GitHub/Slack corpus (`PR #742`) se answer de diya.
- **Permission Test `oauth2-jwt.md` (`exec_01`):**
  - **Gemini ka jawab:** Password hashing aur JWT concepts bataye, par note kiya ki complete code implementation snippets mein nahi hai.
  - **Kyun adhoora:** `oauth2-jwt.md` ke chunks mile, par ~300-char snippet trim ki wajah se `create_access_token` wala poora code Gemini tak nahi pahuncha.

---

## 5. Auto-Fixed Rows & Assumptions

### Auto-Fixed Rows (`questions.csv`)
- **Row 7:** `advanced/events.md, Lifespan` → `advanced/lifespan.md, Use a lifespan context manager { #use-a-lifespan-context-manager }` (kyunki `advanced/events.md` FastAPI docs mein exist nahi karti).
- **Row 5 & Row 14 (`gold_heading`):** File ki asli headings (`Create a dependency, or "dependable" { #create-a-dependency-or-dependable }`, `Get Current User { #get-current-user }`) par update kiya gaya.

### Assumptions
- `R@1`, `R@5`, `MRR` `employee_42` ke accessible 16 gold questions (rows 1–16) par nikala gaya; rows 17–18 (`group_executives`-only) aur rows 19–20 (`NONE`) ko alag se Permission Test aur Out-of-Scope Refusal mein evaluate kiya gaya.
- Live Gemini `/ask` bina `source_types=["DOCS"]` filter ke chalaya gaya taaki real multi-tenant WorkMesh behavior test ho sake.
- `group_executives` permission test ke liye `user_id="exec_01", group_ids=["group_executives"]` use kiya gaya.
- Gemini free-tier rate limit se bachne ke liye har call ke beech 4.5 seconds ka delay rakha gaya.

---

## 6. Counts & Extra Diagnostics

- **Database Counts (`ekr-postgres`):**
  - `DOCS`: **159 documents**, **853 chunks**
  - `EMAIL`: **861 documents**, **3,360 chunks**
  - `GITHUB`: **869 documents**, **3,373 chunks**
  - `SLACK`: **859 documents**, **3,360 chunks**
  - **Total:** **2,748 documents**, **10,946 chunks** (`0` malicious docs)
- **Embedding `max_seq_length`:** `sentence-transformers/all-MiniLM-L6-v2` ka `max_seq_length` **256 tokens** hai; **797 / 853 `DOCS` chunks** 256 tokens se lambe hain (embedding ke waqt truncate hote hain).
- **Pytest 397 vs 386 passed + 11 skipped:** Jab `test_knowledge` live PostgreSQL service (`localhost:5432`) reachable nahi hota, to `test_admin_sync_and_audit.py` (1), `test_live_postgres_phase5_step2.py` (8), aur `test_permission_invariants.py` (2) ke 11 DB-dependent tests skip ho jaate hain (`386 + 11 = 397`).
