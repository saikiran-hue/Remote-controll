"""Speech-to-Text (STT) using Vertex AI Gemini Transcribe and Gemini audio models.

Examples:
    python -m src.stt outputs/speech.wav
    python -m src.stt recording.mp3 --diarization --word-timestamps
    python -m src.stt gs://my-bucket/audio.wav --language en-US
"""

from __future__ import annotations

import argparse
import json
import mimetypes
from pathlib import Path

from google.genai import types

from src.client import get_client

DEFAULT_STT_MODEL = "gemini-3.5-transcribe"


def _guess_mime_type(path_or_uri: str) -> str:
    ext = Path(path_or_uri).suffix.lower()
    overrides = {
        ".wav": "audio/wav",
        ".mp3": "audio/mp3",
        ".flac": "audio/flac",
        ".ogg": "audio/ogg",
        ".m4a": "audio/mp4",
        ".aac": "audio/aac",
        ".webm": "audio/webm",
    }
    if ext in overrides:
        return overrides[ext]
    guessed, _ = mimetypes.guess_type(path_or_uri)
    return guessed or "audio/wav"


def transcribe_audio(
    audio_source: str | Path,
    *,
    model: str = DEFAULT_STT_MODEL,
    language_codes: list[str] | None = None,
    diarization: bool = False,
    word_timestamps: bool = False,
    custom_vocabulary: list[str] | None = None,
    location: str = "global",
    return_raw_parts: bool = False,
) -> str | dict:
    """Transcribe a local audio file or Cloud Storage URI (gs://...)."""
    client = get_client(location=location)
    src_str = str(audio_source)
    mime_type = _guess_mime_type(src_str)

    if src_str.startswith("gs://"):
        audio_part = types.Part.from_uri(file_uri=src_str, mime_type=mime_type)
    else:
        audio_path = Path(src_str)
        if not audio_path.is_file():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        audio_part = types.Part.from_bytes(data=audio_path.read_bytes(), mime_type=mime_type)

    if "transcribe" in model:
        transcription_cfg = types.AudioTranscriptionConfig(
            language_codes=language_codes or None,
            diarization=diarization or None,
            word_timestamp=word_timestamps or None,
            custom_vocabulary=custom_vocabulary or None,
        )
        config = types.GenerateContentConfig(audio_transcription_config=transcription_cfg)
        contents: list = [audio_part]
    else:
        # General multimodal Gemini model fallback (e.g. gemini-3.8-flash)
        config = types.GenerateContentConfig()
        contents = [
            "Transcribe this audio accurately. Return only the transcript.",
            audio_part,
        ]

    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=config,
    )

    text_chunks: list[str] = []
    structured: list[dict] = []
    for candidate in response.candidates or []:
        for part in (candidate.content.parts if candidate.content else []):
            if part.text:
                text_chunks.append(part.text)
            if getattr(part, "audio_transcription", None) is not None:
                structured.append(part.audio_transcription.model_dump(exclude_none=True))

    transcript = "".join(text_chunks).strip()
    if return_raw_parts:
        return {"text": transcript, "audio_transcription": structured}
    return transcript


def main() -> None:
    parser = argparse.ArgumentParser(description="Vertex AI Speech-to-Text (Gemini Transcribe)")
    parser.add_argument("audio", help="Local audio file path or gs:// URI")
    parser.add_argument(
        "--model",
        default=DEFAULT_STT_MODEL,
        help="STT model ID (e.g. gemini-3.5-transcribe, gemini-3.8-flash)",
    )
    parser.add_argument(
        "--language",
        action="append",
        dest="languages",
        help="BCP-47 language code (repeatable, e.g. --language en-US --language hi-IN)",
    )
    parser.add_argument("--diarization", action="store_true", help="Enable speaker diarization")
    parser.add_argument("--word-timestamps", action="store_true", help="Include word-level timestamps")
    parser.add_argument(
        "--vocab",
        action="append",
        dest="vocab",
        help="Custom vocabulary term to bias recognition (repeatable)",
    )
    parser.add_argument("--json", action="store_true", dest="as_json", help="Print structured JSON transcription")
    parser.add_argument("--location", default="global", help="Vertex AI location (default: global)")
    args = parser.parse_args()

    result = transcribe_audio(
        args.audio,
        model=args.model,
        language_codes=args.languages,
        diarization=args.diarization,
        word_timestamps=args.word_timestamps,
        custom_vocabulary=args.vocab,
        location=args.location,
        return_raw_parts=args.as_json,
    )
    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        print(result)


if __name__ == "__main__":
    main()
