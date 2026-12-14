---
name: google-flow-4k
description: Automate or stitch 4K (3840x2160) Google Flow video shots with cached Vertex AI reference plates, Kore TTS narration, STT subtitle alignment, and 4K HUD story cards on a local desktop Antigravity session.
---

# Google Flow 4K + Vertex AI Local Desktop Skill

Use this skill when running in **Antigravity Desktop / IDE** on the user's local machine with an interactive Chrome session signed in to Google Flow (`https://flow.google.com`).

## 1. Prerequisites & Pre-Cached Assets

This repository already bundles the expensive pre-generated assets under `flow_4k_pack/varanasi/` so **no image or TTS API calls** are needed when running this workflow:

- `flow_4k_pack/varanasi/refs/*.png` — 6 photorealistic `1920x1080` reference plates (`temple_dawn_corridor.png`, `acharya_closeup.png`, `acharya_kiosk_wide.png`, `ananya_closeup.png`, `ananya_acharya_twoshot.png`, `edge_sanctuary_unit.png`).
- `flow_4k_pack/varanasi/cache/tts_*.wav` — 19 pre-synthesized Vertex AI `Kore` (`en-IN`) narration cues.
- `flow_4k_pack/varanasi/FLOW_4K_SHOT_GUIDE.md` & `flow_4k_pack/varanasi/flow_shots.json` — full shot list, Flow modes, Extend instructions, and expected filenames.

To run the final stitcher (`src.long_video`), ensure `.env` configures either:
- `VERTEX_AUTH_MODE=adc` + `GOOGLE_CLOUD_PROJECT=<your-project-id>` (for Vertex AI speech-to-subtitle alignment on dialogue shots `s06`, `s07`, `s09`), OR
- `GEMINI_FREE_API_KEY=<key>` (for `$0` Gemini API dialogue timing alignment).
- Local `ffmpeg` (`ffprobe`) and Google Chrome / Chromium / Microsoft Edge installed.

## 2. Generate & Download the 7 Flow `4K` Clips

Open `https://flow.google.com` in the desktop Chrome browser (or connect a local desktop `flow-mcp` server to your signed-in Chrome profile). Ask the user to confirm they are signed into their Google account in that browser before automating clicks.

Read `flow_4k_pack/varanasi/flow_shots.json` and create each of the 7 shots in order (`16:9` Landscape, `Download -> Upscaled (4K)`), saving them into `flow_4k_pack/varanasi/flow_clips/`:

| Filename | Flow Mode | Reference Plates (`flow_4k_pack/varanasi/`) | Duration / Action |
| :--- | :--- | :--- | :--- |
| `s02.mp4` | Frames / Ingredients to Video (Silent) | `refs/temple_dawn_corridor.png` | `6s` -> Download `4K` |
| `s05.mp4` | Frames / Ingredients to Video (Silent) | `refs/acharya_kiosk_wide.png` | `8s` -> Download `4K` |
| `s06.mp4` | Ingredients to Video (`Omni 1.2 Flash`, Audio ON) | `refs/acharya_closeup.png` | `10s` -> Verify lip-sync -> Download `4K` |
| `s07.mp4` | Ingredients to Video (`Omni 1.2 Flash`, Audio ON) | `refs/ananya_acharya_twoshot.png`, `refs/acharya_closeup.png`, `refs/ananya_closeup.png` | `12s` -> Verify 3 Hindi lines finish cleanly -> Download `4K` |
| `s08.mp4` | Frames / Ingredients to Video (Silent) | `refs/edge_sanctuary_unit.png` | `6s` -> Download `4K` |
| `s09.mp4` | Ingredients to Video (`Omni 1.2 Flash` + **Extend**, Audio ON) | `refs/ananya_acharya_twoshot.png`, `refs/acharya_closeup.png`, `refs/ananya_closeup.png` | Generate `10s` base -> run **`Extend` (`+6s`)** using `extend_prompt` -> Download merged `4K` |
| `s10.mp4` | Frames / Ingredients to Video (Silent) | `refs/ananya_acharya_twoshot.png` | `8s` -> Download `4K` |

Use the exact `prompt` (and `extend_prompt` for `s09`) from `flow_4k_pack/varanasi/flow_shots.json` / `flow_4k_pack/varanasi/FLOW_4K_SHOT_GUIDE.md`.

## 3. Stitch the Native `3840x2160` (`4K`) Master

Once all 7 clips exist in `flow_4k_pack/varanasi/flow_clips/`, run the sample-locked stitcher (this reuses the bundled `refs/*.png` and `cache/tts_*.wav`, renders native `3840x2160` HTML story cards & RGBA HUD overlays, aligns dialogue subtitles cleanly, and spends `$0` on video/image/TTS APIs):

```bash
python -m src.long_video \
  --storyboard storyboards/holospectra_varanasi_enterprise_2min.json \
  --work-dir flow_4k_pack/varanasi \
  --flow-clips-dir flow_4k_pack/varanasi/flow_clips \
  --output-resolution 4k \
  --out outputs/holospectra_varanasi_flow_4k_master.mp4
```

Verify the final output dimensions and audio streams with `ffprobe` (`3840x2160`, `24 fps`, `h264` + `aac` `48000 Hz` stereo).
