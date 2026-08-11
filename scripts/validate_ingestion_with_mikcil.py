#!/usr/bin/env python3
"""
Validates the ingestion + storage pipeline end-to-end using the
MikCil/f1-team-radio Hugging Face dataset — WITHOUT calling the live
OpenF1 API and WITHOUT anyone manually transcribing audio.

Why this matters: OpenF1's `/team_radio` endpoint gives you an mp3 URL
but no transcription or ground truth of any kind. MikCil/f1-team-radio
already contains real F1 team-radio audio *paired with a reference
transcription* (14.7k rows, human/model-labeled), so we can run our
storage + manifest logic against real audio bytes and immediately see
whether the pipeline round-trips correctly — while also stashing the
reference transcription for Phase 2 to sanity-check Whisper against
later.

Usage
-----
python scripts/validate_ingestion_with_mikcil.py --n 5
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow `python scripts/validate_ingestion_with_mikcil.py ...` to work
# without installing the project as a package.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import settings  # noqa: E402
from src.ingestion.models import IngestedClipRecord  # noqa: E402
from src.ingestion.storage import LocalRadioStorage  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--n", type=int, default=settings.hf_dataset.default_sample_size,
        help="Number of MikCil rows to pull and validate against",
    )
    parser.add_argument(
        "--manifest-name", type=str, default="mikcil_validation_manifest.jsonl",
        help="Separate manifest file so this never mixes with live OpenF1 ingests",
    )
    args = parser.parse_args()

    try:
        from datasets import load_dataset
    except ImportError:
        print(
            "Missing dependency: `datasets`. Install with:\n"
            "  pip install -r requirements/phase1-ingestion.txt",
            file=sys.stderr,
        )
        return 1

    storage = LocalRadioStorage(
        manifest_path=settings.paths.manifests_dir / args.manifest_name
    )

    print(f"Streaming {args.n} row(s) from {settings.hf_dataset.dataset_name} "
          f"[{settings.hf_dataset.split}] ...")
    ds = load_dataset(
        settings.hf_dataset.dataset_name,
        split=settings.hf_dataset.split,
        streaming=True,
    )

    validated = 0
    failed = 0

    for i, row in enumerate(ds.take(args.n)):
        clip_id = row.get("id", f"mikcil_{i}")
        audio = row["audio"]  # {"array": np.ndarray, "sampling_rate": int, "path": ...}
        transcription = row.get("transcription")

        try:
            audio_bytes = _encode_wav(audio["array"], audio["sampling_rate"])
        except Exception as exc:  # pragma: no cover - defensive, reported below
            print(f"  [FAIL] {clip_id}: could not encode audio ({exc})")
            failed += 1
            continue

        local_path = storage.save_audio_bytes(clip_id, audio_bytes, suffix=".wav")

        record = IngestedClipRecord(
            clip_id=clip_id,
            source="mikcil_dataset",
            driver_number=None,
            driver_id=row.get("driver_id"),
            session_key=None,
            grand_prix=row.get("grand_prix"),
            timestamp=row.get("message_timestamp"),
            local_audio_path=str(local_path),
            duration_seconds=len(audio["array"]) / audio["sampling_rate"],
            reference_transcription=transcription,
        )
        storage.append_manifest_record(record)

        ok = local_path.exists() and local_path.stat().st_size > 0 and bool(transcription)
        status = "OK" if ok else "FAIL"
        if not ok:
            failed += 1
        else:
            validated += 1
        print(f"  [{status}] {clip_id} -> {local_path.name} "
              f"({record.duration_seconds:.1f}s) | ref: \"{(transcription or '')[:60]}\"")

    print(f"\nValidated {validated}/{args.n} clip(s) round-tripped through storage "
          f"({failed} failed). Manifest: {storage.manifest_path}")
    return 0 if failed == 0 else 1


def _encode_wav(array, sampling_rate: int) -> bytes:
    """Encode a float32 numpy array (as returned by HF's Audio feature)
    into WAV bytes using the stdlib only — keeps this script runnable
    even without soundfile/librosa installed."""
    import io
    import wave

    import numpy as np

    pcm16 = (np.clip(array, -1.0, 1.0) * 32767).astype("int16")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sampling_rate)
        wf.writeframes(pcm16.tobytes())
    return buffer.getvalue()


if __name__ == "__main__":
    sys.exit(main())
