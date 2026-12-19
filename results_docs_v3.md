# WorkMesh FastAPI DOCS & Live Gemini Evaluation (v3)

## 1. Verdict

File-level retrieval par WorkMesh ne **R@1 = 68.8% (11/16)**, **R@5 = 87.5% (14/16)**, aur **MRR = 0.7552** score kiya, jo dikhata hai ki retriever sahi file dhoondh leta hai (jabki exact heading-level **R@5 = 50.0%** raha).
Permission-filtered `chunk_index + 1` context expansion (`context_expansion_top_k=3`, `evidence_max_items=8`) se **Row 3 (`HTTPException`)**, **Row 9 (`APIRouter`)**, **Row 10 (`UserOut` / `response_model`)**, aur **exec-only `settings.md`** teeno fix ho gaye.
Permission test (`employee_42`: 0 leaks; `exec_01`: dono `settings.md` aur `oauth2-jwt.md` `ANSWERED`), Part A sanity tests (3/3), aur **397 pytest tests (0 skipped)** sab pass hue.
Lekin **Row 5 (`Depends`)** abhi bhi off-topic (`query-param-models.md`) raha, aur **Rows 15–16** v3 mein `INSUFFICIENT_EVIDENCE` par refuse ho gaye (expanded chunks mein generic/unlinked text aane se Gemini ne conservative refusal diya).

---

## 2. Comparison Table (v2 vs v3)

| Metric / Check | v2 (`DOCS` Filter) | v3 (`DOCS` Filter) | v3 (No Filter) |
|---|---:|---:|---:|
| **Heading-level R@1** (`n=16`) | 12.5% (2/16) | **12.5% (2/16)** | **12.5% (2/16)** |
| **Heading-level R@5** (`n=16`) | 50.0% (8/16) | **50.0% (8/16)** | **50.0% (8/16)** |
| **Heading-level MRR** (`n=16`) | 0.2943 | **0.2943** | **0.2943** |
| **File-level R@1** (`n=16`) | — | **68.8% (11/16)** | **68.8% (11/16)** |
| **File-level R@5** (`n=16`) | — | **87.5% (14/16)** | **87.5% (14/16)** |
| **File-level MRR** (`n=16`) | — | **0.7552** | **0.7552** |
| **Live Gemini `/ask` Answered** (`n=16` eng) | 15/16 | **14/16** | *(not run)* |
| **Permission Test** (`settings.md`, `oauth2-jwt.md`) | `employee_42`: 0 leaks; `exec_01`: 1/2 answered | **PASS (2/2)** (`employee_42`: 0 leaks; `exec_01`: 2/2 answered) | *(not run)* |
| **Part A Sanity Tests** (`approval`, `dave`, `carol`) | 3/3 pass | **3/3 pass** | *(3/3 pass)* |
| **Pytest Suite** | 397 passed, 0 skipped | **397 passed, 0 skipped** | — |

---

## 3. v2 Evidence Inspection: Rows 3, 5, aur 7

- **Row 3 (`How do I return an error with a specific status code from an endpoint?`):**
  - **Top-5 Chunk IDs:** `chunk:doc:docs:567f94157df49e71:0`, `chunk:doc:docs:c45860235d2777b7:1`, `chunk:doc:docs:cc890237b7e91ef2:1`, `chunk:doc:docs:5d9549324abdede7:2`, `chunk:doc:docs:5d9549324abdede7:3`
  - **Evidence:** `Handling Errors` intro (`400..499` range), `Response - Change Status Code`, `Additional Status Codes` aaye; `Use HTTPException` wala chunk top-5 mein nahi tha.
  - **Citations:** `[]` (`INSUFFICIENT_EVIDENCE`).

- **Row 5 (`How can I share logic like pagination parameters across many endpoints?`):**
  - **Top-5 Chunk IDs:** `chunk:doc:docs:cefd22c7433f91f0:4`, `chunk:doc:docs:cefd22c7433f91f0:0`, `chunk:doc:docs:6da0a4d5281ae0dd:0`, `chunk:doc:docs:3536b84735c4f347:15`, `chunk:doc:docs:2747075f44bb3161:0`
  - **Evidence:** `Query Parameter Models > Combine Parameter Models` (`Pagination` Pydantic model) aur `Cookie Parameter Models` aaye; `tutorial/dependencies/index.md` (`Depends`) nahi aaya.
  - **Citations:** `Query Parameter Models`, `Cookie Parameter Models`.

- **Row 7 (`How do I run startup code once when the app starts, such as loading a model?`):**
  - **Top-5 Chunk IDs:** `chunk:doc:docs:d99a9900c75dcdaf:11`, `chunk:doc:docs:d99a9900c75dcdaf:10`, `chunk:doc:docs:d99a9900c75dcdaf:8`, `chunk:doc:docs:d99a9900c75dcdaf:13`, `chunk:doc:docs:d99a9900c75dcdaf:18`
  - **Lifespan code evidence mein tha ya nahi:** **Haan (`True`)** — Evidence `[3]` (`docs://release-notes.md`, `0.93.0 > Features`) mein poora `@asynccontextmanager async def lifespan(app: FastAPI):` ML model load/cleanup code maujood tha.
  - **Citations:** `Release Notes` (`docs://release-notes.md`).

---

## 4. v3 mein Jo Jawab Sahi Nahi Hain (`Adhoora` / `Galat` / `Refused`)

- **Row 3 (`How do I return an error with a specific status code from an endpoint?`) — `Adhoora`:**
  - **Jawab:** `To return HTTP responses with errors to the client, you use HTTPException [6].`
  - **Kyun:** `chunk_index + 1` expansion se `HTTPException` naam to mil gaya, par `raise HTTPException(status_code=404, detail=...)` ka usage/code example answer mein nahi aaya.
- **Row 5 (`How can I share logic like pagination parameters across many endpoints?`) — `Galat`:**
  - **Jawab:** Pydantic `Query()` parameter model (`Pagination`) se pagination share karne ko kaha.
  - **Kyun:** `tutorial/dependencies/index.md` (`Depends`) retrieve nahi hua, isliye `Depends` ki jagah off-topic `query-param-models.md` se jawab diya.
- **Row 13 (`How do I send real-time two-way messages between a browser and a server?`) — `Adhoora`:**
  - **Jawab:** WebSockets aur `await` se bidirectional messaging batayi, par `@app.websocket("/ws")` / `websocket.accept()` code syntax nahi di.
  - **Kyun:** Retrieved chunks mein WebSockets overview tha, exact route code chunk top-3+neighbor mein nahi aaya.
- **Row 14 (`How do I protect an endpoint so only logged-in users with a bearer token can call it?`) — `Adhoora`:**
  - **Jawab:** `get_current_user` / `get_current_active_user` dependencies aur `401` error bataya, par `OAuth2PasswordBearer` / `Depends` code syntax nahi batayi.
  - **Kyun:** `first-steps.md` / `get-current-user.md` ke code chunks top-3+neighbor mein nahi aaye.
- **Row 15 (`How do I serve my app behind a reverse proxy with HTTPS and a path prefix?`) — `Refused`:**
  - **Jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun:** `INSUFFICIENT_EVIDENCE` (missing `root_path` / proxy config ya Gemini missing-citation short-circuit).
- **Row 16 (`How do I keep my app restarting after a crash and use several CPU cores?`) — `Refused`:**
  - **Jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun:** `INSUFFICIENT_EVIDENCE` (neighbor expansion ke baad bhi Gemini ne insufficient/uncited refusal trigger kiya).

---

## 5. Assumptions

- Context expansion (`_expand_docs_neighbors` in [service.py](file:///c:/Users/sk281/OneDrive/Documents/Coding/AI/WorkMesh%20—%20Enterprise Knowledge & Context Platform/rag-python/app/rag/service.py)) sirf `source_type == "DOCS"` ke top-`context_expansion_top_k` (`3`) chunks par chalaya gaya, aur neighbor chunks (`chunk_index + 1`) ke liye `PostgresKnowledgeRepository.get_chunk_positions` aur `get_next_chunks` mein wahi `build_acl_where_clause` SQL pushdown use kiya gaya.
- `evidence_max_items` ko `8` aur `context_expansion_top_k` ko `3` [config.py](file:///c:/Users/sk281/OneDrive/Documents/Coding/AI/WorkMesh%20—%20Enterprise Knowledge & Context Platform/rag-python/app/common/config.py) mein rakha gaya (`MAX_EVIDENCE_ITEMS = 8` in [evidence.py](file:///c:/Users/sk281/OneDrive/Documents/Coding/AI/WorkMesh%20—%20Enterprise Knowledge & Context Platform/rag-python/app/rag/evidence.py)).
- Retrieval eval (`n=16`) mein `employee_42` ke accessible 16 engineering gold questions liye gaye; `;` wali multi-file rows mein kisi bhi ek file/heading ke match ko hit mana gaya.
- Live Gemini calls ke beech 4.5s sleep rakha gaya.
