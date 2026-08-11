"""
Central, dependency-free configuration for the whole project.

Every phase reads from `settings` rather than calling os.getenv() directly,
so team members working on Phase 2-5 get consistent config without editing
this file (avoids merge conflicts). Add new nested dataclasses here as later
phases need config — do not scatter os.getenv() calls elsewhere.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class OpenF1Settings:
    """OpenF1 (https://openf1.org) is free, no API key required for the
    community/historical tier. Rate limits below match the published free
    tier (3 req/s, 30 req/min) as of the API docs — see /docs sponsorship
    tier if the team upgrades."""

    base_url: str = os.getenv("OPENF1_BASE_URL", "https://api.openf1.org/v1")
    max_requests_per_second: float = float(os.getenv("OPENF1_MAX_RPS", "3"))
    max_requests_per_minute: int = int(os.getenv("OPENF1_MAX_RPM", "30"))
    request_timeout_seconds: int = int(os.getenv("OPENF1_TIMEOUT", "15"))
    max_retries: int = int(os.getenv("OPENF1_MAX_RETRIES", "3"))


@dataclass(frozen=True)
class DataPathsSettings:
    raw_audio_dir: Path = PROJECT_ROOT / "data" / "raw"
    manifests_dir: Path = PROJECT_ROOT / "data" / "manifests"
    processed_dir: Path = PROJECT_ROOT / "data" / "processed"

    def ensure_exists(self) -> None:
        for d in (self.raw_audio_dir, self.manifests_dir, self.processed_dir):
            d.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class HFTestDatasetSettings:
    """MikCil/f1-team-radio is used as *ground truth* test data: real F1
    radio audio paired with a human/model reference transcription, so the
    ingestion (and later, ASR) pipeline can be validated without anyone on
    the team manually transcribing audio by hand."""

    dataset_name: str = os.getenv("HF_TEST_DATASET", "MikCil/f1-team-radio")
    split: str = os.getenv("HF_TEST_SPLIT", "train")
    default_sample_size: int = int(os.getenv("HF_TEST_SAMPLE_SIZE", "10"))


@dataclass(frozen=True)
class Settings:
    openf1: OpenF1Settings = field(default_factory=OpenF1Settings)
    paths: DataPathsSettings = field(default_factory=DataPathsSettings)
    hf_dataset: HFTestDatasetSettings = field(default_factory=HFTestDatasetSettings)


settings = Settings()
