"""Text-to-Speech (TTS) using Vertex AI Gemini TTS models.

Examples:
    python -m src.tts "Hello from Vertex AI!" --out outputs/hello.wav
    python -m src.tts "Welcome aboard." --voice Puck --style "warm and energetic" --model gemini-3.8-flash-tts
"""

from __future__ import annotations

import argparse
import wave
from pathlib import Path

from google.genai import types

from src.client import get_client

DEFAULT_TTS_MODEL = "gemini-3.8-flash-lite-tts"  # Cost-efficient; use gemini-3.8-flash-tts for studio fidelity


def synthesize_speech(
    text: str,
    output_path: str | Path = "outputs/speech.wav",
    *,
    model: str = DEFAULT_TTS_MODEL,
    voice: str = "Kore",
    style: str | None = None,
    language_code: str | None = None,
    location: str = "global",
) -> Path:
    """Generate speech from text and save it as a WAV file."""
    client = get_client(location=location)

    part = types.Part(
        text=text,
        speech_metadata=types.SpeechMetadata(style=style) if style else None,
    )
    speech_cfg = types.SpeechConfig(
        voice_config=types.VoiceConfig(voice=voice),
        language_code=language_code,
    )
    config = types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=speech_cfg,
    )

    response = client.models.generate_content(
        model=model,
        contents=[types.Content(role="user", parts=[part])],
        config=config,
    )

    audio_bytes: bytes | None = None
    mime_type: str = ""
    for candidate in response.candidates or []:
        for resp_part in (candidate.content.parts if candidate.content else []):
            if resp_part.inline_data and resp_part.inline_data.data:
                audio_bytes = resp_part.inline_data.data
                mime_type = (resp_part.inline_data.mime_type or "").lower()
                break
        if audio_bytes:
            break

    if not audio_bytes:
        raise RuntimeError(f"No audio returned by {model}. Response: {response}")

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    # Gemini 3.8 TTS unary calls return a complete WAV file (RIFF header);
    # older/PCM responses return headerless 24 kHz 16-bit mono PCM.
    if audio_bytes[:4] == b"RIFF" or "wav" in mime_type:
        out.write_bytes(audio_bytes)
    else:
        with wave.open(str(out), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(24000)
            wf.writeframes(audio_bytes)

    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Vertex AI Gemini Text-to-Speech")
    parser.add_argument("text", help="Transcript text to synthesize")
    parser.add_argument("--out", default="outputs/speech.wav", help="Output WAV file path")
    parser.add_argument(
        "--model",
        default=DEFAULT_TTS_MODEL,
        help="TTS model ID (e.g. gemini-3.8-flash-lite-tts, gemini-3.8-flash-tts)",
    )
    parser.add_argument("--voice", default="Kore", help="Prebuilt voice name (e.g. Kore, Puck, Charon, Aoede)")
    parser.add_argument("--style", default=None, help="Optional delivery style (e.g. 'calm and friendly')")
    parser.add_argument("--language", default=None, help="Optional BCP-47 language code (e.g. en-US, hi-IN)")
    parser.add_argument("--location", default="global", help="Vertex AI location (default: global)")
    args = parser.parse_args()

    out = synthesize_speech(
        args.text,
        args.out,
        model=args.model,
        voice=args.voice,
        style=args.style,
        language_code=args.language,
        location=args.location,
    )
    print(f"Saved speech audio to {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
