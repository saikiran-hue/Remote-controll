"""Image Generation using Vertex AI Gemini Image and Imagen models.

Examples:
    python -m src.image_gen "A serene mountain sunrise in watercolor style" --out outputs/sunrise.png
    python -m src.image_gen "Product photo of a matte black smart remote" --model imagen-4.0-generate-001 --aspect-ratio 16:9
"""

from __future__ import annotations

import argparse
import mimetypes
from io import BytesIO
from pathlib import Path
from typing import Any

from google.genai import types
from PIL import Image

from src.client import get_client

DEFAULT_IMAGE_MODEL = "gemini-3.1-flash-image"


def generate_image(
    prompt: str,
    output_path: str | Path = "outputs/image.png",
    *,
    model: str = DEFAULT_IMAGE_MODEL,
    reference_images: list[str | Path] | None = None,
    aspect_ratio: str = "1:1",
    num_images: int = 1,
    location: str | None = None,
) -> list[Path]:
    """Generate one or more images and save them locally."""
    out_base = Path(output_path)
    out_base.parent.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    if model.startswith("imagen"):
        client = get_client(location=location or "us-central1")
        response = client.models.generate_images(
            model=model,
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=num_images,
                aspect_ratio=aspect_ratio,
                output_mime_type="image/png",
            ),
        )
        for idx, gen_img in enumerate(response.generated_images or []):
            if not gen_img.image or not gen_img.image.image_bytes:
                continue
            target = out_base if idx == 0 else out_base.with_stem(f"{out_base.stem}_{idx + 1}")
            img = Image.open(BytesIO(gen_img.image.image_bytes))
            img.save(target)
            saved.append(target)
    else:
        client = get_client(location=location or "global")
        contents: Any = prompt
        if reference_images:
            parts: list[Any] = []
            for ref in reference_images:
                ref_path = Path(ref)
                if not ref_path.is_file():
                    raise FileNotFoundError(f"Reference image not found: {ref_path}")
                mime, _ = mimetypes.guess_type(str(ref_path))
                parts.append(
                    types.Part.from_bytes(
                        data=ref_path.read_bytes(),
                        mime_type=mime or "image/png",
                    )
                )
            parts.append(prompt)
            contents = parts

        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
                image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
            ),
        )
        idx = 0
        for candidate in response.candidates or []:
            for part in (candidate.content.parts if candidate.content else []):
                if part.inline_data and part.inline_data.data:
                    target = out_base if idx == 0 else out_base.with_stem(f"{out_base.stem}_{idx + 1}")
                    img = Image.open(BytesIO(part.inline_data.data))
                    img.save(target)
                    saved.append(target)
                    idx += 1

    if not saved:
        raise RuntimeError(f"No images returned by {model}.")
    return saved


def main() -> None:
    parser = argparse.ArgumentParser(description="Vertex AI Image Generation (Gemini Image & Imagen)")
    parser.add_argument("prompt", help="Text prompt describing the image")
    parser.add_argument("--out", default="outputs/image.png", help="Output image file path")
    parser.add_argument(
        "--model",
        default=DEFAULT_IMAGE_MODEL,
        help="Image model ID (e.g. gemini-3.1-flash-lite-image, gemini-3.1-flash-image, gemini-nano-banana-3, gemini-3-pro-image)",
    )
    parser.add_argument(
        "--ref",
        action="append",
        dest="refs",
        default=[],
        help="Optional reference image path for identity/style consistency (repeatable)",
    )
    parser.add_argument("--aspect-ratio", default="1:1", help="Aspect ratio (e.g. 1:1, 16:9, 9:16, 4:3)")
    parser.add_argument("--count", type=int, default=1, help="Number of images (Imagen models)")
    parser.add_argument("--location", default=None, help="Vertex AI location (default: global for Gemini, us-central1 for Imagen)")
    args = parser.parse_args()

    paths = generate_image(
        args.prompt,
        args.out,
        model=args.model,
        reference_images=args.refs or None,
        aspect_ratio=args.aspect_ratio,
        num_images=args.count,
        location=args.location,
    )
    for p in paths:
        print(f"Saved image to {p} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
