"""Verify Vertex AI authentication (ADC or API key) with a minimal request."""

from __future__ import annotations

import os

from dotenv import load_dotenv

from src.client import get_client


def main() -> None:
    load_dotenv()
    mode = os.getenv("VERTEX_AUTH_MODE", "adc")
    project = os.getenv("GOOGLE_CLOUD_PROJECT", "<unset>")
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    print(f"Auth mode : {mode}")
    print(f"Project   : {project}")
    print(f"Location  : {location}")

    client = get_client(location="global")
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents="Reply ONLY with the word SUCCESS",
    )
    print(f"Response  : {(response.text or '').strip()}")


if __name__ == "__main__":
    main()
