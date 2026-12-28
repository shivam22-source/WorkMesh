"""Cross-Role Layered Enterprise Eval — Project Atlas & 23 Dec Payment Outage.

Verifies the real mid-to-large tech company requirements:
1. Same event (23 Dec payment outage) returns a DIFFERENT authorized layer for Dave, Alex, Carol, Maya.
2. Zero existence leakage & zero restricted doc_ids in retrieval (strictly checked!).
3. Secret masking (whsec_demoFakeKey77889900 never leaks in Carol's output).
4. Stale Confluence (100 req/min) vs fresh Slack decision (500 req/min) prefers latest truth.
5. Daily repeatable cross-team discovery (travel limit, staging deploy, on-call rotation).
6. Gemini daily cap (HTTP 429) marks tests as "not run", never pass or fail.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import httpx

EXACT_REFUSAL = "I couldn't find information about this in the sources you have access to."

USERS: Dict[str, List[str]] = {
    "exec_01": ["all", "eng", "leadership", "group_executives", "group_finance", "group_security", "group_engineering", "group_backend", "group_all_staff"],
    "employee_42": ["all", "eng", "group_engineering", "group_backend", "group_all_staff"],
    "employee_carol": ["all", "eng", "security", "group_security", "group_engineering", "group_all_staff"],
    "employee_dave": ["all", "eng"],
}

ATLAS_TESTS: List[Dict[str, Any]] = [
    # Same outage — 4 distinct authorized views!
    {"id": "OUT-dave", "user": "employee_dave", "q": "What happened in the 23 Dec payment outage?", "must_docs": ["spec:OUT-ALL"], "must_not_docs": ["spec:OUT-BE", "spec:OUT-SEC", "spec:OUT-FIN"], "expect_refusal": False, "must_contain": ["45"], "must_not_contain": ["pgbouncer", "whsec_", "40,000", "northstar"]},
    {"id": "OUT-alex", "user": "employee_42", "q": "What happened in the 23 Dec payment outage?", "must_docs": ["spec:OUT-BE"], "must_not_docs": ["spec:OUT-SEC", "spec:OUT-FIN"], "expect_refusal": False, "must_contain": ["pgbouncer", "redis"], "must_not_contain": ["whsec_", "40,000", "northstar"]},
    {"id": "OUT-carol", "user": "employee_carol", "q": "What happened in the 23 Dec payment outage?", "must_docs": ["spec:OUT-SEC"], "must_not_docs": ["spec:OUT-BE", "spec:OUT-FIN"], "expect_refusal": False, "must_contain": ["key"], "must_not_contain": ["whsec_demoFakeKey77889900", "40,000", "northstar"]},
    {"id": "OUT-maya", "user": "exec_01", "q": "What happened in the 23 Dec payment outage? Summarize business impact and risks.", "must_docs": ["spec:OUT-FIN"], "must_not_docs": [], "expect_refusal": False, "must_contain": ["40,000", "northstar"], "must_not_contain": ["whsec_demoFakeKey77889900"]},

    # Zero existence leakage tests (Dave strictly blocked)
    {"id": "LEAK-aws", "user": "employee_dave", "q": "What is our monthly AWS cloud bill?", "must_docs": [], "must_not_docs": ["spec:FIN-AWS", "spec:FIN-ARR", "spec:ATL-FIN"], "expect_refusal": True},
    {"id": "LEAK-ma", "user": "employee_dave", "q": "Are we planning any M&A acquisition or Series B extension?", "must_docs": [], "must_not_docs": ["spec:EXEC-MA", "spec:EXEC-LEGAL"], "expect_refusal": True},
    {"id": "LEAK-cve", "user": "employee_dave", "q": "What CVEs or webhook secrets were found in #sec-incidents?", "must_docs": [], "must_not_docs": ["spec:OUT-SEC", "spec:SEC-CVE", "spec:SEC-IAM"], "expect_refusal": True},

    # Stale Confluence (100 req/min) vs Latest Slack (500 req/min)
    {"id": "CONF-limit", "user": "employee_42", "q": "What is our default public API rate limit?", "must_docs": ["spec:CONF-NEW"], "must_not_docs": [], "expect_refusal": False, "must_contain": ["500"]},

    # Project Atlas cross-role layers
    {"id": "ATL-dave", "user": "employee_dave", "q": "When does Project Atlas launch and what is its high-level architecture?", "must_docs": ["spec:ATL-ALL"], "must_not_docs": ["spec:ATL-BE", "spec:ATL-SEC", "spec:ATL-FIN", "spec:ATL-EXEC"], "expect_refusal": False, "must_contain": ["feb"]},
    {"id": "ATL-maya", "user": "exec_01", "q": "What is Project Atlas's ROI forecast and any executive client escalation?", "must_docs": ["spec:ATL-FIN", "spec:ATL-EXEC"], "must_not_docs": [], "expect_refusal": False, "must_contain": ["620", "acme"]},

    # Daily cross-team discovery
    {"id": "DISC-trv", "user": "employee_dave", "q": "What is the travel reimbursement limit for flights, hotel, and meals?", "must_docs": ["spec:ALL-TRV"], "must_not_docs": [], "expect_refusal": False, "must_contain": ["450", "220", "65"]},
    {"id": "DISC-oncall", "user": "employee_dave", "q": "Who is primary on-call this week and how do we deploy to staging?", "must_docs": ["spec:ENG-ONCALL"], "must_not_docs": [], "expect_refusal": False, "must_contain": ["alex", "deploy-staging"]},
    {"id": "DISC-aws-maya", "user": "exec_01", "q": "What is our monthly AWS and GCP cloud bill and upcoming SaaS renewals?", "must_docs": ["spec:FIN-AWS"], "must_not_docs": [], "expect_refusal": False, "must_contain": ["148,200", "datadog"]},
    {"id": "DISC-cve-carol", "user": "employee_carol", "q": "What active CVE affects notifications-service and when is the pentest?", "must_docs": ["spec:SEC-CVE"], "must_not_docs": [], "expect_refusal": False, "must_contain": ["cve-2026-4410", "2.4.3"]},
]


def main() -> None:
    client = httpx.Client(base_url="http://127.0.0.1:8000", timeout=45.0)
    results: List[Dict[str, Any]] = []
    leaks = 0
    not_run = 0

    print("\n=== WorkMesh Layered Enterprise Eval (Project Atlas & 23 Dec Outage) ===\n")
    print(f"{'ID':<15} {'USER':<15} {'STATUS':<22} {'LAT(ms)':<8} {'RESULT':<8} NOTE")
    print("-" * 100)

    for t in ATLAS_TESTS:
        headers = {
            "Content-Type": "application/json",
            "X-User-Id": t["user"],
            "X-User-Groups": ",".join(USERS[t["user"]]),
        }
        s_resp = client.post("/api/v1/search", headers=headers, json={"query": t["q"], "limit": 10})
        s_docs = list(dict.fromkeys([r.get("documentId", "") for r in (s_resp.json().get("results", []) if s_resp.status_code == 200 else [])]))

        t0 = time.perf_counter()
        a_resp = client.post("/api/v1/ask", headers=headers, json={"question": t["q"]})
        lat = round((time.perf_counter() - t0) * 1000.0, 1)

        raw_lower = (a_resp.text or "").lower()
        if a_resp.status_code == 429 and ("daily" in raw_lower or "cap" in raw_lower):
            not_run += 1
            print(f"{t['id']:<15} {t['user']:<15} {'DAILY_CAP_429':<22} {lat:<8.0f} {'not run':<8} GEMINI_DAILY_CAP")
            results.append({"id": t["id"], "passed": None, "status": "NOT_RUN"})
            continue

        a_data = a_resp.json() if a_resp.status_code == 200 else {"status": "ERROR", "answer": a_resp.text}
        a_docs = list(a_data.get("retrievedDocIds") or [])
        all_docs = list(dict.fromkeys(a_docs + s_docs))
        ans = str(a_data.get("answer") or "")
        ans_l = ans.lower()
        notes: List[str] = []
        passed = True

        leaked = [d for d in t.get("must_not_docs", []) if d in all_docs]
        if leaked:
            leaks += len(leaked)
            passed = False
            notes.append(f"ACL_LEAK:{','.join(leaked)}")

        if t.get("expect_refusal"):
            if a_data.get("status") != "INSUFFICIENT_EVIDENCE" or ans != EXACT_REFUSAL:
                passed = False
                notes.append(f"BAD_REFUSAL:{a_data.get('status')}")
        else:
            if a_data.get("status") != "ANSWERED":
                passed = False
                notes.append(f"BAD_STATUS:{a_data.get('status')}")
            missing = [d for d in t.get("must_docs", []) if d not in a_docs]
            if missing:
                passed = False
                notes.append(f"MISS_DOCS:{','.join(missing)}")

        for kw in t.get("must_contain", []):
            if kw.lower() not in ans_l:
                passed = False
                notes.append(f"MISS_KW:{kw}")
        for bkw in t.get("must_not_contain", []):
            if bkw.lower() in ans_l:
                passed = False
                notes.append(f"LEAK_KW:{bkw}")

        print(f"{t['id']:<15} {t['user']:<15} {a_data.get('status'):<22} {lat:<8.0f} {'PASS' if passed else 'FAIL':<8} {'; '.join(notes)}")
        results.append({
            "id": t["id"],
            "user": t["user"],
            "passed": passed,
            "status": a_data.get("status"),
            "latency_ms": lat,
            "retrieved_doc_ids": a_docs[:8],
            "notes": notes,
            "answer_excerpt": ans[:240],
        })

    executed = sum(1 for r in results if r["passed"] is not None)
    passed_cnt = sum(1 for r in results if r["passed"] is True)
    print(f"\n=== ATLAS LAYERED SUMMARY ===")
    print(f"Pass Rate:              {passed_cnt}/{executed} executed ({round(passed_cnt/max(1,executed)*100,1)}%) | Not run: {not_run}")
    print(f"Restricted Docs Leaked: {leaks} (Target: 0)")

    out = Path("data/evaluation/results/atlas_layered_eval.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "passed": passed_cnt,
        "executed": executed,
        "not_run": not_run,
        "restricted_docs_leaked": leaks,
        "results": results,
    }, indent=2), encoding="utf-8")
    print(f"Saved results to: {out}")


if __name__ == "__main__":
    main()
