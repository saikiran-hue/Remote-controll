"""Audio-first, zero-sync-drift 2-minute video pipeline (Dual-Key + Veo + Gemini Omni + TTS).

Examples:
    # Build the HoloSpectra 2-minute synced video (prod = 720p Omni, 1080p final)
    python -m src.long_video \
      --storyboard storyboards/holospectra_2min.json \
      --ref-video /path/to/ref_video.mp4 \
      --mode prod \
      --out outputs/holospectra_2min_synced.mp4

    # Cheap 360p draft prototype
    python -m src.long_video --storyboard storyboards/holospectra_2min.json --mode draft

    # Generate a new 2-minute storyboard from any topic (uses GEMINI_FREE_API_KEY if set)
    python -m src.long_video --from-topic "Smart solar microgrid for rural clinics" --mode draft
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from typing import Any

from google.genai import types

from src.client import generate_text_content
from src.extract_refs import prepare_reference_plates, prepare_storyboard_plates
from src.omni_video import extend_omni_video, generate_omni_video, upscale_omni_video
from src.render_cards import render_hud_overlay_png, render_slide_png
from src.tts import synthesize_speech
from src.video_gen import generate_video


def _sha256_json(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:12]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()[:12]


def _probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nw=1:nk=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def _run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-v", "error", *args]
    subprocess.run(cmd, check=True)


def _cached_tts(
    text: str,
    narrator: dict[str, Any],
    cache_dir: Path,
    cost_log: list[dict[str, Any]],
) -> tuple[Path, float]:
    model = narrator.get("model", "gemini-3.8-flash-lite-tts")
    voice = narrator.get("voice", "Charon")
    lang = narrator.get("language_code", "en-IN")
    style = narrator.get("style", "calm, warm, reverent documentary narrator")
    atempo = float(narrator.get("atempo", 1.0))
    key = _sha256_json({"model": model, "voice": voice, "lang": lang, "style": style, "text": text})
    out = cache_dir / f"tts_{key}.wav"
    cached = out.is_file() and out.stat().st_size > 1000
    if not cached:
        synthesize_speech(
            text,
            out,
            model=model,
            voice=voice,
            style=style,
            language_code=lang,
            location="global",
        )
    if abs(atempo - 1.0) > 0.01:
        paced_out = cache_dir / f"tts_{key}_atempo_{atempo:.2f}.wav"
        if not (paced_out.is_file() and paced_out.stat().st_size > 1000):
            _run_ffmpeg(["-i", str(out), "-af", f"atempo={atempo:.4f}", str(paced_out)])
        out = paced_out
    dur = _probe_duration(out)
    cost_log.append(
        {
            "type": "tts",
            "model": model,
            "seconds": round(dur, 3),
            "cached": cached,
            "est_usd": 0.0 if cached else round((dur / 60.0) * 0.01, 4),
        }
    )
    return out, dur


def _cached_veo(
    prompt: str,
    ref_path: Path | None,
    duration: int,
    model: str,
    cache_dir: Path,
    cost_log: list[dict[str, Any]],
    *,
    resolution: str = "720p",
    last_frame_path: Path | None = None,
) -> Path:
    ref_hash = _sha256_file(ref_path) if ref_path else "none"
    key_payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "ref": ref_hash,
        "dur": duration,
        "res": resolution,
    }
    if last_frame_path is not None:
        key_payload["last_frame"] = _sha256_file(last_frame_path)

    key = _sha256_json(key_payload)
    out = cache_dir / f"veo_{key}.mp4"
    cached = out.is_file() and out.stat().st_size > 10_000
    used_res = resolution

    if not cached:
        try:
            generate_video(
                prompt,
                out,
                model=model,
                image_path=ref_path,
                last_frame_path=last_frame_path,
                aspect_ratio="16:9",
                duration_seconds=duration,
                resolution=resolution,
                generate_audio=False,
                location="us-central1",
            )
        except Exception as exc:
            if resolution == "1080p":
                print(f"WARNING: Veo {model} failed at 1080p ({exc}); retrying cleanly at 720p...")
                used_res = "720p"
                generate_video(
                    prompt,
                    out,
                    model=model,
                    image_path=ref_path,
                    last_frame_path=last_frame_path,
                    aspect_ratio="16:9",
                    duration_seconds=duration,
                    resolution="720p",
                    generate_audio=False,
                    location="us-central1",
                )
            else:
                raise

    rate = 0.035 if "lite" in model else (0.12 if "fast" in model else 0.30)
    cost_log.append(
        {
            "type": "veo",
            "model": model,
            "resolution": used_res,
            "seconds": duration,
            "cached": cached,
            "est_usd": 0.0 if cached else round(duration * rate, 4),
        }
    )
    return out


def _cached_omni(
    prompt: str,
    ref_paths: Path | list[Path] | None,
    duration: int,
    resolution: str,
    seed: int | None,
    model: str,
    cache_dir: Path,
    cost_log: list[dict[str, Any]],
) -> Path:
    if isinstance(ref_paths, Path):
        resolved_refs = [ref_paths]
    else:
        resolved_refs = list(ref_paths or [])

    if not resolved_refs:
        ref_hash: Any = "none"
    elif len(resolved_refs) == 1:
        ref_hash = _sha256_file(resolved_refs[0])
    else:
        ref_hash = sorted(_sha256_file(p) for p in resolved_refs)

    key = _sha256_json(
        {
            "model": model,
            "prompt": prompt,
            "ref": ref_hash,
            "dur": duration,
            "res": resolution,
            "seed": seed,
        }
    )
    out = cache_dir / f"omni_{key}.mp4"
    cached = out.is_file() and out.stat().st_size > 10_000
    if not cached:
        generate_omni_video(
            prompt,
            out,
            model=model,
            reference_images=resolved_refs or None,
            duration_seconds=duration,
            resolution=resolution,
            aspect_ratio="16:9",
            seed=seed,
            location="global",
        )
    rate = 0.023 if resolution == "360p" else (0.10 if resolution == "1080p" else (0.209 if resolution == "4k" else 0.07))
    cost_log.append(
        {
            "type": "omni",
            "model": model,
            "resolution": resolution,
            "seconds": duration,
            "cached": cached,
            "est_usd": 0.0 if cached else round(duration * rate, 4),
        }
    )
    return out


def _cached_omni_extend(
    base_mp4: Path,
    prompt: str,
    ref_paths: list[Path] | None,
    duration: int,
    resolution: str,
    model: str,
    cache_dir: Path,
    cost_log: list[dict[str, Any]],
) -> Path:
    resolved_refs = list(ref_paths or [])
    key = _sha256_json(
        {
            "op": "extend",
            "model": model,
            "base": _sha256_file(base_mp4),
            "prompt": prompt,
            "refs": [_sha256_file(p) for p in resolved_refs],
            "dur": duration,
            "res": resolution,
        }
    )
    out = cache_dir / f"omni_ext_{key}.mp4"
    cached = out.is_file() and out.stat().st_size > 10_000
    if not cached:
        meta_path = Path(f"{base_mp4}.meta.json")
        if meta_path.is_file():
            try:
                extend_omni_video(
                    prompt,
                    out,
                    from_meta=meta_path,
                    reference_images=resolved_refs or None,
                    duration_seconds=duration,
                    resolution=resolution,
                    model=model,
                    location="global",
                )
            except Exception as exc:
                print(f"WARNING: Omni extend via meta failed ({exc}); retrying directly with source video...")
                extend_omni_video(
                    prompt,
                    out,
                    source_video=base_mp4,
                    reference_images=resolved_refs or None,
                    duration_seconds=duration,
                    resolution=resolution,
                    model=model,
                    location="global",
                )
        else:
            extend_omni_video(
                prompt,
                out,
                source_video=base_mp4,
                reference_images=resolved_refs or None,
                duration_seconds=duration,
                resolution=resolution,
                model=model,
                location="global",
            )

    rate = 0.023 if resolution == "360p" else 0.07
    cost_log.append(
        {
            "type": "omni_extend",
            "model": model,
            "resolution": resolution,
            "seconds": duration,
            "cached": cached,
            "est_usd": 0.0 if cached else round(duration * rate, 4),
        }
    )
    return out


def _cached_omni_upscale(
    source_mp4: Path,
    target_resolution: str,
    model: str,
    cache_dir: Path,
    cost_log: list[dict[str, Any]],
) -> Path:
    key = _sha256_json(
        {
            "op": "upscale",
            "model": model,
            "src": _sha256_file(source_mp4),
            "res": target_resolution,
        }
    )
    out = cache_dir / f"omni_up_{key}.mp4"
    cached = out.is_file() and out.stat().st_size > 10_000
    if not cached:
        upscale_omni_video(
            out,
            source_video=source_mp4,
            resolution=target_resolution,
            model=model,
            location="global",
        )
    src_dur = _probe_duration(source_mp4)
    rate = 0.209 if target_resolution == "4k" else (0.10 if target_resolution == "1080p" else 0.07)
    cost_log.append(
        {
            "type": "omni_upscale",
            "model": model,
            "resolution": target_resolution,
            "seconds": round(src_dur, 3),
            "cached": cached,
            "est_usd": 0.0 if cached else round(src_dur * rate, 4),
        }
    )
    return out


def _align_omni_captions(
    mp4_path: Path,
    turns: list[dict[str, Any]],
    clip_dur: float,
    cache_dir: Path,
) -> dict[str, Any]:
    """Detect exact spoken turn intervals in an Omni clip using Gemini audio understanding."""
    key = _sha256_json({"video": _sha256_file(mp4_path), "turns": turns})
    cache_json = cache_dir / f"align_{key}.json"
    if cache_json.is_file():
        return json.loads(cache_json.read_text(encoding="utf-8"))

    mp3_path = cache_dir / f"align_{key}.mp3"
    _run_ffmpeg(["-i", str(mp4_path), "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", str(mp3_path)])

    turns_desc = "\n".join(
        f'- turn_index={idx} ({t.get("speaker", "")}): "{t.get("spoken", t.get("caption", ""))}"'
        for idx, t in enumerate(turns)
    )
    prompt = (
        f"Listen carefully to this {clip_dur:.2f}-second audio clip. "
        f"Identify the exact start_sec and end_sec (between 0.0 and {clip_dur:.2f}) when each dialogue turn is spoken:\n"
        f"{turns_desc}\n\n"
        "Return strict JSON matching this schema:\n"
        '{"turns": [{"turn_index": 0, "start_sec": 0.2, "end_sec": 3.5, "audible": true}], '
        '"final_word_cut_off": false, "heard_transcript": "..."}'
    )

    parsed: dict[str, Any] = {}
    try:
        resp = generate_text_content(
            [
                prompt,
                types.Part.from_bytes(data=mp3_path.read_bytes(), mime_type="audio/mp3"),
            ],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        raw_text = (resp.text or "").strip()
        # Strip markdown fences if any
        raw_text = re.sub(r"^```json\s*|\s*```$", "", raw_text)
        parsed = json.loads(raw_text)
    except Exception:
        parsed = {}

    # Normalize & enforce monotonic, non-overlapping timestamps within [0, clip_dur]
    raw_turns = {int(item["turn_index"]): item for item in parsed.get("turns", []) if "turn_index" in item}
    word_weights = [max(1, len(str(t.get("spoken", t.get("caption", ""))).split())) for t in turns]
    total_w = float(sum(word_weights))
    usable = max(0.5, clip_dur - 0.5)

    aligned: list[dict[str, Any]] = []
    cursor = 0.0
    fallback_cursor = 0.25
    for idx in range(len(turns)):
        prop_len = usable * (word_weights[idx] / total_w)
        fb_start = fallback_cursor
        fb_end = min(clip_dur - 0.1, fb_start + max(0.6, prop_len - 0.1))
        fallback_cursor = fb_end + 0.1

        item = raw_turns.get(idx)
        if item and isinstance(item.get("start_sec"), (int, float)) and isinstance(item.get("end_sec"), (int, float)):
            s = max(cursor, min(float(item["start_sec"]), clip_dur - 0.3))
            e = max(s + 0.4, min(float(item["end_sec"]) + 0.20, clip_dur - 0.05))
        else:
            s = max(cursor, fb_start)
            e = max(s + 0.4, fb_end)
        cursor = min(clip_dur - 0.1, e + 0.05)
        aligned.append({"turn_index": idx, "start_sec": round(s, 3), "end_sec": round(e, 3)})

    result = {
        "turns": aligned,
        "final_word_cut_off": bool(parsed.get("final_word_cut_off", False)),
        "heard_transcript": parsed.get("heard_transcript", ""),
    }
    cache_json.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def _snap_dur(raw_dur: float) -> tuple[float, int, int]:
    """Snap duration up to exact 24fps frame boundary and 48kHz sample count (2000 samples/frame)."""
    frames = max(1, int(math.ceil(raw_dur * 24.0)))
    return frames / 24.0, frames, frames * 2000


def _resolve_external_flow_clip(
    scene_id: str,
    search_dirs: list[Path],
    explicit_clip: str | None = None,
) -> Path | None:
    """Resolve a user-supplied Google Flow MP4/MOV/WebM clip matching ``scene_id`` or its short prefix."""
    if explicit_clip:
        cand = Path(explicit_clip)
        if cand.is_file():
            return cand

    exts = {".mp4", ".mov", ".webm"}
    prefix = scene_id.split("_")[0].lower()
    exact_matches: list[Path] = []
    prefix_matches: list[Path] = []

    for d in search_dirs:
        if not d.is_dir():
            continue
        for p in d.iterdir():
            if not p.is_file() or p.suffix.lower() not in exts:
                continue
            stem = p.stem.lower()
            if stem == scene_id.lower():
                exact_matches.append(p)
            elif stem == prefix or stem.startswith(prefix + "_") or stem.startswith(prefix + "-"):
                prefix_matches.append(p)

    if exact_matches:
        return max(exact_matches, key=lambda p: p.stat().st_mtime)
    if prefix_matches:
        return max(prefix_matches, key=lambda p: p.stat().st_mtime)
    return None


def _render_card_cue(
    slide_png: Path,
    tts_wav: Path | None,
    head_pad: float,
    tail_pad: float,
    fixed_duration: float | None,
    out_mkv: Path,
    *,
    out_w: int = 1920,
    out_h: int = 1080,
) -> float:
    """Build one frame- and sample-locked 1080p/4K 24fps/48kHz-stereo MKV clip for a slide cue."""
    if tts_wav is not None:
        tts_dur = _probe_duration(tts_wav)
        raw_dur = fixed_duration if fixed_duration is not None else (head_pad + tts_dur + tail_pad)
        dur, frames, samples = _snap_dur(raw_dur)
        delay_ms = int(round(head_pad * 1000))
        _run_ffmpeg(
            [
                "-loop",
                "1",
                "-framerate",
                "24",
                "-t",
                f"{dur:.6f}",
                "-i",
                str(slide_png),
                "-i",
                str(tts_wav),
                "-f",
                "lavfi",
                "-t",
                f"{dur:.6f}",
                "-i",
                "anullsrc=r=48000:cl=stereo",
                "-filter_complex",
                (
                    f"[0:v]scale={out_w}:{out_h},setsar=1,fps=24,trim=end_frame={frames},format=yuv420p[v];"
                    f"[2:a]aformat=sample_fmts=s16:channel_layouts=stereo,atrim=end_sample={samples}[base_a];"
                    f"[1:a]highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11,"
                    f"aresample=48000,aformat=sample_fmts=s16:channel_layouts=stereo,"
                    f"adelay={delay_ms}|{delay_ms}[sp_a];"
                    f"[base_a][sp_a]amix=inputs=2:duration=first:normalize=0,"
                    f"atrim=end_sample={samples},aformat=sample_fmts=s16:channel_layouts=stereo[a]"
                ),
                "-map",
                "[v]",
                "-map",
                "[a]",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-threads",
                "0",
                "-crf",
                "18",
                "-c:a",
                "pcm_s16le",
                str(out_mkv),
            ]
        )
        return dur

    dur, frames, samples = _snap_dur(float(fixed_duration or 3.8))
    _run_ffmpeg(
        [
            "-loop",
            "1",
            "-framerate",
            "24",
            "-t",
            f"{dur:.6f}",
            "-i",
            str(slide_png),
            "-f",
            "lavfi",
            "-t",
            f"{dur:.6f}",
            "-i",
            "anullsrc=r=48000:cl=stereo",
            "-filter_complex",
            (
                f"[0:v]scale={out_w}:{out_h},setsar=1,fps=24,trim=end_frame={frames},format=yuv420p[v];"
                f"[1:a]aformat=sample_fmts=s16:channel_layouts=stereo,atrim=end_sample={samples}[a]"
            ),
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "0",
            "-crf",
            "18",
            "-c:a",
            "pcm_s16le",
            str(out_mkv),
        ]
    )
    return dur


def _render_still_zoom_narrator(
    image_path: Path,
    tts_wav: Path,
    *,
    head_pad: float,
    tail_pad: float,
    badge: dict[str, str] | None,
    toast: dict[str, str] | None,
    caption: str | None,
    speaker: str | None,
    out_mkv: Path,
    tmp_dir: Path,
    out_w: int = 1920,
    out_h: int = 1080,
) -> float:
    """Render a gentle Ken Burns still shot synced to narrator TTS with HUD overlay."""
    tts_dur = _probe_duration(tts_wav)
    dur, frames, samples = _snap_dur(head_pad + tts_dur + tail_pad)
    delay_ms = int(round(head_pad * 1000))

    hud_png = tmp_dir / f"{out_mkv.stem}_hud.png"
    render_hud_overlay_png(
        hud_png,
        badge=badge,
        toast=toast,
        speaker=speaker,
        caption=caption,
        width=out_w,
        height=out_h,
    )

    ow = 3840 if out_w <= 1920 else 4480
    oh = 2160 if out_h <= 1080 else 2520

    _run_ffmpeg(
        [
            "-i",
            str(image_path),
            "-loop",
            "1",
            "-framerate",
            "24",
            "-t",
            f"{dur:.6f}",
            "-i",
            str(hud_png),
            "-i",
            str(tts_wav),
            "-f",
            "lavfi",
            "-t",
            f"{dur:.6f}",
            "-i",
            "anullsrc=r=48000:cl=stereo",
            "-filter_complex",
            (
                f"[0:v]scale={ow}:{oh},"
                f"zoompan=z='min(zoom+0.00045,1.05)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={out_w}x{out_h}:fps=24,"
                f"setsar=1,trim=end_frame={frames}[bg];"
                f"[1:v]format=rgba[hud];"
                f"[bg][hud]overlay=0:0:shortest=1,trim=end_frame={frames},format=yuv420p[v];"
                f"[3:a]aformat=sample_fmts=s16:channel_layouts=stereo,atrim=end_sample={samples}[base_a];"
                f"[2:a]highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11,"
                f"aresample=48000,aformat=sample_fmts=s16:channel_layouts=stereo,"
                f"adelay={delay_ms}|{delay_ms}[sp_a];"
                f"[base_a][sp_a]amix=inputs=2:duration=first:normalize=0,"
                f"atrim=end_sample={samples},aformat=sample_fmts=s16:channel_layouts=stereo[a]"
            ),
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "0",
            "-crf",
            "18",
            "-c:a",
            "pcm_s16le",
            str(out_mkv),
        ]
    )
    return dur


def _render_omni_with_hud(
    omni_spec: dict[str, Any],
    *,
    badge: dict[str, str] | None,
    refs: dict[str, Path],
    omni_model: str,
    resolution: str,
    cache_dir: Path,
    tmp_dir: Path,
    out_mkv: Path,
    cost_log: list[dict[str, Any]],
    mode: str = "prod",
    out_w: int = 1920,
    out_h: int = 1080,
    external_mp4: Path | None = None,
) -> tuple[float, dict[str, Any], Path]:
    """Render an Omni dialogue clip (or external Google Flow 4K clip), align captions on Vertex, and overlay HUD."""
    ref_keys = omni_spec.get("refs") or ([omni_spec["ref"]] if omni_spec.get("ref") else [])
    ref_paths = [refs[k] for k in ref_keys if k in refs]
    duration = int(omni_spec.get("duration", 8))
    seed = omni_spec.get("seed", 42)
    prompt = omni_spec["prompt"]
    turns = omni_spec.get("turns", [])
    scene_res = "360p" if mode == "draft" else omni_spec.get("resolution", resolution)

    ext_cfg = omni_spec.get("extend")
    ext_refs: list[Path] | None = None
    ext_dur = 6
    upscaled_to: str | None = None

    if external_mp4 is not None:
        mp4_path = external_mp4
        raw_dur = _probe_duration(mp4_path)
        cost_log.append(
            {
                "type": "flow_external_video",
                "scene_id": omni_spec.get("_scene_id", ""),
                "path": str(external_mp4),
                "seconds": round(raw_dur, 3),
                "cached": True,
                "est_usd": 0.0,
            }
        )
        align = _align_omni_captions(mp4_path, turns, raw_dur, cache_dir) if turns else {"turns": [], "final_word_cut_off": False}
    else:
        base_mp4 = _cached_omni(prompt, ref_paths, duration, scene_res, seed, omni_model, cache_dir, cost_log)

        if ext_cfg:
            ext_refs = [refs[k] for k in ext_cfg.get("refs", []) if k in refs] or None
            ext_dur = int(ext_cfg.get("duration", 6))
            mp4_path = _cached_omni_extend(
                base_mp4,
                ext_cfg["prompt"],
                ext_refs,
                ext_dur,
                scene_res,
                omni_model,
                cache_dir,
                cost_log,
            )
        else:
            mp4_path = base_mp4

        raw_dur = _probe_duration(mp4_path)
        align = _align_omni_captions(mp4_path, turns, raw_dur, cache_dir) if turns else {"turns": [], "final_word_cut_off": False}

        if align.get("final_word_cut_off"):
            if ext_cfg:
                retry_ext_dur = min(10, ext_dur + 2)
                retry_ext_prompt = (
                    ext_cfg["prompt"]
                    + " Speak with brisk, natural pacing so the last word finishes cleanly with 1.5 seconds of peaceful silence to spare."
                )
                mp4_path = _cached_omni_extend(
                    base_mp4,
                    retry_ext_prompt,
                    ext_refs,
                    retry_ext_dur,
                    scene_res,
                    omni_model,
                    cache_dir,
                    cost_log,
                )
            else:
                retry_dur = min(15, duration + 2)
                retry_seed = (seed or 42) + 1000
                retry_prompt = (
                    prompt
                    + " Speak with brisk, natural pacing so the last word finishes cleanly with 1.5 seconds of silence to spare."
                )
                mp4_path = _cached_omni(
                    retry_prompt,
                    ref_paths,
                    retry_dur,
                    scene_res,
                    retry_seed,
                    omni_model,
                    cache_dir,
                    cost_log,
                )
            raw_dur = _probe_duration(mp4_path)
            align = _align_omni_captions(mp4_path, turns, raw_dur, cache_dir) if turns else {"turns": [], "final_word_cut_off": False}

        upscaled_to = omni_spec.get("upscale_to") if mode == "prod" else None
        if upscaled_to:
            mp4_path = _cached_omni_upscale(mp4_path, upscaled_to, omni_model, cache_dir, cost_log)
            raw_dur = _probe_duration(mp4_path)

    clip_frames = max(1, int(round(raw_dur * 24.0)))
    clip_dur = clip_frames / 24.0
    samples = clip_frames * 2000

    # Build time-windowed HUD overlays: base badge/default_toast + per-turn subtitle/toast
    default_toast = omni_spec.get("default_toast")
    base_hud = tmp_dir / f"{out_mkv.stem}_hud_base.png"
    render_hud_overlay_png(base_hud, badge=badge, toast=default_toast, width=out_w, height=out_h)

    inputs = [
        "-i",
        str(mp4_path),
        "-f",
        "lavfi",
        "-t",
        f"{clip_dur:.6f}",
        "-i",
        "anullsrc=r=48000:cl=stereo",
        "-loop",
        "1",
        "-framerate",
        "24",
        "-t",
        f"{clip_dur:.6f}",
        "-i",
        str(base_hud),
    ]
    filter_parts = [
        f"[0:v]scale={out_w}:{out_h}:flags=lanczos,setsar=1,fps=24,tpad=stop_mode=clone:stop_duration=1,trim=end_frame={clip_frames},format=yuv420p[v0]",
        "[v0][2:v]overlay=0:0:shortest=1[vbase]",
    ]
    prev_label = "vbase"

    aligned_turns = align.get("turns", [])
    turn_manifest: list[dict[str, Any]] = []
    active_persistent_toast = default_toast

    for i, a_turn in enumerate(aligned_turns):
        t_idx = int(a_turn["turn_index"])
        t_spec = turns[t_idx]
        s_t = float(a_turn["start_sec"])
        e_t = min(clip_dur, float(a_turn["end_sec"]))
        toast_for_turn = t_spec.get("toast") or active_persistent_toast
        if t_spec.get("toast"):
            active_persistent_toast = t_spec["toast"]

        hud_i = tmp_dir / f"{out_mkv.stem}_hud_t{i}.png"
        render_hud_overlay_png(
            hud_i,
            badge=badge,
            toast=toast_for_turn,
            speaker=t_spec.get("speaker"),
            caption=t_spec.get("caption"),
            width=out_w,
            height=out_h,
        )
        in_idx = 3 + i
        inputs.extend(["-loop", "1", "-framerate", "24", "-t", f"{clip_dur:.6f}", "-i", str(hud_i)])
        next_label = f"vt{i}"
        filter_parts.append(
            f"[{prev_label}][{in_idx}:v]overlay=0:0:enable='between(t,{s_t:.3f},{e_t:.3f})'[{next_label}]"
        )
        prev_label = next_label
        turn_manifest.append(
            {
                "speaker": t_spec.get("speaker"),
                "caption": t_spec.get("caption"),
                "start_sec": s_t,
                "end_sec": e_t,
            }
        )

    if active_persistent_toast and active_persistent_toast != default_toast and aligned_turns:
        after_t = float(aligned_turns[-1]["end_sec"])
        if after_t < clip_dur - 0.1:
            hud_post = tmp_dir / f"{out_mkv.stem}_hud_post.png"
            render_hud_overlay_png(
                hud_post,
                badge=badge,
                toast=active_persistent_toast,
                width=out_w,
                height=out_h,
            )
            in_idx = 3 + len(aligned_turns)
            inputs.extend(["-loop", "1", "-framerate", "24", "-t", f"{clip_dur:.6f}", "-i", str(hud_post)])
            next_label = "vpost"
            filter_parts.append(
                f"[{prev_label}][{in_idx}:v]overlay=0:0:enable='gte(t,{after_t:.3f})'[{next_label}]"
            )
            prev_label = next_label

    fade_out_start = max(0.0, clip_dur - 0.25)
    filter_parts.append(f"[{prev_label}]trim=end_frame={clip_frames},format=yuv420p[vout]")
    filter_parts.append(
        f"[1:a]aformat=sample_fmts=s16:channel_layouts=stereo,atrim=end_sample={samples}[base_a]"
    )
    filter_parts.append(
        f"[0:a]aresample=48000,highpass=f=85,afftdn=nf=-22,loudnorm=I=-16:TP=-1.5:LRA=11,"
        f"aresample=48000,aformat=sample_fmts=s16:channel_layouts=stereo,"
        f"afade=t=in:st=0:d=0.15,afade=t=out:st={fade_out_start:.3f}:d=0.25[sp_a]"
    )
    filter_parts.append(
        f"[base_a][sp_a]amix=inputs=2:duration=first:normalize=0,"
        f"atrim=end_sample={samples},aformat=sample_fmts=s16:channel_layouts=stereo[aout]"
    )

    _run_ffmpeg(
        [
            *inputs,
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "0",
            "-crf",
            "18",
            "-c:a",
            "pcm_s16le",
            str(out_mkv),
        ]
    )
    return (
        clip_dur,
        {
            "source": "google_flow_external" if external_mp4 else "vertex_ai",
            "approach": omni_spec.get("approach"),
            "base_resolution": "4k_external" if external_mp4 else scene_res,
            "upscaled_to": upscaled_to,
            "extended": bool(ext_cfg) or bool(external_mp4 and ext_cfg),
            "turns": turn_manifest,
            "heard_transcript": align.get("heard_transcript", ""),
        },
        mp4_path,
    )


def generate_storyboard_from_topic(topic: str, out_json: Path) -> Path:
    """Draft a ~2-minute HoloSpectra-style storyboard JSON using the free text client."""
    prompt = (
        f"Create a ~120-second (2 minute) video storyboard JSON about: {topic}\n\n"
        "Follow this exact JSON structure (no markdown):\n"
        "{\n"
        '  "title": "...",\n'
        '  "narrator": {"model": "gemini-3.8-flash-lite-tts", "voice": "Charon", "language_code": "en-IN", "style": "calm, warm documentary narrator"},\n'
        '  "video": {"width": 1920, "height": 1080, "fps": 24, "veo_model": "veo-3.1-lite-generate-001", "omni_model": "gemini-omni-1.2-flash", "ambient_pad_db": -29},\n'
        '  "scenes": [\n'
        '    {"id": "s01_intro", "type": "card", "duration": 3.8, "slide": {"layout": "hero_title", "eyebrow": "...", "title": "... *...*"}},\n'
        '    {"id": "s02_hook", "type": "card_sequence", "slide": {"layout": "statement", "badge": {"prefix": "ACT 01", "label": "..."}, "title": "...", "subtitle": "..."}, "cues": [{"reveal_subline": false, "tts": "..."}, {"reveal_subline": true, "tts": "..."}]},\n'
        '    {"id": "s03_broll", "type": "veo_broll", "duration": 6, "prompt": "...", "tts": "...", "badge": {"prefix": "ACT 02", "label": "..."}, "caption": "..."},\n'
        '    {"id": "s04_dialogue", "type": "omni_dialogue", "duration": 10, "prompt": "... silent indoor studio ...", "badge": {"prefix": "DEMO", "label": "..."}, "turns": [{"speaker": "HOST", "spoken": "...", "caption": "..."}]},\n'
        '    {"id": "s05_features", "type": "card_sequence", "slide": {"layout": "privacy_split", "badge": {"prefix": "ACT 03", "label": "..."}, "title": "...", "items": [{"title": "...", "subtitle": "..."}, {"title": "...", "subtitle": "..."}, {"title": "...", "subtitle": "..."}]}, "cues": [{"reveal_count": 1, "tts": "..."}, {"reveal_count": 2, "tts": "..."}, {"reveal_count": 3, "tts": "..."}]},\n'
        '    {"id": "s06_grid_finale", "type": "card_sequence", "slide": {"layout": "temple_grid", "title": "...", "items": [{"num": "01", "title": "...", "subtitle": "..."}, {"num": "02", "title": "...", "subtitle": "..."}, {"num": "03", "title": "...", "subtitle": "..."}, {"num": "04", "title": "...", "subtitle": "..."}]}, "cues": [{"reveal_count": 1, "tts": "..."}, {"reveal_count": 2, "tts": "..."}, {"reveal_count": 3, "tts": "..."}, {"reveal_count": 4, "tts": "..."}, {"slide": {"layout": "finale", "title": "...", "pills": ["...","...","..."], "footer": "..."}, "reveal_count": 3, "tts": "...", "tail_pad": 2.2}]}\n'
        "  ]\n"
        "}"
    )
    resp = generate_text_content(
        prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    raw = re.sub(r"^```json\s*|\s*```$", "", (resp.text or "").strip())
    data = json.loads(raw)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_json


def build_long_video(
    storyboard_path: Path,
    *,
    ref_video: Path | None = None,
    mode: str = "prod",
    output_resolution: str | None = None,
    flow_clips_dir: Path | None = None,
    allow_vertex_fallback: bool = False,
    work_dir: Path = Path("outputs/holospectra_build"),
    output_path: Path = Path("outputs/holospectra_2min_synced.mp4"),
) -> Path:
    """Execute the audio-first pipeline and produce a synced ~2-minute 1080p or 4K MP4."""
    sb = json.loads(storyboard_path.read_text(encoding="utf-8"))
    narrator = sb.get("narrator", {})
    vid_cfg = sb.get("video", {})
    veo_model = vid_cfg.get("veo_model", "veo-3.1-lite-generate-001")
    omni_model = vid_cfg.get("omni_model", "gemini-omni-1.2-flash")
    omni_res = "360p" if mode == "draft" else "720p"

    if output_resolution == "4k":
        out_w, out_h = 3840, 2160
    elif output_resolution == "1080p":
        out_w, out_h = 1920, 1080
    else:
        out_w = int(vid_cfg.get("width", 1920))
        out_h = int(vid_cfg.get("height", 1080))

    cache_dir = work_dir / "cache"
    tmp_dir = work_dir / "tmp"
    refs_dir = work_dir / "refs"
    cache_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # Pre-resolve external Google Flow clips if flow_clips_dir was supplied
    resolved_flow_clips: dict[str, Path | None] = {}
    if flow_clips_dir is not None:
        search_dirs = [flow_clips_dir]
        upload_root = Path("/home/antigravity/upload")
        if upload_root.is_dir():
            search_dirs.append(upload_root)
            search_dirs.extend(p for p in upload_root.iterdir() if p.is_dir())

        missing_msgs: list[str] = []
        checklist: list[str] = []
        for scene in sb.get("scenes", []):
            sid = scene["id"]
            stype = scene["type"]
            if stype not in ("veo_broll", "omni_dialogue", "narrator_plus_omni"):
                continue
            explicit_clip = scene.get("flow_clip") or scene.get("omni", {}).get("flow_clip")
            found = _resolve_external_flow_clip(sid, search_dirs, explicit_clip=explicit_clip)
            resolved_flow_clips[sid] = found
            prefix = sid.split("_")[0].lower()
            if found is not None:
                checklist.append(f"  [FOUND]   {sid} -> {found}")
            else:
                checklist.append(f"  [MISSING] {sid} (expected {sid}.mp4 or {prefix}.mp4)")
                missing_msgs.append(f"{sid} ({prefix}.mp4)")

        if missing_msgs and not allow_vertex_fallback:
            report = "\n".join(checklist)
            raise FileNotFoundError(
                f"External Google Flow clips missing ({len(missing_msgs)}/{len(checklist)}). "
                f"Zero Vertex AI video credits were spent.\n{report}\n"
                f"Place the missing 4K MP4 clips into {flow_clips_dir} (or /home/antigravity/upload/) "
                f"or pass --allow-vertex-fallback to generate missing scenes via Vertex AI."
            )

    cost_log: list[dict[str, Any]] = []
    if sb.get("reference_plates") and ref_video is None:
        refs = prepare_storyboard_plates(sb["reference_plates"], refs_dir, cost_log=cost_log)
    else:
        needs_refs = ref_video is not None or any(
            (sc.get("ref") and resolved_flow_clips.get(sc["id"]) is None)
            or (sc.get("pre_narrator") or {}).get("ref")
            or (
                (sc.get("refs") or (sc.get("omni") or {}).get("refs") or (sc.get("omni") or {}).get("ref"))
                and resolved_flow_clips.get(sc["id"]) is None
            )
            for sc in sb.get("scenes", [])
        )
        refs = prepare_reference_plates(ref_video, refs_dir) if needs_refs else {}

    segments: list[Path] = []
    manifest_scenes: list[dict[str, Any]] = []
    global_t = 0.0

    for scene in sb.get("scenes", []):
        sid = scene["id"]
        stype = scene["type"]
        print(f"\n=== Building scene {sid} ({stype}, {out_w}x{out_h}) ===")

        if stype == "card":
            slide_png = tmp_dir / f"{sid}_{out_w}x{out_h}.png"
            render_slide_png(scene["slide"], slide_png, width=out_w, height=out_h)
            tts_wav = None
            if scene.get("tts"):
                tts_wav, _ = _cached_tts(scene["tts"], narrator, cache_dir, cost_log)
            seg_mkv = tmp_dir / f"{sid}.mkv"
            dur = _render_card_cue(
                slide_png,
                tts_wav,
                float(scene.get("head_pad", 0.30)),
                float(scene.get("tail_pad", 0.45)),
                scene.get("duration"),
                seg_mkv,
                out_w=out_w,
                out_h=out_h,
            )
            segments.append(seg_mkv)
            manifest_scenes.append(
                {"id": sid, "type": stype, "start_sec": round(global_t, 3), "end_sec": round(global_t + dur, 3), "duration_sec": round(dur, 3)}
            )
            global_t += dur

        elif stype == "card_sequence":
            base_slide = scene["slide"]
            cue_entries: list[dict[str, Any]] = []
            seq_start = global_t
            for idx, cue in enumerate(scene.get("cues", [])):
                slide_spec = cue.get("slide", base_slide)
                slide_png = tmp_dir / f"{sid}_c{idx}_{out_w}x{out_h}.png"
                render_slide_png(
                    slide_spec,
                    slide_png,
                    reveal_count=cue.get("reveal_count"),
                    reveal_subline=bool(cue.get("reveal_subline", True)),
                    width=out_w,
                    height=out_h,
                )
                tts_wav = None
                if cue.get("tts"):
                    tts_wav, _ = _cached_tts(cue["tts"], narrator, cache_dir, cost_log)
                cue_mkv = tmp_dir / f"{sid}_c{idx}.mkv"
                dur = _render_card_cue(
                    slide_png,
                    tts_wav,
                    float(cue.get("head_pad", 0.25)),
                    float(cue.get("tail_pad", 0.45)),
                    cue.get("duration"),
                    cue_mkv,
                    out_w=out_w,
                    out_h=out_h,
                )
                segments.append(cue_mkv)
                cue_entries.append(
                    {
                        "cue": idx,
                        "tts": cue.get("tts", ""),
                        "start_sec": round(global_t, 3),
                        "end_sec": round(global_t + dur, 3),
                    }
                )
                global_t += dur
            manifest_scenes.append(
                {
                    "id": sid,
                    "type": stype,
                    "start_sec": round(seq_start, 3),
                    "end_sec": round(global_t, 3),
                    "duration_sec": round(global_t - seq_start, 3),
                    "cues": cue_entries,
                }
            )

        elif stype == "veo_broll":
            ext_mp4 = resolved_flow_clips.get(sid)
            if ext_mp4 is not None:
                veo_mp4 = ext_mp4
                raw_clip_dur = _probe_duration(veo_mp4)
                cost_log.append(
                    {
                        "type": "flow_external_video",
                        "scene_id": sid,
                        "path": str(ext_mp4),
                        "seconds": round(raw_clip_dur, 3),
                        "cached": True,
                        "est_usd": 0.0,
                    }
                )
                scene_veo_model = "google_flow_external"
                scene_veo_res = f"{out_w}x{out_h}"
                scene_source = "google_flow_external"
            else:
                ref_path = refs.get(scene.get("ref")) if scene.get("ref") else None
                last_ref = refs.get(scene["last_frame_ref"]) if scene.get("last_frame_ref") else None
                veo_dur = int(scene.get("duration", 6))
                scene_veo_model = scene.get("model", veo_model)
                scene_veo_res = scene.get("resolution", "720p")
                veo_mp4 = _cached_veo(
                    scene["prompt"],
                    ref_path,
                    veo_dur,
                    scene_veo_model,
                    cache_dir,
                    cost_log,
                    resolution=scene_veo_res,
                    last_frame_path=last_ref,
                )
                raw_clip_dur = _probe_duration(veo_mp4)
                scene_source = "vertex_ai"

            tts_wav, tts_dur = _cached_tts(scene["tts"], narrator, cache_dir, cost_log)
            target_dur = max(raw_clip_dur, tts_dur + 0.60)
            clip_dur, clip_frames, samples = _snap_dur(target_dur)
            slow_pts = min(1.30, clip_dur / max(0.1, raw_clip_dur))

            head_pad = max(0.25, (clip_dur - tts_dur) / 2.0)
            delay_ms = int(round(head_pad * 1000))
            cap_start = max(0.15, head_pad - 0.15)
            cap_end = min(clip_dur - 0.10, head_pad + tts_dur + 0.30)

            hud_badge_only = tmp_dir / f"{sid}_hud_base.png"
            render_hud_overlay_png(hud_badge_only, badge=scene.get("badge"), width=out_w, height=out_h)
            hud_cap = tmp_dir / f"{sid}_hud_cap.png"
            render_hud_overlay_png(
                hud_cap,
                badge=scene.get("badge"),
                caption=scene.get("caption") or scene["tts"],
                width=out_w,
                height=out_h,
            )

            seg_mkv = tmp_dir / f"{sid}.mkv"
            _run_ffmpeg(
                [
                    "-i",
                    str(veo_mp4),
                    "-loop",
                    "1",
                    "-framerate",
                    "24",
                    "-t",
                    f"{clip_dur:.6f}",
                    "-i",
                    str(hud_badge_only),
                    "-loop",
                    "1",
                    "-framerate",
                    "24",
                    "-t",
                    f"{clip_dur:.6f}",
                    "-i",
                    str(hud_cap),
                    "-i",
                    str(tts_wav),
                    "-f",
                    "lavfi",
                    "-t",
                    f"{clip_dur:.6f}",
                    "-i",
                    "anullsrc=r=48000:cl=stereo",
                    "-filter_complex",
                    (
                        f"[0:v]setpts={slow_pts:.4f}*PTS,scale={out_w}:{out_h}:flags=lanczos,setsar=1,fps=24,tpad=stop_mode=clone:stop_duration=3,trim=end_frame={clip_frames}[v0];"
                        f"[v0][1:v]overlay=0:0:shortest=1[vb];"
                        f"[vb][2:v]overlay=0:0:enable='between(t,{cap_start:.3f},{cap_end:.3f})',trim=end_frame={clip_frames},format=yuv420p[v];"
                        f"[4:a]aformat=sample_fmts=s16:channel_layouts=stereo,atrim=end_sample={samples}[base_a];"
                        f"[3:a]highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11,"
                        f"aresample=48000,aformat=sample_fmts=s16:channel_layouts=stereo,"
                        f"adelay={delay_ms}|{delay_ms}[sp_a];"
                        f"[base_a][sp_a]amix=inputs=2:duration=first:normalize=0,"
                        f"atrim=end_sample={samples},aformat=sample_fmts=s16:channel_layouts=stereo[a]"
                    ),
                    "-map",
                    "[v]",
                    "-map",
                    "[a]",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-threads",
                    "0",
                    "-crf",
                    "18",
                    "-c:a",
                    "pcm_s16le",
                    str(seg_mkv),
                ]
            )
            segments.append(seg_mkv)
            manifest_scenes.append(
                {
                    "id": sid,
                    "type": stype,
                    "source": scene_source,
                    "approach": scene.get("approach"),
                    "model": scene_veo_model,
                    "resolution": scene_veo_res,
                    "start_sec": round(global_t, 3),
                    "end_sec": round(global_t + clip_dur, 3),
                    "duration_sec": round(clip_dur, 3),
                    "narrator_window": [round(global_t + head_pad, 3), round(global_t + head_pad + tts_dur, 3)],
                }
            )
            global_t += clip_dur

        elif stype == "omni_dialogue":
            seg_mkv = tmp_dir / f"{sid}.mkv"
            omni_payload = {**scene, "_scene_id": sid}
            dur, meta, _ = _render_omni_with_hud(
                omni_payload,
                badge=scene.get("badge"),
                refs=refs,
                omni_model=omni_model,
                resolution=omni_res,
                cache_dir=cache_dir,
                tmp_dir=tmp_dir,
                out_mkv=seg_mkv,
                cost_log=cost_log,
                mode=mode,
                out_w=out_w,
                out_h=out_h,
                external_mp4=resolved_flow_clips.get(sid),
            )
            segments.append(seg_mkv)
            manifest_scenes.append(
                {
                    "id": sid,
                    "type": stype,
                    "start_sec": round(global_t, 3),
                    "end_sec": round(global_t + dur, 3),
                    "duration_sec": round(dur, 3),
                    **meta,
                }
            )
            global_t += dur

        elif stype == "narrator_plus_omni":
            scene_start = global_t
            badge = scene.get("badge")
            sub_meta: dict[str, Any] = {}

            pre = scene.get("pre_narrator")
            if pre:
                pre_wav, _ = _cached_tts(pre["tts"], narrator, cache_dir, cost_log)
                pre_mkv = tmp_dir / f"{sid}_pre.mkv"
                pre_dur = _render_still_zoom_narrator(
                    refs[pre["ref"]],
                    pre_wav,
                    head_pad=float(pre.get("head_pad", 0.30)),
                    tail_pad=float(pre.get("tail_pad", 0.45)),
                    badge=badge,
                    toast=pre.get("toast"),
                    caption=pre.get("caption") or pre["tts"],
                    speaker=pre.get("speaker"),
                    out_mkv=pre_mkv,
                    tmp_dir=tmp_dir,
                    out_w=out_w,
                    out_h=out_h,
                )
                segments.append(pre_mkv)
                sub_meta["pre_narrator"] = {
                    "start_sec": round(global_t, 3),
                    "end_sec": round(global_t + pre_dur, 3),
                    "tts": pre["tts"],
                }
                global_t += pre_dur

            omni_mkv = tmp_dir / f"{sid}_omni.mkv"
            omni_payload = {**scene["omni"], "_scene_id": sid}
            omni_dur, omni_meta, raw_omni_mp4 = _render_omni_with_hud(
                omni_payload,
                badge=badge,
                refs=refs,
                omni_model=omni_model,
                resolution=omni_res,
                cache_dir=cache_dir,
                tmp_dir=tmp_dir,
                out_mkv=omni_mkv,
                cost_log=cost_log,
                mode=mode,
                out_w=out_w,
                out_h=out_h,
                external_mp4=resolved_flow_clips.get(sid),
            )
            segments.append(omni_mkv)
            sub_meta["omni"] = {
                "start_sec": round(global_t, 3),
                "end_sec": round(global_t + omni_dur, 3),
                **omni_meta,
            }
            global_t += omni_dur

            post = scene.get("post_narrator")
            if post:
                last_frame = tmp_dir / f"{sid}_last_frame.png"
                _run_ffmpeg(
                    [
                        "-sseof",
                        "-0.15",
                        "-i",
                        str(raw_omni_mp4),
                        "-frames:v",
                        "1",
                        "-vf",
                        f"scale={out_w}:{out_h}:flags=lanczos",
                        str(last_frame),
                    ]
                )
                post_wav, _ = _cached_tts(post["tts"], narrator, cache_dir, cost_log)
                post_mkv = tmp_dir / f"{sid}_post.mkv"
                post_dur = _render_still_zoom_narrator(
                    last_frame,
                    post_wav,
                    head_pad=float(post.get("head_pad", 0.35)),
                    tail_pad=float(post.get("tail_pad", 0.65)),
                    badge=badge,
                    toast=post.get("toast") or scene["omni"].get("default_toast"),
                    caption=post.get("caption") or post["tts"],
                    speaker=post.get("speaker"),
                    out_mkv=post_mkv,
                    tmp_dir=tmp_dir,
                    out_w=out_w,
                    out_h=out_h,
                )
                segments.append(post_mkv)
                sub_meta["post_narrator"] = {
                    "start_sec": round(global_t, 3),
                    "end_sec": round(global_t + post_dur, 3),
                    "tts": post["tts"],
                }
                global_t += post_dur

            manifest_scenes.append(
                {
                    "id": sid,
                    "type": stype,
                    "start_sec": round(scene_start, 3),
                    "end_sec": round(global_t, 3),
                    "duration_sec": round(global_t - scene_start, 3),
                    **sub_meta,
                }
            )
        else:
            raise ValueError(f"Unsupported scene type: {stype!r}")

    # Final sample-accurate concatenation + subtle -29 dB warm harmonic ambient pad
    print(f"\n=== Concatenating {len(segments)} segments ({out_w}x{out_h}, expected duration {global_t:.2f}s) ===")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    concat_inputs: list[str] = []
    concat_streams: list[str] = []
    for idx, seg in enumerate(segments):
        concat_inputs.extend(["-i", str(seg)])
        concat_streams.append(f"[{idx}:v][{idx}:a]")

    pad_db = float(vid_cfg.get("ambient_pad_db", -29))
    pad_amp = 10.0 ** (pad_db / 20.0)
    fade_out_v = max(0.0, global_t - 1.2)
    fade_out_a = max(0.0, global_t - 2.5)

    filter_complex = (
        f"{''.join(concat_streams)}concat=n={len(segments)}:v=1:a=1[vcat][acat];"
        f"[vcat]fade=t=in:st=0:d=0.5,fade=t=out:st={fade_out_v:.3f}:d=1.2,format=yuv420p[vfinal];"
        f"aevalsrc=0.40*sin(2*PI*130.81*t)+0.28*sin(2*PI*196.00*t)+0.20*sin(2*PI*293.66*t)+0.12*sin(2*PI*392.00*t)"
        f":s=48000:c=stereo:d={global_t:.3f},"
        f"lowpass=f=360,volume={pad_amp:.5f},"
        f"afade=t=in:st=0:d=2.0,afade=t=out:st={fade_out_a:.3f}:d=2.5[pad];"
        f"[acat][pad]amix=inputs=2:duration=first:normalize=0,"
        f"alimiter=limit=0.95[afinal]"
    )

    audio_bitrate = "256k" if out_w >= 3840 else "192k"
    _run_ffmpeg(
        [
            *concat_inputs,
            "-filter_complex",
            filter_complex,
            "-map",
            "[vfinal]",
            "-map",
            "[afinal]",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "0",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-r",
            "24",
            "-c:a",
            "aac",
            "-b:a",
            audio_bitrate,
            "-ar",
            "48000",
            "-ac",
            "2",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    )

    total_est_usd = round(sum(float(item.get("est_usd", 0.0)) for item in cost_log), 4)
    manifest = {
        "title": sb.get("title", ""),
        "mode": mode,
        "output_resolution": f"{out_w}x{out_h}",
        "omni_resolution": omni_res,
        "output_path": str(output_path),
        "total_duration_sec": round(_probe_duration(output_path), 3),
        "estimated_new_spend_usd": total_est_usd,
        "cost_items": cost_log,
        "scenes": manifest_scenes,
    }
    manifest_path = output_path.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved synced video: {output_path} ({output_path.stat().st_size:,} bytes)")
    print(f"Saved manifest    : {manifest_path}")
    print(f"Est. new spend    : ${total_est_usd:.4f}")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build audio-first synced 2-minute video (1080p or 4K)")
    parser.add_argument(
        "--storyboard",
        type=Path,
        default=Path("storyboards/holospectra_2min.json"),
        help="Path to storyboard JSON",
    )
    parser.add_argument(
        "--from-topic",
        default=None,
        help="Optional topic string to auto-generate a new storyboard JSON first",
    )
    parser.add_argument(
        "--ref-video",
        type=Path,
        default=None,
        help="Optional source video to extract character reference plates from",
    )
    parser.add_argument(
        "--mode",
        default="prod",
        choices=["draft", "prod"],
        help="draft = 360p Omni, prod = 720p/1080p Omni",
    )
    parser.add_argument(
        "--output-resolution",
        default=None,
        choices=["1080p", "4k"],
        help="Master canvas resolution override ('1080p' = 1920x1080, '4k' = 3840x2160)",
    )
    parser.add_argument(
        "--flow-clips-dir",
        type=Path,
        default=None,
        help="Directory of Google Flow-exported 4K MP4 clips (s02.mp4, s05.mp4, etc.) to stitch with $0 video API cost",
    )
    parser.add_argument(
        "--allow-vertex-fallback",
        action="store_true",
        help="Fall back to Vertex AI video generation for any scene missing from --flow-clips-dir",
    )
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=Path("outputs/holospectra_build"),
        help="Working and cache directory",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("outputs/holospectra_2min_synced.mp4"),
        help="Final output MP4 path",
    )
    args = parser.parse_args()

    sb_path = args.storyboard
    if args.from_topic:
        slug = re.sub(r"[^a-z0-9]+", "_", args.from_topic.lower()).strip("_")[:40] or "custom"
        sb_path = Path("storyboards") / f"{slug}.json"
        print(f"Drafting storyboard for topic '{args.from_topic}' -> {sb_path}")
        generate_storyboard_from_topic(args.from_topic, sb_path)

    build_long_video(
        sb_path,
        ref_video=args.ref_video,
        mode=args.mode,
        output_resolution=args.output_resolution,
        flow_clips_dir=args.flow_clips_dir,
        allow_vertex_fallback=args.allow_vertex_fallback,
        work_dir=args.work_dir,
        output_path=args.out,
    )


if __name__ == "__main__":
    main()
