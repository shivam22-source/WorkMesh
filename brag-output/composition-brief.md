# Hyperframes Composition Brief: WorkMesh

## Objective
Create a sharp, 21-second landscape (`1920x1080`, 30 fps) product launch brag video for **WorkMesh**.

## Output
- Composition directory: `brag-output/composition/`
- Rendered video: `brag-output/brag.mp4`
- Format: `landscape` — `1920x1080`
- Duration: `21` seconds (`630` frames @ `30` fps)

## Source Material
- Project root: `.`
- Primary files read: `README.md`, `DESIGN.md`, `frontend/index.html`, `frontend/src/App.jsx`, `frontend/src/components/AskView.jsx`, `frontend/src/components/SourcesDrawer.jsx`, `frontend/src/config/demoUsers.js`
- Product name: **WorkMesh**
- Tagline / strongest claim: *"An internal enterprise search & Q&A engine that guarantees employees only get answers from documents they actually have permission to see."* (`0` leaks / `512` adversarial queries, `95.2%` File Recall@5, `400` automated tests)
- Key UI moment to recreate:
  1. WorkMesh React UI (`WorkMesh` indigo brand, `Viewing as: Engineering (employee_42)` vs `Executive (exec_01)`, `Try Examples`, clickable `[1]` `[2]` chips, right-hand `Sources` drawer).
  2. Real permission flip via `"Ask the same question as: employee_42"` chip (`Answered` on `oauth2-jwt.md` for `exec_01` → `"No matching information was found in your accessible documents."` for `employee_42`).
- Copy that must appear verbatim:
  - `How do I accept an uploaded file in a request?`
  - `How do I create a JWT access token that expires?`
  - `No matching information was found in your accessible documents.`
  - `95.2%` File Recall@5 · `0 / 512` Leaks · `400` Tests

## Creative Direction
- Tone preset: `cinematic` / `polished`
- Creative direction: Fast, tactile launch film anchored in real UI interaction, kinetic typography slams, and clean contrast between light SaaS workspace and dark slate-900 SQL security moments.
- Avoid: Generic SaaS fluff, floating particle/neon dark voids, glowing blobs, waveform equalizer bars, or dimmed screenshots with plain titles on top.

## Visual Identity
- Background: `#ffffff` (workspace canvas), `#f8fafc` (sidebar), `#0f172a` (hook/security/end-card contrast ground)
- Text: `#0f172a` (primary dark ink), `#f8fafc` (on dark surfaces)
- Accent: `#4f46e5` (indigo-600), `#059669` (emerald-600), `#d97706` (amber-600)
- Display / Body font: `Inter`
- Code / Mono font: `JetBrains Mono`

## Storyboard
1. **Scene 1: Hook (`0.0s → 3.0s`)** — Kinetic display headline *"Your RAG bot reads what it shouldn't."* → *"Ours stops at SQL."* + PostgreSQL `EXISTS` semi-join preview.
2. **Scene 2: Real UI Ask + Cite (`3.0s → 8.5s`)** — Cursor clicks `File upload (employee_42)`, grounded `UploadFile` answer + `[1]` `[2]` chips appear, clicking `[1]` highlights `Request Files` in the `Sources (2)` drawer.
3. **Scene 3: Permission Flip (`8.5s → 14.5s`)** — `Executive (exec_01)` gets cited `oauth2-jwt.md` answer; cursor clicks `Ask the same question as: employee_42` chip; clean switch to `No matching information was found in your accessible documents.` (`0 leaks`).
4. **Scene 4: Proof & Metrics (`14.5s → 18.0s`)** — SQL Pushdown + Hybrid RRF (`k=60`) diagram with verified metric locks (`95.2% File R@5`, `0 / 512 Leaks`, `400 Tests`).
5. **Scene 5: End Card (`18.0s → 21.0s`)** — Indigo WorkMesh cube mark + wordmark lockup + *"Permission-aware enterprise Q&A."* + `github.com/shivam22-source/WorkMesh`.

## Audio
- Music: `assets/music/happy-beats-business-moves-vol-1-by-ende-dot-app.mp3` (`data-media-start="3.02"`, `data-volume="0.34"`, `data-fade-out="1.4"`)
- SFX (copied locally into `assets/sfx/`):
  - `assets/sfx/impact/impactSoft_medium_001.ogg`
  - `assets/sfx/interface/click_003.ogg`
  - `assets/sfx/interface/drop_001.ogg`
  - `assets/sfx/impact/impactBell_heavy_000.ogg`
- Cue alignment: Track starts at `3.02s` where beat bars hit every `2.00s` (`120.19 BPM`). Strong reveals align to `1.00s` (hook SQL line), `3.00s` (workspace entry), `6.50s` (sources drawer), `11.50s` (permission flip), `15.00s` (metrics), and `18.00s` (end card lockup).
