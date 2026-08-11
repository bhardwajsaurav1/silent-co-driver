"""
POST /analyze — the single endpoint that Phase 4 (frontend) calls.

Accepts an uploaded audio file, runs both pipelines (ASR + emotion) in
sequence, maps the result to a stress label, and returns the unified
JSON payload defined in `src.logic.stress_mapper.AnalysisResult`.
"""
from __future__ import annotations

import io
import logging
import tempfile
import uuid
from pathlib import Path
from typing import Optional

import librosa
import numpy as np
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from src.backend.app.pipelines.asr_pipeline import ASRPipeline
from src.backend.app.pipelines.emotion_pipeline import EmotionPipeline
from src.logic.stress_mapper import build_analysis_result

logger = logging.getLogger(__name__)

router = APIRouter()

# Module-level singletons — initialised by `init_pipelines()` at
# startup (called from main.py's lifespan hook).
_asr: Optional[ASRPipeline] = None
_emotion: Optional[EmotionPipeline] = None

TARGET_SR = 16_000  # both models expect 16 kHz mono


def init_pipelines(asr: ASRPipeline, emotion: EmotionPipeline) -> None:
    """Inject already-loaded pipeline singletons (avoids re-loading
    per request). Called once from `main.py`."""
    global _asr, _emotion  # noqa: PLW0603
    _asr = asr
    _emotion = emotion


@router.post("/analyze")
async def analyze_audio(
    audio_file: UploadFile = File(...),
    clip_id: Optional[str] = Form(None),
    driver: Optional[str] = Form(None),
):
    """Run both ASR and emotion pipelines on the uploaded audio.

    Returns a JSON body matching `AnalysisResult.to_dict()`.
    """
    if _asr is None or _emotion is None:
        raise HTTPException(status_code=503, detail="Models not loaded yet.")

    # ── Read and decode audio ───────────────────────────────────────
    raw_bytes = await audio_file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Empty audio file.")

    try:
        waveform, sr = librosa.load(io.BytesIO(raw_bytes), sr=TARGET_SR, mono=True)
    except Exception as exc:
        logger.warning("Failed to decode uploaded audio: %s", exc)
        raise HTTPException(
            status_code=422, detail=f"Could not decode audio: {exc}"
        ) from exc

    # ── Pipeline A: Speech-to-Text ──────────────────────────────────
    try:
        transcript = _asr.transcribe(waveform, sampling_rate=TARGET_SR)
    except Exception as exc:
        logger.exception("ASR pipeline error")
        transcript = ""

    # ── Pipeline B: Emotion dimensions ──────────────────────────────
    try:
        emotion_scores = _emotion.predict(waveform, sampling_rate=TARGET_SR)
    except Exception as exc:
        logger.exception("Emotion pipeline error")
        raise HTTPException(
            status_code=500, detail=f"Emotion model failed: {exc}"
        ) from exc

    # ── Phase 3: Merge + map label ──────────────────────────────────
    result = build_analysis_result(
        clip_id=clip_id or str(uuid.uuid4())[:8],
        driver=driver,
        transcript=transcript,
        arousal=emotion_scores.arousal,
        dominance=emotion_scores.dominance,
        valence=emotion_scores.valence,
    )
    return result.to_dict()
