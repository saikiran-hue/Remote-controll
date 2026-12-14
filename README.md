# Vertex AI Media Toolkit (TTS, STT, Image, Video)

Starter Python toolkit using the official `google-genai` SDK on Vertex AI (Gemini Platform) with Application Default Credentials (ADC).

## Setup

1. **Activate the virtual environment**:
   ```bash
   source .venv/bin/activate
   ```
   *(Or recreate it with `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.)*

2. **Configure `.env`**:
   Copy `.env.example` to `.env` and set your Google Cloud Project ID:
   ```bash
   cp .env.example .env
   ```

3. **Verify ADC & Vertex AI access**:
   ```bash
   python -m src.verify
   ```

## Usage

### 1. Text-to-Speech (TTS)
Uses `gemini-3.8-flash-lite-tts` (default, cost-efficient) or `gemini-3.8-flash-tts` (studio fidelity):
```bash
python -m src.tts "Hello from Vertex AI!" --out outputs/hello.wav
python -m src.tts "Welcome to the demo." --model gemini-3.8-flash-tts --voice Puck --style "warm and cheerful"
```

### 2. Speech-to-Text (STT)
Uses `gemini-3.5-transcribe` (default, `global`) or `gemini-3.8-flash`:
```bash
python -m src.stt outputs/hello.wav
python -m src.stt recording.mp3 --diarization --word-timestamps --language en-US --json
```

### 3. Image Generation
Uses `gemini-3.1-flash-image` (default), `gemini-3.1-flash-lite-image` (lowest cost), `gemini-nano-banana-3`, or `gemini-3-pro-image`:
```bash
python -m src.image_gen "A minimalist desk setup at sunset, warm lighting" --out outputs/desk.png --aspect-ratio 16:9
python -m src.image_gen "Studio photo of a sleek remote controller" --model gemini-3.1-flash-lite-image
```

### 4. Video Generation, Extend, Edit & 4K (Veo 3.1 & Gemini Omni 1.2 Flash)
Uses **`gemini-omni-1.2-flash`** (`global`, synced audio, stateful `Extend`, conversational `Edit`, keyframe interpolation, draft-to-`4K` upscale) and **`veo-3.1-*`** (`us-central1`):

#### Gemini Omni 1.2 Flash (`src.omni_video`) — Flow-style workflow on GCP credits
```bash
# Base 8s 720p shot with character reference (auto-saves outputs/base.mp4.meta.json)
python -m src.omni_video "Calm studio shot of speaker welcoming viewers" \
  --ref ref_plate.png --duration 8 --resolution 720p --out outputs/base.mp4

# Multi-turn Extend (+3s to +10s per turn, up to 30-40s continuous)
python -m src.omni_video "Speaker smiles and gestures toward the display." \
  --extend --from-meta outputs/base.mp4.meta.json --duration 10 --out outputs/extended.mp4

# Conversational Edit (via prior interaction sidecar, or --video clip.mp4 [--strip-audio])
python -m src.omni_video "Add soft golden bokeh lighting in the background. Keep everything else the same." \
  --edit --from-meta outputs/base.mp4.meta.json --out outputs/edited.mp4

# First-and-last-frame interpolation (3s-10s)
python -m src.omni_video "Smooth camera transition from dawn to illuminated night" \
  --first-frame start.png --last-frame end.png --duration 8 --out outputs/interp.mp4

# Draft-to-4K standalone upscale (3840x2160)
python -m src.omni_video --upscale --video outputs/base.mp4 --resolution 4k --out outputs/base_4k.mp4
```

#### Veo 3.1 (`src.video_gen`)
```bash
# Economical B-roll (veo-3.1-fast-generate-001 or veo-3.1-lite-generate-001)
python -m src.video_gen "Slow aerial shot of misty mountains at dawn" --duration 4 --aspect-ratio 16:9 --out outputs/mountains.mp4

# First-to-last frame keyframe transition
python -m src.video_gen "Camera smoothly orbits the scene" --image start.png --last-frame end.png --duration 6

# Native 4K generation (requires veo-3.1-generate-001 at 8s)
python -m src.video_gen "Cinematic sunrise over temple courtyard" --model veo-3.1-generate-001 --duration 8 --resolution 4k --out outputs/temple_4k.mp4

# Extend a 720p Veo clip (+7s) or guide with asset references (up to 3)
python -m src.video_gen "Continue panning past glowing diyas" --extend-video outputs/mountains.mp4 --duration 7 --resolution 720p
python -m src.video_gen "Character walks through temple courtyard" --ref char.png --ref robe.png --duration 8
```

### 5. Dual-Key Audio-First 2-Minute Synced Video Pipeline
Builds a sample-accurate ~2-minute `1080p` video by generating narration (`gemini-3.8-flash-lite-tts`) and lip-synced dialogue (`gemini-omni-1.2-flash`) **first**, aligning captions/card reveals to real audio timestamps (`ffprobe` + `gemini-3.8-flash` / optional `GEMINI_FREE_API_KEY`), and assembling everything cleanly via `ffmpeg`:
```bash
# Build from the HoloSpectra 2-minute storyboard (prod = 720p Omni, draft = 360p Omni)
python -m src.long_video \
  --storyboard storyboards/holospectra_2min.json \
  --ref-video path/to/source.mp4 \
  --mode prod \
  --out outputs/holospectra_2min_synced.mp4

# Draft a fresh 2-minute storyboard from any topic (uses GEMINI_FREE_API_KEY if set)
python -m src.long_video --from-topic "Solar microgrids for rural clinics" --mode draft
```

### 6. Hybrid Google Flow 4K + Vertex AI Workflow (`$0` Video API Spend)
Export reference plates, `Kore` Vertex TTS audio, and copy-paste Google Flow prompts, then stitch your Flow-exported `4K` MP4s (`3840x2160`) into a sample-locked `4K` master using Vertex AI only for speech alignment and TTS:
```bash
# 1. Export reference plates, TTS WAVs, 4K previews, and copy-paste shot guide + ZIP
python -m src.flow_pack \
  --storyboard storyboards/holospectra_varanasi_enterprise_2min.json \
  --work-dir outputs/holospectra_varanasi_build \
  --out-dir outputs/holospectra_varanasi_flow_4k_pack

# 2. Drop exported Flow 4K clips (s02.mp4, s05.mp4, s06.mp4, s07.mp4, s08.mp4, s09.mp4, s10.mp4)
#    into flow_clips/ and assemble the native 3840x2160 4K master:
python -m src.long_video \
  --storyboard storyboards/holospectra_varanasi_enterprise_2min.json \
  --work-dir outputs/holospectra_varanasi_build \
  --flow-clips-dir outputs/holospectra_varanasi_flow_4k_pack/flow_clips \
  --output-resolution 4k \
  --out outputs/holospectra_varanasi_flow_4k_master.mp4
```

#### Local Desktop Testing Quickstart (Antigravity Desktop + Interactive Chrome)
This repo bundles `flow_4k_pack/varanasi/` (all 6 pre-rendered `1920x1080` reference plates, 19 `Kore` Vertex TTS audio cues, `FLOW_4K_SHOT_GUIDE.md`, and the project skill `.agents/skills/google-flow-4k/SKILL.md`) so you can run Google Flow interactively in your local desktop Chrome session without paying to regenerate plates or narration:
1. **Install prerequisites locally** (Python 3.10+, `ffmpeg`/`ffprobe`, and Google Chrome, Chromium, or Microsoft Edge; optional `CHROME_BIN` env var).
2. **Clone & install**:
   ```bash
   git clone https://github.com/saikiran-hue/Remote-controll.git
   cd Remote-controll
   python -m venv .venv
   # macOS/Linux: source .venv/bin/activate | Windows PowerShell: .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   cp .env.example .env  # set GOOGLE_CLOUD_PROJECT (for Vertex STT) or GEMINI_FREE_API_KEY
   ```
3. **Generate & Stitch in 4K**:
   - Open this folder in **Antigravity Desktop** (it auto-discovers the `google-flow-4k` skill), sign in to `https://flow.google.com` in Chrome, and have your agent generate the 7 clips into `flow_4k_pack/varanasi/flow_clips/`.
   - Stitch the `3840x2160` 4K master against the bundled cache:
     ```bash
     python -m src.long_video \
       --storyboard storyboards/holospectra_varanasi_enterprise_2min.json \
       --work-dir flow_4k_pack/varanasi \
       --flow-clips-dir flow_4k_pack/varanasi/flow_clips \
       --output-resolution 4k \
       --out outputs/holospectra_varanasi_flow_4k_master.mp4
     ```

### 7. Creator-Grade Remotion Motion Studio (`16:9` 4K & `9:16` Shorts — V2 Documentary Retention Edition)
Eliminate flat title slides and 2010 CSS UI overlays with theatrical motion-design compositions in [`creator_studio/`](creator_studio/) — featuring 85%+ full-bleed footage, pre-baked organic paper/brush/ink/35mm-grain/light-leak textures (`zero` runtime CSS blur/shadow filters), `rembg` rotoscoped text depth sandwiches, a tactile archival dossier interrupt, dynamic `2.39:1` anamorphic reveal/finale bars, thin gold SVG hardware leader lines, boxless 2–5 word `EditorialCaptions`, a 6-movement acoustic orchestral score (`creator_studio/public/music/*.mp3`) with punctuated silence drops, and varied non-repeating transitions (`paperSlideUp`, hard cuts, amber/gold `opticalFilmBurn`, and `zoomThroughCut`).

Bundled motion-design agent skills live under `.agents/skills/` (`remotion-best-practices`, `remotion-markup`, `remotion-captions`, `remotion-render`, `beat-sync-editing`, `remotion-video`, `motion-art-direction`, `animation-principles`, `shot-composition`, and `creative-edits-director`).

1. **Install Python, Node, and optional FluidSynth soundfont dependencies**:
   ```bash
   sudo apt-get install -y fluidsynth fluid-soundfont-gm   # Optional: FluidR3_GM orchestral synthesis (built-in NumPy fallback if absent)
   pip install -r requirements-creator.txt
   cd creator_studio && npm install && cd ..
   ```
2. **Prepare organic textures, foreground cutouts, 6-movement score, SFX, and `timeline.json`** (`$0.00` API spend; invokes [`src/compose_cinema_score.py`](src/compose_cinema_score.py) and automatically prioritizes true `4K` Google Flow clips placed in `flow_4k_pack/varanasi/flow_clips/` over cached clips or Ken Burns proxies):
   ```bash
   python -m src.prepare_creator_assets
   ```
3. **Preview live or render `16:9` / `4K` / `9:16` Shorts**:
   ```bash
   cd creator_studio
   npm run typecheck     # Verify TypeScript strict types
   npm run studio        # Live interactive timeline preview
   npm run render:16x9   # Renders ../outputs/holospectra_creator_edit_16x9.mp4
   npm run render:4k     # Renders 3840x2160 4K master (--scale=2)
   npm run render:short  # Renders 1080x1920 vertical Short/Reel
   ```


## Dual-Key Routing & Tips for Stretching a $40 Credit Budget
- **Free Text Key (`GEMINI_FREE_API_KEY`)**: Set an AI Studio key in `.env` so `--from-topic` storyboard generation and dialogue caption alignment run at `$0` on Google AI Studio while Vertex AI ADC credits (`GOOGLE_CLOUD_PROJECT`) handle TTS, Veo, and Omni media generation.
- **Draft vs. Prod**: Test with `--mode draft` (`360p` Omni) before rendering `--mode prod` (`720p` Omni upscaled cleanly alongside native `1080p` cards). Cached clips under `outputs/*/cache/` are reused automatically on reruns.
- **TTS**: Default to `gemini-3.8-flash-lite-tts` for drafts and batch jobs.
- **Video**: Test B-roll prompts with `veo-3.1-lite-generate-001` at `--duration 4` or `6` with `--no-audio` before higher-tier renders.
- **Image**: Use `gemini-3.1-flash-lite-image` or `gemini-3.1-flash-image` for fast iteration before switching to `gemini-3-pro-image` or `gemini-nano-banana-3`.
- **Security**: Never commit `.env` or service account JSON files — both are ignored in `.gitignore`.
