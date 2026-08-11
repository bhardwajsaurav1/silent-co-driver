"""
Local filesystem storage for ingested radio clips + a JSONL manifest.

Kept behind a small interface (`already_ingested`, `save_audio_bytes`,
`append_manifest_record`, `load_manifest`) on purpose: if the team later
wants to swap local disk for S3/GCS (e.g. to share ingested audio across
laptops), only this file should need to change — Phase 2/3 code should
depend on `IngestedClipRecord` + the manifest file, not on filesystem
paths directly.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from config.settings import settings
from src.ingestion.models import IngestedClipRecord

logger = logging.getLogger(__name__)


class LocalRadioStorage:
    def __init__(self, raw_dir: Optional[Path] = None, manifest_path: Optional[Path] = None):
        self.raw_dir = raw_dir or settings.paths.raw_audio_dir
        self.manifest_path = manifest_path or (
            settings.paths.manifests_dir / "ingestion_manifest.jsonl"
        )
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)

    def audio_path_for(self, clip_id: str, suffix: str = ".mp3") -> Path:
        safe_id = clip_id.replace("/", "_").replace(":", "_")
        return self.raw_dir / f"{safe_id}{suffix}"

    def already_ingested(self, clip_id: str, suffix: str = ".mp3") -> bool:
        return self.audio_path_for(clip_id, suffix).exists()

    def save_audio_bytes(self, clip_id: str, data: bytes, suffix: str = ".mp3") -> Path:
        path = self.audio_path_for(clip_id, suffix)
        path.write_bytes(data)
        logger.debug("Saved %d bytes to %s", len(data), path)
        return path

    def append_manifest_record(self, record: IngestedClipRecord) -> None:
        with self.manifest_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")

    def load_manifest(self) -> list[dict]:
        if not self.manifest_path.exists():
            return []
        with self.manifest_path.open("r", encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def manifest_clip_ids(self) -> set[str]:
        return {r["clip_id"] for r in self.load_manifest()}
