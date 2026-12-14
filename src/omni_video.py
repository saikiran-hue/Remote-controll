"""Video generation, editing, extension, keyframe interpolation & 4K upscaling via Gemini Omni 1.2 Flash.

Examples:
    # 1. Base 8s 720p clip with character reference (saves <out>.meta.json with interaction_id)
    python -m src.omni_video "Panditji smiles warmly and says Namaskaram! Welcome." \
      --ref outputs/holospectra_build/refs/pandit_closeup.png \
      --duration 8 --resolution 720p --out outputs/base.mp4

    # 2. Multi-turn Scene Extend (+10s per turn up to 30-40s total)
    python -m src.omni_video "Extend this video: Panditji joins his palms in Namaste." \
      --extend --from-meta outputs/base.mp4.meta.json --duration 10 --out outputs/extended.mp4

    # 3. Conversational Edit (turn-by-turn or uploaded video)
    python -m src.omni_video "Add warm golden diya bokeh in the background. Keep everything else the same." \
      --edit --from-meta outputs/base.mp4.meta.json --out outputs/edited.mp4

    # 4. First-and-last-frame interpolation (3s-10s)
    python -m src.omni_video "Smooth slow orbit from morning mist to evening lamps" \
      --first-frame start.png --last-frame end.png --duration 8 --out outputs/interp.mp4

    # 5. Standalone 4K (3840x2160) upscale from a 360p/720p draft
    python -m src.omni_video --upscale --video outputs/base.mp4 --resolution 4k --out outputs/base_4k.mp4
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from src.client import download_media_uri, get_client

DEFAULT_OMNI_MODEL = "gemini-omni-1.2-flash"
VALID_RESOLUTIONS = ("360p", "720p", "1080p", "4k")
VALID_TASKS = ("text_to_video", "image_to_video", "reference_to_video", "edit", "extend", "upscale")


def _guess_image_mime(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    return mime or "image/png"


def _guess_video_mime(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    return mime or "video/mp4"


def _encode_image_part(path: str | Path) -> dict[str, str]:
    img_path = Path(path)
    if not img_path.is_file():
        raise FileNotFoundError(f"Image file not found: {img_path}")
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return {
        "type": "image",
        "data": b64,
        "mime_type": _guess_image_mime(img_path),
    }


def _strip_audio_to_temp(src_path: Path, tmp_dir: Path) -> Path:
    stripped = tmp_dir / f"{src_path.stem}_noaudio.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(src_path), "-c:v", "copy", "-an", str(stripped)],
        check=True,
    )
    return stripped


def _encode_video_part(path: str | Path, *, strip_audio: bool = False) -> dict[str, str]:
    vid_path = Path(path)
    if not vid_path.is_file():
        raise FileNotFoundError(f"Video file not found: {vid_path}")
    if strip_audio:
        with tempfile.TemporaryDirectory(prefix="omni_strip_") as tmp:
            stripped = _strip_audio_to_temp(vid_path, Path(tmp))
            raw = stripped.read_bytes()
            mime = "video/mp4"
    else:
        raw = vid_path.read_bytes()
        mime = _guess_video_mime(vid_path)
    b64 = base64.b64encode(raw).decode("ascii")
    return {
        "type": "video",
        "data": b64,
        "mime_type": mime,
    }


def _extract_or_download_video(interaction: Any, client: Any = None) -> tuple[bytes | None, str | None]:
    """Extract inline MP4 bytes or download remote URI bytes from an Interaction object."""
    candidates: list[Any] = []
    output_video = getattr(interaction, "output_video", None)
    if output_video is not None:
        candidates.append(output_video)

    for step in reversed(getattr(interaction, "steps", None) or []):
        if getattr(step, "type", None) != "model_output":
            continue
        for content in reversed(getattr(step, "content", None) or []):
            if getattr(content, "type", None) == "video":
                candidates.append(content)

    # First pass: prefer inline base64 bytes
    for item in candidates:
        raw = getattr(item, "data", None)
        uri = getattr(item, "uri", None) or getattr(item, "name", None)
        if raw:
            data = base64.b64decode(raw) if isinstance(raw, str) else bytes(raw)
            return data, uri

    # Second pass: download from remote URI / Files resource
    for item in candidates:
        uri = getattr(item, "uri", None) or getattr(item, "name", None)
        if uri:
            data = download_media_uri(uri, client=client, timeout=600)
            return data, uri

    return None, None


def _extract_video_bytes(interaction: Any) -> bytes | None:
    """Backward-compatible helper returning inline video bytes from an Interaction object."""
    data, _ = _extract_or_download_video(interaction, client=None)
    return data


def _resolve_meta(from_meta: str | Path) -> tuple[dict[str, Any], Path]:
    candidate = Path(from_meta)
    search_paths = [candidate]
    if candidate.suffix.lower() != ".json":
        search_paths = [Path(f"{candidate}.meta.json"), candidate.with_suffix(".meta.json"), candidate]
    for path in search_paths:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8")), path
    raise FileNotFoundError(f"Metadata file not found for --from-meta {from_meta!r}")


def _build_prompt_with_prefix(
    prompt: str,
    *,
    first_frame: str | Path | None,
    last_frame: str | Path | None,
    extending: bool,
) -> str:
    text = prompt.strip()
    lower = text.lower()
    if last_frame and first_frame:
        if "starting frame" not in lower and "first image" not in lower:
            prefix = "Use the first image as the starting frame and the second image as the final frame."
            text = f"{prefix} {text}".strip() if text else prefix
    elif first_frame:
        if "starting frame" not in lower:
            prefix = "Use the first image as the starting frame."
            text = f"{prefix} {text}".strip() if text else prefix
    elif extending:
        if "extend" not in lower and "scene continues" not in lower and "continue" not in lower:
            text = f"Extend this video: {text}".strip() if text else "Extend this video."
    return text


def generate_omni_video(
    prompt: str = "",
    output_path: str | Path = "outputs/omni_video.mp4",
    *,
    model: str = DEFAULT_OMNI_MODEL,
    reference_images: list[str | Path] | None = None,
    reference_videos: list[str | Path] | None = None,
    first_frame: str | Path | None = None,
    last_frame: str | Path | None = None,
    source_video: str | Path | None = None,
    strip_audio: bool = False,
    previous_interaction_id: str | None = None,
    from_meta: str | Path | None = None,
    task: str | None = None,
    is_extend: bool = False,
    is_edit: bool = False,
    duration_seconds: int | None = 8,
    resolution: str = "720p",
    aspect_ratio: str = "16:9",
    delivery: str = "auto",
    gcs_uri: str | None = None,
    store: bool = True,
    seed: int | None = 42,
    location: str = "global",
    poll_interval: int = 5,
    timeout_seconds: int | None = None,
) -> Path:
    """Generate, extend, edit, interpolate, or upscale a video with Gemini Omni 1.2 Flash."""
    if resolution not in VALID_RESOLUTIONS:
        raise ValueError(f"Unsupported resolution {resolution!r}; expected one of {VALID_RESOLUTIONS}.")
    if delivery not in ("auto", "inline", "uri"):
        raise ValueError(f"Unsupported delivery {delivery!r}; expected 'auto', 'inline', or 'uri'.")
    if task is not None and task not in VALID_TASKS:
        raise ValueError(f"Unsupported task {task!r}; expected one of {VALID_TASKS}.")

    meta_output_path: Path | None = None
    if from_meta is not None:
        meta, meta_path = _resolve_meta(from_meta)
        if not previous_interaction_id:
            previous_interaction_id = meta.get("interaction_id")
        raw_out = meta.get("output_path")
        if raw_out:
            cand = Path(raw_out)
            if not cand.is_file() and (meta_path.parent / cand.name).is_file():
                cand = meta_path.parent / cand.name
            if cand.is_file():
                meta_output_path = cand

    extending = bool(is_extend or task == "extend")
    editing = bool(is_edit or task == "edit")
    upscaling = bool(task == "upscale")
    if sum([extending, editing, upscaling]) > 1:
        raise ValueError("Choose at most one mode among extend, edit, and upscale.")

    if last_frame and not first_frame:
        raise ValueError("--last-frame requires --first-frame.")

    ref_imgs = list(reference_images or [])
    ref_vids = list(reference_videos or [])
    if len(ref_imgs) > 10:
        raise ValueError(f"Gemini Omni supports at most 10 reference images on Vertex AI, got {len(ref_imgs)}.")

    if ref_vids and (extending or editing or upscaling or previous_interaction_id or source_video):
        raise ValueError("Reference videos (--video-ref) are only supported for new video generation.")

    # Duration validation
    dur: int | None
    if upscaling:
        dur = None
    elif editing:
        if duration_seconds is not None and not (3 <= duration_seconds <= 15):
            raise ValueError(f"duration_seconds for edit must be between 3 and 15, got {duration_seconds}")
        dur = duration_seconds
    elif extending:
        if not previous_interaction_id and not source_video:
            raise ValueError("Video extension requires --previous-interaction-id, --from-meta, or --video.")
        dur = 10 if duration_seconds is None else duration_seconds
        if not (3 <= dur <= 10):
            raise ValueError(f"Extension duration_seconds must be between 3 and 10, got {dur}")
    elif first_frame and last_frame:
        dur = 8 if duration_seconds is None else duration_seconds
        if not (3 <= dur <= 10):
            raise ValueError(
                f"First-and-last-frame interpolation supports 3 to 10 seconds, got {dur}"
            )
    else:
        dur = 8 if duration_seconds is None else duration_seconds
        if not (3 <= dur <= 15):
            raise ValueError(f"duration_seconds must be between 3 and 15, got {dur}")

    if ref_vids:
        eff_dur = dur or 8
        max_ref_vids = 3 if eff_dur <= 10 else 1
        if len(ref_vids) > max_ref_vids:
            raise ValueError(
                f"At duration={eff_dur}s, at most {max_ref_vids} reference video(s) are allowed, got {len(ref_vids)}."
            )

    if editing:
        if not previous_interaction_id and not source_video:
            raise ValueError("Video editing requires --previous-interaction-id, --from-meta, or --video.")
        if not prompt.strip():
            raise ValueError("Video editing requires a non-empty prompt describing the requested edit.")

    if upscaling:
        if not source_video and not previous_interaction_id and not meta_output_path:
            raise ValueError("Standalone upscaling requires --video, --previous-interaction-id, or --from-meta.")
        if resolution not in ("720p", "1080p", "4k"):
            raise ValueError(f"Upscale target resolution must be '720p', '1080p', or '4k', got {resolution!r}.")

    final_prompt = _build_prompt_with_prefix(
        prompt,
        first_frame=first_frame,
        last_frame=last_frame,
        extending=extending,
    )
    if not upscaling and not final_prompt and not source_video and not previous_interaction_id:
        raise ValueError("A non-empty prompt is required.")

    def _build_media_parts() -> list[dict[str, str]]:
        parts: list[dict[str, str]] = []
        if first_frame:
            parts.append(_encode_image_part(first_frame))
        if last_frame:
            parts.append(_encode_image_part(last_frame))
        if source_video and not (upscaling and previous_interaction_id):
            parts.append(_encode_video_part(source_video, strip_audio=strip_audio))
        for img in ref_imgs:
            parts.append(_encode_image_part(img))
        for vid in ref_vids:
            parts.append(_encode_video_part(vid, strip_audio=False))
        return parts

    def _build_input_for_turn(*, use_video_file: Path | None = None, prompt_text: str | None = None) -> Any:
        if upscaling:
            if use_video_file is not None:
                return [_encode_video_part(use_video_file, strip_audio=False)]
            return []

        parts = _build_media_parts()
        if parts:
            if prompt_text:
                parts.append({"type": "text", "text": prompt_text})
            return parts
        return prompt_text

    # Determine explicit task override carefully (omit video_config.task on extend when refs exist)
    explicit_video_task: str | None
    if upscaling:
        explicit_video_task = "upscale"
    elif task == "extend" and ref_imgs:
        explicit_video_task = None
    else:
        explicit_video_task = task

    resolved_delivery = (
        "uri"
        if (delivery == "auto" and (resolution in ("1080p", "4k") or gcs_uri is not None))
        else ("inline" if delivery == "auto" else delivery)
    )
    resolved_timeout = timeout_seconds or (900 if (resolution == "4k" or upscaling) else 600)

    client = get_client(location=location)

    def _run_interaction(
        *,
        use_prev_id: str | None,
        inp: Any,
        active_delivery: str,
        use_background: bool,
        use_store: bool,
        use_seed: bool,
    ) -> Any:
        resp_fmt: dict[str, Any] = {
            "type": "video",
            "delivery": active_delivery,
            "resolution": resolution,
        }
        if not upscaling:
            resp_fmt["aspect_ratio"] = aspect_ratio
        if dur is not None and not upscaling:
            resp_fmt["duration"] = f"{dur}s"
        if gcs_uri:
            resp_fmt["gcs_uri"] = gcs_uri

        gen_cfg: dict[str, Any] = {}
        if use_seed and seed is not None and not upscaling:
            gen_cfg["seed"] = int(seed)
        if explicit_video_task:
            gen_cfg["video_config"] = {"task": explicit_video_task}

        kwargs: dict[str, Any] = {
            "model": model,
            "input": inp,
            "response_format": resp_fmt,
            "automatic_continuation": False,
        }
        if use_prev_id:
            kwargs["previous_interaction_id"] = use_prev_id
        if gen_cfg:
            kwargs["generation_config"] = gen_cfg
        if use_background:
            kwargs["background"] = True
            kwargs["store"] = use_store
        else:
            kwargs["store"] = use_store
            kwargs["timeout"] = float(resolved_timeout)
        return client.interactions.create(**kwargs)

    def _create_with_fallbacks(
        *,
        use_prev_id: str | None,
        inp: Any,
        preferred_delivery: str,
    ) -> tuple[Any, str]:
        active_delivery = preferred_delivery
        use_bg = bool(store)
        use_store = bool(store)
        use_seed = bool(seed is not None and not upscaling)

        for _attempt in range(5):
            try:
                inter = _run_interaction(
                    use_prev_id=use_prev_id,
                    inp=inp,
                    active_delivery=active_delivery,
                    use_background=use_bg,
                    use_store=use_store,
                    use_seed=use_seed,
                )
                return inter, active_delivery
            except Exception as exc:
                msg = str(exc).lower()
                if active_delivery == "uri" and gcs_uri is None and (
                    "delivery" in msg or "gcs_uri" in msg or "uri" in msg
                ):
                    active_delivery = "inline"
                    continue
                if use_seed and ("seed" in msg or "generation_config" in msg):
                    use_seed = False
                    continue
                if use_bg and ("background" in msg or "store" in msg):
                    use_bg = False
                    continue
                if use_store and "store" in msg:
                    use_store = False
                    continue
                raise

        inter = _run_interaction(
            use_prev_id=use_prev_id,
            inp=inp,
            active_delivery=active_delivery,
            use_background=False,
            use_store=False,
            use_seed=False,
        )
        return inter, active_delivery

    local_upscale_video = Path(source_video) if source_video else meta_output_path

    if upscaling:
        if source_video:
            used_prev_id = None
            initial_input = _build_input_for_turn(use_video_file=Path(source_video))
        elif previous_interaction_id:
            used_prev_id = previous_interaction_id
            initial_input = _build_input_for_turn()
        else:
            assert local_upscale_video is not None
            used_prev_id = None
            initial_input = _build_input_for_turn(use_video_file=local_upscale_video)

        try:
            interaction, active_delivery = _create_with_fallbacks(
                use_prev_id=used_prev_id,
                inp=initial_input,
                preferred_delivery=resolved_delivery,
            )
        except Exception as exc:
            msg = str(exc)
            is_bad_request = (
                getattr(exc, "status_code", None) == 400
                or getattr(exc, "code", None) == 400
                or "400" in msg
                or "invalid" in msg.lower()
                or "bad request" in msg.lower()
            )
            # If Vertex AI rejects previous_interaction_id for upscale, fall back to raw video input (or vice versa)
            if used_prev_id and local_upscale_video and is_bad_request:
                used_prev_id = None
                fallback_inp = _build_input_for_turn(use_video_file=local_upscale_video)
                interaction, active_delivery = _create_with_fallbacks(
                    use_prev_id=None,
                    inp=fallback_inp,
                    preferred_delivery=resolved_delivery,
                )
            elif not used_prev_id and previous_interaction_id and is_bad_request:
                used_prev_id = previous_interaction_id
                fallback_inp = _build_input_for_turn()
                interaction, active_delivery = _create_with_fallbacks(
                    use_prev_id=used_prev_id,
                    inp=fallback_inp,
                    preferred_delivery=resolved_delivery,
                )
            else:
                raise
    else:
        used_prev_id = previous_interaction_id
        initial_input = _build_input_for_turn(prompt_text=final_prompt)
        interaction, active_delivery = _create_with_fallbacks(
            use_prev_id=used_prev_id,
            inp=initial_input,
            preferred_delivery=resolved_delivery,
        )

    deadline = time.monotonic() + resolved_timeout
    terminal_statuses = {"completed", "failed", "cancelled", "incomplete"}
    status = getattr(interaction, "status", None)

    print(
        f"Started Gemini Omni interaction: {getattr(interaction, 'id', '<sync>')} "
        f"(status={status}, task={explicit_video_task or ('extend' if extending else 'edit' if editing else 'auto')}, "
        f"duration={dur if dur is not None else 'preserve'}, res={resolution}, delivery={active_delivery})"
    )

    while status not in terminal_statuses and getattr(interaction, "id", None):
        if time.monotonic() > deadline:
            raise TimeoutError(
                f"Gemini Omni interaction {interaction.id} timed out after {resolved_timeout}s (status={status})"
            )
        time.sleep(poll_interval)
        interaction = client.interactions.get(interaction.id)
        status = getattr(interaction, "status", None)
        print(f"Polling Omni interaction {interaction.id}: status={status}")

    if status and status != "completed":
        errors = getattr(interaction, "errors", None)
        raise RuntimeError(
            f"Gemini Omni interaction failed with status={status!r}, errors={errors}"
        )

    video_bytes, source_uri = _extract_or_download_video(interaction, client=client)
    if not video_bytes:
        raise RuntimeError(
            f"No video bytes returned by {model} (status={status}, errors={getattr(interaction, 'errors', None)})"
        )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(video_bytes)

    interaction_id = getattr(interaction, "id", None)
    meta_path = Path(f"{out}.meta.json")
    meta_payload = {
        "interaction_id": interaction_id,
        "previous_interaction_id": used_prev_id,
        "model": model,
        "task": explicit_video_task or ("extend" if extending else "edit" if editing else "generate"),
        "resolution": resolution,
        "aspect_ratio": aspect_ratio,
        "duration_seconds": dur,
        "delivery": active_delivery,
        "gcs_uri": gcs_uri,
        "source_uri": source_uri,
        "output_path": str(out),
    }
    meta_path.write_text(json.dumps(meta_payload, indent=2), encoding="utf-8")
    print(f"Saved metadata sidecar to {meta_path} (interaction_id={interaction_id})")
    return out


def extend_omni_video(
    prompt: str,
    output_path: str | Path = "outputs/omni_extended.mp4",
    *,
    previous_interaction_id: str | None = None,
    from_meta: str | Path | None = None,
    source_video: str | Path | None = None,
    reference_images: list[str | Path] | None = None,
    duration_seconds: int = 10,
    resolution: str = "720p",
    aspect_ratio: str = "16:9",
    **kwargs: Any,
) -> Path:
    """Extend a prior Gemini Omni interaction or uploaded <=10s clip by 3-10 seconds."""
    return generate_omni_video(
        prompt,
        output_path,
        previous_interaction_id=previous_interaction_id,
        from_meta=from_meta,
        source_video=source_video,
        reference_images=reference_images,
        is_extend=True,
        duration_seconds=duration_seconds,
        resolution=resolution,
        aspect_ratio=aspect_ratio,
        **kwargs,
    )


def edit_omni_video(
    prompt: str,
    output_path: str | Path = "outputs/omni_edited.mp4",
    *,
    previous_interaction_id: str | None = None,
    from_meta: str | Path | None = None,
    source_video: str | Path | None = None,
    strip_audio: bool = False,
    reference_images: list[str | Path] | None = None,
    duration_seconds: int | None = None,
    resolution: str = "720p",
    aspect_ratio: str = "16:9",
    **kwargs: Any,
) -> Path:
    """Edit an existing Gemini Omni interaction or uploaded video clip conversationally."""
    return generate_omni_video(
        prompt,
        output_path,
        previous_interaction_id=previous_interaction_id,
        from_meta=from_meta,
        source_video=source_video,
        strip_audio=strip_audio,
        reference_images=reference_images,
        is_edit=True,
        duration_seconds=duration_seconds,
        resolution=resolution,
        aspect_ratio=aspect_ratio,
        **kwargs,
    )


def upscale_omni_video(
    output_path: str | Path = "outputs/omni_4k.mp4",
    *,
    source_video: str | Path | None = None,
    previous_interaction_id: str | None = None,
    from_meta: str | Path | None = None,
    resolution: str = "4k",
    aspect_ratio: str = "16:9",
    delivery: str = "uri",
    gcs_uri: str | None = None,
    **kwargs: Any,
) -> Path:
    """Standalone upscale of a 360p/720p <=15s clip to 720p, 1080p, or 4K."""
    return generate_omni_video(
        "",
        output_path,
        source_video=source_video,
        previous_interaction_id=previous_interaction_id,
        from_meta=from_meta,
        task="upscale",
        duration_seconds=None,
        resolution=resolution,
        aspect_ratio=aspect_ratio,
        delivery=delivery,
        gcs_uri=gcs_uri,
        seed=None,
        **kwargs,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Vertex AI Video Generation, Extend, Edit & 4K Upscale (Gemini Omni 1.2 Flash)"
    )
    parser.add_argument("prompt", nargs="?", default="", help="Prompt describing visuals, edits, or audio")
    parser.add_argument("--out", default="outputs/omni_video.mp4", help="Output MP4 path")
    parser.add_argument("--model", default=DEFAULT_OMNI_MODEL, help="Omni model ID")
    parser.add_argument(
        "--ref",
        action="append",
        dest="refs",
        default=[],
        help="Optional reference image path (repeatable up to 10 on Vertex AI)",
    )
    parser.add_argument(
        "--video-ref",
        action="append",
        dest="video_refs",
        default=[],
        help="Optional <=3s motion/style reference video path for new R2V generation",
    )
    parser.add_argument("--first-frame", default=None, help="Starting frame image path (3-15s)")
    parser.add_argument("--last-frame", default=None, help="Ending frame image path (requires --first-frame, 3-10s)")
    parser.add_argument("--video", dest="source_video", default=None, help="Input MP4 path for edit/extend/upscale")
    parser.add_argument(
        "--strip-audio",
        action="store_true",
        help="Strip audio from --video before editing so Omni regenerates audio from scratch",
    )
    parser.add_argument(
        "--prev-id",
        "--previous-interaction-id",
        dest="prev_id",
        default=None,
        help="Prior Omni interaction ID for multi-turn edit/extend/upscale",
    )
    parser.add_argument(
        "--from-meta",
        default=None,
        help="Path to a prior .meta.json (or .mp4) sidecar to inherit interaction_id",
    )
    parser.add_argument("--extend", action="store_true", help="Extend the end of a prior clip (+3 to +10s)")
    parser.add_argument("--edit", action="store_true", help="Conversationally edit a prior or uploaded clip")
    parser.add_argument("--upscale", action="store_true", help="Standalone upscale (default --resolution 4k)")
    parser.add_argument("--task", choices=VALID_TASKS, default=None, help="Explicit video_config.task override")
    parser.add_argument(
        "--duration",
        type=int,
        default=None,
        help="Duration in seconds (default: 8 new, 10 extend, preserve on edit/upscale)",
    )
    parser.add_argument(
        "--resolution",
        default=None,
        choices=VALID_RESOLUTIONS,
        help="Output resolution (default: 4k on --upscale, else 720p)",
    )
    parser.add_argument("--aspect-ratio", default="16:9", choices=["16:9", "9:16"], help="Aspect ratio")
    parser.add_argument(
        "--delivery",
        default="auto",
        choices=["auto", "inline", "uri"],
        help="Delivery mode ('auto' picks uri for >=1080p or gcs_uri)",
    )
    parser.add_argument("--gcs-uri", default=None, help="Optional gs://bucket/prefix/ destination")
    parser.add_argument("--no-store", action="store_true", help="Disable server-side interaction storage")
    parser.add_argument("--seed", type=int, default=42, help="Optional reproducibility seed")
    parser.add_argument("--location", default="global", help="Vertex AI location (default: global)")
    parser.add_argument("--timeout", type=int, default=None, help="Timeout in seconds (default: 600, 900 for 4K)")
    args = parser.parse_args()

    resolved_task = "upscale" if args.upscale else args.task
    resolved_resolution = args.resolution or ("4k" if args.upscale or resolved_task == "upscale" else "720p")
    if args.duration is not None:
        resolved_duration: int | None = args.duration
    elif args.upscale or resolved_task == "upscale" or args.edit or resolved_task == "edit":
        resolved_duration = None
    elif args.extend or resolved_task == "extend":
        resolved_duration = 10
    else:
        resolved_duration = 8

    out = generate_omni_video(
        args.prompt,
        args.out,
        model=args.model,
        reference_images=args.refs or None,
        reference_videos=args.video_refs or None,
        first_frame=args.first_frame,
        last_frame=args.last_frame,
        source_video=args.source_video,
        strip_audio=args.strip_audio,
        previous_interaction_id=args.prev_id,
        from_meta=args.from_meta,
        task=resolved_task,
        is_extend=args.extend,
        is_edit=args.edit,
        duration_seconds=resolved_duration,
        resolution=resolved_resolution,
        aspect_ratio=args.aspect_ratio,
        delivery=args.delivery,
        gcs_uri=args.gcs_uri,
        store=not args.no_store,
        seed=None if (args.upscale or resolved_task == "upscale") else args.seed,
        location=args.location,
        timeout_seconds=args.timeout,
    )
    print(f"Saved Omni video to {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
