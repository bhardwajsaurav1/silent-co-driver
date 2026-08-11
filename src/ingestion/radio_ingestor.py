"""
RadioIngestor: pulls team-radio audio for one F1 session from OpenF1 and
persists it locally with a manifest that Phase 2 (ASR) and Phase 3
(stress mapping) will consume.

This is the piece "adapted" from Bruno-Furtado/f1-team-radio-pipeline's
`function/f1-radio-collector` — same idea (discover session -> list
drivers -> list team_radio -> download mp3s -> record metadata), but
running as a local Python class instead of a deployed GCP Cloud Function
writing to BigQuery.
"""
from __future__ import annotations

import logging
from typing import Optional

from src.ingestion.models import IngestedClipRecord
from src.ingestion.openf1_client import OpenF1Client
from src.ingestion.storage import LocalRadioStorage

logger = logging.getLogger(__name__)


class RadioIngestor:
    def __init__(
        self,
        client: Optional[OpenF1Client] = None,
        storage: Optional[LocalRadioStorage] = None,
    ):
        self.client = client or OpenF1Client()
        self.storage = storage or LocalRadioStorage()

    def ingest_session(
        self,
        session_key: int,
        driver_number: Optional[int] = None,
        max_clips: Optional[int] = None,
    ) -> list[IngestedClipRecord]:
        """
        Fetches team-radio entries for `session_key` (optionally scoped
        to a single `driver_number`), downloads any not already on disk,
        and appends a manifest row for each. Idempotent: re-running is
        safe and will only download new clips.
        """
        session_meta = self._get_session_meta(session_key)
        grand_prix = self._grand_prix_label(session_meta)

        drivers_by_number = {
            d["driver_number"]: d for d in self.client.get_drivers(session_key)
        }

        radio_entries = self.client.get_team_radio(session_key, driver_number)
        if max_clips is not None:
            radio_entries = radio_entries[:max_clips]

        records: list[IngestedClipRecord] = []
        for entry in radio_entries:
            clip_id = self._build_clip_id(entry)

            if self.storage.already_ingested(clip_id):
                logger.info("Skipping already-ingested clip %s", clip_id)
                continue

            try:
                audio_bytes = self.client.download_audio(entry["recording_url"])
            except Exception:
                logger.exception("Failed to download clip %s — skipping", clip_id)
                continue

            local_path = self.storage.save_audio_bytes(clip_id, audio_bytes)
            driver_meta = drivers_by_number.get(entry.get("driver_number"), {})

            record = IngestedClipRecord(
                clip_id=clip_id,
                source="openf1",
                driver_number=entry.get("driver_number"),
                driver_id=driver_meta.get("name_acronym"),
                session_key=session_key,
                grand_prix=grand_prix,
                timestamp=entry.get("date"),
                local_audio_path=str(local_path),
            )
            self.storage.append_manifest_record(record)
            records.append(record)

        logger.info(
            "Ingested %d new clip(s) for session_key=%s (%s new skipped as duplicates)",
            len(records),
            session_key,
            len(radio_entries) - len(records),
        )
        return records

    def _get_session_meta(self, session_key: int) -> dict:
        sessions = self.client.get_sessions(session_key=session_key)
        return sessions[0] if sessions else {}

    @staticmethod
    def _grand_prix_label(session_meta: dict) -> Optional[str]:
        country = session_meta.get("country_name")
        year = session_meta.get("year")
        if country and year:
            return f"{year} {country} Grand Prix"
        return country or None

    @staticmethod
    def _build_clip_id(entry: dict) -> str:
        return f"{entry.get('session_key')}_{entry.get('driver_number')}_{entry.get('date')}"
