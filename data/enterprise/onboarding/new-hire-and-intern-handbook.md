---
title: New Hire & Intern Onboarding Handbook (Developer Experience)
source_type: DOCS
author: dave.intern@company.internal
url: docs://enterprise/onboarding/new-hire-and-intern-handbook
acl_groups: group_all_staff,group_engineering,group_backend,group_security,group_executives
---

# New Hire & Intern Onboarding Handbook

Welcome to WorkMesh Corp! This handbook is available to **all staff** (`group_all_staff`), including engineering interns.

## First-Week Checklist
1. Meet your mentor — for interns, Alex Mercer (`employee_42`) runs daily 15-minute pairing check-ins in `#dev-onboarding`.
2. Start PostgreSQL + pgvector via Docker (`ekr-postgres` on port `15432`). Do **not** run `ekr-postgres-demo` simultaneously because both bind port `15432`.
3. Verify DB health: run `python -m app.cli.verify_db` with the root `.env` loaded.
4. Start the API server in dev mode (`AUTH_MODE=dev`) for local testing. Note: production always enforces `AUTH_MODE=prod` with signed HS256 JWT tokens.
5. Check weekly rituals:
   - **Monday:** Engineering standup & sprint priorities (Maya Patel & Alex Mercer)
   - **Wednesday:** Architecture review (Bob Vance)
   - **Friday:** Security office hours & access requests (Carol Chen in `#security-trust`)

## Requesting Additional Access
WorkMesh enforces **least-privilege access by default**. Interns start in `group_all_staff`. To request temporary read access to backend or security resources, post your ticket ID and business reason in `#security-trust` for Carol Chen (`employee_carol`) and Maya Patel (`exec_01`) to approve.
