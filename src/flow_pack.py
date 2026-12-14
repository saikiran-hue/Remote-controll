"""Export a ready-to-shoot Google Flow 4K Shot Pack using Vertex AI plates and TTS audio."""

from __future__ import annotations

import argparse
import json
import shutil
import zipfile
from pathlib import Path
from typing import Any

from src.extract_refs import prepare_reference_plates, prepare_storyboard_plates
from src.long_video import _cached_tts
from src.render_cards import render_hud_overlay_png, render_slide_png


def export_flow_pack(
    storyboard_path: Path,
    *,
    work_dir: Path = Path("outputs/holospectra_varanasi_build"),
    pack_dir: Path = Path("outputs/holospectra_varanasi_flow_4k_pack"),
) -> Path:
    """Export reference plates, Vertex TTS audio, 4K previews, shot list, and zip bundle."""
    sb = json.loads(storyboard_path.read_text(encoding="utf-8"))
    narrator = sb.get("narrator", {})

    refs_cache_dir = work_dir / "refs"
    tts_cache_dir = work_dir / "cache"
    refs_cache_dir.mkdir(parents=True, exist_ok=True)
    tts_cache_dir.mkdir(parents=True, exist_ok=True)

    pack_refs_dir = pack_dir / "refs"
    pack_tts_dir = pack_dir / "vertex_tts_audio"
    pack_clips_dir = pack_dir / "flow_clips"
    pack_dir.mkdir(parents=True, exist_ok=True)
    pack_refs_dir.mkdir(parents=True, exist_ok=True)
    pack_tts_dir.mkdir(parents=True, exist_ok=True)
    pack_clips_dir.mkdir(parents=True, exist_ok=True)

    cost_log: list[dict[str, Any]] = []
    if sb.get("reference_plates"):
        refs = prepare_storyboard_plates(sb["reference_plates"], refs_cache_dir, cost_log=cost_log)
    else:
        refs = prepare_reference_plates(None, refs_cache_dir)

    copied_refs: dict[str, Path] = {}
    for ref_id, src_png in refs.items():
        dst = pack_refs_dir / src_png.name
        shutil.copy2(src_png, dst)
        copied_refs[ref_id] = dst

    # Export ordered TTS WAVs & extract video shots
    tts_index = 1
    exported_wavs: list[dict[str, Any]] = []
    shots: list[dict[str, Any]] = []

    def _export_tts_line(label: str, text: str) -> None:
        nonlocal tts_index
        if not text.strip():
            return
        wav_path, dur = _cached_tts(text, narrator, tts_cache_dir, cost_log)
        dest_name = f"{tts_index:02d}_{label}.wav"
        dest_path = pack_tts_dir / dest_name
        shutil.copy2(wav_path, dest_path)
        exported_wavs.append({"file": dest_name, "scene": label, "duration_sec": round(dur, 3), "text": text})
        tts_index += 1

    preview_card_spec: dict[str, Any] | None = None
    preview_hud_spec: dict[str, Any] | None = None

    for scene in sb.get("scenes", []):
        sid = scene["id"]
        stype = scene["type"]
        prefix = sid.split("_")[0].lower()

        if stype == "card":
            if preview_card_spec is None:
                preview_card_spec = scene["slide"]
            if scene.get("tts"):
                _export_tts_line(sid, scene["tts"])

        elif stype == "card_sequence":
            for idx, cue in enumerate(scene.get("cues", [])):
                if cue.get("tts"):
                    _export_tts_line(f"{sid}_c{idx}", cue["tts"])

        elif stype == "veo_broll":
            if scene.get("tts"):
                _export_tts_line(sid, scene["tts"])
            ref_key = scene.get("ref")
            attach = [f"refs/{copied_refs[ref_key].name}"] if ref_key and ref_key in copied_refs else []
            if scene.get("last_frame_ref") and scene["last_frame_ref"] in copied_refs:
                attach.append(f"refs/{copied_refs[scene['last_frame_ref']].name}")
            shots.append(
                {
                    "scene_id": sid,
                    "short_filename": f"{prefix}.mp4",
                    "flow_mode": "Frames to Video (or Ingredients to Video, Silent / Ambience only)",
                    "flow_model_suggestion": "Veo 3.1 Lite / Quality or Omni 1.2 Flash (muted)",
                    "attach_refs": attach,
                    "target_duration_sec": int(scene.get("duration", 6)),
                    "prompt": scene["prompt"],
                    "export_setting": "Download -> Upscaled (4K)",
                    "vertex_tts_paired": scene.get("tts", ""),
                }
            )

        elif stype == "omni_dialogue":
            ref_keys = scene.get("refs") or ([scene["ref"]] if scene.get("ref") else [])
            attach = [f"refs/{copied_refs[k].name}" for k in ref_keys if k in copied_refs]
            ext = scene.get("extend")
            shot: dict[str, Any] = {
                "scene_id": sid,
                "short_filename": f"{prefix}.mp4",
                "flow_mode": "Ingredients to Video (Gemini Omni 1.2 Flash · Dialogue Audio ON)",
                "flow_model_suggestion": "Omni 1.2 Flash",
                "attach_refs": attach,
                "target_duration_sec": int(scene.get("duration", 10)),
                "prompt": scene["prompt"],
                "export_setting": "Download -> Upscaled (4K)",
                "dialogue_turns": scene.get("turns", []),
            }
            if ext:
                shot["extend_duration_sec"] = int(ext.get("duration", 6))
                shot["extend_prompt"] = ext["prompt"]
                shot["flow_mode"] = "Ingredients to Video (10s Base + Flow Extend +6s -> 16s Merged · Dialogue ON)"
            shots.append(shot)

        elif stype == "narrator_plus_omni":
            pre = scene.get("pre_narrator")
            if pre and pre.get("tts"):
                _export_tts_line(f"{sid}_pre", pre["tts"])
            omni = scene["omni"]
            ref_keys = omni.get("refs") or ([omni["ref"]] if omni.get("ref") else [])
            attach = [f"refs/{copied_refs[k].name}" for k in ref_keys if k in copied_refs]
            ext = omni.get("extend")
            if preview_hud_spec is None and omni.get("turns"):
                t_sample = omni["turns"][1] if len(omni["turns"]) > 1 else omni["turns"][0]
                preview_hud_spec = {
                    "badge": scene.get("badge"),
                    "toast": t_sample.get("toast") or omni.get("default_toast"),
                    "speaker": t_sample.get("speaker"),
                    "caption": t_sample.get("caption"),
                }
            shot = {
                "scene_id": sid,
                "short_filename": f"{prefix}.mp4",
                "flow_mode": "Ingredients to Video (Gemini Omni 1.2 Flash · Dialogue Audio ON)",
                "flow_model_suggestion": "Omni 1.2 Flash",
                "attach_refs": attach,
                "target_duration_sec": int(omni.get("duration", 12)),
                "prompt": omni["prompt"],
                "export_setting": "Download -> Upscaled (4K)",
                "dialogue_turns": omni.get("turns", []),
            }
            if ext:
                shot["extend_duration_sec"] = int(ext.get("duration", 6))
                shot["extend_prompt"] = ext["prompt"]
                shot["flow_mode"] = "Ingredients to Video (Base + Flow Extend -> Merged 4K · Dialogue ON)"
            shots.append(shot)

            post = scene.get("post_narrator")
            if post and post.get("tts"):
                _export_tts_line(f"{sid}_post", post["tts"])

    # Render sample 4K (3840x2160) story card & HUD overlay previews
    if preview_card_spec is not None:
        render_slide_png(preview_card_spec, pack_dir / "preview_4k_card.png", width=3840, height=2160)
    if preview_hud_spec is not None:
        render_hud_overlay_png(
            pack_dir / "preview_4k_hud.png",
            badge=preview_hud_spec.get("badge"),
            toast=preview_hud_spec.get("toast"),
            speaker=preview_hud_spec.get("speaker"),
            caption=preview_hud_spec.get("caption"),
            width=3840,
            height=2160,
        )

    expected_names = ", ".join(s["short_filename"] for s in shots)
    readme_txt = (
        "Drop your Google Flow Upscaled (4K) MP4 exports into this folder:\n"
        f"  Required filenames: {expected_names}\n"
        "  (Or full scene IDs: " + ", ".join(f"{s['scene_id']}.mp4" for s in shots) + ")\n\n"
        "Then stitch the true 3840x2160 4K master with Vertex AI TTS & synced HUD subtitles:\n"
        f"  .venv/bin/python -m src.long_video \\\n"
        f"    --storyboard {storyboard_path} \\\n"
        f"    --work-dir {work_dir} \\\n"
        f"    --flow-clips-dir {pack_clips_dir} \\\n"
        f"    --output-resolution 4k \\\n"
        f"    --out outputs/holospectra_varanasi_flow_4k_master.mp4\n"
    )
    (pack_clips_dir / "README.txt").write_text(readme_txt, encoding="utf-8")

    (pack_dir / "flow_shots.json").write_text(
        json.dumps(
            {
                "title": sb.get("title", ""),
                "target_output_resolution": "3840x2160 (4K)",
                "shots": shots,
                "vertex_tts_audio": exported_wavs,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    guide_lines = [
        f"# Google Flow 4K Shot Pack — {sb.get('title', storyboard_path.stem)}",
        "",
        "Use **Google Flow (`flow.google.com`)** to generate & upscale the **7 live-action 4K MP4 clips** below,",
        "while **Vertex AI** supplies all character plates (`refs/*.png`), `Kore` narration (`vertex_tts_audio/*.wav`),",
        "speech-to-subtitle millisecond alignment (`gemini-3.8-flash`), `3840x2160` story cards, and final 4K stitching.",
        "",
        "## Quick Settings in Google Flow",
        "- **Aspect Ratio:** `16:9` (Landscape)",
        "- **Export Setting:** Generate draft -> verify dialogue/motion -> **Extend** (for `s09.mp4`) -> **Download -> Upscaled (4K)** (`3840x2160`).",
        f"- **Expected Filenames:** `{expected_names}`",
        "",
        "---",
        "",
    ]

    for idx, s in enumerate(shots, start=1):
        refs_str = ", ".join(f"`{r}`" for r in s["attach_refs"]) or "_None_"
        guide_lines.extend(
            [
                f"### Shot {idx}: Save as `flow_clips/{s['short_filename']}` (`{s['scene_id']}`)",
                f"- **Flow Mode:** {s['flow_mode']}",
                f"- **Attach References (`Ingredients` / `Frames`):** {refs_str}",
                f"- **Target Base Length:** `{s['target_duration_sec']}s`"
                + (f" + **Extend:** `+{s['extend_duration_sec']}s`" if "extend_duration_sec" in s else ""),
                f"- **Export:** {s['export_setting']}",
                "",
                "**Base Prompt (copy-paste into Google Flow):**",
                "```text",
                s["prompt"],
                "```",
                "",
            ]
        )
        if "extend_prompt" in s:
            guide_lines.extend(
                [
                    f"**Extend Prompt (`+{s['extend_duration_sec']}s` continuation in Flow):**",
                    "```text",
                    s["extend_prompt"],
                    "```",
                    "",
                ]
            )
        if s.get("vertex_tts_paired"):
            guide_lines.append(f"> Paired with Vertex AI `Kore` voiceover: *\"{s['vertex_tts_paired']}\"*")
            guide_lines.append("")

    guide_lines.extend(
        [
            "---",
            "",
            "## Final Step: Stitch the 3840x2160 (4K) Master at $0 Video Credit Cost",
            "Upload your 7 exported 4K MP4 files (`s02.mp4`, `s05.mp4`, `s06.mp4`, `s07.mp4`, `s08.mp4`, `s09.mp4`, `s10.mp4`)",
            "into this chat or into `outputs/holospectra_varanasi_flow_4k_pack/flow_clips/`, then run:",
            "",
            "```bash",
            ".venv/bin/python -m src.long_video \\",
            f"  --storyboard {storyboard_path} \\",
            f"  --work-dir {work_dir} \\",
            f"  --flow-clips-dir {pack_clips_dir} \\",
            "  --output-resolution 4k \\",
            "  --out outputs/holospectra_varanasi_flow_4k_master.mp4",
            "```",
            "",
        ]
    )

    guide_path = pack_dir / "FLOW_4K_SHOT_GUIDE.md"
    guide_path.write_text("\n".join(guide_lines), encoding="utf-8")

    zip_path = pack_dir.with_suffix(".zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in [
            guide_path,
            pack_dir / "flow_shots.json",
            pack_clips_dir / "README.txt",
            *sorted(pack_refs_dir.glob("*.png")),
            *sorted(pack_tts_dir.glob("*.wav")),
        ]:
            if file_path.is_file():
                zf.write(file_path, arcname=str(file_path.relative_to(pack_dir)))

    est_new = round(sum(float(item.get("est_usd", 0.0)) for item in cost_log), 4)
    print(f"Exported Google Flow 4K Shot Pack to {pack_dir} ({len(shots)} shots, {len(exported_wavs)} TTS WAVs)")
    print(f"Bundle ZIP   : {zip_path} ({zip_path.stat().st_size:,} bytes)")
    print(f"Est. new spend: ${est_new:.4f}")
    return pack_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Google Flow 4K Shot Pack from a storyboard JSON")
    parser.add_argument(
        "--storyboard",
        type=Path,
        default=Path("storyboards/holospectra_varanasi_enterprise_2min.json"),
        help="Path to storyboard JSON",
    )
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=Path("outputs/holospectra_varanasi_build"),
        help="Working directory with cached Vertex AI plates and TTS",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("outputs/holospectra_varanasi_flow_4k_pack"),
        help="Output directory for the Flow 4K Shot Pack",
    )
    args = parser.parse_args()
    export_flow_pack(args.storyboard, work_dir=args.work_dir, pack_dir=args.out_dir)


if __name__ == "__main__":
    main()
