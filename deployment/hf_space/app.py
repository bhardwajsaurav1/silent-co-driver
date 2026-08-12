import os
import json
import uuid
import torch
import torch.nn as nn
import librosa
import gradio as gr
import spaces
from transformers import pipeline as hf_pipeline
from transformers import Wav2Vec2FeatureExtractor
from transformers.models.wav2vec2.modeling_wav2vec2 import Wav2Vec2Model, Wav2Vec2PreTrainedModel

# ─── Configuration ───
ASR_MODEL = "openai/whisper-base"
EMOTION_MODEL = "audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim"
TARGET_SR = 16000

AROUSAL_HIGH = 0.55
VALENCE_NEG  = 0.45
AROUSAL_LOW  = 0.40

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

# ─── Load Models (CPU Memory) ───
# ZeroGPU will automatically move them to GPU during execution
print("Loading ASR model...")
asr_pipe = hf_pipeline("automatic-speech-recognition", model=ASR_MODEL)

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

    # 1. ASR
    # With pipeline, if device is available on GPU, it should ideally use it.
    # We can explicitly pass device="cuda" but ZeroGPU handles the patch.
    asr_res = asr_pipe({"raw": waveform, "sampling_rate": TARGET_SR}, return_timestamps=True)
    transcript = asr_res.get("text", "").strip()

    # 2. Emotion
    inputs = emotion_feature_extractor(
        waveform, sampling_rate=TARGET_SR,
        return_tensors="pt", padding=True,
    )
    # Move inputs to CUDA if available (ZeroGPU provides cuda)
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
        "confidence_note": "No speech detected" if not transcript else None,
    }
    return json.dumps(result)


# ─── Gradio Interface ───
# We define a simple interface just to expose the API endpoint.
# The UI itself is a basic file uploader for debugging.

demo = gr.Interface(
    fn=analyze_audio_api,
    inputs=[
        gr.Audio(type="filepath", label="Upload F1 Radio Clip"),
        gr.Textbox(label="Clip ID (Optional)"),
        gr.Textbox(label="Driver (Optional)")
    ],
    outputs=gr.JSON(label="Analysis Result"),
    title="Silent Co-Driver API (ZeroGPU)",
    description="This space exposes a fast API for the Silent Co-Driver dashboard. Use `/api/predict` via gradio_client."
)

if __name__ == "__main__":
    demo.launch()
