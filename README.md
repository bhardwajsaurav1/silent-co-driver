# Silent Co-Driver

Analyzes Formula 1 driver radio audio to detect speech text and driver
stress levels. MVP built in 5 phases; **this repo currently has Phase 1
fully implemented**, with the rest scaffolded so the team can build in
parallel without merge conflicts.

| Phase | What | Status |
|---|---|---|
| 1 | Data Ingestion & Infrastructure (OpenF1 + MikCil test data) | ✅ **Implemented** |
| 2 | Dual-Pipeline Backend (Whisper ASR + Wav2Vec2 emotion, FastAPI) | ✅ **Implemented** |
| 3 | Logic & Label Mapping (Arousal/Valence → Stressed/Tired/Calm) | ✅ **Implemented** |
| 4 | Frontend Visualization (Streamlit/React) | ⏳ Scaffolded — see `src/frontend/README.md` |
| 5 | Polish & Presentation | ⏳ Not started |

## Project layout

```
silent-co-driver/
├── config/settings.py          # single source of config truth (env-driven)
├── src/
│   ├── ingestion/               # Phase 1 — fully implemented
│   ├── backend/                 # Phase 2 — fully implemented (Kaggle notebook + local modules)
│   ├── logic/                   # Phase 3 — fully implemented (stress_mapper.py)
│   └── frontend/                # Phase 4 — stub + interface docs only
├── scripts/
│   ├── ingest_session.py                  # CLI: pull live OpenF1 radio for a session
│   └── validate_ingestion_with_mikcil.py  # CLI: validate pipeline against MikCil dataset
├── tests/
│   ├── conftest.py
│   └── test_ingestion.py        # Phase 1 test suite (unit + mocked + MikCil integration)
├── data/
│   ├── raw/                     # downloaded audio (gitignored)
│   ├── processed/               # reserved for Phase 2/3 outputs
│   └── manifests/               # JSONL manifests (gitignored)
├── requirements/                # one file per phase — avoids dependency merge conflicts
└── docs/phase1-ingestion.md     # design notes + adaptation rationale
```

## Phase 1 — Data Ingestion & Infrastructure

Pulls team-radio audio from the [OpenF1 API](https://openf1.org) (no API
key required for historical data) and provides a way to validate the
whole ingestion pipeline against the
[MikCil/f1-team-radio](https://huggingface.co/datasets/MikCil/f1-team-radio)
dataset — which ships real audio *paired with reference
transcriptions* — so nobody has to hand-transcribe anything to sanity
check the pipeline.

The ingestion approach is adapted from
[Bruno-Furtado/f1-team-radio-pipeline](https://github.com/Bruno-Furtado/f1-team-radio-pipeline)
(same source endpoints: sessions → drivers → team_radio → mp3 download),
reimplemented as a plain local-first Python module instead of GCP Cloud
Functions + BigQuery, to fit a laptop-friendly hackathon MVP. Full
rationale in [`docs/phase1-ingestion.md`](docs/phase1-ingestion.md).

### Setup

```bash
python -m venv .venv && source .venv/bin/activate      # or .venv\Scripts\activate on Windows
pip install -r requirements/phase1-ingestion.txt
cp .env.example .env      # defaults work out of the box, no keys needed
```

### Run the test suite

```bash
pytest                        # everything, including the MikCil integration test
pytest -m "not integration"   # fast subset — no network / HF Hub calls
```

### Validate ingestion against real F1 radio + real transcriptions

```bash
python scripts/validate_ingestion_with_mikcil.py --n 5
```

This streams 5 rows from MikCil/f1-team-radio (no full dataset
download), decodes the audio, pushes it through the exact same storage
layer live ingestion uses, and prints each clip's reference
transcription for a sanity check. Output lands in
`data/raw/*.wav` and `data/manifests/mikcil_validation_manifest.jsonl`.

### Pull real OpenF1 audio

```bash
# 1. Find a session_key for a given GP/year:
python scripts/ingest_session.py find --year 2024 --session-name Race --country "Abu Dhabi"

# 2. Ingest team radio for that session (idempotent — safe to re-run):
python scripts/ingest_session.py ingest --session-key <SESSION_KEY> --max-clips 25
```

Output: audio files in `data/raw/`, one manifest row per clip in
`data/manifests/ingestion_manifest.jsonl` — this manifest is the
contract Phase 2 reads from.

## Handoff contract for Phase 2+

Every ingested clip (live OpenF1 or MikCil test data) is recorded as one
line of `data/manifests/*.jsonl`, matching
`src.ingestion.models.IngestedClipRecord`:

```json
{
  "clip_id": "9636_1_2024-12-08T13:21:04.123000+00:00",
  "source": "openf1",
  "driver_number": 1,
  "driver_id": "VER",
  "session_key": 9636,
  "grand_prix": "2024 Abu Dhabi Grand Prix",
  "timestamp": "2024-12-08T13:21:04.123000+00:00",
  "local_audio_path": "data/raw/9636_1_2024-12-08T13_21_04.123000+00_00.mp3",
  "duration_seconds": null,
  "reference_transcription": null
}
```

Phase 2 should read this file and treat `local_audio_path` as the input
to both the ASR and emotion pipelines. Don't change existing field
names without updating this README and `src/ingestion/models.py`
together.

## Phase 2 & 3 — AI Backend (Hybrid Kaggle Setup)

The AI backend uses a **hybrid architecture**: heavy GPU inference runs
on Kaggle's free T4 GPU, exposed as a public API via ngrok. The local
machine runs only the lightweight frontend and data ingestion.

### Quick start (Kaggle)

1. Upload `src/backend/kaggle_backend_server.ipynb` to [Kaggle](https://kaggle.com)
2. Enable **GPU T4 x2** in Settings → Accelerator
3. Get a free ngrok token from [ngrok.com](https://dashboard.ngrok.com/get-started/your-authtoken)
4. Paste it in Cell 2 of the notebook
5. Click **Run All** — the last cell prints your public API URL

### Smoke test (local)

```bash
python scripts/test_kaggle_api.py https://xxxx-yyyy.ngrok-free.app
# Or with a specific audio file:
python scripts/test_kaggle_api.py https://xxxx-yyyy.ngrok-free.app --audio data/raw/some_clip.wav
```

### API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/analyze` | Upload one audio file → `{transcript, stress_label, arousal, valence, ...}` |
| POST | `/analyze-batch` | Upload multiple audio files → array of results |
| GET | `/docs` | Interactive Swagger UI |

### Local backend (if you have a GPU)

If your laptop has a GPU, you can also run the backend locally:

```bash
pip install -r requirements/phase2-backend.txt
python -m src.backend.app.main
# or: uvicorn src.backend.app.main:app --host 0.0.0.0 --port 8000
```

## Attribution / usage notes

- [OpenF1](https://openf1.org) is an independent, community-run project,
  not affiliated with F1/FIA — free for non-commercial/educational use
  (this hackathon MVP qualifies), CC BY-NC-SA 4.0.
- [MikCil/f1-team-radio](https://huggingface.co/datasets/MikCil/f1-team-radio)
  is CC BY 4.0.
