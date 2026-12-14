"""Prepare offline assets (4K/1080p clips, rembg subject cutouts, 120 BPM beat bed, SFX, and Remotion timeline.json) with $0 API spend."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import urllib.request
import wave
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
FLOW_CLIPS_DIR = REPO_ROOT / "flow_4k_pack" / "varanasi" / "flow_clips"
FLOW_REFS_DIR = REPO_ROOT / "flow_4k_pack" / "varanasi" / "refs"
FLOW_TTS_CACHE = REPO_ROOT / "flow_4k_pack" / "varanasi" / "cache"
VARANASI_CACHE = REPO_ROOT / "outputs" / "holospectra_varanasi_build" / "cache"
STORYBOARD_PATH = REPO_ROOT / "storyboards" / "holospectra_varanasi_enterprise_2min.json"

PUBLIC_DIR = REPO_ROOT / "creator_studio" / "public"
TIMELINE_OUT = REPO_ROOT / "creator_studio" / "src" / "data" / "timeline.json"

CLIP_FALLBACK_MAP: dict[str, tuple[str, str, int]] = {
    # clip_id: (cached_mp4_name, fallback_ref_plate, fallback_duration_sec)
    "s02": ("veo_cb4deda732cf.mp4", "temple_dawn_corridor.png", 6),
    "s05": ("veo_d53e64fb72c8.mp4", "acharya_kiosk_wide.png", 8),
    "s06": ("omni_up_0107208061e2.mp4", "acharya_closeup.png", 10),
    "s07": ("omni_b7e39ed30f46.mp4", "ananya_acharya_twoshot.png", 12),
    "s08": ("veo_51a7da01529c.mp4", "edge_sanctuary_unit.png", 6),
    "s09": ("omni_ext_75e8e0bd21e4.mp4", "ananya_acharya_twoshot.png", 16),
    "s10": ("veo_e9b800221dac.mp4", "ananya_acharya_twoshot.png", 8),
}

CUTOUT_TARGETS: list[tuple[str, str, str]] = [
    ("acharya_closeup.png", "acharya_closeup_fg.png", "u2net_human_seg"),
    ("acharya_kiosk_wide.png", "acharya_kiosk_fg.png", "u2net_human_seg"),
    ("ananya_acharya_twoshot.png", "ananya_acharya_fg.png", "isnet-general-use"),
    ("ananya_closeup.png", "ananya_closeup_fg.png", "u2net_human_seg"),
]

# Base TTS texts paired cleanly to Creator Studio acts (hashes match pre-cached Kore WAVs)
TTS_ROLE_TEXTS: dict[str, tuple[str, float]] = {
    "tts_hook": ("Ten thousand footsteps every morning. Three fleeting seconds at the sanctum.", 1.28),
    "tts_trust_gap": ("Sacred words do not belong on a distant server.", 1.26),
    "tts_reveal": ("So we created HoloSpectra Sanctuary — a photorealistic Acharya who lives entirely inside the temple walls.", 1.32),
    "tts_vault": ("Every voiceprint stays encrypted on one air-gapped vault inside the shrine.", 1.26),
    "tts_return": ("Two weeks later, Ananya returns — and Acharyaji remembers what mattered most.", 1.30),
    "tts_finale": ("HoloSpectra Sanctuary. Sovereign by design. Tradition, remembered.", 1.26),
}

OFFICIAL_REMOTION_SFX = [
    "whoosh.wav",
    "whip.wav",
    "switch.wav",
    "mouse-click.wav",
    "shutter-modern.wav",
    "ding.wav",
]

SAMPLE_RATE = 48_000


def _sha256_json(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:12]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def _ffprobe_info(path: Path) -> dict[str, Any]:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,width,height:format=duration",
            "-of",
            "json",
            str(path),
        ]
    ).decode("utf-8")
    data = json.loads(out)
    dur = float(data.get("format", {}).get("duration", 0.0))
    v_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    return {
        "duration_sec": round(dur, 4),
        "width": int(v_stream.get("width", 0)),
        "height": int(v_stream.get("height", 0)),
        "has_audio": bool(a_stream),
    }


def _find_ffmpeg_mono_args() -> list[str]:
    return ["ffmpeg", "-y", "-v", "error"]


def _make_ken_burns_proxy(ref_png: Path, out_mp4: Path, duration: int) -> None:
    """Create a smooth silent Ken Burns proxy MP4 when Flow/cached clips aren't present on a fresh clone."""
    frames = duration * 30
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            *_find_ffmpeg_mono_args(),
            "-loop",
            "1",
            "-i",
            str(ref_png),
            "-f",
            "lavfi",
            "-t",
            str(duration),
            "-i",
            f"anullsrc=r={SAMPLE_RATE}:cl=stereo",
            "-filter_complex",
            (
                f"[0:v]scale=3840:2160,"
                f"zoompan=z='min(zoom+0.0005,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=30,"
                f"format=yuv420p[v]"
            ),
            "-map",
            "[v]",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "18",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            str(out_mp4),
        ],
        check=True,
    )


def _prepare_clips() -> dict[str, dict[str, Any]]:
    clips_out = PUBLIC_DIR / "clips"
    clips_out.mkdir(parents=True, exist_ok=True)
    meta: dict[str, dict[str, Any]] = {}

    for sid, (cached_name, ref_name, fallback_dur) in CLIP_FALLBACK_MAP.items():
        dst = clips_out / f"{sid}.mp4"
        flow_candidate = FLOW_CLIPS_DIR / f"{sid}.mp4"
        cache_candidate = VARANASI_CACHE / cached_name

        source_label = "proxy"
        if flow_candidate.is_file() and flow_candidate.stat().st_size > 50_000:
            shutil.copy2(flow_candidate, dst)
            source_label = "google_flow"
        elif cache_candidate.is_file() and cache_candidate.stat().st_size > 50_000:
            shutil.copy2(cache_candidate, dst)
            source_label = "vertex_cache"
        elif not (dst.is_file() and dst.stat().st_size > 50_000):
            ref_png = FLOW_REFS_DIR / ref_name
            if not ref_png.is_file():
                raise FileNotFoundError(f"Missing reference plate for proxy clip: {ref_png}")
            print(f"[clips] Synthesizing smooth Ken Burns proxy for {sid}.mp4 from {ref_name}...")
            _make_ken_burns_proxy(ref_png, dst, fallback_dur)

        info = _ffprobe_info(dst)
        info["source"] = source_label
        meta[sid] = info
        print(f"[clips] {sid}.mp4 ({source_label}) -> {info['width']}x{info['height']} {info['duration_sec']:.2f}s")
    return meta


def _prepare_refs() -> None:
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps

    refs_out = PUBLIC_DIR / "refs"
    refs_out.mkdir(parents=True, exist_ok=True)
    for src in sorted(FLOW_REFS_DIR.glob("*.png")):
        dst = refs_out / src.name
        if not dst.is_file() or dst.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dst)

    twoshot = refs_out / "ananya_acharya_twoshot.png"
    if twoshot.is_file():
        gray_dst = refs_out / "ananya_acharya_twoshot_gray.png"
        if not gray_dst.is_file():
            with Image.open(twoshot) as im:
                gray = ImageOps.grayscale(im.convert("RGB")).convert("RGB")
                gray = ImageEnhance.Brightness(gray).enhance(0.45)
                gray = ImageEnhance.Contrast(gray).enhance(1.20)
                gray.save(gray_dst, format="PNG")
            print("[refs] Generated pre-baked grayscale plate ananya_acharya_twoshot_gray.png")

        blur_dst = refs_out / "ananya_acharya_twoshot_blur.png"
        if not blur_dst.is_file():
            with Image.open(twoshot) as im:
                blurred = im.convert("RGB").filter(ImageFilter.GaussianBlur(radius=7))
                blurred = ImageEnhance.Brightness(blurred).enhance(0.65)
                blurred.save(blur_dst, format="PNG")
            print("[refs] Generated pre-baked blur plate ananya_acharya_twoshot_blur.png")

    print(f"[refs] Ready ({len(list(refs_out.glob('*.png')))} PNGs)")


def _bake_drop_shadow(
    rgba_im: Any,
    offset: tuple[int, int] = (0, 16),
    radius: int = 18,
    opacity: float = 0.72,
) -> Any:
    """Bake a soft dark drop-shadow behind an RGBA cutout so Chrome renders without CSS filter."""
    from PIL import Image, ImageFilter

    rgba = rgba_im.convert("RGBA")
    alpha = rgba.getchannel("A")
    blurred_alpha = alpha.filter(ImageFilter.GaussianBlur(radius=radius))
    scaled_alpha = blurred_alpha.point(lambda p: int(p * opacity))

    shifted_alpha = Image.new("L", rgba.size, 0)
    shifted_alpha.paste(scaled_alpha, offset)

    shadow_layer = Image.new("RGBA", rgba.size, (0, 0, 0, 0))
    shadow_layer.putalpha(shifted_alpha)
    return Image.alpha_composite(shadow_layer, rgba)


def _prepare_cutouts(force: bool = False) -> None:
    from PIL import Image
    from rembg import new_session, remove

    cutouts_out = PUBLIC_DIR / "cutouts"
    cutouts_out.mkdir(parents=True, exist_ok=True)
    refs_out = PUBLIC_DIR / "refs"
    shadow_marker = cutouts_out / ".shadows_baked_v1"

    needed = [t for t in CUTOUT_TARGETS if force or not (cutouts_out / t[1]).is_file()]
    if needed:
        sessions: dict[str, Any] = {}
        for src_name, dst_name, model_name in needed:
            if model_name not in sessions:
                sessions[model_name] = new_session(model_name)
            src_path = refs_out / src_name
            dst_path = cutouts_out / dst_name
            print(f"[cutouts] Extracting foreground cutout {dst_name} via {model_name}...")
            with Image.open(src_path) as im:
                out_im = remove(im.convert("RGBA"), session=sessions[model_name])
                alpha = np.asarray(out_im)[:, :, 3]
                ratio = float((alpha > 32).mean())
                if not (0.04 <= ratio <= 0.94):
                    print(f"[cutouts] WARNING: unusual foreground alpha ratio {ratio:.3f} on {dst_name}; using u2net fallback")
                    if "u2net" not in sessions:
                        sessions["u2net"] = new_session("u2net")
                    out_im = remove(im.convert("RGBA"), session=sessions["u2net"])
                    ratio = float((np.asarray(out_im)[:, :, 3] > 32).mean())
                out_im = _bake_drop_shadow(out_im)
                out_im.save(dst_path, format="PNG")
                print(f"[cutouts] Saved {dst_name} with baked shadow (foreground alpha coverage={ratio * 100:.1f}%)")
        shadow_marker.write_text("v1\n", encoding="utf-8")
    elif not shadow_marker.is_file():
        for _, dst_name, _ in CUTOUT_TARGETS:
            dst_path = cutouts_out / dst_name
            with Image.open(dst_path) as im:
                rgba = im.convert("RGBA")
                ratio = float((np.asarray(rgba)[:, :, 3] > 32).mean())
                baked = _bake_drop_shadow(rgba)
                baked.save(dst_path, format="PNG")
            print(f"[cutouts] Baked soft drop-shadow onto existing {dst_name} (foreground alpha coverage={ratio * 100:.1f}%)")
        shadow_marker.write_text("v1\n", encoding="utf-8")
    else:
        for _, dst_name, _ in CUTOUT_TARGETS:
            with Image.open(cutouts_out / dst_name) as im:
                ratio = float((np.asarray(im.convert("RGBA"))[:, :, 3] > 32).mean())
            print(f"[cutouts] Reused {dst_name} (baked shadow ready, alpha coverage={ratio * 100:.1f}%)")


def _prepare_tts() -> dict[str, float]:
    tts_out = PUBLIC_DIR / "tts"
    tts_out.mkdir(parents=True, exist_ok=True)
    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    n = sb["narrator"]
    durations: dict[str, float] = {}

    for role_id, (text, atempo) in TTS_ROLE_TEXTS.items():
        key = _sha256_json(
            {
                "model": n["model"],
                "voice": n["voice"],
                "lang": n["language_code"],
                "style": n["style"],
                "text": text,
            }
        )
        src_wav = FLOW_TTS_CACHE / f"tts_{key}.wav"
        if not src_wav.is_file():
            src_wav = VARANASI_CACHE / f"tts_{key}.wav"
        if not src_wav.is_file():
            raise FileNotFoundError(f"Missing cached base TTS WAV for {role_id}: {src_wav}")

        dst_wav = tts_out / f"{role_id}.wav"
        subprocess.run(
            [
                *_find_ffmpeg_mono_args(),
                "-i",
                str(src_wav),
                "-af",
                (
                    f"atempo={atempo:.4f},"
                    "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,"
                    "loudnorm=I=-16:TP=-1.5:LRA=11,"
                    f"aresample={SAMPLE_RATE},aformat=sample_fmts=s16:channel_layouts=stereo"
                ),
                str(dst_wav),
            ],
            check=True,
        )
        dur = _ffprobe_info(dst_wav)["duration_sec"]
        durations[role_id] = dur
        print(f"[tts] {role_id}.wav -> {dur:.2f}s (atempo={atempo})")
    return durations


def _write_stereo_wav(path: Path, samples: np.ndarray, sample_rate: int = SAMPLE_RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def _synth_beat_bed(out_wav: Path, duration_sec: float = 65.0, bpm: float = 120.0) -> None:
    """Synthesize a crisp 120 BPM warm cinematic pulse + D-minor sanctuary pad."""
    n_samples = int(round(duration_sec * SAMPLE_RATE))
    t = np.arange(n_samples, dtype=np.float64) / SAMPLE_RATE
    beat_sec = 60.0 / bpm  # 0.500s per beat = 15 frames @ 30fps

    # Warm evolving D-minor atmospheric pad (D2, A2, F3, A3) with slow filter-like amplitude shimmer
    pad = (
        0.34 * np.sin(2 * np.pi * 73.42 * t)
        + 0.24 * np.sin(2 * np.pi * 110.00 * t + 0.4)
        + 0.14 * np.sin(2 * np.pi * 174.61 * t + 1.1)
        + 0.09 * np.sin(2 * np.pi * 220.00 * t + 0.7)
    )
    shimmer = 0.72 + 0.28 * np.sin(2 * np.pi * 0.25 * t)
    pad = pad * shimmer * 0.22

    # 120 BPM Kick on beats 0, 2, 4... + subtle rim/tick on every quarter beat (0.500s)
    beat_phase = t % beat_sec
    beat_idx = np.floor(t / beat_sec).astype(np.int64)
    is_kick = (beat_idx % 2 == 0)

    # Exponential pitch-drop sub-kick (95Hz -> 42Hz)
    kick_env = np.where(is_kick, np.exp(-beat_phase * 14.0) * (beat_phase < 0.22), 0.0)
    kick_freq = 42.0 + 58.0 * np.exp(-beat_phase * 28.0)
    kick = 0.58 * kick_env * np.sin(2 * np.pi * kick_freq * beat_phase)

    # Crisp muted wooden/rim transient on offbeats & quarters for tactile beat lock
    rng = np.random.default_rng(42)
    noise = rng.normal(0.0, 1.0, size=n_samples)
    tick_env = np.exp(-beat_phase * 65.0) * (beat_phase < 0.08)
    wood_tone = np.sin(2 * np.pi * np.where(beat_idx % 4 == 0, 1180.0, 880.0) * beat_phase)
    perc = 0.16 * tick_env * (0.65 * wood_tone + 0.35 * noise)

    # Half-beat soft shaker on offbeat 8th notes
    half_phase = (t + beat_sec * 0.5) % beat_sec
    shaker_env = np.exp(-half_phase * 48.0) * (half_phase < 0.07)
    shaker = 0.04 * shaker_env * noise

    mono = pad + kick + perc + shaker
    # Subtle stereo width by micro-phase offset on pad
    left = mono + 0.03 * np.sin(2 * np.pi * 174.61 * t) * shimmer
    right = mono - 0.03 * np.sin(2 * np.pi * 174.61 * t) * shimmer

    fade_n = int(0.15 * SAMPLE_RATE)
    env = np.ones(n_samples, dtype=np.float64)
    env[:fade_n] = np.linspace(0.0, 1.0, fade_n)
    env[-fade_n:] = np.linspace(1.0, 0.0, fade_n)
    stereo = np.stack([left * env, right * env], axis=1)
    _write_stereo_wav(out_wav, stereo)


def _synth_sub_impact(out_wav: Path, duration_sec: float = 1.4) -> None:
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    rng = np.random.default_rng(7)
    freq = 28.0 + 48.0 * np.exp(-t * 9.0)
    sub = np.sin(2 * np.pi * freq * t) * np.exp(-t * 3.1)
    punch = np.exp(-t * 45.0) * rng.normal(0.0, 0.25, size=n)
    mono = np.tanh((sub * 0.85 + punch) * 1.4) * 0.82
    fade_out = int(0.12 * SAMPLE_RATE)
    mono[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)
    _write_stereo_wav(out_wav, np.stack([mono, mono], axis=1))


def _synth_riser_swell(out_wav: Path, duration_sec: float = 1.0) -> None:
    n = int(round(duration_sec * SAMPLE_RATE))
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    rng = np.random.default_rng(99)
    progress = t / duration_sec
    swell = np.power(progress, 2.2)
    sweep_tone = np.sin(2 * np.pi * (160.0 + 980.0 * (progress ** 2)) * t)
    noise = rng.normal(0.0, 0.35, size=n)
    mono = swell * (0.45 * sweep_tone + 0.55 * noise) * 0.55
    # Crisp tail cut at end for clean landing
    tail = int(0.03 * SAMPLE_RATE)
    mono[-tail:] *= np.linspace(1.0, 0.0, tail)
    _write_stereo_wav(out_wav, np.stack([mono, mono], axis=1))


def _synth_fallback_sfx(name: str, out_wav: Path) -> None:
    rng = np.random.default_rng(sum(ord(c) for c in name))
    if name in ("whoosh.wav", "whip.wav"):
        dur = 0.38 if name == "whip.wav" else 0.55
        n = int(dur * SAMPLE_RATE)
        t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
        env = np.sin(np.pi * (t / dur)) ** 2
        tone = np.sin(2 * np.pi * (240.0 + 420.0 * np.sin(np.pi * t / dur)) * t)
        sig = env * (0.72 * rng.normal(0.0, 0.65, n) + 0.28 * tone) * 0.65
    elif name == "ding.wav":
        dur = 0.85
        n = int(dur * SAMPLE_RATE)
        t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
        sig = np.exp(-t * 5.2) * (0.65 * np.sin(2 * np.pi * 1046.5 * t) + 0.35 * np.sin(2 * np.pi * 1567.98 * t)) * 0.5
    else:  # mouse-click, switch, shutter-modern
        dur = 0.14
        n = int(dur * SAMPLE_RATE)
        t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
        sig = np.exp(-t * 70.0) * (0.55 * np.sin(2 * np.pi * 1400.0 * t) + 0.45 * rng.normal(0.0, 0.5, n)) * 0.6
    _write_stereo_wav(out_wav, np.stack([sig, sig], axis=1))


def _prepare_sfx() -> None:
    sfx_out = PUBLIC_DIR / "sfx"
    sfx_out.mkdir(parents=True, exist_ok=True)

    _synth_beat_bed(sfx_out / "beat_bed_120bpm.wav", duration_sec=90.0, bpm=120.0)
    _synth_sub_impact(sfx_out / "sub_impact.wav", duration_sec=1.4)
    _synth_riser_swell(sfx_out / "riser_swell.wav", duration_sec=1.0)
    print("[sfx] Synthesized beat_bed_120bpm.wav, sub_impact.wav, riser_swell.wav")

    for name in OFFICIAL_REMOTION_SFX:
        dst = sfx_out / name
        if dst.is_file() and dst.stat().st_size > 2_000:
            continue
        url = f"https://remotion.media/{name}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                dst.write_bytes(resp.read())
            print(f"[sfx] Downloaded {name}")
        except Exception as exc:
            print(f"[sfx] Download failed for {name} ({exc}); synthesizing clean fallback WAV")
            _synth_fallback_sfx(name, dst)


def _split_words_into_captions(
    turns: list[dict[str, Any]],
    align_turns: list[dict[str, Any]],
    fallback_dur: float,
) -> list[dict[str, Any]]:
    """Expand aligned speech turn ranges into crisp word-level Caption entries."""
    captions: list[dict[str, Any]] = []
    n_turns = len(turns)
    for idx, turn in enumerate(turns):
        if idx < len(align_turns):
            start_s = float(align_turns[idx].get("start_sec", idx * fallback_dur / max(1, n_turns)))
            end_s = float(align_turns[idx].get("end_sec", (idx + 1) * fallback_dur / max(1, n_turns)))
        else:
            start_s = idx * fallback_dur / max(1, n_turns)
            end_s = (idx + 1) * fallback_dur / max(1, n_turns)

        caption_markup = turn.get("caption", turn.get("spoken", ""))
        words_raw = [w for w in caption_markup.strip().split() if w]
        if not words_raw:
            continue

        span_ms = max(250.0, (end_s - start_s) * 1000.0)
        weights = [max(1.5, float(len(re.sub(r"[^A-Za-z0-9]", "", w)))) for w in words_raw]
        total_w = sum(weights)

        cur_ms = start_s * 1000.0
        for wi, (w_raw, wt) in enumerate(zip(words_raw, weights)):
            is_hl = "*" in w_raw
            clean = w_raw.replace("*", "")
            word_ms = span_ms * (wt / total_w)
            w_start = int(round(cur_ms))
            w_end = int(round(cur_ms + word_ms))
            captions.append(
                {
                    "text": (" " + clean) if captions else clean,
                    "display": clean,
                    "highlight": is_hl,
                    "speaker": turn.get("speaker", ""),
                    "turnIndex": idx,
                    "startMs": w_start,
                    "endMs": max(w_start + 60, w_end),
                    "timestampMs": w_start + int(word_ms * 0.4),
                    "confidence": 1.0,
                    "pageBreakAfter": wi == len(words_raw) - 1,
                    "toast": turn.get("toast"),
                }
            )
            cur_ms += word_ms
    return captions


def _load_turn_alignments(clips_meta: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Load cached align_*.json turn timings for s06, s07, and s09 (or compute uniform timings)."""
    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    by_id = {sc["id"]: sc for sc in sb["scenes"]}
    result: dict[str, Any] = {}

    for sid, short_id in [
        ("s06_acharya_welcome", "s06"),
        ("s07_visit1_ananya_consent", "s07"),
        ("s09_visit2_ananya_return_extended", "s09"),
    ]:
        sc = by_id[sid]
        om = sc if "turns" in sc else sc["omni"]
        turns = om.get("turns", [])
        dur = clips_meta[short_id]["duration_sec"]

        # Lookup existing align_*.json if cache file hashes match
        clip_path = PUBLIC_DIR / "clips" / f"{short_id}.mp4"
        align_key = _sha256_json(
            {
                "video": _sha256_file(clip_path),
                "turns": [t["spoken"] for t in turns],
                "model": "gemini-3.8-flash",
            }
        )
        align_file = VARANASI_CACHE / f"align_{align_key}.json"
        if align_file.is_file():
            aligned = json.loads(align_file.read_text(encoding="utf-8"))
        else:
            # Match known spoken transcripts cleanly if file exists under VARANASI_CACHE
            aligned = None
            first_phrase = turns[0]["spoken"][:22] if turns else ""
            for cand in VARANASI_CACHE.glob("align_*.json"):
                cand_data = json.loads(cand.read_text(encoding="utf-8"))
                if first_phrase and first_phrase in cand_data.get("heard_transcript", ""):
                    aligned = cand_data
                    break
            if aligned is None:
                step = dur / max(1, len(turns))
                aligned = {
                    "turns": [
                        {"turn_index": i, "start_sec": round(i * step + 0.15, 2), "end_sec": round((i + 1) * step - 0.15, 2)}
                        for i in range(len(turns))
                    ]
                }

        result[short_id] = {
            "duration_sec": dur,
            "turn_windows": aligned.get("turns", []),
            "captions": _split_words_into_captions(turns, aligned.get("turns", []), dur),
        }
    return result


def prepare_all(force_cutouts: bool = False) -> Path:
    clips_meta = _prepare_clips()
    _prepare_refs()
    _prepare_cutouts(force=force_cutouts)
    tts_durs = _prepare_tts()
    _prepare_sfx()
    dialogue = _load_turn_alignments(clips_meta)

    fps = 30
    bpm = 120
    frames_per_beat = int(round((60.0 / bpm) * fps))  # 15 frames
    transition_frames = 12

    def beat_ceil(min_sec: float) -> int:
        beats = math.ceil((min_sec * fps) / frames_per_beat)
        return max(4, beats) * frames_per_beat

    # Beat-quantized act durations sized cleanly to TTS + live dialogue + transition overlap
    act1_f = max(165, beat_ceil(tts_durs["tts_hook"] + 0.55))          # 165-180f (~5.5-6.0s)
    act2_f = max(210, beat_ceil(tts_durs["tts_trust_gap"] + 0.60 + tts_durs["tts_reveal"] + 0.65))
    act3_f = max(315, beat_ceil(clips_meta["s06"]["duration_sec"] + 0.40))
    act4_f = max(360, beat_ceil(clips_meta["s07"]["duration_sec"] + 0.45))
    act5_f = max(195, beat_ceil(tts_durs["tts_vault"] + 0.60))
    s09_dur = clips_meta["s09"]["duration_sec"]
    act6_hook_f = beat_ceil(tts_durs["tts_return"] + 0.25)
    act6_clip_f = beat_ceil(s09_dur + 0.35)
    act6_f = act6_hook_f + act6_clip_f
    act7_f = max(195, beat_ceil(tts_durs["tts_finale"] + 0.80))

    timeline = {
        "fps": fps,
        "bpm": bpm,
        "framesPerBeat": frames_per_beat,
        "transitionFrames": transition_frames,
        "ttsDurations": tts_durs,
        "clips": clips_meta,
        "dialogue": dialogue,
        "acts16x9": {
            "act1": act1_f,
            "act2": act2_f,
            "act3": act3_f,
            "act4": act4_f,
            "act5": act5_f,
            "act6Hook": act6_hook_f,
            "act6": act6_f,
            "act7": act7_f,
        },
        # High-energy 9:16 Vertical Short pacing (~49s net, complete Ananya climax)
        "actsShort": {
            "act1": beat_ceil(tts_durs["tts_hook"] + 0.45),
            "act2": beat_ceil(tts_durs["tts_trust_gap"] + 0.50),
            "act3": beat_ceil(min(clips_meta["s06"]["duration_sec"], 10.2) + 0.25),
            "act4": beat_ceil(min(clips_meta["s07"]["duration_sec"], 11.4) + 0.25),
            "act6Hook": 60,
            "act6": 60 + beat_ceil(9.6),  # Peak return greet + complete "he came home today!" climax
            "act7": beat_ceil(tts_durs["tts_finale"] + 0.55),
        },
    }

    TIMELINE_OUT.parent.mkdir(parents=True, exist_ok=True)
    TIMELINE_OUT.write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")
    total_16x9 = (act1_f + act2_f + act3_f + act4_f + act5_f + act6_f + act7_f) - 6 * transition_frames
    s_acts = timeline["actsShort"]
    total_short = (s_acts["act1"] + s_acts["act2"] + s_acts["act3"] + s_acts["act4"] + s_acts["act6"] + s_acts["act7"]) - 5 * transition_frames
    print(f"[timeline] Wrote {TIMELINE_OUT}")
    print(f"[timeline] 16:9 total={total_16x9} frames ({total_16x9 / fps:.2f}s @ {fps}fps)")
    print(f"[timeline] 9:16 Short total={total_short} frames ({total_short / fps:.2f}s @ {fps}fps)")
    return TIMELINE_OUT


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare Creator Studio cutouts, beats, SFX, and timeline metadata.")
    parser.add_argument("--force-cutouts", action="store_true", help="Re-run rembg human segmentation cutouts")
    args = parser.parse_args()
    prepare_all(force_cutouts=args.force_cutouts)


if __name__ == "__main__":
    main()
