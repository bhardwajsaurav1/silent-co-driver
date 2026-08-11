"""
Phase 1 test suite.

Three layers, cheapest-and-most-reliable first:

1. Pure-logic unit tests (rate limiter, storage) — no network, no mocks.
2. Mocked-OpenF1 tests — validate RadioIngestor's orchestration logic
   without touching the real API (fast, deterministic, safe for CI).
3. MikCil-dataset validation (marked `integration`) — pulls a handful of
   *real* F1 radio clips + reference transcriptions from
   MikCil/f1-team-radio on the Hugging Face Hub and pushes them through
   the same storage layer real ingestion uses. This is the "validate
   ingestion without needing manual transcriptions" requirement from the
   project brief: MikCil already ships a transcription per clip, so we
   get ground truth for free.

Run everything: `pytest`
Skip the network-touching layer: `pytest -m "not integration"`
"""
from __future__ import annotations

import time

import pytest

from src.ingestion.models import IngestedClipRecord
from src.ingestion.openf1_client import OpenF1RateLimiter
from src.ingestion.radio_ingestor import RadioIngestor


# ---------------------------------------------------------------------------
# 1. Pure logic — rate limiter
# ---------------------------------------------------------------------------

def test_rate_limiter_allows_burst_up_to_limit():
    limiter = OpenF1RateLimiter(max_per_second=3, max_per_minute=100)
    start = time.monotonic()
    for _ in range(3):
        limiter.wait_if_needed()
    elapsed = time.monotonic() - start
    # 3 calls within the per-second budget should not be throttled at all
    assert elapsed < 0.5


def test_rate_limiter_throttles_beyond_per_second_limit():
    limiter = OpenF1RateLimiter(max_per_second=2, max_per_minute=100)
    start = time.monotonic()
    for _ in range(3):  # 3rd call exceeds the 2/sec budget
        limiter.wait_if_needed()
    elapsed = time.monotonic() - start
    assert elapsed >= 0.9  # had to wait roughly ~1s for the window to clear


# ---------------------------------------------------------------------------
# 1. Pure logic — local storage
# ---------------------------------------------------------------------------

def test_storage_save_and_detect_already_ingested(tmp_storage):
    clip_id = "9636_1_2024-12-08T13:21:04"
    assert not tmp_storage.already_ingested(clip_id)

    path = tmp_storage.save_audio_bytes(clip_id, b"fake-mp3-bytes")

    assert path.exists()
    assert path.read_bytes() == b"fake-mp3-bytes"
    assert tmp_storage.already_ingested(clip_id)


def test_manifest_append_and_load_roundtrip(tmp_storage):
    record = IngestedClipRecord(
        clip_id="9636_1_2024-12-08T13:21:04",
        source="openf1",
        driver_number=1,
        driver_id="VER",
        session_key=9636,
        grand_prix="2024 Abu Dhabi Grand Prix",
        timestamp="2024-12-08T13:21:04.123000+00:00",
        local_audio_path="/fake/path.mp3",
    )
    tmp_storage.append_manifest_record(record)

    loaded = tmp_storage.load_manifest()
    assert len(loaded) == 1
    assert loaded[0]["clip_id"] == record.clip_id
    assert loaded[0]["driver_id"] == "VER"
    assert tmp_storage.manifest_clip_ids() == {record.clip_id}


# ---------------------------------------------------------------------------
# 2. Mocked OpenF1 — RadioIngestor orchestration
# ---------------------------------------------------------------------------

def test_ingest_session_downloads_and_records_new_clips(
    tmp_storage, mock_sessions_response, mock_drivers_response, mock_team_radio_response, mocker
):
    fake_client = mocker.MagicMock()
    fake_client.get_sessions.return_value = mock_sessions_response
    fake_client.get_drivers.return_value = mock_drivers_response
    fake_client.get_team_radio.return_value = mock_team_radio_response
    fake_client.download_audio.return_value = b"fake-audio-bytes"

    ingestor = RadioIngestor(client=fake_client, storage=tmp_storage)
    records = ingestor.ingest_session(session_key=9636)

    assert len(records) == 2
    assert {r.driver_id for r in records} == {"VER", "HAM"}
    assert all(r.grand_prix == "2024 Abu Dhabi Grand Prix" for r in records)
    assert fake_client.download_audio.call_count == 2
    assert len(tmp_storage.load_manifest()) == 2


def test_ingest_session_is_idempotent(
    tmp_storage, mock_sessions_response, mock_drivers_response, mock_team_radio_response, mocker
):
    fake_client = mocker.MagicMock()
    fake_client.get_sessions.return_value = mock_sessions_response
    fake_client.get_drivers.return_value = mock_drivers_response
    fake_client.get_team_radio.return_value = mock_team_radio_response
    fake_client.download_audio.return_value = b"fake-audio-bytes"

    ingestor = RadioIngestor(client=fake_client, storage=tmp_storage)
    first_run = ingestor.ingest_session(session_key=9636)
    second_run = ingestor.ingest_session(session_key=9636)

    assert len(first_run) == 2
    assert len(second_run) == 0  # nothing new — both clips already on disk
    assert fake_client.download_audio.call_count == 2  # not re-downloaded
    assert len(tmp_storage.load_manifest()) == 2  # not duplicated


def test_ingest_session_respects_max_clips(
    tmp_storage, mock_sessions_response, mock_drivers_response, mock_team_radio_response, mocker
):
    fake_client = mocker.MagicMock()
    fake_client.get_sessions.return_value = mock_sessions_response
    fake_client.get_drivers.return_value = mock_drivers_response
    fake_client.get_team_radio.return_value = mock_team_radio_response
    fake_client.download_audio.return_value = b"fake-audio-bytes"

    ingestor = RadioIngestor(client=fake_client, storage=tmp_storage)
    records = ingestor.ingest_session(session_key=9636, max_clips=1)

    assert len(records) == 1


def test_ingest_session_skips_clip_on_download_failure(
    tmp_storage, mock_sessions_response, mock_drivers_response, mock_team_radio_response, mocker
):
    fake_client = mocker.MagicMock()
    fake_client.get_sessions.return_value = mock_sessions_response
    fake_client.get_drivers.return_value = mock_drivers_response
    fake_client.get_team_radio.return_value = mock_team_radio_response
    fake_client.download_audio.side_effect = ConnectionError("simulated network failure")

    ingestor = RadioIngestor(client=fake_client, storage=tmp_storage)
    records = ingestor.ingest_session(session_key=9636)

    assert records == []
    assert tmp_storage.load_manifest() == []


# ---------------------------------------------------------------------------
# 3. MikCil dataset — validates ingestion/storage against real audio +
#    real reference transcriptions, with no manual transcription needed.
# ---------------------------------------------------------------------------

@pytest.mark.integration
def test_storage_pipeline_against_mikcil_dataset(tmp_storage):
    datasets = pytest.importorskip(
        "datasets", reason="install requirements/phase1-ingestion.txt to run this test"
    )

    try:
        ds = datasets.load_dataset(
            "MikCil/f1-team-radio", split="train", streaming=True
        )
        rows = list(ds.take(3))
    except Exception as exc:  # network/hub unavailable — don't fail CI on that
        pytest.skip(f"Could not reach Hugging Face Hub: {exc}")

    assert len(rows) == 3

    for row in rows:
        # The dataset's own schema contract — if MikCil changes shape,
        # we want this test to fail loudly rather than downstream code
        # silently ingesting garbage.
        assert "audio" in row and "array" in row["audio"]
        assert row["audio"]["sampling_rate"] > 0
        assert isinstance(row.get("transcription"), str) and row["transcription"].strip()

        clip_id = row["id"]
        # Save a tiny slice as raw bytes just to exercise the storage
        # write path — full WAV encoding is done in
        # scripts/validate_ingestion_with_mikcil.py for the CLI demo.
        fake_bytes = str(row["audio"]["array"][:100].tolist()).encode("utf-8")
        path = tmp_storage.save_audio_bytes(clip_id, fake_bytes, suffix=".raw")

        record = IngestedClipRecord(
            clip_id=clip_id,
            source="mikcil_dataset",
            driver_number=None,
            driver_id=row.get("driver_id"),
            session_key=None,
            grand_prix=row.get("grand_prix"),
            timestamp=row.get("message_timestamp"),
            local_audio_path=str(path),
            reference_transcription=row["transcription"],
        )
        tmp_storage.append_manifest_record(record)

        assert path.exists() and path.stat().st_size > 0

    manifest = tmp_storage.load_manifest()
    assert len(manifest) == 3
    assert all(r["reference_transcription"] for r in manifest)
