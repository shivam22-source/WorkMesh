---
title: Executive Board Memo — Q4 Priorities & AI Platform Roadmap
source_type: DOCS
author: maya.patel@company.internal
url: docs://enterprise/exec/board-memo-q4-priorities
acl_groups: group_executives
---

# Executive Board Memo — Q4 Priorities & AI Platform Roadmap

**Classification:** Executive Only (`group_executives`) — Do Not Distribute.
**Author:** Maya Patel (`exec_01`, VP of Engineering & Operations).

## Top 3 Q4 Priorities
1. **Ship Project Phoenix v2 Beta (Jan 20, 2027):** Deliver enterprise-grade hybrid RAG search with strict inline citation alignment, sub-250ms p95 retrieval, and persona-aware executive/engineering views.
2. **Pass SOC2 Type II Audit (March 1–19, 2027):** Zero high-severity findings; complete `CC7.2` alert routing and verify `SEC-INC-014` remediation.
3. **AI Engineering Quality Gate Before Agents:** Achieve >= 80% semantic Recall@5 and cut false `INSUFFICIENT_EVIDENCE` refusals before enabling autonomous multi-step agents in production.

## Phased AI Platform Roadmap (Glean / Onyx-Class Architecture)
- **Phase 1 (Now): Production RAG Core** — Hybrid BM25 + pgvector HNSW + RRF, neighbor context expansion, exact citation renumbering, grounding identifier checks, caller identity awareness, and automated eval harness.
- **Phase 2 (Next): Bounded Tool-Using Agents** — Multi-hop read-only retrieval, structured tool traces, step budgets, cost/latency caps, and measurable accuracy lift over single-shot RAG.
- **Phase 3 (Hardening): Zero-Trust Security & Governance** — Mandatory JWT/RBAC in prod, DLP/BCC guardrails, prompt-injection containment, and full audit analytics.

## Approved Q4 Headcount
- **1x Senior ML Engineer (Retrieval & Reranking)** — reporting to Alex Mercer / Maya Patel.
- **1x Security Engineer (AppSec & SOC2)** — reporting to Carol Chen.
