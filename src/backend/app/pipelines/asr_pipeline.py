"""
Pipeline A — Automatic Speech Recognition (ASR) via openai/whisper-base.

Wraps HuggingFace's `pipeline('automatic-speech-recognition')` behind a
thin class so the FastAPI route only depends on `.transcribe()` and never
touches transformers internals directly — makes swapping Whisper sizes
(tiny → base → small) a one-line config change.
"""
from __future__ import annotations

import logging
from typing import Optional, Union

import numpy as np
import torch
from transformers import pipeline as hf_pipeline

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "openai/whisper-base"


class ASRPipeline:
    """Lazy-loaded Whisper ASR wrapper."""

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        device: Optional[str] = None,
    ):
        self.model_name = model_name
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self._pipe = None  # lazy
        logger.info(
            "ASRPipeline configured: model=%s device=%s (not loaded yet)",
            self.model_name, self.device,
        )

    def load(self) -> None:
        """Eagerly load the model into memory / GPU."""
        if self._pipe is not None:
            return
        logger.info("Loading ASR model %s on %s ...", self.model_name, self.device)
        self._pipe = hf_pipeline(
            "automatic-speech-recognition",
            model=self.model_name,
            device=self.device,
        )
        logger.info("ASR model loaded.")

    @property
    def pipe(self):
        if self._pipe is None:
            self.load()
        return self._pipe

    def transcribe(
        self,
        audio: Union[np.ndarray, str],
        sampling_rate: int = 16_000,
    ) -> str:
        """Run ASR on a numpy waveform or a file path.

        Parameters
        ----------
        audio : np.ndarray | str
            Either a 1-D float32 waveform at `sampling_rate` Hz, or
            an absolute path to a .wav/.mp3 file.
        sampling_rate : int
            Only used when `audio` is an ndarray (ignored for file paths,
            Whisper resamples internally).

        Returns
        -------
        str
            The transcribed text.
        """
        if isinstance(audio, np.ndarray):
            # Whisper expects {"raw": array, "sampling_rate": int}
            result = self.pipe({"raw": audio, "sampling_rate": sampling_rate})
        else:
            result = self.pipe(audio)
        return result.get("text", "").strip()
