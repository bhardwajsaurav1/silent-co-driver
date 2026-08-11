"""
Data contracts for Phase 1 (Ingestion).

`IngestedClipRecord` is the row shape written to the manifest
(data/manifests/ingestion_manifest.jsonl). Phase 2 (ASR + emotion) and
Phase 3 (label mapping) will read this manifest, so keep field names
stable — if you need to add a field, add it with a default so old
manifest rows still parse.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Optional


@dataclass(frozen=True)
class SessionInfo:
    """Mirrors the relevant subset of OpenF1's /sessions endpoint."""

    session_key: int
    meeting_key: int
    session_name: str
    session_type: str
    year: int
    country_name: Optional[str] = None
    circuit_short_name: Optional[str] = None
    date_start: Optional[str] = None


@dataclass(frozen=True)
class DriverInfo:
    """Mirrors the relevant subset of OpenF1's /drivers endpoint."""

    driver_number: int
    full_name: Optional[str] = None
    name_acronym: Optional[str] = None
    team_name: Optional[str] = None
    session_key: Optional[int] = None


@dataclass(frozen=True)
class TeamRadioClip:
    """A single raw entry as returned by OpenF1's /team_radio endpoint."""

    session_key: int
    meeting_key: int
    driver_number: int
    date: str
    recording_url: str


@dataclass
class IngestedClipRecord:
    """
    Canonical local record for one ingested radio clip, regardless of
    whether it came from the live OpenF1 API or the MikCil validation
    dataset. This is the shared contract downstream phases consume.

    `reference_transcription` is only populated for clips sourced from
    the MikCil dataset (used to validate/benchmark Phase 2's ASR output
    later — nobody needs to hand-transcribe anything for that).
    """

    clip_id: str
    source: str  # "openf1" | "mikcil_dataset"
    driver_number: Optional[int]
    driver_id: Optional[str]
    session_key: Optional[int]
    grand_prix: Optional[str]
    timestamp: Optional[str]
    local_audio_path: str
    duration_seconds: Optional[float] = None
    reference_transcription: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)
