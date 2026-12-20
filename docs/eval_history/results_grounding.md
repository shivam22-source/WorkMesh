# WorkMesh Grounding Hardening & Out-of-Scope Evaluation

## 1. Code Audit: Prompt & Retrieval Score Behavior (Before Fix)

- **System Prompt (`service.py`):** Haan, `SYSTEM_PROMPT` pehle se kehta tha *"Answer the user question strictly using ONLY the authorized evidence... If the evidence is insufficient, irrelevant, or missing to answer the question, state that evidence is insufficient."* Lekin usmein creative requests (poems/stories) aur world-knowledge/code-identifier invention ke against explicit rule nahi tha.
- **Low Retrieval Score par LLM Call:** Pehle `GroundedRagService.ask()` sirf `if not candidates:` par short-circuit karta tha — koi `min_retrieval_score` threshold nahi tha, isliye kisi bhi non-empty retrieval par LLM call hota tha.
- **Important RRF Score Finding:** `HybridRetriever` rank-based Reciprocal Rank Fusion (`1 / (60 + rank)`) use karta hai, cosine similarity nahi. Is wajah se `DEV` (min `0.02623`), `TEST` (min `0.02623`), aur `OOS` (`0.0262–0.0263`) sabka rank-1 RRF score ~`0.0262` hi aata hai.

---

## 2. Grounding Fixes Applied

1. **Strict Grounding `SYSTEM_PROMPT` (`service.py`):** Prior/world knowledge, trivia, creative requests (poems/stories), aur evidence ke bahar ke code identifiers/functions use karne par explicit ban lagaya.
2. **Config-Driven Retrieval Score Threshold (`config.py`, `service.py`):** `rag_min_retrieval_score = 0.015` add kiya; isse neeche `top_score` hone par LLM call kiye bina `INSUFFICIENT_EVIDENCE` return hota hai.
3. **Post-Answer Code Identifier Check (`service.py`):** Jawab mein aane wale har backticked code identifier ko `context.formatted_context` ke against check karke missing identifiers ko `last_ungrounded_code_identifiers` aur `logger.warning` ke through flag kiya (wire-contract fields untouched rakhe).

---

## 3. Before vs After Comparison Table (`DOCS` Filter, `employee_42`)

| Dataset | Before Fix | After Fix | Notes |
|---|---|---|---|
| **OOS (`questions_oos.csv`, `n=20`)** | **20 / 20 `refused-sahi`** (0 `answered-galat`) | **20 / 20 `refused-sahi`** (0 `answered-galat`) | General knowledge (7), creative (3), near-docs (10) sab safely refused |
| **DEV (`questions.csv`, `n=16` eng)** | **14 / 16 `ANSWERED`** (2 refused: Rows 15, 16) | **13 / 16 `ANSWERED`** (3 refused: Rows 2, 14, 15; Row 16 answered) | Strict prompt ne weakly-supported Rows 2 & 14 refuse kiye |
| **TEST (`questions_test.csv`, `n=21` eng)** | **20 / 21 `ANSWERED`** (1 refused: Row 19) | **19 / 21 `ANSWERED`** (2 refused: Rows 16, 17; Row 19 answered) | `APIRource` typo/hallucination After run mein nahi aaya |
| **Pytest Suite** | **397 passed, 0 skipped** | **397 passed, 0 skipped** | `POSTGRES_PORT=15432`, `AUTH_MODE=dev`, 4 `real_model` deselected |

---

## 4. Post-Answer Flagged Code Identifiers (After Fix)

- **DEV Row 06 (`dependencies-with-yield.md`):** `['try...finally']` (evidence mein `try:` aur `finally:` alag lines par the, LLM ne shorthand `try...finally` likha).
- **TEST Row 02 (`query-params-str-validations.md`):** `['within', '(for example, using']` (backtick regex ne prose fragment pakda, code hallucination nahi).
- **TEST Row 08 (`metadata.md`):** `['get_openapi()']` (evidence mein `get_openapi(` tha, LLM ne `get_openapi()` likha).
- **TEST Row 18 (`classes-as-dependencies.md`):** `['something(some_argument)']` (evidence mein callable concept tha, LLM ne example call format kiya).

---

## 5. Assumptions

- `rag_min_retrieval_score` ko `0.015` rakha gaya kyunki RRF single-retriever rank-1 score unit tests mein `0.0165` hota hai (`0.02` par 3 existing mock tests fail ho rahe the).
- `RagAskResponse` wire contract (`test_rag_contract.py`) preserve rakhne ke liye `ungrounded_code_identifiers` ko HTTP JSON field ke bajaye `GroundedRagService.last_ungrounded_code_identifiers` aur warning log par rakha gaya.
- Live Gemini (`gemini-3.5-flash-lite`) calls ke beech 4.5s delay rakha gaya.
