---
title: Q3 Departmental Financial Summary & Infrastructure Spend
source_type: DOCS
author: maya.patel@company.internal
url: docs://enterprise/exec/q3-financial-summary
acl_groups: group_finance,group_executives
---

# Q3 Departmental Financial Summary & Infrastructure Spend

**Classification:** Confidential — Finance & Executive Leadership Only (`group_finance`, `group_executives`).
**Prepared by:** Alex Mercer (`employee_42`) & Finance Team.
**Approved by:** Maya Patel (`exec_01`, VP of Engineering & Operations).
**Reference Attachment:** `q3_expenditure.csv` (Email `msg-301`).

## Q3 Spend Overview
- **Approved Q3 Budget:** $1,240,000
- **Actual Q3 Spend:** $1,187,500
- **Variance:** **$52,500 under budget (4.2% favorable)**

## Line-Item Breakdown
| Category | Budget | Actual | Variance | Notes |
|---|---|---|---|---|
| Cloud Compute (App & Workers) | $640,000 | $612,000 | -$28,000 | Autoscaling savings on staging clusters |
| PostgreSQL / pgvector & Storage | $185,000 | $198,000 | +$13,000 | HNSW index memory headroom for enterprise corpus |
| AI / LLM Inference APIs | $150,000 | $142,500 | -$7,500 | Cached embeddings & compact prompt context |
| Security & Observability | $120,000 | $118,000 | -$2,000 | Structured audit logging rollout |
| Vendor SaaS & Contractor SLAs | $145,000 | $117,000 | -$28,000 | Deferred legacy search vendor renewal |

## Upcoming Vendor & Budget Decisions
- **CloudHost Enterprise SLA Renewal:** Due **January 15, 2027** ($410,000 annual commitment). Owner: Maya Patel (`exec_01`) with Sam Rivera (`employee_admin`).
- **Q4 Database Capacity Reserve:** Maya approved +$20,000 buffer for multi-region read replicas supporting Project Phoenix v2 beta.
- **Cost Optimization Target:** Reduce LLM token spend per query by 20% using deterministic hybrid retrieval before synthesis.
