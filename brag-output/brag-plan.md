# Brag Plan: WorkMesh

## What is this app?
WorkMesh is a permission-aware enterprise search and grounded Q&A engine built on FastAPI, PostgreSQL 16 (`pgvector` HNSW + `GIN tsvector`), local `all-MiniLM-L6-v2` embeddings, and live Gemini synthesis — guaranteeing employees only retrieve documents they have SQL-level permission to read.

## The angle
Most RAG demos slap prompt guardrails on top of a vector database and pray nobody sees an executive doc. WorkMesh pushes the ACL semi-join inside PostgreSQL *before* ranking or `LIMIT`: ask the exact same question as `exec_01` and `employee_42`, and unauthorized docs don't just get hidden from the reply — they never enter the retrieval pool or the LLM prompt.

## Hook (first 2-3 seconds)
Frame 0 opens crisp and unmistakable on WorkMesh's real brand identity (`#ffffff` / `#0f172a` / `#4f46e5`):
Giant kinetic display headline: **"Your RAG bot reads what it shouldn't."** followed cleanly on beat `1.0s` by **"Ours stops at SQL."** — snapping straight into the live WorkMesh UI workspace.

## Key moments (the middle)
- Cursor clicks **`File upload (employee_42)`** in the real WorkMesh sidebar; answer streams cleanly with formatted Python code (`UploadFile`, `python-multipart`) and clickable `[1]`, `[2]` indigo citation chips; clicking `[1]` opens the right-hand **Sources (2)** drawer.
- Switch to **`Executive (exec_01)`** on `"How do I create a JWT access token that expires?"` → `Answered · 2 sources` from `oauth2-jwt.md` (`#059669` emerald verified badge).
- Cursor clicks **`Ask the same question as: employee_42`** chip → instant colour/state shift into clean refusal (`"No matching information was found in your accessible documents."`) — zero leaks, zero ACL hints.
- SQL Pushdown Proof beat: Postgres semi-join filter + real verified benchmarks (`95.2% File R@5` held-out · `0 / 512 Leaks` · `400 Tests`) land on beat.

## Outro / punchline
The **WorkMesh** indigo geometric cube mark locks in center-frame with:
**"Permission-aware enterprise Q&A. Built from scratch."** + `github.com/shivam22-source/WorkMesh` held clean for 2.2s.

## User flow worth showing
1. Click example **`File upload (employee_42)`** → get grounded answer with `[1] [2]` citations and Sources drawer.
2. View **`JWT expiry (exec_01)`** answered → click **`Ask the same question as: employee_42`** chip → clean zero-leak refusal.

## Tone
- Preset: `cinematic` / `polished` (high-velocity launch film)
- Creative direction: Fast, tactile UI product film with sharp beat-locked typography cuts, real UI interaction (cursor + clicks + role-switch), and crisp contrast between clean slate-white UI and deep slate-900 SQL security frames.
- Interpretation: Fast-in entrances (0.3–0.45s) followed by rock-steady readable holds; no floating generic cards or glowing blobs.

## Format: landscape — 1920x1080 (30 fps)
## Duration: 21 seconds (630 frames)

## Visual identity (from the project)
- Background: `#ffffff` (workspace light surface), `#f8fafc` (slate-50 sidebar), `#0f172a` (slate-900 high-contrast security/code surface)
- Accent: `#4f46e5` (indigo-600 primary brand), `#059669` (emerald-600 verified), `#d97706` (amber-600 guard)
- Text: `#0f172a` (slate-900 on light), `#f8fafc` (slate-50 on dark)
- Display font: `Inter`
- Body font: `Inter` / Mono: `JetBrains Mono`
- Strongest visual element: Real WorkMesh React workspace (sidebar, `Viewing as:` dropdown, `[1]` `[2]` indigo citation chips, Sources drawer, and `"Ask the same question as:"` chips).

## Share copy (draft)
Most RAG chatbots leak secrets the moment you ask nicely. WorkMesh pushes ACL permissions into PostgreSQL before vector ranking — 95.2% held-out Recall@5, 0 leaks across 512 adversarial queries, and real inline citations.

## Audio direction
- Role: Punchy, clean upbeat rhythmic bed driving sharp UI cuts and landing reveals.
- Music: `happy-beats-business-moves-vol-1-by-ende-dot-app.mp3` (120.19 BPM)
- Music treatment: Starts cleanly at bar `3.02s` (`data-media-start="3.02"` so the beat hits immediately from 0.00s!), volume `0.34`, `data-fade-out="1.4"` at end card.
- Music cue guidance: Bundled cue preset `assets/music/cues/happy-beats-business-moves-vol-1-by-ende-dot-app.music-cues.json` read (`120.19 BPM`, strong cues spaced every 0.50s / 2.00s bars). After shifting audio by `data-media-start="3.02"`, strong beat bars land every `2.00s` (`0.00s, 2.00s, 4.00s, 8.00s, 14.00s, 18.00s`).
- Audio-reactive treatment: Subtle; use RMS/bass energy from the music track to gently modulate the WorkMesh hero border luminance and verified shield halo (zero waveform bars or equalizer visuals).
- SFX posture: Moderate, motion-matched, low HF risk (`interface/click_003.ogg`, `impact/impactSoft_medium_001.ogg`, `interface/drop_001.ogg`, `impact/impactBell_heavy_000.ogg`).
- Audio-coupled moments:
  - Cursor click on sidebar example (`4.00s`) → click SFX
  - Citations `[1] [2]` popping in & Sources drawer slide (`6.50s`) → soft drop SFX
  - Role flip `exec_01` → `employee_42` (`11.00s` / `13.00s`) → click + crisp impact transition
  - Metrics slam & WorkMesh end-card lock (`18.00s`) → deep bell accent
- Restraint rule: Keep SFX clean and 3–6 dB above music bed; never stack bright clicks rapidly.

## Storyboard (Total = 21.0s)

### Scene 1 — Hook — `0.0s → 3.0s` (`3.0s`)
High-contrast `#0f172a` slate-900 obsidian canvas. Giant `Inter` 800 headline slams in fast: **"Your RAG bot reads"** / **"what it shouldn't."** (`0.2s`), followed by indigo accent punch at `1.2s`: **"Ours stops at SQL."** with a crisp `EXISTS (SELECT 1 FROM acl_references ...)` SQL line sharpening underneath (`1.5s–2.9s`).
- Sequential/interaction: 2-beat kinetic text slam + SQL line highlight
- Audio intent: Immediate upbeat groove drop (`data-media-start="3.02"`), warm soft impact on `"Ours stops at SQL."`
- Transition mood: Morph/expand UI frame cleanly into the live app → Scene 2

### Scene 2 — Real UI Flow: Ask + Cite — `3.0s → 8.5s` (`5.5s`)
WorkMesh workspace fills the frame (`#ffffff` canvas, `#f8fafc` left sidebar with `Try Examples`, topbar `Viewing as: Engineering (employee_42)`). Large vector cursor glides to **`File upload (employee_42)`** and clicks (`3.8s`). Query bubble `"How do I accept an uploaded file in a request?"` settles (`4.1s`), then verified emerald pill (`Answered · 1.99s · 2 sources`), formatted answer + Python code snippet (`from fastapi import UploadFile`), and clickable `[1]` `[2]` chips land (`5.0s–6.5s`). Cursor clicks `[1]` (`6.8s`) and the right-hand **Sources (2)** drawer expands/highlights `Request Files` snippet (`7.0s–8.5s`).
- Sequential/interaction: Cursor clicks sidebar button → answer & code reveal → cursor clicks `[1]` → Sources drawer highlights chunk
- Audio intent: Tactile cursor clicks + subtle drop on Sources drawer reveal
- Transition mood: Whip/push on topbar `Viewing as:` dropdown → Scene 3

### Scene 3 — Permission Boundary in Action (`exec_01` → `employee_42`) — `8.5s → 14.5s` (`6.0s`)
Camera pushes in on the live permission contrast inside WorkMesh:
- Beat A (`8.5s–11.3s`): `Executive (exec_01)` asks `"How do I create a JWT access token that expires?"` → Emerald pill `Answered · 2 sources` (`tutorial/security/oauth2-jwt.md`).
- Beat B (`11.3s`): Cursor moves down and clicks the **`employee_42`** pill inside **`Ask the same question as: employee_42`**.
- Beat C (`11.6s–14.5s`): Smooth wipe into `employee_42`'s response turn — amber badge `No matching evidence · 390 ms` and clean card: `"No matching information was found in your accessible documents."` Banner stamp slides in cleanly below: **`0 permission leaks. Never enters the prompt.`**
- Sequential/interaction: Cursor clicks `Ask the same question as: employee_42` chip → view morphs cleanly to zero-leak refusal
- Audio intent: Click on chip, warm soft impact when `No matching evidence` lands
- Transition mood: Colour flood (`#ffffff` → `#0f172a`) into the proof card → Scene 4

### Scene 4 — Architecture & Verified Numbers — `14.5s → 18.0s` (`3.5s`)
Crisp architectural SQL pushdown visual + real verified benchmarks landing cleanly one-by-one and holding together:
- Top statement: **SQL Pushdown + Hybrid RRF (`k=60`)** (`pgvector` HNSW `ef_search=200` + `GIN tsvector`)
- Three large data blocks (one per beat, then held):
  - **`95.2%`** File Recall@5 *(held-out docs)*
  - **`0 / 512`** Permission Leaks *(adversarial suite)*
  - **`400`** Automated Tests *(`ruff` + `pytest`)*
- Sequential/interaction: 3 metric pillars land on consecutive half-bar beats and hold steady
- Audio intent: Subtle bass-driven glow + clean impact accent on each pillar
- Transition mood: Scale down pillars cleanly into the final WorkMesh mark → Scene 5

### Scene 5 — End Card — `18.0s → 21.0s` (`3.0s`)
Center-stage WorkMesh indigo geometric hexagon/cube mark (`#4f46e5`) builds cleanly at `18.02s` (matching the `1.00` strong cue!). **WorkMesh** wordmark wipes in (`18.4s`), followed by tagline: **"Permission-aware enterprise Q&A."** and repo line **`github.com/shivam22-source/WorkMesh`**, held solid cleanly until `21.0s` while music fades gracefully.
- Audio intent: Deep bell hit (`impactBell_heavy_000.ogg`) on lockup landing at `18.02s`; music fades out `19.6s → 21.0s`.

**Music mood for this video:** Upbeat, sharp, product-launch rhythm (`120.19 BPM`)
**Audio summary:** Tight upbeat corporate groove from `0.00s` synced to cursor clicks and SQL permission flips, culminating in a warm bell resolve at `18.02s`.
