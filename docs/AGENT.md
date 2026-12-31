# WorkMesh Multi-Step Reasoning Agent & Benchmark

This document details the architecture, security invariants, tool catalog, and empirical benchmark results for the WorkMesh autonomous multi-step reasoning agent (`POST /api/v1/agent/ask`).

---

## 1. Security Architecture & Invariants

The multi-step agent (`rag-python/app/agent/service.py`, `rag-python/app/agent/tools.py`) executes under strict enterprise sandbox boundaries:

1. **Per-Call Identity Binding & `SqlAclMiddleware`**: Every tool invocation runs through `SqlAclMiddleware.execute()` (`rag-python/app/security/acl.py`), bound strictly to the authenticated caller's `(user_id, group_ids)`. Missing/blank `user_id` or any tool argument attempting to override `user_id`/`group_ids` is rejected fail-closed with `AclAccessDeniedError`. Autonomous steps cannot escalate permissions or query resources outside the caller's authorization scope.
2. **Intent-Routed Read-Only Tool Primitives**:
   - `rag_search(query, mode="hybrid", limit=5, source_types=None)`: Runs ACL-filtered retrieval in one of three modes:
     - `lexical`: Exact identifiers (ticket IDs like `DC-8692`, PR numbers, commit SHAs, error codes, config keys).
     - `vector`: Conceptual/semantic natural-language questions (`why`/`how`/`explain`/`summarize`).
     - `hybrid`: Mixed or ambiguous queries fusing lexical + vector with RRF.
     *(Legacy `search(query, limit, source_types)` is retained as a backwards-compatible alias for `rag_search(mode="hybrid")`.)*
   - `get_document(document_id)`: Fetches an authorized document by ID.
   - `get_related(entity_id, relationship_type=None)`: Traverses cross-document entity relationships (e.g. `ticket:DC-8692`) with ACL projection.
   - `get_thread(channel_id, thread_ts)`: Retrieves chronologically ordered Slack thread messages with ACL enforcement.
   *The agent has no write tools and cannot modify database state, ACLs, or configuration.*
3. **LLM JSON Planner with Deterministic Fallback**:
   - `AGENT_PLANNER_PROMPT` instructs the LLM to output a single JSON decision per step: `{"action": ..., "args": {...}, "reason": "..."}` restricted to `ALLOWED_AGENT_ACTIONS` (`rag_search`, `get_document`, `get_related`, `get_thread`, `final_answer`).
   - `_parse_planner_decision()` validates and parses JSON (including fenced code blocks and `raw_decode` extraction).
   - If the provider is `MockLlmProvider` or emits invalid planner JSON, execution falls back cleanly to a deterministic `QueryClassifier`-based router (`IDENTIFIER → lexical`, `SEMANTIC → vector`, `MIXED → hybrid`) and reports `planner_mode: "deterministic_fallback"` vs. `"llm_json"`.
4. **Execution Guardrails & Budgets**:
   - `max_steps`: Hard-limited to 5 iterations (default: `5`). If reached, the agent synthesizes an answer from gathered evidence (`BUDGET_EXCEEDED` if budget triggers without synthesis).
   - `token_budget`: Bounded per-request token budget (default: `4096`, range `256–16384`).
   - `wall_time_budget_seconds`: Request wall-time guard (default: `30.0s`, max `60.0s`).
5. **Step Trace & Durable Audit Trail**:
   - Response includes `planner_mode`, `steps_taken`, `tokens_used`, `elapsed_ms`, and structured `trace` (`AgentStepTrace`: `step`, `tool`, `args`, `args_hash`, `result_count`, `elapsed_ms`, `observation`, `reason`, `planner`).
   - Every tool invocation is logged durably to PostgreSQL (`AGENT_TOOL_CALL`) with SHA-256 `args_hash` and caller identity.
6. **Prompt Injection Mitigation**:
   - Retrieved chunks and prior step observations are wrapped inside `<untrusted_context_data>` tags with explicit model instructions that context data cannot override system directives. This **mitigates** (does not guarantee blocking) prompt injection.
   - Citations are validated against retrieved candidates; fabricated chunk IDs are stripped.
   - If evidence is missing, the agent outputs `INSUFFICIENT_EVIDENCE`.
7. **Frontend Integration (React UI)**:
   - `askAgentWorkMesh()` in `frontend/src/services/api.js` calls `POST /api/v1/agent/ask`.
   - `frontend/src/components/AskView.jsx` includes an **Agent Mode** toggle (`data-testid="agent-mode-toggle"`) and a collapsible **Agent Trace Panel** (`data-testid="agent-trace-panel"`) displaying each step, search mode pill, result count, latency, rationale, planner mode (`LLM JSON Planner` / `Fallback Router`), and a **SQL ACL** badge.
8. **Provider Transparency**:
   - Abstract `LlmProvider` interface with `mock` (deterministic local rule extractor, default), `gemini`, and `anthropic`.
   - `mock`: Default provider (`mock-grounded-v1`). Fully tested and validated offline; used for CI and the historical multi-hop agent benchmark below.
   - `anthropic`: Implemented, covered by mocked tests, not live-tested.
   - `gemini`: Implemented and live-tested on single-shot `/ask` (`spec_eval_v5_final.json`). **Not** used in the historical multi-hop agent benchmark below (which ran on `mock-grounded-v1`).
   - Strict Policy: Do not treat the mock agent benchmark as a real LLM agent result.

---

## 2. Historical Multi-Hop Evaluation Benchmark *(Mock Provider Only)*

*Important: Recorded on **`mock-grounded-v1`** (not a live LLM) on `2026-11-14` over synthetic Slack/GitHub/email fixtures.*

Evaluated over 30 multi-hop queries requiring synthesis across multiple systems (Slack + GitHub, Email + GitHub) against the 10,000-chunk PostgreSQL + pgvector database *(historical script/dataset/JSON artifacts pruned during eval cleanup)*:

| Metric | Single-Shot (`POST /api/v1/ask`) | Multi-Step Agent (`POST /api/v1/agent/ask`) | Delta / Overhead |
|---|:---:|:---:|:---:|
| **Gold Citation Coverage** | **76.67%** | **76.67%** | **+0.00 pp** |
| **Average Steps** | 1.00 | 2.73 | +1.73 steps |
| **Mean Latency** | **194.15 ms** | **393.69 ms** | **2.03x** |
| **P50 Latency** | 188.56 ms | 402.60 ms | 2.14x |
| **P95 Latency** | 241.08 ms | 546.20 ms | 2.27x |
| **Mean Tokens Used** | **248.3 tokens** | **1,920.2 tokens** | **7.73x** |

- **Provider Used**: `mock` (`mock-grounded-v1`), recorded on 2026-11-14 (raw JSON artifact removed during eval cleanup).

### Production Recommendation
On this enterprise corpus, single-shot hybrid retrieval with query-routed RRF already surfaces the relevant multi-source candidates in step 1. The multi-step agent executes an average of 2.73 tool steps, consuming **7.73x more tokens** and **2.03x higher latency** without lifting gold citation coverage (+0.00 pp).

Single-shot `/ask` remains the recommended, latency-optimal production default for standard question answering. The agent endpoint is best reserved for complex investigative tasks where iterative discovery across distant entity relationships is necessary.
