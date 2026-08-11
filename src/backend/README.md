# Phase 2 — The Dual-Pipeline Backend (NOT YET IMPLEMENTED)

**Status:** scaffolding only. Do not build here until Phase 1 is signed off.

## Scope (per project brief)
Build a FastAPI or Flask backend with two independent pipelines:

- **Pipeline A (Speech-to-Text):** `openai/whisper-base` via a Hugging Face
  `pipeline("automatic-speech-recognition", ...)`.
- **Pipeline B (Emotion/Stress Detection):** `audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim`
  (outputs continuous Arousal / Valence / Dominance, not discrete labels —
  Phase 3 maps those to Stressed/Tired/Calm).

## Expected layout (create these when Phase 2 starts)
```
src/backend/
├── app/
│   ├── main.py                    # FastAPI() app, mounts routes
│   ├── pipelines/
│   │   ├── asr_pipeline.py        # loads openai/whisper-base
│   │   └── emotion_pipeline.py    # loads audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim
│   └── routes/
│       └── analyze.py             # POST /analyze -> {transcript, arousal, valence}
```

## Input contract from Phase 1
Read `data/manifests/ingestion_manifest.jsonl` (one JSON object per line,
schema = `src.ingestion.models.IngestedClipRecord`). Each row's
`local_audio_path` points to a playable audio file on disk — that's your
input to both pipelines. `reference_transcription` (present only for
`source == "mikcil_dataset"` rows) can be used to sanity-check Whisper's
output during development.

## requirements
Uncomment `requirements/phase2-backend.txt` when you start.
