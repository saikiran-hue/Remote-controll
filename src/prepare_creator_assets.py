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

from src.compose_cinema_score import prepare_music_and_foley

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
    "shutter-old.wav",
    "page-turn.wav",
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


def _synth_fallback_sfx(name: str, out_wav: Path) -> None:
    rng = np.random.default_rng(sum(ord(c) for c in name))
    if name in ("whoosh.wav", "whip.wav", "page-turn.wav"):
        dur = 0.42
        n_s = int(dur * SAMPLE_RATE)
        t = np.arange(n_s, dtype=np.float64) / SAMPLE_RATE
        env = np.sin(np.pi * (t / dur)) ** 1.7
        sig = env * rng.normal(0.0, 0.55, n_s) * 0.6
    elif name == "ding.wav":
        dur = 0.85
        n_s = int(dur * SAMPLE_RATE)
        t = np.arange(n_s, dtype=np.float64) / SAMPLE_RATE
        sig = np.exp(-t * 5.2) * (0.65 * np.sin(2 * np.pi * 1046.5 * t) + 0.35 * np.sin(2 * np.pi * 1567.98 * t)) * 0.5
    else:  # mouse-click, switch, shutter-modern, shutter-old
        dur = 0.16
        n_s = int(dur * SAMPLE_RATE)
        t = np.arange(n_s, dtype=np.float64) / SAMPLE_RATE
        sig = np.exp(-t * 65.0) * (0.55 * np.sin(2 * np.pi * 1250.0 * t) + 0.45 * rng.normal(0.0, 0.5, n_s)) * 0.6
    _write_stereo_wav(out_wav, np.stack([sig, sig], axis=1))


def _prepare_sfx() -> None:
    sfx_out = PUBLIC_DIR / "sfx"
    sfx_out.mkdir(parents=True, exist_ok=True)

    old_loop = sfx_out / "beat_bed_120bpm.wav"
    if old_loop.is_file():
        old_loop.unlink()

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


def _synth_brush_stroke(
    width: int,
    height: int,
    rgb: tuple[int, int, int],
    highlight_rgb: tuple[int, int, int],
    seed: int,
) -> Any:
    """Create a hand-painted dry-bristle brush stroke RGBA PNG with tapered ends."""
    from PIL import Image, ImageFilter

    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, 1.0, width)[None, :]
    y = np.linspace(-1.0, 1.0, height)[:, None]

    # Organic wavy center curve & tapered end widths
    center_offset = 0.09 * np.sin(x * np.pi * 3.1 + 0.4) + 0.04 * np.cos(x * np.pi * 7.3)
    edge_taper = np.minimum(1.0, x / 0.07) * np.minimum(1.0, (1.0 - x) / 0.09)
    half_h = (0.72 * edge_taper) * (0.86 + 0.14 * np.sin(x * 19.0))
    dist = np.abs(y - center_offset) / np.maximum(0.08, half_h)

    # Dry bristle horizontal streaks (vary cleanly per row)
    row_streaks = rng.uniform(0.45, 1.0, size=(height, 1))
    row_low = np.convolve(row_streaks[:, 0], np.ones(3) / 3.0, mode="same")[:, None]
    fine_grain = rng.normal(0.0, 0.10, size=(height, width))
    alpha_f = np.clip((1.0 - dist ** 1.8) * (0.78 + 0.25 * row_low) + fine_grain, 0.0, 1.0)
    alpha_f *= np.clip(edge_taper * 1.4, 0.0, 1.0)

    # Smooth pigment modulation inside stroke
    mix = np.clip(0.5 + 0.5 * np.sin(x * np.pi * 2.0) - y * 0.25, 0.0, 1.0)
    arr = np.zeros((height, width, 4), dtype=np.uint8)
    for c_idx in range(3):
        col = rgb[c_idx] * (1.0 - 0.35 * mix) + highlight_rgb[c_idx] * (0.35 * mix)
        arr[:, :, c_idx] = np.clip(col, 0, 255).astype(np.uint8)
    arr[:, :, 3] = np.clip(alpha_f * 232.0, 0, 255).astype(np.uint8)
    im = Image.fromarray(arr, mode="RGBA").filter(ImageFilter.GaussianBlur(radius=0.6))
    return im


def _prepare_textures() -> None:
    """Pre-bake warm archival paper, halftone cloud dossier card, painted brushes, ink loop, light leaks & 35mm grain."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

    tex_out = PUBLIC_DIR / "textures"
    tex_out.mkdir(parents=True, exist_ok=True)
    refs_out = PUBLIC_DIR / "refs"

    # 1. paper_archival.png (1920x1080 RGB): #F3EDE0 warm archival stock with fiber grain & hairline border
    paper_path = tex_out / "paper_archival.png"
    if not paper_path.is_file():
        w, h = 1920, 1080
        rng = np.random.default_rng(108)
        # Coarse paper clouds (low-res upsampled) + fine paper tooth
        coarse = rng.normal(0.0, 6.5, size=(135, 240)).astype(np.float32)
        coarse_im = Image.fromarray(np.clip(128 + coarse, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR)
        coarse_delta = (np.asarray(coarse_im, dtype=np.float32) - 128.0) * 0.9
        fine_delta = rng.normal(0.0, 3.2, size=(h, w)).astype(np.float32)

        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        dx = (xx - w * 0.5) / (w * 0.5)
        dy = (yy - h * 0.5) / (h * 0.5)
        edge_burn = np.clip((dx * dx + dy * dy - 0.55) * 28.0, 0.0, 26.0)

        base = np.zeros((h, w, 3), dtype=np.float32)
        base[:, :, 0] = 243.0 + coarse_delta + fine_delta - edge_burn * 0.75
        base[:, :, 1] = 236.0 + coarse_delta + fine_delta - edge_burn * 0.95
        base[:, :, 2] = 221.0 + coarse_delta * 0.9 + fine_delta - edge_burn * 1.25

        paper_im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGB")
        draw = ImageDraw.Draw(paper_im)
        # Subtle vintage drafting margin rule
        draw.rectangle([54, 48, w - 54, h - 48], outline=(196, 184, 162), width=1)
        paper_im.save(paper_path, format="PNG")
        print("[textures] Generated paper_archival.png")

    # 2. dossier_photo_cloud.png (960x680 RGBA): Halftone grayscale print in cream border + baked shadow
    dossier_path = tex_out / "dossier_photo_cloud.png"
    twoshot = refs_out / "ananya_acharya_twoshot.png"
    if twoshot.is_file() and not dossier_path.is_file():
        with Image.open(twoshot) as src:
            bw = ImageOps.grayscale(src.convert("RGB"))
            bw = ImageEnhance.Contrast(bw).enhance(1.38)
            bw = ImageEnhance.Brightness(bw).enhance(0.92)
            # Subtle warm archival sepia tint + print dot grain
            sepia = ImageOps.colorize(bw, black="#1B1613", white="#EAE0CE").convert("RGB")
            photo = ImageOps.fit(sepia, (876, 592), method=Image.Resampling.LANCZOS)

        card = Image.new("RGBA", (916, 632), (250, 247, 240, 255))
        card.paste(photo, (20, 20))
        d_card = ImageDraw.Draw(card)
        d_card.rectangle([0, 0, 915, 631], outline=(188, 176, 156, 255), width=2)

        canvas = Image.new("RGBA", (960, 680), (0, 0, 0, 0))
        canvas.paste(card, (22, 16), card)
        shadowed = _bake_drop_shadow(canvas, offset=(0, 14), radius=14, opacity=0.45)
        shadowed.save(dossier_path, format="PNG")
        print("[textures] Generated dossier_photo_cloud.png")

    # 3. Painted brush strokes
    gold_path = tex_out / "brush_gold.png"
    if not gold_path.is_file():
        _synth_brush_stroke(820, 130, rgb=(217, 119, 6), highlight_rgb=(251, 191, 36), seed=21).save(
            gold_path, format="PNG"
        )
        print("[textures] Generated brush_gold.png")

    crimson_path = tex_out / "brush_crimson.png"
    if not crimson_path.is_file():
        _synth_brush_stroke(820, 110, rgb=(153, 27, 27), highlight_rgb=(239, 68, 68), seed=33).save(
            crimson_path, format="PNG"
        )
        print("[textures] Generated brush_crimson.png")

    # 4. Supersampled double-loop red fountain-pen ink circle (540x220 RGBA)
    circle_path = tex_out / "ink_circle_red.png"
    if not circle_path.is_file():
        sw, sh = 1080, 440
        ink = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        draw = ImageDraw.Draw(ink)
        pts = []
        steps = 260
        for i in range(steps):
            ang = -0.35 + (i / (steps - 1)) * (2.32 * math.pi)
            r_mod = 1.0 + 0.04 * math.sin(ang * 2.1) - 0.03 * (i / steps)
            rx = sw * 0.42 * r_mod
            ry = sh * 0.37 * (1.0 + 0.05 * math.cos(ang * 1.7))
            px = sw * 0.50 + rx * math.cos(ang) + (i / steps - 0.5) * 14.0
            py = sh * 0.50 + ry * math.sin(ang) + math.sin(ang * 3.0) * 5.0
            pts.append((px, py))
        for j in range(len(pts) - 1):
            w_stroke = 10 if (30 < j < 190) else 7
            draw.line([pts[j], pts[j + 1]], fill=(185, 28, 28, 238), width=w_stroke)
        ink_small = ink.resize((540, 220), Image.Resampling.LANCZOS)
        ink_small.save(circle_path, format="PNG")
        print("[textures] Generated ink_circle_red.png")

    # 5. Organic Kodak optical film-burn light leaks (amber + gold, 1920x1080 RGBA)
    for fname, c_core, c_edge, seed in [
        ("light_leak_amber.png", (255, 214, 153), (225, 82, 24), 51),
        ("light_leak_gold.png", (255, 244, 196), (245, 158, 11), 79),
    ]:
        lpath = tex_out / fname
        if not lpath.is_file():
            w, h = 960, 540
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            nx = xx / w
            ny = yy / h
            # Three soft asymmetric optical bokeh/flare lobes
            if "amber" in fname:
                lobe1 = np.exp(-(((nx - 0.22) / 0.24) ** 2 + ((ny - 0.52) / 0.65) ** 2))
                lobe2 = 0.85 * np.exp(-(((nx - 0.78) / 0.22) ** 2 + ((ny - 0.44) / 0.55) ** 2))
                lobe3 = 0.65 * np.exp(-(((nx - 0.46) / 0.34) ** 2 + ((ny - 0.35) / 0.48) ** 2))
            else:
                lobe1 = np.exp(-(((nx - 0.50) / 0.34) ** 2 + ((ny - 0.48) / 0.52) ** 2))
                lobe2 = 0.75 * np.exp(-(((nx - 0.18) / 0.26) ** 2 + ((ny - 0.25) / 0.44) ** 2))
                lobe3 = 0.70 * np.exp(-(((nx - 0.84) / 0.24) ** 2 + ((ny - 0.72) / 0.48) ** 2))

            field = np.clip(lobe1 + lobe2 * 0.85 + lobe3 * 0.75, 0.0, 1.35)
            intensity = np.clip(field / 1.35, 0.0, 1.0)
            arr = np.zeros((h, w, 4), dtype=np.uint8)
            for ci in range(3):
                col = c_edge[ci] * (1.0 - intensity) + c_core[ci] * intensity
                arr[:, :, ci] = np.clip(col, 0, 255).astype(np.uint8)
            arr[:, :, 3] = np.clip((intensity ** 1.15) * 235.0, 0, 255).astype(np.uint8)
            Image.fromarray(arr, mode="RGBA").resize((1920, 1080), Image.Resampling.BICUBIC).save(lpath, format="PNG")
            print(f"[textures] Generated {fname}")

    # 6. 35mm fine film grain + soft optical corner vignette overlay (1920x1080 RGBA)
    grain_path = tex_out / "film_grain_overlay.png"
    if not grain_path.is_file():
        w, h = 1920, 1080
        rng = np.random.default_rng(35)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        dx = (xx - w * 0.5) / (w * 0.5)
        dy = (yy - h * 0.5) / (h * 0.5)
        r2 = dx * dx + dy * dy
        vignette_a = np.clip((r2 - 0.58) * 95.0, 0.0, 82.0)

        speckle = rng.normal(0.0, 1.0, size=(h, w)).astype(np.float32)
        arr = np.zeros((h, w, 4), dtype=np.uint8)
        grain_luma = np.where(speckle > 0.0, 230.0, 12.0) * np.where(vignette_a > 24.0, 0.35, 1.0)
        arr[:, :, 0] = grain_luma.astype(np.uint8)
        arr[:, :, 1] = grain_luma.astype(np.uint8)
        arr[:, :, 2] = grain_luma.astype(np.uint8)
        grain_a = np.clip(np.abs(speckle) * 7.5, 0.0, 16.0)
        arr[:, :, 3] = np.clip(np.maximum(grain_a, vignette_a), 0, 110).astype(np.uint8)
        Image.fromarray(arr, mode="RGBA").save(grain_path, format="PNG")
        print("[textures] Generated film_grain_overlay.png")


def _chunk_turn_words(words_raw: list[str]) -> list[list[str]]:
    """Break a turn into punchy 2-5 word cinema caption phrases honoring natural punctuation."""
    total = len(words_raw)
    if total <= 5:
        return [words_raw]

    phrases: list[list[str]] = []
    cur: list[str] = []
    for idx, w in enumerate(words_raw):
        cur.append(w)
        remaining = total - (idx + 1)
        clean = w.replace("*", "")
        ends_strong = clean.endswith((".", "!", "?", "—"))
        ends_comma = clean.endswith(",") and len(cur) >= 3
        if (len(cur) >= 4 or (len(cur) >= 2 and (ends_strong or ends_comma))) and remaining >= 2:
            phrases.append(cur)
            cur = []
    if cur:
        if phrases and len(cur) == 1 and len(phrases[-1]) <= 4:
            phrases[-1].extend(cur)
        else:
            phrases.append(cur)
    return phrases


def _split_words_into_captions(
    turns: list[dict[str, Any]],
    align_turns: list[dict[str, Any]],
    fallback_dur: float,
) -> list[dict[str, Any]]:
    """Expand aligned speech turn ranges into crisp 2-5 word phrase-indexed Caption entries."""
    captions: list[dict[str, Any]] = []
    n_turns = len(turns)
    global_phrase_idx = 0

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

        phrases = _chunk_turn_words(words_raw)
        flat_words = [w for ph in phrases for w in ph]
        span_ms = max(250.0, (end_s - start_s) * 1000.0)
        weights = [max(1.5, float(len(re.sub(r"[^A-Za-z0-9]", "", w)))) for w in flat_words]
        total_w = sum(weights)

        cur_ms = start_s * 1000.0
        w_global = 0
        for p_local_idx, ph_words in enumerate(phrases):
            for wi, w_raw in enumerate(ph_words):
                wt = weights[w_global]
                w_global += 1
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
                        "phraseIndex": global_phrase_idx,
                        "phraseLocalIndex": p_local_idx,
                        "startMs": w_start,
                        "endMs": max(w_start + 60, w_end),
                        "timestampMs": w_start + int(word_ms * 0.4),
                        "confidence": 1.0,
                        "pageBreakAfter": wi == len(ph_words) - 1,
                        "toast": turn.get("toast"),
                    }
                )
                cur_ms += word_ms
            global_phrase_idx += 1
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
    _prepare_textures()
    tts_durs = _prepare_tts()
    _prepare_sfx()
    prepare_music_and_foley(PUBLIC_DIR)
    dialogue = _load_turn_alignments(clips_meta)

    fps = 30

    def beat_ceil(min_sec: float, frames_per_beat: int = 15) -> int:
        beats = math.ceil((min_sec * fps) / frames_per_beat)
        return max(4, beats) * frames_per_beat

    # Unpredictable chapter-paced cinema durations & varied transitions
    acts_16x9 = {
        "act1": 180,
        "act2": 375,
        "act2DossierEnd": 114,
        "act2SilenceEnd": 124,
        "act3": 315,
        "act4": 375,
        "act5": 195,
        "act6Hook": 135,
        "act6": 135 + beat_ceil(clips_meta["s09"]["duration_sec"] + 0.35),
        "act7": 195,
    }
    trans_16x9 = {"t12": 12, "t23": 0, "t34": 14, "t45": 10, "t56": 0, "t67": 16}

    acts_short = {
        "act1": 180,
        "act2": 210,
        "act2DossierEnd": 106,
        "act2SilenceEnd": 116,
        "act3": 315,
        "act4": 360,
        "act6Hook": 60,
        "act6": 60 + beat_ceil(9.6),
        "act7": 180,
    }
    trans_short = {"t12": 12, "t23": 0, "t34": 14, "t46": 0, "t67": 16}

    timeline = {
        "fps": fps,
        "ttsDurations": tts_durs,
        "clips": clips_meta,
        "dialogue": dialogue,
        "acts16x9": acts_16x9,
        "transitions16x9": trans_16x9,
        "actsShort": acts_short,
        "transitionsShort": trans_short,
    }

    TIMELINE_OUT.parent.mkdir(parents=True, exist_ok=True)
    TIMELINE_OUT.write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")

    total_16x9 = (
        acts_16x9["act1"]
        + acts_16x9["act2"]
        + acts_16x9["act3"]
        + acts_16x9["act4"]
        + acts_16x9["act5"]
        + acts_16x9["act6"]
        + acts_16x9["act7"]
        - sum(trans_16x9.values())
    )
    total_short = (
        acts_short["act1"]
        + acts_short["act2"]
        + acts_short["act3"]
        + acts_short["act4"]
        + acts_short["act6"]
        + acts_short["act7"]
        - sum(trans_short.values())
    )
    print(f"[timeline] Wrote {TIMELINE_OUT}")
    print(f"[timeline] 16:9 total={total_16x9} frames ({total_16x9 / fps:.2f}s @ {fps}fps)")
    print(f"[timeline] 9:16 Short total={total_short} frames ({total_short / fps:.2f}s @ {fps}fps)")
    return TIMELINE_OUT


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare Creator Studio cutouts, acoustic score, textures, SFX, and timeline metadata.")
    parser.add_argument("--force-cutouts", action="store_true", help="Re-run rembg human segmentation cutouts")
    args = parser.parse_args()
    prepare_all(force_cutouts=args.force_cutouts)


if __name__ == "__main__":
    main()
