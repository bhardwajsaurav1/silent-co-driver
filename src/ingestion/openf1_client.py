"""
Thin, dependency-light client for the OpenF1 API (https://openf1.org).

Adapted from the ingestion concept in Bruno-Furtado/f1-team-radio-pipeline
(https://github.com/Bruno-Furtado/f1-team-radio-pipeline), which pulls
sessions/drivers/team_radio from OpenF1 inside GCP Cloud Functions and
writes to BigQuery. We keep the *same source endpoints and data shape*
but reimplement ingestion as a plain local-first Python module — no GCP,
no BigQuery — so it runs on a laptop for the hackathon MVP. See
docs/phase1-ingestion.md for the full rationale.

No API key is required for OpenF1's historical/community tier. The free
tier is rate-limited (3 req/s, 30 req/min as published at openf1.org) —
`OpenF1RateLimiter` below enforces that client-side so we don't get
throttled mid-ingestion.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Optional

import requests
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from config.settings import settings

logger = logging.getLogger(__name__)


class OpenF1RateLimiter:
    """Client-side sliding-window limiter honoring OpenF1's published
    free-tier caps (default: 3 req/s, 30 req/min)."""

    def __init__(self, max_per_second: float, max_per_minute: int):
        self.max_per_second = max_per_second
        self.max_per_minute = max_per_minute
        self._second_window: list[float] = []
        self._minute_window: list[float] = []

    def wait_if_needed(self) -> None:
        now = time.monotonic()
        self._second_window = [t for t in self._second_window if now - t < 1.0]
        self._minute_window = [t for t in self._minute_window if now - t < 60.0]

        if len(self._second_window) >= self.max_per_second:
            sleep_for = 1.0 - (now - self._second_window[0])
            if sleep_for > 0:
                time.sleep(sleep_for)
        if len(self._minute_window) >= self.max_per_minute:
            sleep_for = 60.0 - (now - self._minute_window[0])
            if sleep_for > 0:
                time.sleep(sleep_for)

        now = time.monotonic()
        self._second_window.append(now)
        self._minute_window.append(now)


class OpenF1Client:
    """
    Wraps the three OpenF1 endpoints ingestion needs:
      GET /sessions     — find a session_key for a GP/year/session type
      GET /drivers       — driver_number -> name/team mapping for a session
      GET /team_radio    — list of {driver_number, date, recording_url}

    Every call goes through `_get`, which is rate-limited and retried
    with exponential backoff on transient network errors.
    """

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or settings.openf1.base_url).rstrip("/")
        self.http = requests.Session()
        self.rate_limiter = OpenF1RateLimiter(
            settings.openf1.max_requests_per_second,
            settings.openf1.max_requests_per_minute,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type(requests.exceptions.RequestException),
        reraise=True,
    )
    def _get(self, path: str, params: Optional[dict] = None) -> Any:
        self.rate_limiter.wait_if_needed()
        url = f"{self.base_url}/{path.lstrip('/')}"
        logger.debug("GET %s params=%s", url, params)
        response = self.http.get(
            url, params=params, timeout=settings.openf1.request_timeout_seconds
        )
        response.raise_for_status()
        return response.json()

    def get_sessions(
        self,
        year: Optional[int] = None,
        session_name: Optional[str] = None,
        country_name: Optional[str] = None,
        session_key: Optional[int] = None,
    ) -> list[dict]:
        """List sessions matching the given filters. Pass `session_key`
        alone to fetch metadata for a single already-known session."""
        params: dict[str, Any] = {}
        if year is not None:
            params["year"] = year
        if session_name:
            params["session_name"] = session_name
        if country_name:
            params["country_name"] = country_name
        if session_key is not None:
            params["session_key"] = session_key
        return self._get("sessions", params)

    def get_drivers(self, session_key: int) -> list[dict]:
        return self._get("drivers", {"session_key": session_key})

    def get_team_radio(
        self, session_key: int, driver_number: Optional[int] = None
    ) -> list[dict]:
        params: dict[str, Any] = {"session_key": session_key}
        if driver_number is not None:
            params["driver_number"] = driver_number
        return self._get("team_radio", params)

    def download_audio(self, url: str) -> bytes:
        """Downloads a team-radio mp3. Not rate-limited against the
        `/v1` API budget since audio files are served from a separate
        static host, but we still retry transient failures."""
        return self._download_with_retry(url)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type(requests.exceptions.RequestException),
        reraise=True,
    )
    def _download_with_retry(self, url: str) -> bytes:
        response = self.http.get(url, timeout=settings.openf1.request_timeout_seconds)
        response.raise_for_status()
        return response.content
