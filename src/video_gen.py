"""Video Generation using Vertex AI Veo 3.1 models (4K, Extend, Keyframes, References).

Examples:
    # Standard text-to-video
    python -m src.video_gen "A golden retriever running through autumn leaves" --out outputs/dog.mp4

    # First-to-last frame keyframe transition
    python -m src.video_gen "Smooth camera orbit" --image start.png --last-frame end.png --duration 6

    # Native 4K generation (requires veo-3.1-generate-001 at duration=8)
    python -m src.video_gen "Cinematic aerial over mist-covered temple" \
      --model veo-3.1-generate-001 --duration 8 --resolution 4k --out outputs/temple_4k.mp4

    # Video extension (+7s on a 720p Veo clip)
    python -m src.video_gen "Continue gliding smoothly past the lanterns" \
      --extend-video outputs/base_720p.mp4 --duration 7 --resolution 720p --out outputs/extended.mp4

    # Multi-reference asset/style generation
    python -m src.video_gen "The hero walks through a futuristic corridor" \
      --ref char_front.png --ref robe.png --duration 8 --out outputs/hero.mp4
"""

from __future__ import annotations

import argparse
import mimetypes
import time
from pathlib import Path

from google.genai import types

from src.client import download_media_uri, get_client

# veo-3.1-lite-generate-001 and veo-3.1-fast-generate-001 are much more economical
# than veo-3.1-generate-001 when working within a $40 credit budget.
DEFAULT_VIDEO_MODEL = "veo-3.1-fast-generate-001"
VALID_VEO_RESOLUTIONS = ("720p", "1080p", "4k")


def _load_types_image(path: str | Path) -> types.Image:
    img_file = Path(path)
    if not img_file.is_file():
        raise FileNotFoundError(f"Image file not found: {img_file}")
    mime_type, _ = mimetypes.guess_type(str(img_file))
    return types.Image(
        image_bytes=img_file.read_bytes(),
        mime_type=mime_type or "image/png",
    )


def _load_types_video(path_or_uri: str | Path) -> types.Video:
    raw = str(path_or_uri).strip()
    if raw.startswith("gs://"):
        return types.Video(uri=raw, mime_type="video/mp4")
    vid_file = Path(raw)
    if not vid_file.is_file():
        raise FileNotFoundError(f"Input video not found: {vid_file}")
    mime_type, _ = mimetypes.guess_type(str(vid_file))
    return types.Video(
        video_bytes=vid_file.read_bytes(),
        mime_type=mime_type or "video/mp4",
    )


def generate_video(
    prompt: str | None = None,
    output_path: str | Path = "outputs/video.mp4",
    *,
    model: str = DEFAULT_VIDEO_MODEL,
    image_path: str | Path | None = None,
    last_frame_path: str | Path | None = None,
    extend_video_path: str | Path | None = None,
    reference_images: list[str | Path] | None = None,
    style_image_path: str | Path | None = None,
    aspect_ratio: str = "16:9",
    duration_seconds: int = 4,
    resolution: str | None = None,
    generate_audio: bool = True,
    seed: int | None = None,
    negative_prompt: str | None = None,
    output_gcs_uri: str | None = None,
    location: str = "us-central1",
    poll_interval: int = 10,
) -> list[str]:
    """Generate or extend a video with Veo 3.1 and save local MP4 files."""
    if resolution is not None and resolution not in VALID_VEO_RESOLUTIONS:
        raise ValueError(
            f"Unsupported Veo resolution {resolution!r}; expected one of {VALID_VEO_RESOLUTIONS}."
        )

    if resolution == "4k" and ("lite" in model or "fast" in model):
        raise ValueError(
            f"Model {model!r} does not support 4k output. "
            "Use --model veo-3.1-generate-001 --duration 8 (or `python -m src.omni_video --resolution 4k`)."
        )

    if last_frame_path and not image_path:
        raise ValueError("--last-frame requires a starting frame via --image.")

    has_refs = bool(reference_images or style_image_path)
    if extend_video_path:
        if image_path or last_frame_path or has_refs:
            raise ValueError(
                "--extend-video is mutually exclusive with --image, --last-frame, --ref, and --style-image."
            )
        if resolution in ("1080p", "4k"):
            raise ValueError(
                "Veo 3.1 video extension supports 720p clips only (cannot combine --extend-video with 1080p or 4k)."
            )

    if has_refs and (image_path or last_frame_path or extend_video_path):
        raise ValueError(
            "--ref and --style-image are mutually exclusive with --image, --last-frame, and --extend-video."
        )

    ref_assets = list(reference_images or [])
    if len(ref_assets) > 3:
        raise ValueError(f"Veo supports at most 3 asset reference images, got {len(ref_assets)}.")

    if not prompt and not image_path and not extend_video_path:
        raise ValueError("Provide a text prompt, --image, or --extend-video.")

    client = get_client(location=location)

    input_image = _load_types_image(image_path) if image_path else None
    last_frame_img = _load_types_image(last_frame_path) if last_frame_path else None
    input_video = _load_types_video(extend_video_path) if extend_video_path else None

    ref_objs: list[types.VideoGenerationReferenceImage] = []
    for ref in ref_assets:
        ref_objs.append(
            types.VideoGenerationReferenceImage(
                image=_load_types_image(ref),
                reference_type=types.VideoGenerationReferenceType.ASSET,
            )
        )
    if style_image_path:
        ref_objs.append(
            types.VideoGenerationReferenceImage(
                image=_load_types_image(style_image_path),
                reference_type=types.VideoGenerationReferenceType.STYLE,
            )
        )

    config = types.GenerateVideosConfig(
        aspect_ratio=aspect_ratio,
        duration_seconds=duration_seconds,
        resolution=resolution,
        generate_audio=generate_audio,
        output_gcs_uri=output_gcs_uri,
        last_frame=last_frame_img,
        reference_images=ref_objs or None,
        seed=seed,
        negative_prompt=negative_prompt,
        number_of_videos=1,
    )

    operation = client.models.generate_videos(
        model=model,
        source=types.GenerateVideosSource(
            prompt=prompt,
            image=input_image,
            video=input_video,
        ),
        config=config,
    )
    print(f"Started video generation operation: {operation.name}")

    while not operation.done:
        time.sleep(poll_interval)
        operation = client.operations.get(operation)
        print("Waiting for video generation to complete...")

    if operation.error:
        raise RuntimeError(f"Video generation failed: {operation.error}")

    result = operation.result or operation.response
    generated = getattr(result, "generated_videos", None) or []
    if not generated:
        raise RuntimeError(f"No videos returned. Operation result: {result}")

    outputs: list[str] = []
    out_base = Path(output_path)
    out_base.parent.mkdir(parents=True, exist_ok=True)

    for idx, item in enumerate(generated):
        vid = item.video
        if not vid:
            continue
        target = out_base if idx == 0 else out_base.with_stem(f"{out_base.stem}_{idx + 1}")
        if vid.video_bytes:
            target.write_bytes(vid.video_bytes)
            outputs.append(str(target))
        elif vid.uri:
            print(f"Downloading Veo video from {vid.uri} -> {target}")
            vid_bytes = download_media_uri(vid.uri, client=client, timeout=600)
            target.write_bytes(vid_bytes)
            outputs.append(str(target))

    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Vertex AI Video Generation, Extension, Keyframes & 4K (Veo 3.1)"
    )
    parser.add_argument("prompt", nargs="?", default=None, help="Text prompt describing the video")
    parser.add_argument("--out", default="outputs/video.mp4", help="Output MP4 file path")
    parser.add_argument(
        "--model",
        default=DEFAULT_VIDEO_MODEL,
        help="Veo model ID (veo-3.1-lite-generate-001, veo-3.1-fast-generate-001, veo-3.1-generate-001)",
    )
    parser.add_argument("--image", default=None, help="Starting frame image path for image-to-video")
    parser.add_argument("--last-frame", default=None, help="Ending frame image path (requires --image)")
    parser.add_argument(
        "--extend-video",
        default=None,
        help="Existing 720p Veo MP4 path or gs:// URI to extend",
    )
    parser.add_argument(
        "--ref",
        action="append",
        dest="refs",
        default=[],
        help="Asset reference image path (repeatable up to 3)",
    )
    parser.add_argument("--style-image", default=None, help="Optional style reference image path")
    parser.add_argument("--aspect-ratio", default="16:9", choices=["16:9", "9:16"], help="Video aspect ratio")
    parser.add_argument("--duration", type=int, default=4, choices=[4, 6, 7, 8], help="Video length in seconds")
    parser.add_argument(
        "--resolution",
        default=None,
        choices=VALID_VEO_RESOLUTIONS,
        help="Optional resolution (720p, 1080p, or 4k on veo-3.1-generate-001)",
    )
    parser.add_argument("--no-audio", action="store_true", help="Disable native audio generation")
    parser.add_argument("--seed", type=int, default=None, help="Optional RNG seed")
    parser.add_argument("--negative-prompt", default=None, help="Elements to exclude from video")
    parser.add_argument("--output-gcs-uri", default=None, help="Optional gs://bucket/prefix/ output directory")
    parser.add_argument("--location", default="us-central1", help="Vertex AI location (default: us-central1)")
    args = parser.parse_args()

    results = generate_video(
        args.prompt,
        args.out,
        model=args.model,
        image_path=args.image,
        last_frame_path=args.last_frame,
        extend_video_path=args.extend_video,
        reference_images=args.refs or None,
        style_image_path=args.style_image,
        aspect_ratio=args.aspect_ratio,
        duration_seconds=args.duration,
        resolution=args.resolution,
        generate_audio=not args.no_audio,
        seed=args.seed,
        negative_prompt=args.negative_prompt,
        output_gcs_uri=args.output_gcs_uri,
        location=args.location,
    )
    for r in results:
        print(f"Video output: {r}")


if __name__ == "__main__":
    main()
