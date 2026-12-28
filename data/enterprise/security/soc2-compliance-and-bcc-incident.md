---
title: SOC2 Type II Readiness & Security Incident SEC-INC-014 (BCC Audit)
source_type: DOCS
author: carol.security@company.internal
url: docs://enterprise/security/soc2-compliance-and-bcc-incident
acl_groups: group_security,group_executives
---

# SOC2 Type II Readiness & Security Incident SEC-INC-014

**Classification:** Confidential — Security & Executive Leadership Only (`group_security`, `group_executives`).
**Owner:** Carol Chen (`employee_carol`, Principal Security Engineer).
**Executive Approver:** Maya Patel (`exec_01`).
**External Audit Window:** **March 1–19, 2027**.

## Control Readiness Summary
- **CC6.1 (Logical Access Control):** **PASS** — SQL pushdown ACL enforcement verified with 0 unauthorized leaks across the 90-query security & retrieval evaluation suite. Fail-closed `AUTH_MODE=prod` JWT validation rejects spoofed `X-User-*` headers with HTTP 401.
- **CC8.1 (Change Management):** **PASS** — Production payment refactor `DC-8692` (PR `#123`) enforced security sign-off from Carol Chen and peer review from Sam Rivera before merge.
- **CC7.2 (System Monitoring & Audit Logging):** **IN PROGRESS** — All `SEARCH`, `ASK`, and `AGENT_ASK` requests record structured audit events. Automated PagerDuty alert routing for anomaly spikes is due February 5, 2027.

## Security Incident `SEC-INC-014` — Accidental BCC on Project Phoenix Briefing
- **Date:** October 16, 2026
- **Summary:** An internal email (`msg-201`, *"Confidential Project Phoenix Briefing"*) between Alex Mercer and Bob Vance accidentally BCC'd `dave.intern@company.internal` (Dave Lin). Because WorkMesh preserves exact mailbox ownership ACLs, Dave could legitimately see his own inbox copy while Carol (not on `msg-201`) could not.
- **Root Cause:** Manual recipient autocompletion without a BCC-warning banner for restricted internal labels.
- **Remediation Completed:**
  1. Verified Dave Lin (`employee_dave`) remains restricted strictly to `group_all_staff` (no access to `group_executives`, `group_finance`, `group_security`, or `group_backend`).
  2. Added email DLP confirmation when external or intern mailboxes are placed in BCC on Confidential-tagged threads.
  3. Kept `msg-201` as a permanent regression test case confirming WorkMesh enforces exact user-level mailbox ACL isolation without leaking to unauthorized peers.
