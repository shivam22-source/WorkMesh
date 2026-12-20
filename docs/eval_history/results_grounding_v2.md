# WorkMesh Grounding & Stability Evaluation (v2)

## 1. Post-Answer Identifier Check & Unit Test

- **Refinement (`service.py`):**
  - Space wale backticked strings (`" " in tok`) skip kiye jaate hain (taaki `"for example, using"` jaise prose fragments flag na hon).
  - Trailing `()` aur `(` normalize kiya jaata hai (`re.sub(r"\(\)?$", "", tok)`), isliye `get_openapi()` evidence ke `get_openapi(` se match ho jaata hai.
- **New Unit Test (`test_grounding_identifier_check.py`):**
  - Fake LLM jawab mein `` `APIRource` ``, `` `get_openapi()` ``, aur `` `for example, using` `` diya gaya jabki evidence mein `` `APIRoute` `` aur `` `get_openapi(` `` tha — test verify karta hai ki sirf `['APIRource']` flag hota hai.
- **Full Pytest Suite:** **`398 passed, 0 skipped, 4 deselected in 33.74s`** (`POSTGRES_PORT=15432`, `AUTH_MODE=dev`).

---

## 2. Top-1 MiniLM Cosine Similarity (`DEV` vs `TEST` vs `OOS`)

`PostgresKnowledgeRepository.search_vector(..., limit=1, source_types=["DOCS"])` se `employee_42` par naapi gayi top-1 cosine similarity (`1 - cosine_distance`):

| Dataset | Count | Min | Max | Mean | Median |
|---|---:|---:|---:|---:|---:|
| **DEV** (`questions.csv`) | 16 | 0.5092 | 0.6750 | 0.5843 | 0.5998 |
| **TEST** (`questions_test.csv`) | 21 | 0.5084 | 0.8099 | 0.6237 | 0.6084 |
| **OOS** (`questions_oos.csv`) | 20 | 0.1224 | 0.6223 | 0.4196 | 0.4594 |

- **Range Overlap:** **Haan, overlap hota hai (`0.5084` se `0.6223` ke beech).**
  - General knowledge aur creative OOS sawaal (`"capital of France"`, `"haiku"`) neeche (`0.12–0.35`) rehte hain, par **near-docs OOS sawaal** (`"Django ORM with FastAPI"`, `"Redis caching in FastAPI"`) shared `"FastAPI"` / `"ORM"` / `"database"` tokens ki wajah se `0.6223` tak pahunch jaate hain. Isliye sirf cosine similarity threshold se near-docs OOS ko bina false-refusals ke alag nahi kiya ja sakta.

---

## 3. Gemini 2-Run Stability / Noise Check (`DOCS` Filter, Same Settings)

Same config (`gemini-3.5-flash-lite`, `temperature=0.0`, `rag_min_retrieval_score=0.015`, `context_expansion_top_k=3`, `evidence_max_items=8`) par DEV (16) aur TEST (21) ko **2 baar** run karne par:

- **DEV Flips:** **3 / 16 (18.8%)**
  - `DEV 02` (`CORS`): `INSUFFICIENT_EVIDENCE` → `ANSWERED`
  - `DEV 06` (`yield` DB dependency): `ANSWERED` → `INSUFFICIENT_EVIDENCE`
  - `DEV 09` (`APIRouter`): `ANSWERED` → `INSUFFICIENT_EVIDENCE`
- **TEST Flips:** **6 / 21 (28.6%)**
  - `TEST 01` (`query-params`): `ANSWERED` → `INSUFFICIENT_EVIDENCE`
  - `TEST 02` (`min_length`): `ANSWERED` → `INSUFFICIENT_EVIDENCE`
  - `TEST 18` (`classes-as-dependencies`): `ANSWERED` → `INSUFFICIENT_EVIDENCE`
  - `TEST 19` (`fastapicloud`): `ANSWERED` → `INSUFFICIENT_EVIDENCE`
  - `TEST 20` (`versions`): `ANSWERED` → `INSUFFICIENT_EVIDENCE`
  - `TEST 21` (`server-sent-events`): `ANSWERED` → `INSUFFICIENT_EVIDENCE`
- **Combined Noise:** **9 / 37 (24.3%)** sawaalon par `ANSWERED` vs `INSUFFICIENT_EVIDENCE` flip hua (mostly kyunki Gemini kabhi-kabhi `[1]` citation omit kar deta hai ya caveat mein `"insufficient"` likh deta hai, jisse `service.py` ka post-LLM refusal rule trigger hota hai).
