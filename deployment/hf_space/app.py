import os
import json
import uuid
import torch
import torch.nn as nn
import librosa
import numpy as np
import gradio as gr
import spaces
from faster_whisper import WhisperModel
from transformers import Wav2Vec2FeatureExtractor
from transformers.models.wav2vec2.modeling_wav2vec2 import Wav2Vec2Model, Wav2Vec2PreTrainedModel

# ─── Configuration ───
ASR_MODEL = "large-v3-turbo"
EMOTION_MODEL = "audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim"
TARGET_SR = 16000

AROUSAL_HIGH = 0.55
VALENCE_NEG  = 0.45
AROUSAL_LOW  = 0.40

# faster-whisper uses CTranslate2 which has its own CUDA context —
# ZeroGPU only patches PyTorch, so we run ASR on CPU with int8
# (CTranslate2's int8 CPU kernels are highly optimized and still fast).
ASR_DEVICE = "cpu"
ASR_COMPUTE_TYPE = "int8"
BEAM_SIZE = 5

# ─── Emotion Model Definition ───
class RegressionHead(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.dense = nn.Linear(config.hidden_size, config.hidden_size)
        self.dropout = nn.Dropout(config.final_dropout)
        self.out_proj = nn.Linear(config.hidden_size, config.num_labels)

    def forward(self, features, **kwargs):
        x = features
        x = self.dropout(x)
        x = self.dense(x)
        x = torch.tanh(x)
        x = self.dropout(x)
        x = self.out_proj(x)
        return x

class EmotionModel(Wav2Vec2PreTrainedModel):
    def __init__(self, config):
        super().__init__(config)
        self.config = config
        self.wav2vec2 = Wav2Vec2Model(config)
        self.classifier = RegressionHead(config)
        self.post_init()

    def forward(self, input_values, attention_mask=None, **kwargs):
        outputs = self.wav2vec2(input_values, attention_mask=attention_mask)
        hidden_states = outputs[0]
        hidden_states = torch.mean(hidden_states, dim=1)
        logits = self.classifier(hidden_states)
        return hidden_states, logits

# ─── Load Models ───
print(f"Loading faster-whisper {ASR_MODEL} on {ASR_DEVICE} ({ASR_COMPUTE_TYPE})...")
asr_model = WhisperModel(ASR_MODEL, device=ASR_DEVICE, compute_type=ASR_COMPUTE_TYPE)
print("ASR model loaded.")

print("Loading Emotion model...")
emotion_feature_extractor = Wav2Vec2FeatureExtractor.from_pretrained(EMOTION_MODEL)
emotion_model = EmotionModel.from_pretrained(EMOTION_MODEL)
emotion_model.eval()
print("Models loaded successfully.")

def map_stress_label(arousal: float, valence: float) -> str:
    if arousal >= AROUSAL_HIGH and valence < VALENCE_NEG:
        return "Stressed"
    if arousal <= AROUSAL_LOW and valence < VALENCE_NEG:
        return "Tired"
    return "Calm"

def run_asr(audio_array, sr=16000):
    """Run faster-whisper (large-v3-turbo) on a numpy waveform."""
    segments, info = asr_model.transcribe(
        audio_array,
        language="en",
        beam_size=BEAM_SIZE,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
    )
    text = "".join(segment.text for segment in segments).strip()
    return text

# ─── The ZeroGPU Function ───
@spaces.GPU
def analyze_audio_api(audio_filepath: str, clip_id: str = "", driver: str = "") -> str:
    if not audio_filepath:
        return json.dumps({"error": "No audio file provided"})

    # Decode audio
    try:
        waveform, sr = librosa.load(audio_filepath, sr=TARGET_SR, mono=True)
    except Exception as e:
        return json.dumps({"error": f"Failed to load audio: {str(e)}"})

    if len(waveform) == 0:
        return json.dumps({"error": "Empty audio file"})

    # 1. ASR (runs on CPU via CTranslate2 — independent of ZeroGPU)
    transcript = run_asr(waveform, sr=TARGET_SR)

    # 2. Emotion (runs on ZeroGPU via PyTorch)
    inputs = emotion_feature_extractor(
        waveform, sampling_rate=TARGET_SR,
        return_tensors="pt", padding=True,
    )
    device = "cuda" if torch.cuda.is_available() else "cpu"
    inputs = {k: v.to(device) for k, v in inputs.items()}
    emotion_model_device = emotion_model.to(device)

    with torch.no_grad():
        outputs = emotion_model_device(**inputs)

    if hasattr(outputs, 'logits'):
        preds = outputs.logits.cpu().numpy()[0]
    elif isinstance(outputs, dict) and 'logits' in outputs:
        preds = outputs['logits'].cpu().numpy()[0]
    else:
        preds = outputs[1].cpu().numpy()[0]

    arousal, dominance, valence = float(preds[0]), float(preds[1]), float(preds[2])
    stress_label = map_stress_label(arousal, valence)

    result = {
        "clip_id": clip_id or str(uuid.uuid4())[:8],
        "driver": driver,
        "transcript": transcript,
        "arousal": round(arousal, 4),
        "dominance": round(dominance, 4),
        "valence": round(valence, 4),
        "stress_label": stress_label,
        "confidence_note": "No speech detected — stress label based on audio signal only." if not transcript else None,
    }
    return json.dumps(result)


# ─── Gradio Interface ───
demo = gr.Interface(
    fn=analyze_audio_api,
    inputs=[
        gr.Audio(type="filepath", label="Upload F1 Radio Clip"),
        gr.Textbox(label="Clip ID (Optional)"),
        gr.Textbox(label="Driver (Optional)")
    ],
    outputs=gr.JSON(label="Analysis Result"),
    title="Silent Co-Driver API (ZeroGPU)",
    description="F1 team-radio analysis: faster-whisper large-v3-turbo STT + Wav2Vec2 emotion/stress detection. Use /api/predict via gradio_client."
)

if __name__ == "__main__":
    demo.launch()
