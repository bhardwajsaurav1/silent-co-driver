# Phase 1 design notes: Data Ingestion & Infrastructure

## What we adapted from the boilerplate repo, and what we didn't

[Bruno-Furtado/f1-team-radio-pipeline](https://github.com/Bruno-Furtado/f1-team-radio-pipeline)
is a real, working reference implementation, but it targets a different
deployment shape than a hackathon MVP needs:

| | Boilerplate repo | This project |
|---|---|---|
| Runtime | GCP Cloud Functions | Plain Python module, runs locally |
| Storage | Cloud Storage (GCS) + BigQuery | Local filesystem + JSONL manifest |
| Transcription/analysis | Vertex AI Gemini | Hugging Face Whisper + Wav2Vec2 (Phase 2) |
| Deploy story | `gcloud`, `bash infra/setup.sh`, IAM roles | `pip install`, run a script |

**What we kept:** the data flow. Their collector does
`sessions → drivers → team_radio → download mp3 → record metadata`
against the same OpenF1 endpoints we use. That flow is sound regardless
of where it runs, so `src/ingestion/radio_ingestor.py` mirrors it
1:1 — just without any GCP dependency, so any teammate can run it with
`pip install` and no cloud account, and the demo doesn't depend on
Google Cloud being provisioned before judging.

**What we deliberately skipped:** their `f1-radio-analyzer` function
(Gemini-based sentiment) and the BigQuery `mart` views — that's out of
scope for Phase 1, and Phase 2/3 in this project use a different model
stack (Whisper + Wav2Vec2 per the project brief) rather than Gemini.

## Why OpenF1 needs a client-side rate limiter

OpenF1's free/community tier is capped at 3 requests/second and 30
requests/minute (per their published docs). `OpenF1RateLimiter` in
`openf1_client.py` is a small sliding-window limiter that self-throttles
before hitting those caps, so a bulk ingest of a full race session's
radio doesn't get silently rate-limited or blocked mid-run.

## Why MikCil/f1-team-radio for validation

The brief asks for a way to "validate ingestion without needing manual
transcriptions." OpenF1's `/team_radio` endpoint gives an mp3 URL and
nothing else — there's no ground truth to check against. MikCil's
dataset schema (`id`, `driver_id`, `racing_number`, `grand_prix`,
`session_date`, `message_timestamp`, `audio`, `transcription`) already
pairs 14.7k real F1 radio clips with reference transcriptions, so we can
exercise the exact same storage/manifest code path against real audio
and immediately see pass/fail — and stash those reference transcriptions
for Phase 2 to spot-check Whisper against later, again without anyone
transcribing anything by hand.

`scripts/validate_ingestion_with_mikcil.py` streams rows (doesn't
download the full dataset) and decodes each with the Python stdlib
`wave` module only, so the demo works even in an environment without
`soundfile`/`librosa` installed.

## Manifest format is the Phase 1 → Phase 2 contract

`IngestedClipRecord` (in `src/ingestion/models.py`) is intentionally the
*only* thing Phase 2 should depend on from this phase — not file paths,
not the OpenF1 client, not internal helpers. If Phase 2 needs something
else from ingestion, add a field to that dataclass (with a default, so
old manifest rows keep parsing) rather than reaching into
`radio_ingestor.py` internals.

## Known limitations / next steps

- No dedup across sessions beyond "file already exists on disk" —
  fine for a single-session MVP demo, would need a proper index if we
  ingest many sessions.
- `download_audio` isn't rate-limited against OpenF1's `/v1` API budget
  (the mp3s are served from a separate static host), but it does retry
  transient failures.
- Local filesystem storage only. `LocalRadioStorage`'s interface was
  kept narrow specifically so swapping in S3/GCS later doesn't ripple
  into Phase 2/3 code.
