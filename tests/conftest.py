from __future__ import annotations

import pytest

from src.ingestion.storage import LocalRadioStorage


@pytest.fixture
def tmp_storage(tmp_path) -> LocalRadioStorage:
    """A LocalRadioStorage rooted in a pytest tmp_path, so tests never
    touch the real data/ directory."""
    return LocalRadioStorage(
        raw_dir=tmp_path / "raw",
        manifest_path=tmp_path / "manifests" / "manifest.jsonl",
    )


@pytest.fixture
def mock_sessions_response() -> list[dict]:
    """Shape mirrors OpenF1's real /sessions payload (trimmed to the
    fields this project uses)."""
    return [
        {
            "session_key": 9636,
            "meeting_key": 1245,
            "session_name": "Race",
            "session_type": "Race",
            "year": 2024,
            "country_name": "Abu Dhabi",
            "circuit_short_name": "Yas Marina Circuit",
            "date_start": "2024-12-08T13:00:00+00:00",
        }
    ]


@pytest.fixture
def mock_drivers_response() -> list[dict]:
    return [
        {
            "driver_number": 1,
            "full_name": "Max VERSTAPPEN",
            "name_acronym": "VER",
            "team_name": "Red Bull Racing",
            "session_key": 9636,
        },
        {
            "driver_number": 44,
            "full_name": "Lewis HAMILTON",
            "name_acronym": "HAM",
            "team_name": "Mercedes",
            "session_key": 9636,
        },
    ]


@pytest.fixture
def mock_team_radio_response() -> list[dict]:
    return [
        {
            "session_key": 9636,
            "meeting_key": 1245,
            "driver_number": 1,
            "date": "2024-12-08T13:21:04.123000+00:00",
            "recording_url": "https://example-openf1-audio.test/clip_1.mp3",
        },
        {
            "session_key": 9636,
            "meeting_key": 1245,
            "driver_number": 44,
            "date": "2024-12-08T13:25:41.456000+00:00",
            "recording_url": "https://example-openf1-audio.test/clip_2.mp3",
        },
    ]
