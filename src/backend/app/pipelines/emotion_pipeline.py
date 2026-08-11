"""
Pipeline B — Emotion dimension extraction via
audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim.

This model outputs three *continuous* dimensions per audio clip:
  • Arousal  — how activated/excited the speaker sounds  (0 = calm → 1 = agitated)
  • Dominance — perceived control in the voice            (0 = submissive → 1 = dominant)
  • Valence  — emotional positivity                       (0 = negative → 1 = positive)

Phase 3 (`src.logic.stress_mapper`) converts these into the discrete
"Stressed / Tired / Calm" label the frontend displays.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import numpy as np
import torch
from transformers import Wav2Vec2FeatureExtractor

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim"
EXPECTED_SAMPLE_RATE = 16_000


@dataclass
class EmotionScores:
    """Raw dimensional output from the emotion model."""
    arousal: float
    dominance: float
    valence: float


class EmotionPipeline:
    """Lazy-loaded wav2vec2 emotion-dimension wrapper."""

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        device: Optional[str] = None,
    ):
        self.model_name = model_name
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self._model = None
        self._feature_extractor = None
        logger.info(
            "EmotionPipeline configured: model=%s device=%s (not loaded yet)",
            self.model_name, self.device,
        )

    def load(self) -> None:
        """Eagerly load model + feature extractor."""
        if self._model is not None:
            return
        logger.info("Loading emotion model %s on %s ...", self.model_name, self.device)

        self._feature_extractor = Wav2Vec2FeatureExtractor.from_pretrained(
            self.model_name
        )

        # The audeering model ships custom modelling code on the Hub;
        # trust_remote_code=True lets transformers load it.
        from transformers import AutoModel
        self._model = AutoModel.from_pretrained(
            self.model_name, trust_remote_code=True
        )
        self._model.to(self.device)
        self._model.eval()
        logger.info("Emotion model loaded.")

    @property
    def model(self):
        if self._model is None:
            self.load()
        return self._model

    @property
    def feature_extractor(self):
        if self._feature_extractor is None:
            self.load()
        return self._feature_extractor

    def predict(self, audio: np.ndarray, sampling_rate: int = EXPECTED_SAMPLE_RATE) -> EmotionScores:
        """Return arousal/dominance/valence for a single waveform.

        Parameters
        ----------
        audio : np.ndarray
            1-D float32 waveform at `sampling_rate` Hz.
        sampling_rate : int
            Must match what the model expects (16 kHz).

        Returns
        -------
        EmotionScores
        """
        inputs = self.feature_extractor(
            audio,
            sampling_rate=sampling_rate,
            return_tensors="pt",
            padding=True,
        )
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self.model(**inputs)

        # The model returns a dict or ModelOutput with a `logits` tensor
        # of shape (batch, 3) -> [arousal, dominance, valence].
        if hasattr(outputs, "logits"):
            preds = outputs.logits.cpu().numpy()[0]
        elif isinstance(outputs, dict) and "logits" in outputs:
            preds = outputs["logits"].cpu().numpy()[0]
        else:
            # Some versions return a plain tuple — first element is the
            # regression head output.
            preds = outputs[0].cpu().numpy()[0]

        return EmotionScores(
            arousal=float(preds[0]),
            dominance=float(preds[1]),
            valence=float(preds[2]),
        )
