---
title: Project Phoenix v2 — Executive Launch Brief & Risk Tracker
source_type: DOCS
author: maya.patel@company.internal
url: docs://enterprise/exec/project-phoenix-executive-brief
acl_groups: group_executives,group_engineering,group_security
---

# Project Phoenix v2 — Executive Launch Brief & Risk Tracker

**Overall Status:** **YELLOW** (On track for beta, 2 open risks under active mitigation)
**Executive Sponsor:** Maya Patel (`exec_01`)
**Backend Lead:** Alex Mercer (`employee_42`)
**Architecture Lead:** Bob Vance (`employee_bob`)
**Security Gatekeeper:** Carol Chen (`employee_carol`)
**SRE / Ops Owner:** Sam Rivera (`employee_admin`)

## Key Milestones
- **Architecture Sign-Off:** Completed (Bob Vance & Alex Mercer)
- **Private Beta Launch:** **January 20, 2027**
- **General Availability (GA):** **February 12, 2027**

## Target SLAs & Success Criteria
- Hybrid retrieval (BM25 + pgvector HNSW + RRF) p95 latency **< 250 ms**
- Zero cross-user or cross-group ACL leaks across automated permission suite
- 100% inline citation alignment (every `[n]` maps to its exact source card)
- Semantic Recall@5 improved from **50%** baseline to **>= 80%**

## Open Risks
1. **PHO-Risk-1 (Medium — Latency):** Cold-start embedding model load adds ~15–20s delay on the very first request after API restart. *Owner:* Sam Rivera (`employee_admin`). *Mitigation:* Warm up `all-MiniLM-L6-v2` on FastAPI startup lifespan.
2. **PHO-Risk-2 (High — Compliance):** Ensure email BCC mishandling cannot expose internal design briefs to least-privilege accounts (tracked under `SEC-INC-014`). *Owner:* Carol Chen (`employee_carol`). *Status:* Guardrails active; final SOC2 verification pending.
