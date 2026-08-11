"""
Phase 3 — Stress-label mapping.

Maps the continuous Arousal (A) and Valence (V) dimensions from the
audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim model to one of
three discrete driver-state labels used by the frontend:

  * "Stressed"  — high arousal + negative valence (shouting, angry, panicked)
  * "Tired"     — low arousal + negative valence  (flat, exhausted, disengaged)
  * "Calm"      — positive or neutral valence      (focused, collected)

Thresholds are intentionally exposed as module-level constants so the
team can tune them against real F1 radio samples before the demo.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal, Optional

# ── Tunable thresholds ──────────────────────────────────────────────
# The emotion model outputs values in roughly [0, 1] for each dim.
# Centre is ~0.5; above = high, below = low.
AROUSAL_HIGH_THRESHOLD: float = 0.55
VALENCE_NEGATIVE_THRESHOLD: float = 0.45
AROUSAL_LOW_THRESHOLD: float = 0.40

StressLabel = Literal["Stressed", "Tired", "Calm"]


@dataclass
class AnalysisResult:
    """Unified output of Phase 2 (ASR + emotion) and Phase 3 (label mapping).
    This is the JSON shape the frontend (Phase 4) consumes."""

    clip_id: str
    driver: Optional[str]
    transcript: str
    arousal: float
    dominance: float
    valence: float
    stress_label: StressLabel
    confidence_note: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


def map_stress_label(
    arousal: float,
    valence: float,
    *,
    arousal_high: float = AROUSAL_HIGH_THRESHOLD,
    valence_neg: float = VALENCE_NEGATIVE_THRESHOLD,
    arousal_low: float = AROUSAL_LOW_THRESHOLD,
) -> StressLabel:
    """Quadrant-style heuristic.

    Parameters
    ----------
    arousal, valence : float
        Raw model outputs, expected in [0, 1].
    arousal_high, valence_neg, arousal_low : float
        Override thresholds for unit-testing or experimentation.

    Returns
    -------
    StressLabel
        One of 'Stressed', 'Tired', or 'Calm'.
    """
    if arousal >= arousal_high and valence < valence_neg:
        return "Stressed"
    if arousal <= arousal_low and valence < valence_neg:
        return "Tired"
    return "Calm"


def build_analysis_result(
    clip_id: str,
    driver: Optional[str],
    transcript: str,
    arousal: float,
    dominance: float,
    valence: float,
) -> AnalysisResult:
    """Convenience constructor that derives the stress label automatically."""
    label = map_stress_label(arousal, valence)
    note = None
    # Flag edge cases for the frontend
    if not transcript or transcript.strip() == "":
        note = "No speech detected — stress label based on audio signal only."
    return AnalysisResult(
        clip_id=clip_id,
        driver=driver,
        transcript=transcript,
        arousal=round(arousal, 4),
        dominance=round(dominance, 4),
        valence=round(valence, 4),
        stress_label=label,
        confidence_note=note,
    )
