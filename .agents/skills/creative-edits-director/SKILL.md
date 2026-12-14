---
name: creative-edits-director
description: Directs high-retention @Creativeeditss-level creator motion graphics, 3-layer rotoscoped text depth sandwiches, 3D glassmorphic card decks, whip-blur transitions, and 120 BPM beat-synced SFX in Remotion 4.0.549 across 16:9 and 9:16 formats.
---

# Creative Edits Director Skill (`@Creativeeditss`-Grade Remotion Motion Studio)

Use this skill alongside `remotion-best-practices`, `remotion-markup`, `remotion-captions`, `beat-sync-editing`, and `remotion-video` when directing or customizing `creator_studio/`.

## 1. Visual Craft Rules (Zero Generic Blank Slides)

1. **Zero Dead/Blank Title Pages:** Never cut away from live video to a flat, static text slide. Every headline, comparison, card deck, or feature callout MUST float over live motion (slow-push video, Ken Burns reference plates, animated radial glow, technical protractor grid `@ 15°/30°` arcs, and drifting `noise2D` bokeh particles).
2. **0–3s Outcome-First Hook (`3D Fanned Card Deck`):** Open immediately on Frame 0 with 3 tilted frosted-glass video preview cards (`perspective(1400px)`) fanning out on beat, then push/zoom through the center card bezel straight into live-action footage.
3. **3-Layer Rotoscoped Depth Sandwich:** Place giant condensed uppercase display typography (`Anton` / Impact-grade, crisp `#FAF4EC` top line + glowing `#F59E0B` saffron / `#EF4444` crimson bloom bottom line) **behind** pre-extracted `rembg` foreground subject cutouts (`public/cutouts/*_fg.png`) and **in front of** pushing background layers (`[Background Plate/Video] -> [Display Typography] -> [Foreground Subject PNG @ 1.035x Parallax]`).
4. **Comparison Split Cards (`$10 vs $199` Pattern):** Contrast pain vs. solution visually on one frame — desaturated low-contrast "Old/Cloud" card stamped with glowing crimson corner-bracket reticles and `✕` warnings behind a sharp, warm-lit front hero card showing live `1080p`/`4K` footage and real-time counters (`0.0 KB CLOUD`).
5. **AE/Figma Bounding-Box Selection Pills & Micro-HUD:** Style callout chips with thin white corner-bracket selection handles and animated cursor clicks (`mouse-click.wav`), and maintain a non-intrusive minimalist camera viewfinder HUD (`REC` pulse dot, corner reticles, ticking `MM:SS:mmm` timecode) so no frame ever reads as frozen.
6. **Orbital Node Networks & Spotlight Focus Masks:** Animate curved SVG Bezier paths (`strokeDashoffset`) radiating from core hardware/app nodes to orbiting frosted cards, and pair multi-speaker shots with soft radial spotlight vignettes tracking the active speaker plus iOS frosted-glass consent/recognition banners (`ding.wav`).

## 2. `120 BPM` Beat Grid & Audio-Visual Synchronization

- **Frame Math (`30 fps`, `120 BPM`):** `1 beat = 0.500s = 15 frames`; `1/2 beat = 7.5 frames`; `1 bar = 60 frames`.
- **Directional Whip-Blur Transitions (`360° Shutter`):** Bridge acts with overlapping `12-frame` `WhipBlurPresentation` transitions (`translateX` + horizontal stretch + directional CSS blur peaking at mid-wipe + warm golden light-sweep flash).
- **Multi-Layer Sound Mix:**
  - `sfx/beat_bed_120bpm.wav` continuously underpins momentum (`volume = 0.25` on hooks/transitions, interpolated smoothly down to `0.065` whenever TTS narration or Gemini Omni dialogue is speaking).
  - Pre-transition tension (`sfx/riser_swell.wav`, `24 frames` before cut) lands into `sfx/whip.wav` / `sfx/whoosh.wav` + `sfx/sub_impact.wav` on Frame 0 of the incoming act.
  - UI accents (`sfx/mouse-click.wav` on selection-handle pills, `sfx/ding.wav` on iOS consent banner, `sfx/shutter-modern.wav` on spotlight switches).

## 3. Dual-Format Responsive Choreography (`16:9` & `9:16`)

- Use `const isVertical = height > width;` in every scene so `HoloSpectraCreator16x9` (`1920x1080`, scalable to `4K` via `--scale=2`) and `HoloSpectraShort9x16` (`1080x1920`) adapt deck layouts, stacked split comparisons, centered kinetic captions, and cutout crops cleanly without clipping or tiny text.
- Respect vertical Reels/Shorts safe zones (`top >= 150px`, `bottom >= 260px`, `side >= 54px`) in `9:16`.

## 4. Pipeline Commands

1. Regenerate cutouts, offline `120 BPM` beat/SFX WAVs, and `src/data/timeline.json` (`$0` API cost; automatically picks up `flow_4k_pack/varanasi/flow_clips/*.mp4` if present):
   ```bash
   python -m src.prepare_creator_assets
   ```
2. Typecheck, preview in Studio, and render `16:9` / `4K` / `9:16` from `creator_studio/`:
   ```bash
   npm run typecheck
   npm run studio
   npm run render:16x9
   npm run render:short
   npm run render:4k
   ```
