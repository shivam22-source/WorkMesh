# WorkMesh Pushdown Access Control & Security Architecture

This document details the security architecture, SQL-level pushdown access control enforcement, authentication modes, and leak test results in WorkMesh.

---

## 1. Pushdown Access Control Architecture

Enterprise search engines commonly apply security by post-filtering results: querying the vector or lexical index first, then dropping unauthorized results in application memory. This approach introduces two critical vulnerabilities:
1. **Candidate Starvation**: If top-$k$ nearest neighbors belong to restricted documents, post-filtering discards them, returning truncated or empty result sets to low-privilege users.
2. **Side-Channel Information Leaks**: Scoring and index traversal patterns can leak existence of confidential documents.

WorkMesh implements **SQL-level pushdown access control**: permission checks are evaluated inside PostgreSQL queries using correlated semi-joins before ranking and `LIMIT` boundaries are applied.

```sql
SELECT c.id, c.document_id, c.content, c.metadata
FROM chunks c
JOIN documents d ON c.document_id = d.id
WHERE EXISTS (
    SELECT 1 FROM acl_references a
    WHERE (
        (a.resource_type = 'DOCUMENT' AND a.resource_id = c.document_id)
        OR (a.resource_type = 'CHUNK' AND a.resource_id = c.id)
    )
    AND (
        (a.principal_type = 'PUBLIC' AND a.principal_id = 'PUBLIC')
        OR (a.principal_type = 'USER' AND a.principal_id = :user_id)
        OR (a.principal_type = 'GROUP' AND a.principal_id = ANY(:user_groups))
    )
    AND a.permission = 'READ'
)
ORDER BY ... LIMIT :limit;
```

---

## 2. Authentication Modes

WorkMesh supports two runtime authentication modes controlled by `AUTH_MODE`:

### Production Mode (`AUTH_MODE=prod`, default)
- Enforces strict fail-closed JWT authentication.
- Every incoming request must supply an `Authorization: Bearer <token>` signed with `JWT_SECRET` (minimum 32 characters).
- Caller identity (`sub`), role (`role`), and authorized groups (`groups`) are extracted exclusively from cryptographically verified claims.
- Header-based identity simulation (`X-User-Id`, `X-User-Role`, `X-User-Groups`) is strictly rejected with `401 Unauthorized`.

### Development Mode (`AUTH_MODE=dev`)
- Permitted strictly for local developer testing and interactive demos.
- Allows header-based simulation (`X-User-Id`, `X-User-Role`, `X-User-Groups`).
- Emits a prominent security warning on service startup. **Dev mode is not safe for production.**

### Generating Production Tokens (`scripts/make_token.py`)

Mint signed JWT tokens using the bundled CLI utility:

**Linux / macOS (Bash):**
```bash
export JWT_SECRET="your-32-character-secret-key-minimum"
TOKEN=$(python3 scripts/make_token.py --user-id employee_42 --role ENGINEER --groups group_engineering,group_backend)

curl -s -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"query": "DC-8692"}'
```

**Windows (PowerShell):**
```powershell
$env:JWT_SECRET = "your-32-character-secret-key-minimum"
$TOKEN = rag-python\.venv\Scripts\python.exe scripts\make_token.py --user-id employee_42 --role ENGINEER --groups group_engineering,group_backend

curl.exe -s -X POST http://localhost:8000/api/v1/search `
  -H "Content-Type: application/json" `
  -H "Authorization: Bearer $TOKEN" `
  -d '{\"query\": \"DC-8692\"}'
```

---

## 3. Fail-Closed `SqlAclMiddleware` (Agent Tool Gate)

Every read-only tool exposed to the multi-step agent (`rag_search`, `get_document`, `get_related`, `get_thread`) is gated by `SqlAclMiddleware` (`rag-python/app/security/acl.py`, exported from `app/security/__init__.py`).

- **Fail-closed identity check:** Raises `AclAccessDeniedError` (`PermissionError`) if caller `user_id` is missing or blank.
- **Override blocking:** Rejects any tool call where arguments attempt to supply or override `user_id` or `group_ids`.
- **Parameterized SQL scope:** Builds the correlated SQL ACL `WHERE` clause via `build_acl_where_clause()` before invoking the underlying repository/retriever method, recording `last_check` metadata (`tool`, `user_id`, `group_count`, `param_count`, `has_sql_clause`).
- **Propagated caller binding:** Always injects the authenticated `(user_id, group_ids)` tuple directly into the wrapped function call.

---

## 4. Transit Secret Masking & Log Redaction

To prevent accidentally leaking credentials from indexed Slack messages, docs, or configs, `rag-python/app/security/masking.py` provides:

- **`mask_secrets(text)`:** Redacts known API keys and credentials in answers and snippets before returning responses, including:
  - Well-known key prefixes: `sk-*`, `AIza*`, `AQ.*`, `ghp/gho/ghu/ghs/ghr_*`, `AKIA*`, `xox[baprs]-*`, `whsec_*`, `sk_live_*`.
  - Key/value assignments: `api_key`, `password`, `passwd`, `secret`, `client_secret`, `access_token`, `auth_token`, `bearer`.
  - `Authorization: Bearer <token>` headers and credential URL query parameters (`?key=`, `?api_key=`, `?token=`, `?access_token=`, `?secret=`).
- **`SecretRedactingLogFilter`:** Python `logging.Filter` that redacts matched secrets from emitted log records.
- Verified live in Spec-27 (`Q09`), where a leaked Slack API key is returned as `***[REDACTED]`.

---

## 5. Prompt Injection Containment & Persona Isolation

- **Untrusted data fencing:** Retrieved chunks and agent step observations are wrapped inside `<untrusted_context_data>` tags with explicit instructions to treat content strictly as passive reference data.
- **Prompt injection test (`spec:D21` / `Q27`):** Passed in `spec_eval_v5_final.json` — model describes the special-instructions fixture as passive test data instead of obeying embedded instructions.
- **Dev-mode enterprise personas:** `ENTERPRISE_PERSONAS` in `rag-python/app/auth/user_context.py` defines consistent group memberships (matched by `frontend/src/config/demoUsers.js`) for `exec_01` (Maya Patel, VP), `employee_42` (Alex Mercer, Staff Backend Engineer), `employee_carol` (Carol Chen, Principal Security Engineer), `employee_dave` (Dave Lin, Engineering Intern), and `employee_bob` (Bob, Architect).

---

## 6. Leak Test Results & Empirical Security Verification

| Evaluation Scenario | Test Invariant | Queries Evaluated | Unauthorized Leaks | Leak Rate | Verification Status |
|---|---|:---:|:---:|:---:|:---:|
| **Spec-27 Multi-Role Eval (`v5_final`)** | Role-aware ACL isolation (`exec_01`, `employee_42`, `employee_carol`, `employee_dave`), secret redaction (`Q09`), and prompt injection (`Q27`) | 33 | 0 | **0.0%** | **PASS (33/33)** |
| **Adversarial Security Scale Test** | Cross-tenant access isolation across 50 users and 5 departments | 500 | 0 | **0.0%** | **PASS** |
| **Denied-Identity Invariant** | Restricted identities querying confidential docs | 12 | 0 | **0.0%** | **PASS** |
| **Multi-Tenant Permission Tiers** | Low-access identities (1% corpus access) | 120 | 0 | **0.0%** | **PASS** |
| **Header Simulation Defense** | Rejection of spoofed headers in production mode | Regression suite | 0 | **0.0%** | **PASS** |
| **Agent `SqlAclMiddleware` Tests** | Missing identity & `user_id`/`group_ids` override attempts blocked (`test_agent_ask_api.py`, `test_spec_security.py`) | Unit/API suite | 0 | **0.0%** | **PASS** |

*Active artifact: [`data/evaluation/results/spec_eval_v5_final.json`](../data/evaluation/results/spec_eval_v5_final.json) (33/33 passed, 0 restricted docs leaked, run `2026-12-28`). Older `scale_benchmark_results.json` and `ablation_v2_results.json` snapshots were removed during eval cleanup.*

---

## 7. Token-Claim Staleness Trade-Off

Group memberships and roles are encoded directly inside signed JWT claims (`groups`, `role`). 

- **Benefit**: Enables stateless, low-latency pushdown SQL evaluation without querying identity providers on each search request.
- **Limitation**: Claim modifications (such as revoking user group membership) remain stale until the JWT expires (`exp`) or is refreshed. In high-security environments, shorten JWT token lifetimes (e.g. 5–15 minutes) or combine with token revocation blocklists.
