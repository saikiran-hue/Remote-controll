---
name: creative-edits-director
description: Directs high-retention V2 documentary and creator motion edits in Remotion 4.0.549 across 16:9 and 9:16 — pairing 85%+ full-bleed real footage with pre-baked archival paper/brush/ink/grain/light-leak textures, 6-movement FluidSynth acoustic scoring with strategic silence drops, boxless 2-5 word cinema captions, and varied non-repeating transitions.
---

# Creative Edits Director Skill (V2 Cinema & 10M-View Documentary Retention Playbook)

Apply this playbook when turning multi-clip AI cinema or documentary footage into high-retention `16:9` masters and `9:16` vertical Shorts/Reels in [`creator_studio/`](../../creator_studio/).

## 1. Entrepreneur 1M–10M View Retention Principles

Grounded in the MrBeast Retention Memo, LegisMusic soundtrack guidance, Alex Hormozi retention playbook, Joyspace pattern-interrupt guide, and the AIR 4.5M-video retention study:

1. **85%+ Full-Bleed Real Footage & Zero "2010 CSS" Boxes:** Never wrap visuals in fake HTML rounded cards, neon border badges, blueprint grid overlays, or constant viewfinder corner HUD telemetry (`REC` dots / fake lens rings). Let live camera motion, composition, and real environments carry at least 85% of runtime.
2. **Motivated Pattern Interrupts Every 3–6 Seconds:** Maintain viewer curiosity through deliberate framing resets — motivated punch-ins (`1.04x`–`1.09x`), speaker angle cuts, `2.39:1` anamorphic reveal/finale letterbox bars (`CinemaPostOverlay`), or a **3-Layer Rotoscoped Depth Sandwich** putting pre-extracted `rembg` foreground subject cutouts (`public/cutouts/*_fg.png`) in front of `Playfair Display` italic + condensed uppercase `Anton` display typography over real footage.
3. **Tactile Mixed-Media Dossier Interrupts (Vox / Documentary Craft):** Contrasts or problem setups should never look like web pricing tables. Stage one physical archival paper interrupt (`textures/paper_archival.png`) featuring a tilted monochrome contact photo (`textures/dossier_photo_cloud.png`), a red paintbrush cross-out (`textures/brush_crimson.png`), and hand-drawn ink circling (`textures/ink_circle_red.png`), followed immediately by a smash cut back to warmth and color.
4. **Thin Architectural Hardware Callouts (Act 5):** For macro product/hardware shots, anchor clean `1px` SVG leader lines and small pins directly to physical chamfered geometry in the live frame — no glassmorphic pills or bounding-box cursors.

## 2. Zero Runtime CSS Filters for Fast Headless Rendering

- **Strict Rule:** Do **NOT** use runtime `backdropFilter`, `filter: blur(...)`, `drop-shadow(...)`, `mixBlendMode`, or `maskImage` in Remotion components. Runtime software compositing slows headless Chromium renders dramatically.
- **Pre-Bake Organic PNGs Offline:** Synthesize paper grain, paint brush strokes, hand-drawn ink circles, archival prints, golden/amber optical light leaks, and 35mm film grain once into `creator_studio/public/textures/*.png` inside [`src/prepare_creator_assets.py`](../../src/prepare_creator_assets.py), then animate only GPU-friendly `transform` (`translate` / `scale` / `rotate`) and `opacity`.
- Render masters with Remotion's patched `chrome-headless-shell` (`Page.remotionCreateFramePool`) and even integer dimensions for `yuv420p` (`1440x810` / `810x1440` at `--scale=0.75` or full `1920x1080` / `3840x2160` at `--scale=2`).

## 3. 6-Movement Evolving Acoustic Score & Strategic Silence

Never loop a single electronic beat bed across an entire video. Score each narrative beat with an evolving acoustic palette synthesized offline by [`src/compose_cinema_score.py`](../../src/compose_cinema_score.py) via Format-1 MIDI + FluidSynth (`FluidR3_GM.sf2`, plus multi-harmonic NumPy fallback) mastered with `ffmpeg loudnorm`:

| Cue File | Tempo | Palette & Instruments | Narrative Role |
| :--- | :--- | :--- | :--- |
| `music/m1_urgent_dawn.mp3` | `124 BPM` | Clockwork woodblock, deep Taiko, pizzicato strings | Urgent morning hook & rotoscoped reveal (`Act1DeckHook`) |
| `music/m2_dossier_mystery.mp3` | `98 BPM` | Vox-style pizzicato strings, vibraphone, low piano | Archival paper dossier (`Act2SplitCompare` part 1) |
| `music/m3_sacred_sanctuary.mp3` | `72 BPM` | Tubular temple bell, sitar phrases, harp arpeggios, slow strings | `2.39:1` sanctuary reveal + Acharya booth (`Act2b` + `Act3`) |
| `music/m4_intimate_vow.mp3` | `64 BPM` | Solo felt piano + delicate celesta | Consent spotlight & intimate prayer (`Act4ConsentSpotlight`) |
| `music/m5_vault_precision.mp3` | `108 BPM` | Warm precision marimba pulse + finger bass | `VARA-1` macro hardware callout (`Act5OrbitalVault`) |
| `music/m6_reunion_catharsis.mp3` | `84 BPM` | Intimate cello/piano opening -> full soaring strings & French horn | 35mm memory climax + `2.39:1` Sandhya finale (`Act6` + `Act7`) |

- **Punctuated Silence Drops:** Cut music with `sfx/tape_stop.wav`, hold a deliberate pocket of stripped-back dead air (~0.3s in `Act2` before `sfx/cinema_boom.wav` smash-reveals `Act2b`, plus raw voice + `ding.wav` opening `Act4`), and interpolate background score smoothly down during dialogue turns.

## 4. Varied Non-Repeating Transitions & Boxless Cinema Captions

- **Never Repeat Adjacent Transitions:** Alternate physical motion language across cuts in [`src/transitions/CinemaTransitions.tsx`](../../creator_studio/src/transitions/CinemaTransitions.tsx) and [`src/HoloSpectraCreatorVideo.tsx`](../../creator_studio/src/HoloSpectraCreatorVideo.tsx):
  - `Act1 -> Act2`: `paperSlideUp()` physical archival sheet wipe
  - `Act2a -> Act2b`: Internal silence smash-cut (`tape_stop.wav` -> silence -> `cinema_boom.wav` + `2.39:1` bars)
  - `Act2 -> Act3`: Direct hard beat cut (`0` frame overlap)
  - `Act3 -> Act4`: `opticalFilmBurn({leakImage: 'textures/light_leak_amber.png'})`
  - `Act4 -> Act5`: `zoomThroughCut()` dynamic lens punch into macro enclave
  - `Act5/4 -> Act6`: Hard cut into 35mm contact-sheet scrub (`Act6MemoryClimax`)
  - `Act6 -> Act7`: `opticalFilmBurn({leakImage: 'textures/light_leak_gold.png'})`
- **Boxless `EditorialCaptions`:** Group dialogue into natural 2–5 word `phraseIndex` chunks (`EditorialCaptions.tsx`). Render crisp editorial serif/sans subtitles directly over footage with subtle text shadow, warm amber active emphasis, organic brush highlight underlines (`BrushHighlight.tsx` + `textures/brush_gold.png`), and zero pill backgrounds or borders. Keep `9:16` subtitles inside vertical safe zones (`bottom >= 260px`, `top >= 150px`, `side >= 54px`) and keep `16:9` finale/reveal titles clear of `121px` `2.39:1` letterbox bars.

## 5. Pipeline Commands

1. Regenerate organic textures, `rembg` cutouts, 6-movement score + foley WAVs, and `src/data/timeline.json` (`$0.00` Vertex AI spend):
   ```bash
   python -m src.prepare_creator_assets
   ```
   Optional FluidSynth system package for full orchestral SF2 rendering (`NumPy` fallback runs automatically if omitted):
   ```bash
   sudo apt-get install -y fluidsynth fluid-soundfont-gm
   ```
2. Typecheck, preview in Remotion Studio, and render from `creator_studio/`:
   ```bash
   npm run typecheck
   npm run studio
   npm run render:16x9
   npm run render:short
   npm run render:4k
   ```
