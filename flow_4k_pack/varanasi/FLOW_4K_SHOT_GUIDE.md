# Google Flow 4K Shot Pack — HoloSpectra Sanctuary — Kashi Edition (Enterprise 4-Approach 2-Minute Promo)

Use **Google Flow (`flow.google.com`)** to generate & upscale the **7 live-action 4K MP4 clips** below,
while **Vertex AI** supplies all character plates (`refs/*.png`), `Kore` narration (`vertex_tts_audio/*.wav`),
speech-to-subtitle millisecond alignment (`gemini-3.8-flash`), `3840x2160` story cards, and final 4K stitching.

## Quick Settings in Google Flow
- **Aspect Ratio:** `16:9` (Landscape)
- **Export Setting:** Generate draft -> verify dialogue/motion -> **Extend** (for `s09.mp4`) -> **Download -> Upscaled (4K)** (`3840x2160`).
- **Expected Filenames:** `s02.mp4, s05.mp4, s06.mp4, s07.mp4, s08.mp4, s09.mp4, s10.mp4`

---

### Shot 1: Save as `flow_clips/s02.mp4` (`s02_dawn_at_kashi`)
- **Flow Mode:** Frames to Video (or Ingredients to Video, Silent / Ambience only)
- **Attach References (`Ingredients` / `Frames`):** `refs/temple_dawn_corridor.png`
- **Target Base Length:** `6s`
- **Export:** Download -> Upscaled (4K)

**Base Prompt (copy-paste into Google Flow):**
```text
Smooth slow forward cinema gimbal glide down the carved sandstone Varanasi temple corridor at golden dawn. Warm morning sunbeams filter softly through faint incense haze, brass bells gently gleam above pilgrims waiting peacefully down the corridor. Natural realistic camera physics, completely silent, no text overlays.
```

> Paired with Vertex AI `Kore` voiceover: *"At dawn in Varanasi, thousands arrive carrying a quiet prayer."*

### Shot 2: Save as `flow_clips/s05.mp4` (`s05_sanctuary_reveal_hero`)
- **Flow Mode:** Frames to Video (or Ingredients to Video, Silent / Ambience only)
- **Attach References (`Ingredients` / `Frames`):** `refs/acharya_kiosk_wide.png`
- **Target Base Length:** `8s`
- **Export:** Download -> Upscaled (4K)

**Base Prompt (copy-paste into Google Flow):**
```text
Majestic slow Steadicam push-in across the sunlit carved-sandstone Varanasi temple alcove toward the sleek brushed-brass and clear glass HoloSpectra Sanctuary kiosk. Inside the glass frame, Elder Acharyaji stands serenely in his saffron shawl, folds his hands gently into Namaste, and offers a warm slight bow as diya flames softly flicker on either side. Natural sunlight, photorealistic cinema textures, no text or graphics.
```

> Paired with Vertex AI `Kore` voiceover: *"So we created HoloSpectra Sanctuary — a photorealistic Acharya who lives entirely inside the temple walls."*

### Shot 3: Save as `flow_clips/s06.mp4` (`s06_acharya_welcome`)
- **Flow Mode:** Ingredients to Video (Gemini Omni 1.2 Flash · Dialogue Audio ON)
- **Attach References (`Ingredients` / `Frames`):** `refs/acharya_closeup.png`
- **Target Base Length:** `10s`
- **Export:** Download -> Upscaled (4K)

**Base Prompt (copy-paste into Google Flow):**
```text
Single continuous unbroken locked-off medium close-up shot with zero scene cuts. Inside the brushed-brass and glass HoloSpectra Sanctuary frame in front of carved sandstone pillars, Elder Acharyaji (the exact silver-bearded priest from the reference image in his saffron shawl) smiles gently at the camera, folds his hands briefly in greeting, and speaks clearly in calm, warm Indian English with natural lip-sync and unhurried pacing so his final words finish cleanly by 8 seconds, leaving 2 seconds of serene eye contact and natural breathing: 'Pranam, and welcome. I am Acharya ji. Here, no prayer is rushed — I listen, I remember, and I stay.' Quiet indoor temple alcove acoustics, soft subtle natural room tone only, no background music, no crowds, no bells, no text or subtitles on screen.
```

### Shot 4: Save as `flow_clips/s07.mp4` (`s07_visit1_ananya_consent`)
- **Flow Mode:** Ingredients to Video (Gemini Omni 1.2 Flash · Dialogue Audio ON)
- **Attach References (`Ingredients` / `Frames`):** `refs/ananya_acharya_twoshot.png`, `refs/acharya_closeup.png`, `refs/ananya_closeup.png`
- **Target Base Length:** `12s`
- **Export:** Download -> Upscaled (4K)

**Base Prompt (copy-paste into Google Flow):**
```text
Single continuous locked-off wide two-shot matching the spatial composition of the first reference image inside the carved sandstone Varanasi temple alcove. On the left in three-quarter profile stands Ananya (matching the third reference image in muted-teal kurta and ivory dupatta). On the right inside the brushed-brass glass HoloSpectra kiosk stands Elder Acharyaji (matching the second reference image in silver beard and saffron shawl). Both remain stationary facing each other with natural micro-expressions, gentle gestures, and crisp lip-sync. Speak with clear natural pacing so all three Hindi lines complete smoothly within 10 seconds, leaving 2 seconds of serene silence at the end: First, Acharyaji asks warmly: 'Pranam beti. Kya main aapki prarthana yaad rakh sakta hoon?' Next, Ananya replies earnestly with hands together: 'Ji Acharyaji. Main Ananya hoon. Pitaji ki surgery ke liye aayi hoon.' Finally, Acharyaji raises one palm gently in reassurance: 'Mahadev raksha karenge, Ananya beti.' Quiet indoor temple alcove acoustics, zero music, zero background noise, no text or subtitles on screen.
```

### Shot 5: Save as `flow_clips/s08.mp4` (`s08_edge_vault_broll`)
- **Flow Mode:** Frames to Video (or Ingredients to Video, Silent / Ambience only)
- **Attach References (`Ingredients` / `Frames`):** `refs/edge_sanctuary_unit.png`
- **Target Base Length:** `6s`
- **Export:** Download -> Upscaled (4K)

**Base Prompt (copy-paste into Google Flow):**
```text
Slow macro cinema slider pan right across the brushed-brass and obsidian-slate HoloSpectra Sanctuary on-premise appliance resting quietly inside the carved sandstone niche. The subtle amber LED breathes calmly while nearby temple diya flames cast organic warm reflections across the brushed metal. Completely silent, no text overlays.
```

> Paired with Vertex AI `Kore` voiceover: *"Every voiceprint stays encrypted on one air-gapped vault inside the shrine."*

### Shot 6: Save as `flow_clips/s09.mp4` (`s09_visit2_ananya_return_extended`)
- **Flow Mode:** Ingredients to Video (Base + Flow Extend -> Merged 4K · Dialogue ON)
- **Attach References (`Ingredients` / `Frames`):** `refs/ananya_acharya_twoshot.png`, `refs/acharya_closeup.png`, `refs/ananya_closeup.png`
- **Target Base Length:** `10s` + **Extend:** `+6s`
- **Export:** Download -> Upscaled (4K)

**Base Prompt (copy-paste into Google Flow):**
```text
Single continuous locked-off wide two-shot matching the first reference image in the carved sandstone Varanasi temple alcove. Ananya (third reference image, muted-teal kurta) stands left facing right; Elder Acharyaji (second reference image, silver beard, saffron shawl) stands inside the brushed-brass HoloSpectra kiosk facing left. Speak with natural unhurried pacing so both Hindi lines finish cleanly by 8.5 seconds, ending in warm eye contact and smiling composure: First, Acharyaji greets her joyfully: 'Ananya beti, swagat hai! Pitaji ki surgery kaisi rahi?' Next, Ananya beams with relief and folds her hands gratefully: 'Sab safal raha Acharyaji! Aaj woh ghar aa gaye.' Quiet indoor temple acoustics, no music, no text overlays.
```

**Extend Prompt (`+6s` continuation in Flow):**
```text
Extend this video seamlessly in the same continuous locked-off two-shot inside the carved sandstone temple alcove. Maintaining exact facial identity and wardrobe continuity for Ananya on the left and Elder Acharyaji inside the glass kiosk on the right, both join their palms peacefully in grateful Namaste as Acharyaji offers a serene blessing in 4 seconds: 'Har Har Mahadev. Ishwar unhein dirghayu dein. Om Namah Shivaya.' Leave 1.8 seconds of calm folded-hands Namaste silence at the end. Quiet indoor acoustics, no music, no text overlays.
```

### Shot 7: Save as `flow_clips/s10.mp4` (`s10_sandhya_blessing_hero`)
- **Flow Mode:** Frames to Video (or Ingredients to Video, Silent / Ambience only)
- **Attach References (`Ingredients` / `Frames`):** `refs/ananya_acharya_twoshot.png`
- **Target Base Length:** `8s`
- **Export:** Download -> Upscaled (4K)

**Base Prompt (copy-paste into Google Flow):**
```text
Warm golden late-afternoon sandhya light streaming gently across the carved sandstone Varanasi temple alcove. Smooth subtle camera arc around Ananya on the left standing serenely with hands folded in peaceful Namaste gratitude while Elder Acharyaji inside the glowing brushed-brass HoloSpectra Sanctuary kiosk gently raises his right hand in quiet blessing. Rich natural cinema bokeh, diya reflections on glass, completely silent audio, no text or subtitles.
```

> Paired with Vertex AI `Kore` voiceover: *"From ancient pilgrimage corridors to neighborhood mandirs, presence now scales without losing its soul."*

---

## Final Step: Stitch the 3840x2160 (4K) Master at $0 Video Credit Cost
Upload your 7 exported 4K MP4 files (`s02.mp4`, `s05.mp4`, `s06.mp4`, `s07.mp4`, `s08.mp4`, `s09.mp4`, `s10.mp4`)
into this chat or into `flow_4k_pack/varanasi/flow_clips/`, then run:

```bash
.venv/bin/python -m src.long_video \
  --storyboard storyboards/holospectra_varanasi_enterprise_2min.json \
  --work-dir flow_4k_pack/varanasi \
  --flow-clips-dir flow_4k_pack/varanasi/flow_clips \
  --output-resolution 4k \
  --out outputs/holospectra_varanasi_flow_4k_master.mp4
```
