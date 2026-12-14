---
name: google-flow-4k
description: Automate or stitch 4K (3840x2160) Google Flow video shots with cached Vertex AI reference plates, Kore TTS narration, STT subtitle alignment, and 4K HUD story cards on a local desktop Antigravity session.
---

# Google Flow 4K + Vertex AI Local Desktop Skill

Use this skill when running in **Antigravity Desktop / IDE** on the user's local machine with an interactive Chrome or built-in browser session signed in to Google Flow (`https://flow.google.com`).

> **Orchestration Rule:** Run from the **main local agent** (with shell/file tools), NOT a pure `/browser` slash command, so the main agent can stage reference `.png` files from this local workspace for browser upload, collect downloaded `4K` `.mp4` files from disk, and stitch or publish results.

## 0. Sync Latest Runbook First

Before starting work on the user's local device, pull the latest shot guide, scripts, and skill instructions:

```bash
git pull origin main
```

## 1. Prerequisites & Pre-Cached Assets

This repository already bundles the pre-generated assets under `flow_4k_pack/varanasi/` so **no image or TTS API calls** are needed:

- `flow_4k_pack/varanasi/refs/*.png` — 6 photorealistic `1920x1080` reference plates (`temple_dawn_corridor.png`, `acharya_closeup.png`, `acharya_kiosk_wide.png`, `ananya_closeup.png`, `ananya_acharya_twoshot.png`, `edge_sanctuary_unit.png`).
- `flow_4k_pack/varanasi/cache/tts_*.wav` — 19 pre-synthesized Vertex AI `Kore` (`en-IN`) narration cues.
- `flow_4k_pack/varanasi/FLOW_4K_SHOT_GUIDE.md` & `flow_4k_pack/varanasi/flow_shots.json` — full shot list, Flow modes, Extend instructions, and expected filenames.

For local `4K` stitching (`src.long_video`), ensure `.env` configures either:
- `VERTEX_AUTH_MODE=adc` + `GOOGLE_CLOUD_PROJECT=<your-project-id>` (for Vertex AI speech-to-subtitle alignment on dialogue shots `s06`, `s07`, `s09`), OR
- `GEMINI_FREE_API_KEY=<key>` (for `$0` Gemini API dialogue timing alignment).
- Local `ffmpeg` (`ffprobe`) and Google Chrome / Chromium / Microsoft Edge installed.

## 2. Staging Local Device Files for Google Flow Upload

The built-in `browser` subagent is sandboxed and cannot read workspace paths directly:

1. **Before each `browser` invocation (or follow-up `send_message`)** that needs to upload reference plates for a shot, copy only the required `.png` file(s) from `<workspace>/flow_4k_pack/varanasi/refs/<plate>.png` into `<Artifact Directory Path>/browser_sandbox/uploads/<plate>.png` using a **single-segment filename** (for example, `temple_dawn_corridor.png`).
2. **Important:** `browser_sandbox/uploads/` is wiped automatically whenever a `browser` subagent turn exits. Always re-stage the needed `.png` file(s) immediately before every `browser` turn or `send_message` that uploads files.
3. In the `browser` subagent prompt, pass the **bare filename(s)** (e.g., `temple_dawn_corridor.png`) and instruct it to attach them using `fileChooser.setFiles` / `setInputFiles` on Google Flow's Ingredients or Frames upload control inside the user's already-signed-in `https://flow.google.com` tab.
   - Never navigate away from or log out of the user's signed-in session.
   - If Flow displays a login, consent, or verification prompt, pause immediately and let the user sign in inside the built-in right-side browser pane before sending a follow-up `send_message` to resume.

*(Alternative if a local `google-flow-mcp` stdio server is active instead of UI automation: pass the absolute local device path `<workspace>/flow_4k_pack/varanasi/refs/<plate>.png` directly to its upload/generation tool.)*

## 3. Generate & Download the 7 Flow `4K` Clips

Read `flow_4k_pack/varanasi/flow_shots.json` and `flow_4k_pack/varanasi/FLOW_4K_SHOT_GUIDE.md`. Create each of the 7 shots in order (`16:9` Landscape, `Download -> Upscaled (4K)`), using the exact `prompt` (and `extend_prompt` for `s09`):

| Filename | Flow Mode | Reference Plates (`flow_4k_pack/varanasi/`) | Duration / Action |
| :--- | :--- | :--- | :--- |
| `s02.mp4` | Frames / Ingredients to Video (Silent) | `refs/temple_dawn_corridor.png` | `6s` -> Download `4K` |
| `s05.mp4` | Frames / Ingredients to Video (Silent) | `refs/acharya_kiosk_wide.png` | `8s` -> Download `4K` |
| `s06.mp4` | Ingredients to Video (`Omni 1.2 Flash`, Audio ON) | `refs/acharya_closeup.png` | `10s` -> Verify lip-sync -> Download `4K` |
| `s07.mp4` | Ingredients to Video (`Omni 1.2 Flash`, Audio ON) | `refs/ananya_acharya_twoshot.png`, `refs/acharya_closeup.png`, `refs/ananya_closeup.png` | `12s` -> Verify 3 Hindi lines finish cleanly -> Download `4K` |
| `s08.mp4` | Frames / Ingredients to Video (Silent) | `refs/edge_sanctuary_unit.png` | `6s` -> Download `4K` |
| `s09.mp4` | Ingredients to Video (`Omni 1.2 Flash` + **Extend**, Audio ON) | `refs/ananya_acharya_twoshot.png`, `refs/acharya_closeup.png`, `refs/ananya_closeup.png` | Generate `10s` base -> run **`Extend` (`+6s`)** using `extend_prompt` -> Download merged `4K` |
| `s10.mp4` | Frames / Ingredients to Video (Silent) | `refs/ananya_acharya_twoshot.png` | `8s` -> Download `4K` |

After each `Download -> Upscaled (4K)` completes, locate the downloaded `.mp4` inside the browser subagent downloads directory (`<Artifact Directory Path>/browser_sandbox/...`) or the user's `~/Downloads` folder, verify resolution with `ffprobe` (`3840x2160` expected), and move/copy it to `flow_4k_pack/varanasi/flow_clips/<sXX>.mp4`.

## 4. Final Step: Local 4K Stitch OR Upload Clips Back for Cloud VM Stitching

### Option 1 — Stitch Locally on Your Device (`$0` Video/Image/TTS Spend)
Once all 7 clips exist in `flow_4k_pack/varanasi/flow_clips/`, run the sample-locked `3840x2160` stitcher (reusing `refs/*.png` and `cache/tts_*.wav`):

```bash
python -m src.long_video \
  --storyboard storyboards/holospectra_varanasi_enterprise_2min.json \
  --work-dir flow_4k_pack/varanasi \
  --flow-clips-dir flow_4k_pack/varanasi/flow_clips \
  --output-resolution 4k \
  --out outputs/holospectra_varanasi_flow_4k_master.mp4
```

Verify final streams with `ffprobe` (`3840x2160`, `24 fps`, `h264` + `aac` `48000 Hz` stereo).

### Option 2 — Upload Clips From Local Device to GitHub Release (Cloud VM Handoff)
To hand the 7 `4K` `.mp4` clips back to the remote cloud VM session for Vertex AI STT alignment and final assembly (without hitting Git's 100 MB commit limit), upload them as GitHub Release assets on `saikiran-hue/Remote-controll`:

```bash
gh release create flow-4k-clips-v1 flow_4k_pack/varanasi/flow_clips/*.mp4 \
  -R saikiran-hue/Remote-controll \
  --title "Google Flow 4K Varanasi Clips" \
  --notes "4K clips exported from local desktop Google Flow session"
```

If release `flow-4k-clips-v1` already exists, update assets instead with:

```bash
gh release upload flow-4k-clips-v1 flow_4k_pack/varanasi/flow_clips/*.mp4 \
  -R saikiran-hue/Remote-controll \
  --clobber
```
