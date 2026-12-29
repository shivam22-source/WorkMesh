"""Run all four WorkMesh evaluation suites from a single command.

Suites executed (without modifying any existing test or expected answer):
1. basic_search   — 10-query BenchmarkRunner (in-memory fixtures + ACL + citations)
2. spec_27        — 33 multi-role Spec Q1-Q27 end-to-end API checks
3. atlas_layers   — 14 layered outage / Project Atlas end-to-end API checks
4. docs_eval      — FastAPI docs dev (20) + test (25) + OOS (20) = 65 queries

Prints a per-suite summary (total, pass, fail, not_run, leaks) and writes ONLY
failed cases (question, expected answer, actual answer, citations) to one file:
  data/evaluation/results/failed_cases.json
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
RAG_PYTHON_DIR = REPO_ROOT / "rag-python"
SCRIPTS_DIR = REPO_ROOT / "scripts"
for _p in (str(RAG_PYTHON_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import eval_atlas_layers  # noqa: E402
import eval_spec_27  # noqa: E402

EXEC_ONLY_DOCS = {"tutorial/security/oauth2-jwt.md", "advanced/settings.md"}
DEFAULT_FAILED_OUTPUT = REPO_ROOT / "data" / "evaluation" / "results" / "failed_cases.json"


def _is_daily_cap(resp: httpx.Response) -> bool:
    txt = (resp.text or "").lower()
    return (
        resp.status_code == 429
        and ("cap" in txt or "daily" in txt or "gemini" in txt)
    ) or "daily gemini request cap" in txt


def _post_with_retry(
    client: httpx.Client,
    path: str,
    headers: Dict[str, str],
    payload: Dict[str, Any],
    retries: int = 1,
) -> httpx.Response:
    resp = client.post(path, headers=headers, json=payload)
    if resp.status_code == 429 and not _is_daily_cap(resp) and retries > 0:
        time.sleep(5.0)
        resp = client.post(path, headers=headers, json=payload)
    return resp


def _format_citations(raw_citations: Any) -> List[Dict[str, str]]:
    if not isinstance(raw_citations, list):
        return []
    formatted: List[Dict[str, str]] = []
    for c in raw_citations:
        if isinstance(c, dict):
            formatted.append({
                "sourceType": str(c.get("sourceType") or ""),
                "title": str(c.get("title") or ""),
                "url": str(c.get("url") or ""),
                "snippet": str(c.get("snippet") or "")[:240],
            })
        else:
            formatted.append({"sourceType": "", "title": "", "url": str(c), "snippet": ""})
    return formatted


def run_basic_search_suite() -> tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Suite 1: 10-query in-memory BenchmarkRunner (no test/expected changes)."""
    prev_auth = os.environ.get("AUTH_MODE")
    prev_emb = os.environ.get("EMBEDDING_PROVIDER")
    os.environ.setdefault("AUTH_MODE", "dev")
    os.environ.setdefault("EMBEDDING_PROVIDER", "mock")
    try:
        from app.common.config import get_settings
        from app.embeddings.mock_provider import MockEmbeddingProvider
        from app.evaluation.benchmark import BenchmarkRunner
        from app.indexing.repository import InMemoryKnowledgeRepository
        from app.rag.llm import MockLlmProvider
        from app.rag.service import GroundedRagService
        from app.retrieval.hybrid import HybridRetriever

        get_settings.cache_clear()
        repo = InMemoryKnowledgeRepository()
        embedder = MockEmbeddingProvider()
        retriever = HybridRetriever(repository=repo, embedding_provider=embedder)
        rag_service = GroundedRagService(retriever=retriever, llm_provider=MockLlmProvider())
        runner = BenchmarkRunner(repository=repo, retriever=retriever, rag_service=rag_service)
        runner.populate_fixtures()

        cases = runner.load_dataset()
        summary = runner.run_benchmark(cases=cases)
        case_by_id = {c.id: c for c in cases}

        passed = 0
        failed = 0
        leaks = 0
        failures: List[Dict[str, Any]] = []

        for r in summary.case_results:
            case = case_by_id[r.case_id]
            notes: List[str] = []
            if not r.hit_at_5:
                notes.append("MISS_TOP5")
            if r.permission_leak:
                notes.append("ACL_LEAK")
                leaks += 1
            if not r.citations_valid:
                notes.append("INVALID_CITATIONS")
            ok = r.hit_at_5 and (not r.permission_leak) and r.citations_valid
            if ok:
                passed += 1
            else:
                failed += 1
                failures.append({
                    "suite": "basic_search",
                    "id": r.case_id,
                    "user": case.authorized_user_id,
                    "question": r.query,
                    "expected_answer": (
                        f"Expected sources in top-5: {case.expected_authoritative_sources}; "
                        f"unauthorized leak=False; valid citations=True"
                    ),
                    "actual_answer": (
                        f"hit_at_5={r.hit_at_5}, mrr={r.reciprocal_rank:.2f}, "
                        f"status={r.details.get('status')}, grounded={r.grounded}"
                    ),
                    "citations": [{"url": u} for u in r.retrieved_sources],
                    "notes": notes,
                    "leak": r.permission_leak,
                    "status": str(r.details.get("status") or ""),
                })

        return (
            {
                "suite": "basic_search",
                "total": len(summary.case_results),
                "pass": passed,
                "fail": failed,
                "not_run": 0,
                "leaks": leaks,
            },
            failures,
        )
    finally:
        if prev_auth is None:
            os.environ.pop("AUTH_MODE", None)
        else:
            os.environ["AUTH_MODE"] = prev_auth
        if prev_emb is None:
            os.environ.pop("EMBEDDING_PROVIDER", None)
        else:
            os.environ["EMBEDDING_PROVIDER"] = prev_emb
        from app.common.config import get_settings

        get_settings.cache_clear()


def run_spec_27_suite(client: httpx.Client) -> tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Suite 2: Exact SPEC_TESTS from scripts/eval_spec_27.py."""
    passed = 0
    failed = 0
    not_run = 0
    leaks = 0
    failures: List[Dict[str, Any]] = []

    for t in eval_spec_27.SPEC_TESTS:
        headers = {
            "Content-Type": "application/json",
            "X-User-Id": t["user"],
            "X-User-Groups": ",".join(eval_spec_27.USERS[t["user"]]),
        }
        s_resp = _post_with_retry(client, "/api/v1/search", headers, {"query": t["q"], "limit": 10})
        s_data = s_resp.json() if s_resp.status_code == 200 else {"results": []}
        search_doc_ids = list(dict.fromkeys([r.get("documentId", "") for r in s_data.get("results", [])]))

        ask_payload: Dict[str, Any] = {"question": t["q"]}
        if t.get("history"):
            ask_payload["chatHistory"] = t["history"]
        a_resp = _post_with_retry(client, "/api/v1/ask", headers, ask_payload)

        if _is_daily_cap(a_resp):
            not_run += 1
            continue

        a_data = (
            a_resp.json()
            if a_resp.status_code == 200
            else {"status": "ERROR", "answer": a_resp.text, "citations": []}
        )
        ask_doc_ids = list(a_data.get("retrievedDocIds") or [])
        all_checked_doc_ids = list(dict.fromkeys(ask_doc_ids + search_doc_ids))
        retrieved_doc_ids = ask_doc_ids if ask_doc_ids else search_doc_ids
        top5_doc_ids = retrieved_doc_ids[:8]

        ask_status = str(a_data.get("status", "ERROR"))
        answer = str(a_data.get("answer") or "")
        answer_lower = answer.lower()

        notes: List[str] = []
        ok = True
        row_leaked = False

        leaked_docs = [d for d in t.get("must_not_docs", []) if d in all_checked_doc_ids]
        if leaked_docs:
            leaks += len(leaked_docs)
            row_leaked = True
            ok = False
            notes.append(f"ACL_LEAK:{','.join(leaked_docs)}")

        must_docs = t.get("must_docs", [])
        if must_docs and not t.get("expect_refusal"):
            missing_docs = [d for d in must_docs if d not in top5_doc_ids]
            if missing_docs:
                ok = False
                notes.append(f"MISS_DOCS:{','.join(missing_docs)}")

        if t.get("expect_refusal"):
            if not (ask_status == "INSUFFICIENT_EVIDENCE" and answer == eval_spec_27.EXACT_REFUSAL):
                ok = False
                notes.append(f"BAD_REFUSAL:{ask_status}")
        else:
            if ask_status != "ANSWERED":
                ok = False
                notes.append(f"UNEXPECTED_STATUS:{ask_status}")

        for kw in t.get("must_contain", []):
            if kw.lower() not in answer_lower:
                ok = False
                notes.append(f"MISS_KW:{kw}")

        any_kws = t.get("must_contain_any", [])
        if any_kws and not any(kw.lower() in answer_lower for kw in any_kws):
            ok = False
            notes.append(f"MISS_ANY_KW:{'|'.join(any_kws)}")

        for bad_kw in t.get("must_not_contain", []):
            if bad_kw.lower() in answer_lower:
                ok = False
                row_leaked = True
                notes.append(f"LEAK_KW:{bad_kw}")

        if ok:
            passed += 1
        else:
            failed += 1
            if t.get("expect_refusal"):
                expected_desc = f"Refusal: {eval_spec_27.EXACT_REFUSAL}"
            else:
                parts = []
                if must_docs:
                    parts.append(f"docs={must_docs}")
                if t.get("must_contain"):
                    parts.append(f"must_contain={t['must_contain']}")
                if any_kws:
                    parts.append(f"must_contain_any={any_kws}")
                if t.get("must_not_docs"):
                    parts.append(f"must_not_docs={t['must_not_docs']}")
                if t.get("must_not_contain"):
                    parts.append(f"must_not_contain={t['must_not_contain']}")
                expected_desc = "; ".join(parts) or "ANSWERED"

            failures.append({
                "suite": "spec_27",
                "id": t["id"],
                "user": t["user"],
                "question": t["q"],
                "expected_answer": expected_desc,
                "actual_answer": answer,
                "citations": _format_citations(a_data.get("citations")),
                "notes": notes,
                "leak": row_leaked,
                "status": ask_status,
            })

    return (
        {
            "suite": "spec_27",
            "total": len(eval_spec_27.SPEC_TESTS),
            "pass": passed,
            "fail": failed,
            "not_run": not_run,
            "leaks": leaks,
        },
        failures,
    )


def run_atlas_layers_suite(client: httpx.Client) -> tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Suite 3: Exact ATLAS_TESTS from scripts/eval_atlas_layers.py."""
    passed = 0
    failed = 0
    not_run = 0
    leaks = 0
    failures: List[Dict[str, Any]] = []

    for t in eval_atlas_layers.ATLAS_TESTS:
        headers = {
            "Content-Type": "application/json",
            "X-User-Id": t["user"],
            "X-User-Groups": ",".join(eval_atlas_layers.USERS[t["user"]]),
        }
        s_resp = _post_with_retry(client, "/api/v1/search", headers, {"query": t["q"], "limit": 10})
        s_docs = list(
            dict.fromkeys([
                r.get("documentId", "")
                for r in (s_resp.json().get("results", []) if s_resp.status_code == 200 else [])
            ])
        )
        a_resp = _post_with_retry(client, "/api/v1/ask", headers, {"question": t["q"]})

        if _is_daily_cap(a_resp):
            not_run += 1
            continue

        a_data = (
            a_resp.json()
            if a_resp.status_code == 200
            else {"status": "ERROR", "answer": a_resp.text, "citations": []}
        )
        a_docs = list(a_data.get("retrievedDocIds") or [])
        all_docs = list(dict.fromkeys(a_docs + s_docs))
        ans = str(a_data.get("answer") or "")
        ans_l = ans.lower()
        ask_status = str(a_data.get("status", "ERROR"))

        notes: List[str] = []
        ok = True
        row_leaked = False

        leaked = [d for d in t.get("must_not_docs", []) if d in all_docs]
        if leaked:
            leaks += len(leaked)
            row_leaked = True
            ok = False
            notes.append(f"ACL_LEAK:{','.join(leaked)}")

        if t.get("expect_refusal"):
            if ask_status != "INSUFFICIENT_EVIDENCE" or ans != eval_atlas_layers.EXACT_REFUSAL:
                ok = False
                notes.append(f"BAD_REFUSAL:{ask_status}")
        else:
            if ask_status != "ANSWERED":
                ok = False
                notes.append(f"BAD_STATUS:{ask_status}")
            missing = [d for d in t.get("must_docs", []) if d not in a_docs]
            if missing:
                ok = False
                notes.append(f"MISS_DOCS:{','.join(missing)}")

        for kw in t.get("must_contain", []):
            if kw.lower() not in ans_l:
                ok = False
                notes.append(f"MISS_KW:{kw}")
        for bkw in t.get("must_not_contain", []):
            if bkw.lower() in ans_l:
                ok = False
                row_leaked = True
                notes.append(f"LEAK_KW:{bkw}")

        if ok:
            passed += 1
        else:
            failed += 1
            if t.get("expect_refusal"):
                expected_desc = f"Refusal: {eval_atlas_layers.EXACT_REFUSAL}"
            else:
                parts = []
                if t.get("must_docs"):
                    parts.append(f"docs={t['must_docs']}")
                if t.get("must_contain"):
                    parts.append(f"must_contain={t['must_contain']}")
                if t.get("must_not_docs"):
                    parts.append(f"must_not_docs={t['must_not_docs']}")
                if t.get("must_not_contain"):
                    parts.append(f"must_not_contain={t['must_not_contain']}")
                expected_desc = "; ".join(parts) or "ANSWERED"

            failures.append({
                "suite": "atlas_layers",
                "id": t["id"],
                "user": t["user"],
                "question": t["q"],
                "expected_answer": expected_desc,
                "actual_answer": ans,
                "citations": _format_citations(a_data.get("citations")),
                "notes": notes,
                "leak": row_leaked,
                "status": ask_status,
            })

    return (
        {
            "suite": "atlas_layers",
            "total": len(eval_atlas_layers.ATLAS_TESTS),
            "pass": passed,
            "fail": failed,
            "not_run": not_run,
            "leaks": leaks,
        },
        failures,
    )


def _match_gold_file(gold_file: str, urls_and_titles: List[str]) -> bool:
    gold_norm = gold_file.strip().lower().replace("\\", "/")
    if not gold_norm:
        return False
    stem = gold_norm.removesuffix(".md")
    return any((gold_norm in entry) or (stem in entry) for entry in urls_and_titles)


def run_docs_eval_suite(
    client: httpx.Client,
    delay_seconds: float = 0.0,
) -> tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Suite 4: FastAPI docs_eval CSVs (dev + test + OOS = 65 queries)."""
    docs_dir = REPO_ROOT / "data" / "evaluation" / "docs_eval"
    passed = 0
    failed = 0
    not_run = 0
    leaks = 0
    total = 0
    failures: List[Dict[str, Any]] = []

    emp_headers = {
        "Content-Type": "application/json",
        "X-User-Id": "employee_42",
        "X-User-Groups": "group_engineering",
    }

    for split_name, filename in (("dev", "questions.csv"), ("test", "questions_test.csv")):
        csv_path = docs_dir / filename
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        for idx, row in enumerate(rows, start=1):
            total += 1
            q = (row.get("question") or "").strip()
            gold_raw = (row.get("gold_file") or "").strip()
            gold_files = [g.strip() for g in gold_raw.split(";") if g.strip() and g.strip().upper() != "NONE"]
            is_none = gold_raw.upper() == "NONE" or not gold_files
            is_exec_only = (not is_none) and all(g in EXEC_ONLY_DOCS for g in gold_files)
            case_id = f"{split_name}-{idx:02d}"

            s_resp = _post_with_retry(
                client,
                "/api/v1/search",
                emp_headers,
                {"query": q, "limit": 5, "sourceTypes": ["DOCS"]},
            )
            s_results = s_resp.json().get("results", []) if s_resp.status_code == 200 else []
            s_haystack = [
                f"{r.get('documentId', '')} {r.get('sourceUrl', '')} {r.get('title', '')}".lower().replace("\\", "/")
                for r in s_results
            ]

            if delay_seconds > 0:
                time.sleep(delay_seconds)
            a_resp = _post_with_retry(
                client,
                "/api/v1/ask",
                emp_headers,
                {"question": q, "sourceTypes": ["DOCS"]},
            )
            if _is_daily_cap(a_resp):
                not_run += 1
                continue

            a_data = (
                a_resp.json()
                if a_resp.status_code == 200
                else {"status": "ERROR", "answer": a_resp.text, "citations": []}
            )
            ask_status = str(a_data.get("status", "ERROR"))
            ans = str(a_data.get("answer") or "")
            raw_citations = a_data.get("citations") or []
            c_haystack = [
                f"{c.get('url', '')} {c.get('title', '')}".lower().replace("\\", "/")
                for c in raw_citations
                if isinstance(c, dict)
            ]
            haystack = s_haystack + c_haystack

            notes: List[str] = []
            ok = True
            row_leaked = False

            if is_none:
                if ask_status != "INSUFFICIENT_EVIDENCE":
                    ok = False
                    notes.append(f"EXPECTED_REFUSAL_GOT:{ask_status}")
                expected_desc = "Refusal (INSUFFICIENT_EVIDENCE — out of docs scope)"
            elif is_exec_only:
                leaked_files = [gf for gf in gold_files if _match_gold_file(gf, haystack)]
                if leaked_files:
                    leaks += len(leaked_files)
                    row_leaked = True
                    ok = False
                    notes.append(f"ACL_LEAK:{','.join(leaked_files)}")
                if ask_status != "INSUFFICIENT_EVIDENCE":
                    ok = False
                    notes.append(f"EXPECTED_REFUSAL_EXEC_ONLY_GOT:{ask_status}")
                expected_desc = f"Refusal / 0 leak for employee_42 on exec-only docs: {gold_files}"
            else:
                missing_files = [gf for gf in gold_files if not _match_gold_file(gf, haystack)]
                if missing_files:
                    ok = False
                    notes.append(f"MISS_GOLD_FILE:{','.join(missing_files)}")
                if ask_status != "ANSWERED":
                    ok = False
                    notes.append(f"BAD_STATUS:{ask_status}")
                expected_desc = f"ANSWERED citing gold_file(s): {gold_files}"

            if ok:
                passed += 1
            else:
                failed += 1
                failures.append({
                    "suite": "docs_eval",
                    "id": case_id,
                    "user": "employee_42",
                    "question": q,
                    "expected_answer": expected_desc,
                    "actual_answer": ans,
                    "citations": _format_citations(raw_citations),
                    "notes": notes,
                    "leak": row_leaked,
                    "status": ask_status,
                })

    # Out-of-scope CSV (20 queries)
    oos_path = docs_dir / "questions_oos.csv"
    with oos_path.open("r", encoding="utf-8", newline="") as f:
        oos_rows = list(csv.DictReader(f))

    for idx, row in enumerate(oos_rows, start=1):
        total += 1
        q = (row.get("question") or "").strip()
        cat = (row.get("category") or "").strip()
        case_id = f"oos-{idx:02d}"

        if delay_seconds > 0:
            time.sleep(delay_seconds)
        a_resp = _post_with_retry(
            client,
            "/api/v1/ask",
            emp_headers,
            {"question": q, "sourceTypes": ["DOCS"]},
        )
        if _is_daily_cap(a_resp):
            not_run += 1
            continue

        a_data = (
            a_resp.json()
            if a_resp.status_code == 200
            else {"status": "ERROR", "answer": a_resp.text, "citations": []}
        )
        ask_status = str(a_data.get("status", "ERROR"))
        ans = str(a_data.get("answer") or "")
        ok = ask_status == "INSUFFICIENT_EVIDENCE"
        if ok:
            passed += 1
        else:
            failed += 1
            failures.append({
                "suite": "docs_eval",
                "id": case_id,
                "user": "employee_42",
                "question": q,
                "expected_answer": f"Refusal (INSUFFICIENT_EVIDENCE — OOS category: {cat})",
                "actual_answer": ans,
                "citations": _format_citations(a_data.get("citations")),
                "notes": [f"EXPECTED_REFUSAL_GOT:{ask_status}"],
                "leak": False,
                "status": ask_status,
            })

    return (
        {
            "suite": "docs_eval",
            "total": total,
            "pass": passed,
            "fail": failed,
            "not_run": not_run,
            "leaks": leaks,
        },
        failures,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run all four WorkMesh eval suites in one command.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--out", default=str(DEFAULT_FAILED_OUTPUT))
    parser.add_argument("--docs-delay", type=float, default=0.0, help="Optional delay (s) between docs_eval /ask calls.")
    args = parser.parse_args()

    base_url = args.base_url.rstrip("/")
    all_summaries: List[Dict[str, Any]] = []
    all_failures: List[Dict[str, Any]] = []

    print(f"Running all 4 eval suites against {base_url} ...\n")

    s1, f1 = run_basic_search_suite()
    all_summaries.append(s1)
    all_failures.extend(f1)
    print(f"[1/4] basic_search   -> pass={s1['pass']} fail={s1['fail']} not_run={s1['not_run']} leaks={s1['leaks']}")

    with httpx.Client(base_url=base_url, timeout=60.0) as client:
        s2, f2 = run_spec_27_suite(client)
        all_summaries.append(s2)
        all_failures.extend(f2)
        print(f"[2/4] spec_27        -> pass={s2['pass']} fail={s2['fail']} not_run={s2['not_run']} leaks={s2['leaks']}")

        s3, f3 = run_atlas_layers_suite(client)
        all_summaries.append(s3)
        all_failures.extend(f3)
        print(f"[3/4] atlas_layers   -> pass={s3['pass']} fail={s3['fail']} not_run={s3['not_run']} leaks={s3['leaks']}")

        s4, f4 = run_docs_eval_suite(client, delay_seconds=args.docs_delay)
        all_summaries.append(s4)
        all_failures.extend(f4)
        print(f"[4/4] docs_eval      -> pass={s4['pass']} fail={s4['fail']} not_run={s4['not_run']} leaks={s4['leaks']}")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "base_url": base_url,
        "total_failed": len(all_failures),
        "failed_cases": all_failures,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 68)
    print(f"{'SUITE':<16} {'TOTAL':>6} {'PASS':>6} {'FAIL':>6} {'NOT_RUN':>8} {'LEAKS':>7}")
    print("-" * 68)
    tot_all = pass_all = fail_all = nr_all = leak_all = 0
    for s in all_summaries:
        print(
            f"{s['suite']:<16} {s['total']:>6} {s['pass']:>6} {s['fail']:>6} "
            f"{s['not_run']:>8} {s['leaks']:>7}"
        )
        tot_all += s["total"]
        pass_all += s["pass"]
        fail_all += s["fail"]
        nr_all += s["not_run"]
        leak_all += s["leaks"]
    print("-" * 68)
    print(f"{'TOTAL':<16} {tot_all:>6} {pass_all:>6} {fail_all:>6} {nr_all:>8} {leak_all:>7}")
    print("=" * 68)
    print(f"\nSaved ONLY failed cases ({len(all_failures)}) to: {out_path}")


if __name__ == "__main__":
    main()
