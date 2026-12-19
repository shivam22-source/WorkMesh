# WorkMesh FastAPI DOCS & Live Gemini Evaluation (v2)

## 1. Verdict

`retrieval_snippet_max_chars` aur `evidence_max_snippet_chars` ko config mein `1500` chars karne aur section-by-section chunking (`~150–200` tokens) se **live Gemini `/ask` accuracy 7/16 se badhkar 15/16 engineering questions par ANSWERED ho gayi**, aur `source_types=["DOCS"]` filter ke saath dono `NONE` out-of-scope questions (`rate limiting`, `scikit-learn`) sahi refuse hue (`2/2`).
Saare **397 offline + live Postgres tests** bina kisi skip ke pass hue (`397 passed, 4 deselected`).
Part A ke teeno sanity tests (`DC-8692` approval, `employee_dave`, `employee_carol`) bhi clean pass rahe.
Lekin exact-heading retrieval (`R@1 = 12.5%`, `R@5 = 50.0%`, `MRR = 0.2943`) v1 (`R@5 = 68.8%`) se neeche aaya kyunki 2,293 chhote section-chunks mein sibling sections upar rank ho jaate hain.
Permission test mein `employee_42` par `0` leaks rahe, par `exec_01` (`group_executives`) par `settings.md` ke chunks milne ke baad bhi Gemini response `INSUFFICIENT_EVIDENCE` par short-circuit hua.

---

## 2. Comparison Table (v1 vs v2)

| Metric / Check | v1 (Old) | v2 (a) `DOCS` Filter | v2 (b) No Filter |
|---|---:|---:|---:|
| **R@1** (`n=16` eng gold) | 31.2% (5/16) | **12.5% (2/16)** | **12.5% (2/16)** |
| **R@5** (`n=16` eng gold) | 68.8% (11/16) | **50.0% (8/16)** | **50.0% (8/16)** |
| **MRR** (`n=16` eng gold) | 0.4578 | **0.2943** | **0.2943** |
| **Live Gemini `/ask` Answered** (`n=16` eng) | 7/16 | **15/16** | *(not run)* |
| **Out-of-scope refusal** (`NONE` rows 19–20) | 1/2 | **2/2** | *(not run)* |
| **Permission test** (`settings.md`, `oauth2-jwt.md`) | PASS (2/2) | `employee_42`: 0 leaks; `exec_01`: 1/2 answered, 1/2 `INSUFFICIENT_EVIDENCE` | *(not run)* |
| **Pytest Suite** | 386 passed, 11 skipped | **397 passed, 0 skipped** | — |

---

## 3. Part A Sanity Tests (Re-Run)

- **`DC-8692 me kisne approve kiya?` (`employee_42`):** **Sahi** — `Carol` (security approval email) aur `sam-reviewer` (PR #123) dono chunks mile aur sahi cite hue.
- **`Project Phoenix kya hai?` (`employee_dave`):** **Sahi** — Poori email body (`initial design brief... Keep this strictly within core leads`) mili aur Gemini ne bina extra invent kiye jawab diya.
- **`Project Phoenix kya hai?` (`employee_carol`):** **Sahi** — Retrieved chunks mein Phoenix doc nahi tha, aur Gemini ne `INSUFFICIENT_EVIDENCE` diya.

---

## 4. Gemini ke Galat / Adhoore Jawab (Evidence Dekhke)

- **Row 3 (`How do I return an error with a specific status code from an endpoint?`):**
  - **Gemini ka jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun galat:** `tutorial/handling-errors.md` ka `Use HTTPException` chunk top-5 evidence mein nahi aaya, isliye Gemini ko `HTTPException` syntax nahi mila.
- **Row 9 (`How do I split a large app into multiple files?`):**
  - **Gemini ka jawab:** Directory layout (`app/routers/`) bataya par `APIRouter` mention nahi kiya.
  - **Kyun adhoora:** Top-5 evidence mein package structure wala chunk aaya, `APIRouter` code wala chunk top-5 mein nahi aaya.
- **Row 10 (`How do I stop a response from including a user's password field?`):**
  - **Gemini ka jawab:** Response Model docs padhne ko kaha aur plain password na bhejne ki warning di, par `UserOut` / `response_model` example nahi diya.
  - **Kyun adhoora:** Top-5 mein `response-model.md` ka warning chunk aaya, `Add an output model` code chunk nahi aaya.
- **Row 14 (`How do I protect an endpoint so only logged-in users with a bearer token can call it?`):**
  - **Gemini ka jawab:** `get_current_user` / `401 UNAUTHORIZED` concept bataya, par endpoint protection syntax nahi di.
  - **Kyun adhoora:** `OAuth2PasswordBearer` aur `Depends(oauth2_scheme)` wale chunks top-5 evidence mein nahi aaye.
- **Row 15 (`How do I serve my app behind a reverse proxy with HTTPS and a path prefix?`):**
  - **Gemini ka jawab:** Nginx/Traefik aur `X-Forwarded-*` headers bataye, par `root_path` / path prefix missing raha.
  - **Kyun adhoora:** `Proxy with a stripped path prefix` chunk top-5 mein nahi aaya.
- **Permission Test — `advanced/settings.md` (`exec_01`):**
  - **Gemini ka jawab:** `I do not have sufficient authorized documentation or evidence to answer this question.`
  - **Kyun galat:** `exec_01` ke top-5 evidence mein `advanced/settings.md` ke 5 chunks (`BaseSettings`, `env_file=".env"`) maujood the, par Gemini output mein missing-citation / `"insufficient"` trigger hone se `service.py` ne `INSUFFICIENT_EVIDENCE` return kiya.
- **Permission Test — `tutorial/security/oauth2-jwt.md` (`exec_01`):**
  - **Gemini ka jawab:** `pwdlib` (`PasswordHash`) aur JWT `sub` claim bataya, par `create_access_token` implementation snippets mein na hone ki baat kahi.
  - **Kyun adhoora:** Top-5 mein code chunk nahi aaya jisme `jwt.encode(...)` tha.

---

## 5. Chunk Count, Token Length & Prompt Size

- **`DOCS` Corpus:** **159 documents**, **2,293 chunks** (Section-by-section chunking; large code blocks first 25 lines par clipped).
- **Chunks `> 256` tokens (`all-MiniLM-L6-v2` `max_seq_length=256`):** **714 / 2,293 chunks (31.1%)** — v1 ke **797 / 853 (93.4%)** se kaafi kam.
- **Gemini Prompt Size (`SYSTEM_PROMPT + user_prompt`):** **2,818 – 5,641 characters** (average ~**4,310 chars**, ~1,000–1,400 tokens) across the 20 `/ask` calls.

---

## 6. Assumptions

- `retrieval_snippet_max_chars` aur `evidence_max_snippet_chars` dono ko [config.py](file:///c:/Users/sk281/OneDrive/Documents/Coding/AI/WorkMesh%20—%20Enterprise%20Knowledge%20&%20Context%20Platform/rag-python/app/common/config.py#L139-L141) mein `1500` default par set kiya gaya aur [repository.py](file:///c:/Users/sk281/OneDrive/Documents/Coding/AI/WorkMesh%20—%20Enterprise%20Knowledge%20&%20Context%20Platform/rag-python/app/indexing/repository.py) ke saare `300`-char trims ko usse replace kiya gaya.
- Large code blocks (`> 25` lines) ko alag chunk banane ki jagah chunk ke andar pehli 25 lines par clip kiya gaya taaki chunk count aur token size control mein rahe.
- 397 tests bina skip ke chalane ke liye `ekr-postgres` (port `15432`) mein `test_knowledge` DB initialize kiya gaya (`POSTGRES_PORT=15432`, `AUTH_MODE=dev`), bina kisi existing test file ko badle.
- `R@1`, `R@5`, `MRR` `employee_42` ke 16 engineering-accessible gold questions par nikala gaya; rows 17–18 (`group_executives`-only) aur rows 19–20 (`NONE`) ko Permission Test aur Out-of-Scope Refusal mein evaluate kiya gaya.
- Live Gemini calls ke beech free-tier rate limit ke liye 4.5s sleep rakha gaya.
