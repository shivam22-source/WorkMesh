# Visual & Craft Review: WorkMesh Launch Video

## Creative Choices Made
- **Picked Storyline:** High-velocity SQL security contrast into real WorkMesh Ask AI UI flow (`File upload` + clickable `[1]`/`[2]` Sources drawer + `exec_01` -> `employee_42` live permission flip via `"Ask the same question as: employee_42"` chip) + verified metrics (`95.2% File R@5`, `0 / 512 Leaks`, `400 Automated Tests`) + WorkMesh indigo cube lockup.
- **Alternative Concepts Skipped:** Static architecture diagram explainer (too passive), pure terminal benchmark scroll (misses the real React UI).

## What Was Inspected & Fixed
1. **First Check & Review Sheets (`review-beats.jpg`, `review-phone.jpg`, `review-seam-02.jpg`, `review-seam-03.jpg`):**
   - Fixed `#s2-drawer` initial `x: 140` overflow into `autoAlpha: 0, x: 24 -> 0`.
   - Eliminated `content_overlap` in `scene-acl-flip.html` by tightening exit/entry (`2.70s–2.88s` vs `2.90s`) and added live topbar role flip (`exec_01` -> `employee_42`).
   - Added `immediateRender: false` on repeated cursor tweens so pre-tween seeks stay clean.
   - Bumped all readable labels/chips/snippets to `>= 28px` (verified readable on `review-phone.jpg` 360px sheet).
   - Fixed cursor target coordinates dynamically via DOM bounding boxes and parked cursor clear of `"0 permission leaks"` stamp.
   - Matched SFX `<audio data-duration>` to natural OGG file lengths (`0.18s`, `0.01s`, `0.11s`, `0.90s`).
2. **Audio Status:** Verified rendered output audio track programmatically via `npx hyperframes audio` (levels and hit timings measured programmatically rather than heard):
   - **Stream:** `48000 Hz`, stereo `aac`, `21.0s`, `0` clipping events, `0` silence gaps
   - **Loudness:** `-24.1 LUFS` integrated, `-22.3 LUFS` short-term max, `-2.5 dB` sample peak / `-2.5 dBTP` true peak
   - **Measured Strongest Onsets:** `3.815s` (`1.0`), `5.715s` (`0.87`), `5.975s` (`0.63`), `11.015s` (`0.91`)
3. **Final Render & Poster Bake (`ffprobe` + Frame 0 Visual Check):**
   - `brag-output/brag.mp4`: `1920x1080`, `30 fps`, `h264` + `aac`, `21.000s`, `1,580,081` bytes
   - `brag-output/brag.jpg`: baked cleanly at Frame 0 (`check_frame0.jpg` inspected visually)
