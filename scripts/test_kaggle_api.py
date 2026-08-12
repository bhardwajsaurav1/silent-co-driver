#!/usr/bin/env python3
"""
Smoke-test script for the remote Kaggle backend API.

Usage
-----
# Against the ngrok tunnel URL from your Kaggle notebook:
python scripts/test_kaggle_api.py https://xxxx-yyyy.ngrok-free.app

# With a specific audio file:
python scripts/test_kaggle_api.py https://xxxx-yyyy.ngrok-free.app --audio data/raw/some_clip.wav

# Against localhost (if running main.py locally with a GPU):
python scripts/test_kaggle_api.py http://localhost:8000
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import requests


def health_check(base_url: str) -> bool:
    try:
        headers = {"ngrok-skip-browser-warning": "true"}
        r = requests.get(f"{base_url}/health", headers=headers, timeout=10)
        r.raise_for_status()
        data = r.json()
        print(f"  Health check:  {data}")
        return data.get("status") == "ok"
    except Exception as exc:
        print(f"  Health check FAILED: {exc}")
        return False


def analyze(base_url: str, audio_path: str) -> dict:
    url = f"{base_url}/analyze"
    with open(audio_path, "rb") as f:
        files = {"audio_file": (Path(audio_path).name, f, "audio/wav")}
        data = {"clip_id": "test-clip", "driver": "TEST"}
        print(f"  POST {url}  (file={audio_path})")
        t0 = time.perf_counter()
        headers = {"ngrok-skip-browser-warning": "true"}
        r = requests.post(url, headers=headers, files=files, data=data, timeout=120)
        elapsed = time.perf_counter() - t0
    r.raise_for_status()
    result = r.json()
    print(f"  Response ({elapsed:.2f}s):")
    print(json.dumps(result, indent=2))
    return result


def _find_default_audio() -> str | None:
    """Try to find any audio file in data/raw/ for a quick test."""
    raw = Path("data/raw")
    if not raw.exists():
        return None
    for ext in ("*.wav", "*.mp3"):
        files = sorted(raw.glob(ext))
        if files:
            return str(files[0])
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url", help="Base URL of the backend, e.g. https://xxxx.ngrok-free.app")
    parser.add_argument("--audio", default=None, help="Path to an audio file to test with")
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    print(f"\n=== Silent Co-Driver API smoke test ===")
    print(f"  Target: {base}\n")

    # Step 1: Health
    if not health_check(base):
        print("\nBackend is not reachable. Is the notebook running?")
        return 1

    # Step 2: Analyze
    audio = args.audio or _find_default_audio()
    if audio is None:
        print("\n  No audio file found. Run the Phase 1 ingestion first, or pass --audio.")
        print("  Health check passed though — backend is live!")
        return 0

    try:
        result = analyze(base, audio)
    except requests.HTTPError as exc:
        print(f"\n  /analyze FAILED: {exc}")
        print(f"  Response body: {exc.response.text[:500]}")
        return 1

    # Step 3: Validate shape
    expected_keys = {"clip_id", "driver", "transcript", "arousal", "dominance", "valence", "stress_label"}
    missing = expected_keys - set(result.keys())
    if missing:
        print(f"\n  WARNING: Response missing keys: {missing}")
        return 1

    print(f"\n=== ALL CHECKS PASSED ===")
    print(f"  Transcript : {result['transcript'][:80]}..." if len(result.get('transcript','')) > 80 else f"  Transcript : {result.get('transcript', '')}")
    print(f"  Stress     : {result['stress_label']}")
    print(f"  Arousal={result['arousal']:.3f}  Valence={result['valence']:.3f}  Dominance={result['dominance']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
