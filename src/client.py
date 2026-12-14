"""Shared Google Gen AI client factory for Vertex AI (ADC and API key modes)."""

from __future__ import annotations

import os
import subprocess
import tempfile
import time
import urllib.parse
from pathlib import Path
from typing import Optional

import google.auth
import requests
from dotenv import load_dotenv
from google import genai
from google.auth.transport.requests import AuthorizedSession
from google.genai import types

load_dotenv()


def get_client(
    *,
    location: Optional[str] = None,
    api_version: Optional[str] = None,
    auth_mode: Optional[str] = None,
) -> genai.Client:
    """Create a Google Gen AI client configured for Vertex AI.

    Uses Application Default Credentials (ADC) by default when
    ``VERTEX_AUTH_MODE=adc``. Set ``VERTEX_AUTH_MODE=api_key`` and
    ``VERTEX_API_KEY`` to use Vertex AI Express / API-key authentication.
    """
    mode = (auth_mode or os.getenv("VERTEX_AUTH_MODE", "adc")).strip().lower()
    http_options = types.HttpOptions(api_version=api_version) if api_version else None

    if mode == "api_key":
        api_key = os.getenv("VERTEX_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError(
                "VERTEX_AUTH_MODE=api_key requires VERTEX_API_KEY to be set in .env or the environment."
            )
        return genai.Client(
            vertexai=True,
            api_key=api_key,
            http_options=http_options,
        )

    project = os.getenv("GOOGLE_CLOUD_PROJECT")
    resolved_location = location or os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    if not project:
        raise RuntimeError(
            "GOOGLE_CLOUD_PROJECT is not set. Set it in .env or run `gcloud config set project <PROJECT_ID>`."
        )

    return genai.Client(
        vertexai=True,
        project=project,
        location=resolved_location,
        http_options=http_options,
    )


def get_free_text_client() -> tuple[genai.Client, str]:
    """Return a client and model pair for low/zero-cost text & multimodal analysis.

    Uses ``GEMINI_FREE_API_KEY`` via the Google AI Studio (Developer) API when set,
    and falls back to Vertex AI ADC (``gemini-3.8-flash``) when unset.
    """
    free_key = (os.getenv("GEMINI_FREE_API_KEY") or "").strip()
    if free_key:
        model = (os.getenv("GEMINI_FREE_TEXT_MODEL") or "gemini-2.5-flash").strip()
        return genai.Client(vertexai=False, api_key=free_key), model
    return get_client(location="global"), "gemini-3.8-flash"


def generate_text_content(contents, *, config: Optional[types.GenerateContentConfig] = None):
    """Run generate_content using the free text client, falling back to Vertex on error."""
    client, model = get_free_text_client()
    try:
        return client.models.generate_content(model=model, contents=contents, config=config)
    except Exception:
        if os.getenv("GEMINI_FREE_API_KEY"):
            fallback_client = get_client(location="global")
            return fallback_client.models.generate_content(
                model="gemini-3.8-flash",
                contents=contents,
                config=config,
            )
        raise


def download_media_uri(
    uri: str,
    *,
    client: Optional[genai.Client] = None,
    timeout: int = 300,
) -> bytes:
    """Download media bytes from a ``gs://``, ``https://``, or Files API ``files/...`` URI."""
    target = uri.strip()

    if target.startswith("gs://"):
        without_scheme = target[len("gs://") :]
        if "/" not in without_scheme:
            raise ValueError(f"Invalid GCS URI (missing object path): {uri!r}")
        bucket, object_path = without_scheme.split("/", 1)
        creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        session = AuthorizedSession(creds)
        encoded_obj = urllib.parse.quote(object_path, safe="")
        media_url = f"https://storage.googleapis.com/storage/v1/b/{bucket}/o/{encoded_obj}?alt=media"
        resp = session.get(media_url, timeout=timeout)
        if resp.status_code == 200:
            return resp.content
        with tempfile.TemporaryDirectory(prefix="gcs_dl_") as tmp_dir:
            tmp_file = Path(tmp_dir) / (Path(object_path).name or "media.bin")
            subprocess.run(["gcloud", "storage", "cp", target, str(tmp_file)], check=True)
            return tmp_file.read_bytes()

    if target.startswith("https://") or target.startswith("http://"):
        mode = os.getenv("VERTEX_AUTH_MODE", "adc").strip().lower()
        is_signed_url = "x-goog-signature" in target.lower()

        if mode == "api_key":
            api_key = os.getenv("VERTEX_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
            resp = requests.get(
                target,
                headers={"x-goog-api-key": api_key} if api_key else None,
                timeout=timeout,
            )
            if resp.status_code in (400, 401, 403) and is_signed_url:
                resp = requests.get(target, timeout=timeout)
            resp.raise_for_status()
            return resp.content

        creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        session = AuthorizedSession(creds)
        resp = session.get(target, timeout=timeout)
        if resp.status_code in (400, 401, 403) and is_signed_url:
            resp = requests.get(target, timeout=timeout)
        resp.raise_for_status()
        return resp.content

    if target.startswith("files/") or "/files/" in target:
        active_client = client
        if active_client is None:
            free_key = (os.getenv("GEMINI_FREE_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
            if not free_key:
                raise RuntimeError(
                    f"Downloading Files API resource {target!r} requires a non-Vertex client or API key."
                )
            active_client = genai.Client(vertexai=False, api_key=free_key)

        deadline = time.monotonic() + timeout
        file_obj = active_client.files.get(name=target)
        state_val = getattr(getattr(file_obj, "state", None), "name", None) or str(
            getattr(file_obj, "state", "")
        )
        while "ACTIVE" not in state_val.upper():
            if "FAILED" in state_val.upper():
                raise RuntimeError(f"Files API resource {target!r} entered FAILED state: {file_obj}")
            if time.monotonic() > deadline:
                raise TimeoutError(f"Timed out waiting for {target!r} to become ACTIVE (state={state_val}).")
            time.sleep(2)
            file_obj = active_client.files.get(name=target)
            state_val = getattr(getattr(file_obj, "state", None), "name", None) or str(
                getattr(file_obj, "state", "")
            )
        return bytes(active_client.files.download(file=target))

    raise ValueError(f"Unsupported media URI scheme: {uri!r}")

