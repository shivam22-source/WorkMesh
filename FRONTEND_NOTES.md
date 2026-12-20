# WorkMesh Frontend & Public Demo Notes

## Overview

The React + Vite + Tailwind CSS frontend lives in `frontend/` and connects directly to the WorkMesh FastAPI backend (`/api/v1/ask` and `/api/v1/search`), preserving the layout of `workmesh_interactive_prototype.html` (Ask AI view, collapsible Sources drawer, clickable citations, Search view, and user switcher) with all mock/fake prototype elements removed.

## What Was Removed vs. Prototype

Removed all hardcoded/mocked prototype elements:
- `DOCUMENTS`, `retrieveDocuments`, and `buildGroundedAnswer`
- Hardcoded latency numbers (now measured live via `performance.now()`)
- `"0 leaks"` telemetry pill and `"N restricted hidden"` ACL banner
- LLM provider selector dropdown, fake Connectors & Settings page, and `"Add source"` modal

## Implemented Behavior

1. **Real Backend Integration (`frontend/src/services/api.js`):**
   - Calls `POST ${VITE_API_BASE_URL}/api/v1/ask` and `POST ${VITE_API_BASE_URL}/api/v1/search`.
   - Sends `X-User-Id` and `X-User-Groups` from the whitelisted demo user selector (`employee_42`, `exec_01`, `employee_dave`, `employee_carol`).
   - Renders real `answer`, `citations` (`sourceType`, `title`, `url`, `snippet`), search `results`, and measured client latency.

2. **Three Distinct API Status UIs (`frontend/src/components/AskView.jsx`):**
   - `ANSWERED`: Grounded answer with clickable `[1]`, `[2]` citation badges linked to the right-hand Sources drawer.
   - `INSUFFICIENT_EVIDENCE`: Displays `"Is sawaal ka jawab tumhare accessible documents me nahi mila"` without mentioning ACLs or permissions.
   - `ERROR` (or HTTP/network error): Displays error message with a **Retry** button.

3. **Frontend-Only Greeting Handler (`frontend/src/utils/greeting.js`):**
   - Detects greetings/small talk (`hi`, `hello`, `hey`, `thanks`, `who are you`, `namaste`, etc.) on the client and responds immediately without calling `/api/v1/ask`, listing the types of questions WorkMesh can answer.

4. **Single-Turn Notice:**
   - Displays `"Har sawaal alag hai, pichli baat yaad nahi rehti."` on the Ask workspace. Multi-turn conversation memory is intentionally disabled.

5. **Example Question Buttons (`frontend/src/config/demoUsers.js`):**
   - File upload (`employee_42`): `"How do I accept an uploaded file in a request?"`
   - Project Phoenix (`employee_dave` vs `employee_carol`): `"Project Phoenix kya hai?"`
   - Env config (`employee_42` vs `exec_01`): `"How do I load configuration like API keys from environment variables?"`

## Public Demo Guardrails (`frontend/server.mjs`)

To protect the backend and Gemini quota without modifying `rag-python/` backend code, `frontend/server.mjs` provides a lightweight Node HTTP server that serves `frontend/dist/` and proxies `/api/v1/*` to `BACKEND_URL` (default `http://127.0.0.1:8000`) with:
- **Whitelisted Demo Users:** Only `employee_42`, `exec_01`, `employee_dave`, and `employee_carol` are accepted (`403 DEMO_USER_NOT_ALLOWED` otherwise), and `X-User-Groups` is overwritten server-side from the whitelist so clients cannot spoof `group_executives`.
- **Per-IP Rate Limit:** Sliding 60-second window (`DEMO_RATE_LIMIT_PER_MIN`, default `20` req/min/IP, returning `429 RATE_LIMITED`).
- **Gemini Daily Cap:** Tracks UTC-day `/api/v1/ask` calls (`DEMO_DAILY_ASK_CAP`, default `200`/day, returning `429 DAILY_CAP_REACHED`).
- **Server-Only Secrets:** `GEMINI_API_KEY` stays exclusively on the backend server; the frontend bundle only reads `VITE_API_BASE_URL`.

## Assumptions

- **Windows `&` Path Workaround:** Because the workspace folder name contains `&` (`WorkMesh — Enterprise Knowledge & Context Platform`), `npm` `.cmd` shims in `node_modules/.bin` fail under `cmd.exe`. `frontend/package.json` invokes `node ./node_modules/vite/bin/vite.js` and `node ./node_modules/vitest/vitest.mjs` directly so `npm run dev`, `npm run build`, and `npm test` work reliably.
- **No Backend Modification:** Public demo guardrails (user whitelist, per-IP rate limit, daily `/ask` cap) were placed in `frontend/server.mjs` rather than inside `rag-python/` so backend RAG, retrieval, eval, and existing tests remain completely untouched.
- **Single-Turn State:** Switching the active user re-runs the current question/search for the newly selected identity so side-by-side access differences (e.g., Dave vs. Carol, `employee_42` vs. `exec_01`) can be demonstrated immediately.

## Running Locally

```powershell
# 1. Start the WorkMesh backend on http://127.0.0.1:8000 (with AUTH_MODE=dev)
# 2. In frontend/:
cd frontend
npm run dev          # Vite dev server on http://127.0.0.1:5173 (proxies /api -> :8000)
# OR for production build + public demo guardrails proxy:
npm run build
npm run demo:server  # Serves dist/ and guarded /api/v1/* on http://127.0.0.1:8787
```

## Verification

- Automated tests (`frontend/src/test/App.states.test.jsx` & `frontend/src/test/guardrails.test.js`): `npm test` -> **7 passed (2 test files)** covering `greeting`, `insufficient`, `error` (+ retry), `answered` (+ citations/drawer), and demo guardrails.
- Production build: `npm run build` -> outputs `frontend/dist/`.
