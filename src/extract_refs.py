"""Extract clean, HUD-free character & booth reference plates for video generation."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path
from typing import Any, Optional

from PIL import Image, ImageOps

DEFAULT_SHOTS = {
    "pandit_full": (35.0, (36, 32, 588, 104)),
    "pandit_closeup": (43.9, (36, 32, 588, 104)),
    "rahul_pandit": (75.0, (36, 32, 804, 104)),
}

PILL_PATCH_BOX = (36, 32, 804, 104)


def _patch_top_left_pill(image_path: Path, box: tuple[int, int, int, int] = PILL_PATCH_BOX) -> None:
    """Seamlessly remove a top-left HUD pill using vertical column interpolation."""
    im = Image.open(image_path).convert("RGB")
    px = im.load()
    x0, y0, x1, y1 = box
    width, height = im.size
    x0, y0 = max(0, x0), max(2, y0)
    x1, y1 = min(width - 1, x1), min(height - 3, y1)

    for x in range(x0, x1 + 1):
        # Average 3 clean pixels just above and just below the pill per column
        top_samples = [px[x, max(0, y0 - offset)] for offset in (1, 2, 3)]
        bot_samples = [px[x, min(height - 1, y1 + offset)] for offset in (1, 2, 3)]
        top_rgb = tuple(sum(s[c] for s in top_samples) / 3.0 for c in range(3))
        bot_rgb = tuple(sum(s[c] for s in bot_samples) / 3.0 for c in range(3))

        span = float(max(1, y1 - y0))
        for y in range(y0, y1 + 1):
            t = (y - y0) / span
            rgb = tuple(int(round(top_rgb[c] * (1.0 - t) + bot_rgb[c] * t)) for c in range(3))
            px[x, y] = rgb

    im.save(image_path, format="PNG")


def _extract_frame(source_video: Path, timestamp: float, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-ss",
        f"{timestamp:.3f}",
        "-i",
        str(source_video),
        "-frames:v",
        "1",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)


def prepare_reference_plates(
    source_video: Optional[Path],
    out_dir: Path,
    *,
    force: bool = False,
) -> dict[str, Path]:
    """Ensure clean 1080p reference PNGs exist in ``out_dir``.

    Extracts and cleans frames from ``source_video`` when available; otherwise
    generates synthetic reference plates via Gemini Image (``gemini-3.1-flash-lite-image``).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    plates: dict[str, Path] = {
        name: out_dir / f"{name}.png" for name in DEFAULT_SHOTS
    }

    if not force and all(p.is_file() and p.stat().st_size > 10_000 for p in plates.values()):
        return plates

    if source_video and Path(source_video).is_file():
        for name, (ts, patch_box) in DEFAULT_SHOTS.items():
            target = plates[name]
            _extract_frame(Path(source_video), ts, target)
            _patch_top_left_pill(target, patch_box)
        return plates

    # Fallback when no reference video is supplied: generate clean plates with Gemini Image
    from src.image_gen import generate_image

    fallback_prompts = {
        "pandit_full": (
            "Wide studio photograph of a calm middle-aged South Indian Hindu priest standing "
            "inside a sleek matte white vertical glass HoloSpectra life-size display booth in a "
            "minimalist white cyclorama studio, wearing traditional white dhoti with gold border, "
            "rudraksha mala beads, vibhuti forehead markings, hands folded in Namaste, soft even lighting."
        ),
        "pandit_closeup": (
            "Medium close-up studio photograph of the same kind middle-aged Hindu priest inside "
            "the white vertical HoloSpectra display frame, warm gentle smile, vibhuti and tilak on "
            "forehead, rudraksha beads, white angavastram over left shoulder, clean studio lighting."
        ),
        "rahul_pandit": (
            "Wide two-shot in a bright minimalist white cyclorama studio: a young Indian man in a "
            "light blue button-down shirt, dark grey trousers, and office lanyard stands on the left "
            "in profile looking right toward a sleek matte white life-size HoloSpectra display booth "
            "on the right where the Hindu priest smiles warmly back at him."
        ),
    }
    for name, prompt in fallback_prompts.items():
        generate_image(
            prompt,
            plates[name],
            model="gemini-3.1-flash-lite-image",
            aspect_ratio="16:9",
        )
    return plates


def prepare_storyboard_plates(
    plate_specs: list[dict[str, Any]],
    out_dir: Path,
    *,
    cost_log: list[dict[str, Any]] | None = None,
    force: bool = False,
) -> dict[str, Path]:
    """Generate dependency-ordered, 1920x1080 reference plates for a custom storyboard."""
    from src.image_gen import generate_image

    out_dir.mkdir(parents=True, exist_ok=True)
    plates: dict[str, Path] = {}

    for spec in plate_specs:
        plate_id = spec["id"]
        target = out_dir / f"{plate_id}.png"
        plates[plate_id] = target

        preferred_model = spec.get("model", "gemini-3-pro-image")
        cached = (not force) and target.is_file() and target.stat().st_size > 10_000
        if cached:
            if cost_log is not None:
                cost_log.append(
                    {
                        "type": "image",
                        "id": plate_id,
                        "model": preferred_model,
                        "cached": True,
                        "est_usd": 0.0,
                    }
                )
            continue

        ref_paths = [plates[r] for r in spec.get("refs", [])]
        candidates = list(
            dict.fromkeys(
                [preferred_model, "gemini-nano-banana-3", "gemini-3.1-flash-image"]
            )
        )

        last_exc: Exception | None = None
        used_model = preferred_model
        for cand in candidates:
            try:
                print(f"Generating plate {plate_id!r} with {cand} (refs={len(ref_paths)})...")
                generate_image(
                    spec["prompt"],
                    target,
                    model=cand,
                    reference_images=ref_paths or None,
                    aspect_ratio="16:9",
                    location="global",
                )
                used_model = cand
                last_exc = None
                break
            except Exception as exc:
                last_exc = exc
                print(f"Plate {plate_id!r} candidate {cand} failed ({exc}); trying fallback...")

        if last_exc is not None:
            raise last_exc

        with Image.open(target) as im:
            normalized = ImageOps.fit(
                im.convert("RGB"),
                (1920, 1080),
                method=Image.Resampling.LANCZOS,
            )
            normalized.save(target, format="PNG")

        if cost_log is not None:
            cost_log.append(
                {
                    "type": "image",
                    "id": plate_id,
                    "model": used_model,
                    "cached": False,
                    "est_usd": 0.04,
                }
            )

    return plates


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract clean reference plates from source video")
    parser.add_argument("--source-video", type=Path, default=None, help="Path to source MP4")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("outputs/holospectra_build/refs"),
        help="Output directory for clean PNG plates",
    )
    parser.add_argument("--force", action="store_true", help="Regenerate plates even if present")
    args = parser.parse_args()

    plates = prepare_reference_plates(args.source_video, args.out_dir, force=args.force)
    for k, v in plates.items():
        print(f"{k}: {v} ({v.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
