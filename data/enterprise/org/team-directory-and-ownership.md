---
title: WorkMesh Corp — Team Directory & Ownership Roster
source_type: DOCS
author: maya.patel@company.internal
url: docs://enterprise/org/team-directory-and-ownership
acl_groups: group_all_staff,group_engineering,group_backend,group_security,group_finance,group_executives
---

# WorkMesh Corp — Team Directory & Ownership Roster

This is the authoritative directory of the core WorkMesh Corp team, reporting lines, access groups, and system ownership.

## Leadership & Core Team Members

There are 4 primary workspace personas plus 2 core engineering collaborators:

### 1. Maya Patel (`exec_01`) — VP of Engineering & Operations
- **Email:** `maya.patel@company.internal`
- **Department:** Executive Leadership
- **Reports to:** CEO & Board of Directors
- **Direct Reports:** Alex Mercer (`employee_42`), Carol Chen (`employee_carol`), Bob Vance (`employee_bob`), Sam Rivera (`employee_admin`)
- **Access Groups:** `group_executives`, `group_finance`, `group_security`, `group_engineering`, `group_backend`, `group_all_staff`
- **What she owns:** Company engineering strategy, Q3/Q4 budget and infrastructure spend, Project Phoenix v2 go/no-go decision, executive board memos, SOC2 audit sponsorship, and cross-functional risk escalations.

### 2. Alex Mercer (`employee_42`) — Staff Backend Engineer
- **Email:** `alex.engineer@company.internal`
- **Department:** Payments & Platform Engineering
- **Manager:** Maya Patel (`exec_01`)
- **Access Groups:** `group_engineering`, `group_backend`, `group_all_staff`
- **What he owns:** `PaymentValidationService`, checkout validation reliability (`DC-8692`, GitHub PR `#123`), Project Phoenix backend API design, `/internal/v1/` service endpoint standardization, and mentoring Dave Lin (`employee_dave`).

### 3. Carol Chen (`employee_carol`) — Principal Security Engineer
- **Email:** `carol.security@company.internal`
- **Department:** Trust, Security & Compliance
- **Manager:** Maya Patel (`exec_01`)
- **Access Groups:** `group_security`, `group_engineering`, `group_all_staff`
- **What she owns:** Security approvals for production changes (including `DC-8692` fail-closed startup compliance), SOC2 Type II readiness audit, IAM/ACL boundary audits, BCC leak incident remediation (`SEC-INC-014`), and JWT/OAuth2 threat modeling.

### 4. Dave Lin (`employee_dave`) — Engineering Intern
- **Email:** `dave.intern@company.internal`
- **Department:** Developer Experience (Least-Privilege Intern Role)
- **Mentor:** Alex Mercer (`employee_42`)
- **Access Groups:** `group_all_staff` (no access to `group_executives`, `group_finance`, `group_security`, or `group_backend`)
- **What he owns:** Local developer setup documentation, onboarding handbook improvements, and test fixture cleanup.

### Core Collaborators (Referenced Across Systems)
- **Bob Vance (`employee_bob`, `bob.architect@company.internal`)** — Principal Systems Architect (reports to Maya Patel). Owns multi-region failover and Project Phoenix technical architecture reviews.
- **Sam Rivera (`employee_admin`, `sam.admin@company.internal`)** — Platform Admin & Staff SRE (reports to Maya Patel). Owns PostgreSQL + pgvector cluster operations, CI/CD pipelines, PR `#123` code review, and production incident command.

## Escalation Channels
- `#payments-engineering` — Checkout validation, `DC-8692`, payment API issues (Alex Mercer & Sam Rivera)
- `#security-trust` — Security reviews, SOC2 compliance, access requests (Carol Chen)
- `#exec-leadership` — Board priorities, Q3/Q4 finance, vendor renewals (Maya Patel)
- `#general-dev` — Internal API standards (`/internal/v1/`), platform announcements
- `#dev-onboarding` — Local setup and intern mentorship (Alex Mercer & Dave Lin)
