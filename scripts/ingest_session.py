#!/usr/bin/env python3
"""
CLI entrypoint for Phase 1 live ingestion.

Examples
--------
# Find a session_key first (prints candidates, does not download anything):
python scripts/ingest_session.py find --year 2024 --session-name Race --country "Abu Dhabi"

# Ingest team radio for a known session_key:
python scripts/ingest_session.py ingest --session-key 9litre-example-9636 --max-clips 25

# Ingest only one driver (e.g. #1 = Verstappen) from that session:
python scripts/ingest_session.py ingest --session-key 9636 --driver-number 1
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Allow `python scripts/ingest_session.py ...` to work without installing
# the project as a package — put the repo root on sys.path first.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingestion.openf1_client import OpenF1Client  # noqa: E402
from src.ingestion.radio_ingestor import RadioIngestor  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ingest_session")


def cmd_find(args: argparse.Namespace) -> None:
    client = OpenF1Client()
    sessions = client.get_sessions(
        year=args.year, session_name=args.session_name, country_name=args.country
    )
    if not sessions:
        print("No sessions matched those filters.")
        return
    for s in sessions:
        print(
            f"session_key={s.get('session_key'):<8} "
            f"{s.get('year')} {s.get('country_name'):<20} "
            f"{s.get('session_name'):<12} circuit={s.get('circuit_short_name')}"
        )


def cmd_ingest(args: argparse.Namespace) -> None:
    ingestor = RadioIngestor()
    records = ingestor.ingest_session(
        session_key=args.session_key,
        driver_number=args.driver_number,
        max_clips=args.max_clips,
    )
    print(f"\nIngested {len(records)} new clip(s).")
    for r in records[:10]:
        print(f"  {r.clip_id} -> {r.local_audio_path}")
    if len(records) > 10:
        print(f"  ... and {len(records) - 10} more")


def main() -> int:
    parser = argparse.ArgumentParser(description="Silent Co-Driver — Phase 1 ingestion CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_find = sub.add_parser("find", help="Look up a session_key from OpenF1")
    p_find.add_argument("--year", type=int, required=True)
    p_find.add_argument("--session-name", type=str, default=None, help='e.g. "Race", "Qualifying"')
    p_find.add_argument("--country", type=str, default=None, help='e.g. "Abu Dhabi"')
    p_find.set_defaults(func=cmd_find)

    p_ingest = sub.add_parser("ingest", help="Download team radio for a session")
    p_ingest.add_argument("--session-key", type=int, required=True)
    p_ingest.add_argument("--driver-number", type=int, default=None)
    p_ingest.add_argument("--max-clips", type=int, default=None)
    p_ingest.set_defaults(func=cmd_ingest)

    args = parser.parse_args()
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
