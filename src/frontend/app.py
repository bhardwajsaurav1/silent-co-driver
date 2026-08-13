"""
🏎️ Silent Co-Driver — Streamlit Dashboard
Faithfully mirrors the React frontend design system.
"""
from __future__ import annotations

import io
import json
import os
import random
import sys
import tempfile
from pathlib import Path

os.environ["PYTHONIOENCODING"] = "utf-8"
if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

import numpy as np
import pandas as pd
import requests
import soundfile as sf
import streamlit as st
from dotenv import load_dotenv
import plotly.graph_objects as go

# ─── Env ────────────────────────────────────────────────────────
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

# ─── Page Config ────────────────────────────────────────────────
st.set_page_config(
    page_title="Silent Co-Driver | F1 Radio Mood Analysis",
    page_icon="🏎️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── CSS — mirrors React design tokens exactly ──────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=Inter:wght@400;500;600;700&display=swap');

:root {
  --racing-500: #e10600;
  --racing-400: #ff5b5b;
  --carbon-950: #0a0a0d;
  --carbon-900: #121216;
  --carbon-800: #1a1a1f;
  --carbon-700: #26262b;
  --carbon-600: #34343a;
  --carbon-500: #4a4a52;
  --carbon-400: #6b6b75;
  --carbon-300: #9a9aa3;
  --carbon-200: #c9c9cf;
  --carbon-100: #e7e7ea;
  --amber-400:  #fbbf24;
  --amber-500:  #f59e0b;
  --emerald-400: #34d399;
  --emerald-500: #10b981;
  --blue-400: #60a5fa;
}

html, body, .stApp {
  background-color: var(--carbon-950) !important;
  background-image:
    linear-gradient(to bottom, rgba(225, 6, 0, 0.04), transparent 280px),
    radial-gradient(ellipse 70% 40% at 50% -5%, rgba(225, 6, 0, 0.08), transparent),
    linear-gradient(rgba(38, 38, 43, 0.4) 1px, transparent 1px),
    linear-gradient(90deg, rgba(38, 38, 43, 0.4) 1px, transparent 1px) !important;
  background-size: 100% 100%, 100% 100%, 48px 48px, 48px 48px !important;
  background-attachment: fixed !important;
  font-family: 'Inter', system-ui, sans-serif !important;
  color: var(--carbon-100) !important;
}

#MainMenu, footer, header { visibility: hidden !important; }
.stDeployButton { display: none !important; }

.main .block-container {
  max-width: 1024px !important;
  padding: 0 24px 24px 24px !important;
}

/* Sticky header */
.scd-header {
  position: sticky; top: 0; z-index: 30;
  border-bottom: 1px solid var(--carbon-700);
  background: rgba(10, 10, 13, 0.85);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  padding: 0 24px;
  margin: 0 -24px 20px -24px;
}
.scd-header-inner {
  max-width: 1024px; margin: 0 auto;
  height: 64px; display: flex;
  align-items: center; justify-content: space-between; gap: 16px;
}
.scd-logo-row { display: flex; align-items: center; gap: 12px; }
.scd-logo-icon {
  width: 36px; height: 36px; background: var(--racing-500);
  border-radius: 8px; display: flex; align-items: center; justify-content: center;
  box-shadow: 0 0 0 1px rgba(225,6,0,0.4), 0 0 24px -4px rgba(225,6,0,0.25);
  font-size: 1rem; color: white; font-weight: 700; font-family: 'JetBrains Mono',monospace;
}
.scd-title {
  font-family: 'JetBrains Mono', monospace;
  font-size: 1.1rem; font-weight: 700; letter-spacing: 0.18em;
  color: white; margin: 0; line-height: 1.2;
}
.scd-subtitle {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px; letter-spacing: 0.22em;
  color: var(--carbon-300); margin: 0; text-transform: uppercase;
}
.scd-status-pill {
  display: flex; align-items: center; gap: 10px;
  border: 1px solid var(--carbon-700); background: rgba(18,18,22,0.8);
  border-radius: 100px; padding: 6px 14px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px; letter-spacing: 0.16em; color: var(--carbon-200);
}
.scd-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.scd-dot-red    { background: var(--racing-500); }
.scd-dot-green  { background: var(--emerald-500); }
.scd-dot-amber  { background: var(--amber-500); animation: pulse-soft 2s ease-in-out infinite; }
@keyframes pulse-soft { 0%,100%{opacity:1} 50%{opacity:0.5} }

/* Section Card */
.scd-card {
  position: relative; overflow: hidden;
  border-radius: 8px; border: 1px solid var(--carbon-700);
  background: rgba(18, 18, 22, 0.5);
  box-shadow: inset 0 1px 0 0 rgba(255,255,255,0.03);
  margin-bottom: 16px;
}
.scd-card::before {
  content: ''; position: absolute; left: 0; top: 0;
  height: 100%; width: 3px; background: rgba(225, 6, 0, 0.7);
}
.scd-card-header {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; border-bottom: 1px solid rgba(38,38,43,0.6);
  padding: 10px 20px;
}
.scd-card-title-row { display: flex; align-items: center; gap: 10px; }
.scd-card-icon { color: var(--racing-500); font-size: 14px; }
.scd-card-title {
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px; font-weight: 600; letter-spacing: 0.2em;
  color: var(--carbon-200); margin: 0; text-transform: uppercase;
}
.scd-card-badge {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px; letter-spacing: 0.16em; color: var(--carbon-500);
}
.scd-card-body { padding: 20px; }

/* Driver */
.scd-driver-row { display: flex; align-items: center; gap: 20px; }
.scd-driver-num {
  font-family: 'JetBrains Mono', monospace; font-size: 2.5rem; font-weight: 700;
  color: var(--racing-500); min-width: 56px; text-align: center; line-height: 1;
}
.scd-driver-name {
  font-family: 'Inter', sans-serif; font-size: 1.6rem; font-weight: 700;
  color: white; margin: 0; line-height: 1.2; text-transform: uppercase; letter-spacing: 1px;
}
.scd-driver-team { font-family: 'JetBrains Mono', monospace; font-size: 11px; color: var(--carbon-400); margin-top: 4px; }
.scd-driver-code {
  display: inline-block; background: var(--carbon-800); color: var(--racing-400);
  border-radius: 4px; padding: 2px 6px; font-size: 10px; font-weight: 600;
  margin-right: 6px; letter-spacing: 1px;
}

/* Demo banner */
.scd-demo-banner {
  display: flex; align-items: center; gap: 8px;
  border: 1px solid rgba(245,158,11,0.3); background: rgba(245,158,11,0.05);
  border-radius: 6px; padding: 8px 16px; margin-bottom: 16px;
}
.scd-demo-badge {
  font-family: 'JetBrains Mono', monospace; font-size: 10px;
  letter-spacing: 0.18em; color: var(--amber-400); font-weight: 700;
}
.scd-demo-text { font-size: 12px; color: var(--carbon-300); }

/* Transcript */
.scd-transcript-meta {
  display: flex; align-items: center; gap: 8px;
  font-family: 'JetBrains Mono', monospace; font-size: 10px;
  letter-spacing: 0.16em; color: var(--carbon-400); margin-bottom: 12px;
}
.scd-transcript-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--racing-500); display: inline-block; }
.scd-transcript-code { background: var(--carbon-800); color: var(--racing-400); border-radius: 4px; padding: 2px 6px; font-size: 10px; }
.scd-transcript-box { position: relative; border-radius: 6px; border: 1px solid var(--carbon-700); background: rgba(26,26,31,0.4); padding: 16px; }
.scd-transcript-quote { position: absolute; right: 12px; top: 12px; font-size: 2.5rem; line-height: 1; color: rgba(38,38,43,0.7); font-family: serif; user-select: none; }
.scd-transcript-text { font-size: 1.1rem; line-height: 1.6; color: var(--carbon-100); padding-right: 32px; margin: 0; }
.scd-confidence-note { margin-top: 10px; font-family: 'JetBrains Mono', monospace; font-size: 10px; letter-spacing: 0.12em; color: var(--carbon-500); line-height: 1.6; }

/* Mood */
.scd-mood-box { display: flex; flex-direction: column; align-items: center; justify-content: center; border-radius: 6px; padding: 24px 16px; border: 1px solid; transition: all 0.5s; }
.scd-mood-stressed { border-color: rgba(225,6,0,0.6); background: rgba(225,6,0,0.05); box-shadow: 0 0 24px -6px rgba(225,6,0,0.5); }
.scd-mood-tired { border-color: rgba(245,158,11,0.5); background: rgba(245,158,11,0.05); box-shadow: 0 0 24px -6px rgba(245,158,11,0.4); }
.scd-mood-calm { border-color: rgba(16,185,129,0.5); background: rgba(16,185,129,0.05); box-shadow: 0 0 24px -6px rgba(16,185,129,0.4); }
.scd-mood-unknown { border-color: var(--carbon-700); background: transparent; }
.scd-mood-label { font-family: 'JetBrains Mono', monospace; font-size: 10px; letter-spacing: 0.2em; color: var(--carbon-400); margin-bottom: 6px; display: flex; align-items: center; gap: 8px; }
.scd-mood-label-dot { width: 6px; height: 6px; border-radius: 50%; display: inline-block; }
.scd-mood-value { font-family: 'JetBrains Mono', monospace; font-size: 2.5rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; }
.scd-mood-val-stressed { color: var(--racing-400); }
.scd-mood-val-tired    { color: var(--amber-400); }
.scd-mood-val-calm     { color: var(--emerald-400); }
.scd-mood-val-unknown  { color: var(--carbon-400); }

/* Metric bars */
.scd-metric-row { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.scd-metric-label { font-family: 'JetBrains Mono', monospace; font-size: 10px; letter-spacing: 0.16em; color: var(--carbon-400); width: 80px; flex-shrink: 0; }
.scd-metric-track { flex: 1; height: 6px; border-radius: 3px; background: var(--carbon-700); overflow: hidden; }
.scd-metric-fill { height: 100%; border-radius: 3px; transition: width 0.7s ease-out; }
.scd-metric-val { font-family: 'JetBrains Mono', monospace; font-size: 12px; color: var(--carbon-100); width: 48px; text-align: right; flex-shrink: 0; }

/* File uploader */
div[data-testid="stFileUploader"] > section {
  background: rgba(26,26,31,0.4) !important;
  border: 1px dashed var(--carbon-600) !important;
  border-radius: 6px !important; padding: 16px !important; transition: border-color 0.2s;
}
div[data-testid="stFileUploader"] > section:hover { border-color: var(--racing-500) !important; }
div[data-testid="stFileUploader"] small,
div[data-testid="stFileUploader"] span,
div[data-testid="stFileUploader"] p {
  font-family: 'JetBrains Mono', monospace !important;
  font-size: 11px !important; color: var(--carbon-400) !important;
}

/* Buttons */
.stButton > button {
  font-family: 'JetBrains Mono', monospace !important;
  font-size: 11px !important; letter-spacing: 0.16em !important;
  border-radius: 6px !important; transition: all 0.15s !important;
}
.stButton > button[kind="primary"] {
  background: var(--racing-500) !important; border-color: var(--racing-500) !important; color: white !important;
}
.stButton > button[kind="primary"]:hover { background: #c00500 !important; border-color: #c00500 !important; }
.stButton > button[kind="secondary"] { background: var(--carbon-800) !important; border: 1px solid var(--carbon-600) !important; color: var(--carbon-200) !important; }
.stButton > button[kind="secondary"]:hover { border-color: var(--carbon-500) !important; }

audio { width: 100% !important; border-radius: 6px !important; }

.stTextInput > div > div > input {
  background: var(--carbon-950) !important; border: 1px solid var(--carbon-700) !important;
  color: var(--carbon-200) !important; font-family: 'JetBrains Mono', monospace !important;
  font-size: 12px !important; border-radius: 6px !important;
}
.stTextInput > div > div > input:focus {
  border-color: var(--racing-500) !important; box-shadow: 0 0 0 1px var(--racing-500) !important;
}

.scd-footer { border-top: 1px solid var(--carbon-800); padding-top: 16px; margin-top: 24px; text-align: center; font-family: 'JetBrains Mono', monospace; font-size: 10px; letter-spacing: 0.16em; color: var(--carbon-600); }

.scd-error { display: flex; align-items: flex-start; gap: 8px; border: 1px solid rgba(225,6,0,0.4); background: rgba(225,6,0,0.05); border-radius: 6px; padding: 10px 14px; margin-top: 8px; }
.scd-error-text { font-size: 13px; color: var(--racing-400); }
</style>
""", unsafe_allow_html=True)


# ─── Driver data ────────────────────────────────────────────────
DRIVER_MAP = {
    "VERMAX01": {"name": "Max Verstappen",  "num": 1,  "code": "VER", "team": "Oracle Red Bull Racing"},
    "HAMLER01": {"name": "Lewis Hamilton",  "num": 44, "code": "HAM", "team": "Mercedes"},
    "LECCHA01": {"name": "Charles Leclerc", "num": 16, "code": "LEC", "team": "Ferrari"},
    "NORLAN01": {"name": "Lando Norris",    "num": 4,  "code": "NOR", "team": "McLaren"},
    "SAINCAR01":{"name": "Carlos Sainz",    "num": 55, "code": "SAI", "team": "Ferrari"},
    "RUSGER01": {"name": "George Russell",  "num": 63, "code": "RUS", "team": "Mercedes"},
    "PIAOCS01": {"name": "Oscar Piastri",   "num": 81, "code": "PIA", "team": "McLaren"},
    "ALOFER01": {"name": "Fernando Alonso", "num": 14, "code": "ALO", "team": "Aston Martin"},
    "STRLAN01": {"name": "Lance Stroll",    "num": 18, "code": "STR", "team": "Aston Martin"},
    "GASPIA01": {"name": "Pierre Gasly",    "num": 10, "code": "GAS", "team": "Alpine"},
    "OCOEST01": {"name": "Esteban Ocon",    "num": 31, "code": "OCO", "team": "Alpine"},
    "TSUYU01":  {"name": "Yuki Tsunoda",    "num": 22, "code": "TSU", "team": "RB"},
    "RICDAN01": {"name": "Daniel Ricciardo","num": 3,  "code": "RIC", "team": "RB"},
    "HULNIC01": {"name": "Nico Hulkenberg", "num": 27, "code": "HUL", "team": "Haas"},
    "BOTVAL01": {"name": "Valtteri Bottas", "num": 77, "code": "BOT", "team": "Kick Sauber"},
    "ZHOGUN01": {"name": "Guanyu Zhou",     "num": 24, "code": "ZHO", "team": "Kick Sauber"},
    "MAGNKE01": {"name": "Kevin Magnussen", "num": 20, "code": "MAG", "team": "Haas"},
    "ALBALE01": {"name": "Alex Albon",      "num": 23, "code": "ALB", "team": "Williams"},
    "SARLOG01": {"name": "Logan Sargeant",  "num": 2,  "code": "SAR", "team": "Williams"},
    "LAWLIA01": {"name": "Liam Lawson",     "num": 40, "code": "LAW", "team": "AlphaTauri"},
    "BREHAR01": {"name": "Brendon Hartley", "num": 28, "code": "HAR", "team": "Toro Rosso"},
}


@st.cache_resource(show_spinner=False)
def load_f1_dataset():
    from datasets import load_from_disk
    p = Path("datasets/f1-team-radio")
    if not p.exists():
        return None
    return load_from_disk(str(p))["train"]


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_lap_data(driver_number: int) -> pd.DataFrame | None:
    try:
        r = requests.get(
            f"https://api.openf1.org/v1/laps?session_key=latest&driver_number={driver_number}",
            timeout=10
        )
        if r.status_code == 200 and r.json():
            df = pd.DataFrame(r.json())
            df = df.dropna(subset=["lap_duration", "lap_number"])
            df = df[df["lap_duration"] > 30]
            return df.sort_values("lap_number").reset_index(drop=True)
    except Exception:
        pass
    return None


def audio_array_to_wav_bytes(arr: np.ndarray, sr: int) -> bytes:
    buf = io.BytesIO()
    sf.write(buf, arr, sr, format="WAV", subtype="PCM_16")
    buf.seek(0)
    return buf.read()


DEFAULT_HF_SPACE = os.getenv("HF_SPACE", "vr3g/Silent-Co-driver")


def _normalize_hf_url(url: str) -> str:
    if not url:
        return DEFAULT_HF_SPACE
    url = url.strip().rstrip("/")
    if "huggingface.co/spaces/" in url:
        return url.split("huggingface.co/spaces/")[-1]
    return url


def _is_ngrok_or_local(url: str) -> bool:
    return any(k in url for k in ("ngrok", "localhost", "127.0.0.1"))


def check_backend_health(url: str, hf_token: str | None = None) -> bool:
    try:
        if not url: return False
        if _is_ngrok_or_local(url):
            r = requests.get(f"{url}/health",
                             headers={"ngrok-skip-browser-warning": "true"}, timeout=8)
            return r.status_code == 200
        else:
            from gradio_client import Client
            Client(_normalize_hf_url(url), hf_token=hf_token)
            return True
    except Exception:
        return False


def _send_to_url(url: str, audio_bytes: bytes, clip_id: str, driver: str, hf_token: str | None) -> dict:
    if not url: raise ValueError("URL is empty")
    if _is_ngrok_or_local(url):
        r = requests.post(
            f"{url}/analyze",
            headers={"ngrok-skip-browser-warning": "true"},
            files={"audio_file": ("clip.wav", audio_bytes, "audio/wav")},
            data={"clip_id": clip_id, "driver": driver},
            timeout=120,
        )
        r.raise_for_status()
        return r.json()
    else:
        from gradio_client import Client, handle_file
        hf_id = _normalize_hf_url(url)
        tmp = ""
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                f.write(audio_bytes)
                tmp = f.name
            client = Client(hf_id, hf_token=hf_token)
            info = client.view_api(return_format="dict")
            named = info.get("named_endpoints", {})
            unnamed = info.get("unnamed_endpoints", {})
            api_name = (list(named.keys())[0] if named
                        else list(unnamed.keys())[0] if unnamed
                        else "/predict")
            res = client.predict(handle_file(tmp), clip_id, driver, api_name=api_name)
            return json.loads(res) if isinstance(res, str) else res
        finally:
            if tmp and os.path.exists(tmp):
                os.remove(tmp)

def send_audio_for_analysis(hf_url: str, ngrok_url: str, audio_bytes: bytes,
                             clip_id: str = "", driver: str = "",
                             hf_token: str | None = None) -> dict:
    error_msg = ""
    if hf_url:
        try:
            return _send_to_url(hf_url, audio_bytes, clip_id, driver, hf_token)
        except Exception as e:
            error_msg += f"HF Error: {e}. "
    
    if ngrok_url:
        try:
            return _send_to_url(ngrok_url, audio_bytes, clip_id, driver, hf_token)
        except Exception as e:
            error_msg += f"Ngrok Error: {e}. "
            
    raise RuntimeError(f"Both backends failed. {error_msg}")


# ─── Default demo data ──────────────────────────────────────────
DEMO_DRIVER_ID = "VERMAX01"
DEMO_ANALYSIS = {
    "clip_id": "demo-ver-lap42",
    "driver": "VER",
    "transcript": "The rear tyres are completely gone. I cannot drive this anymore.",
    "arousal": 0.740,
    "valence": 0.280,
    "dominance": 0.610,
    "acoustic_stress_label": "STRESSED",
    "stress_label": "STRESSED",
    "stress_label_source": "text",
    "stress_label_confidence": "high",
    "text_emotion": "angry",
    "text_emotion_topk": [{"label": "angry", "similarity": 0.85}],
    "confidence_note": None,
    "isDemo": True,
}


# ─── Session state init ─────────────────────────────────────────
defaults = {
    "hf_backend_url": DEFAULT_HF_SPACE,
    "ngrok_backend_url": "https://professed-unsworn-musky.ngrok-free.dev",
    "analysis_result": DEMO_ANALYSIS,
    "dataset_clip_idx": None,
    "error_msg": None,
    "hf_status": "checking",
    "ngrok_status": "checking",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

hf_token = os.getenv("HF_TOKEN") or None

# Auto-ping backend once per session
if st.session_state.hf_status == "checking":
    ok_hf = check_backend_health(st.session_state.hf_backend_url, hf_token)
    st.session_state.hf_status = "connected" if ok_hf else "disconnected"
if st.session_state.ngrok_status == "checking":
    ok_ngrok = check_backend_health(st.session_state.ngrok_backend_url, hf_token)
    st.session_state.ngrok_status = "connected" if ok_ngrok else "disconnected"


# ─── Resolve active clip ────────────────────────────────────────
dataset = load_f1_dataset()
active_driver_id = DEMO_DRIVER_ID
active_audio: bytes | None = None
active_filename = "demo-ver-lap42.wav"
active_clip_id = st.session_state.analysis_result.get("clip_id", "demo-ver-lap42")

uploaded = st.session_state.get("uploaded_audio_file")
if uploaded is not None:
    active_audio = uploaded.getvalue()
    active_filename = uploaded.name
    for did, meta in DRIVER_MAP.items():
        if meta["code"].lower() in active_filename.lower():
            active_driver_id = did
            break
    active_clip_id = f"clip-{active_filename}"
elif st.session_state.dataset_clip_idx is not None and dataset:
    idx = st.session_state.dataset_clip_idx
    sample = dataset[idx]
    active_driver_id = sample.get("driver_id", DEMO_DRIVER_ID)
    arr = np.array(sample["audio"]["array"], dtype=np.float32)
    sr = sample["audio"]["sampling_rate"]
    active_audio = audio_array_to_wav_bytes(arr, sr)
    active_filename = f"dataset_clip_{idx}.wav"
    active_clip_id = f"clip-{idx}"

drv = DRIVER_MAP.get(active_driver_id,
                     {"name": "Unknown Driver", "num": 0, "code": "UNK", "team": "Unknown Team"})
is_demo = st.session_state.analysis_result.get("isDemo", True)


# ═══════════════════════════════════════════════════════════════
# UI RENDERING
# ═══════════════════════════════════════════════════════════════

# ── Header ──────────────────────────────────────────────────────
any_checking = st.session_state.hf_status == "checking" or st.session_state.ngrok_status == "checking"
any_connected = st.session_state.hf_status == "connected" or st.session_state.ngrok_status == "connected"
status = "checking" if any_checking and not any_connected else "connected" if any_connected else "disconnected"

dot_cls = (
    "scd-dot-amber" if status == "checking"
    else "scd-dot-green" if status == "connected"
    else "scd-dot-red"
)
status_text = (
    "CHECKING BACKENDS\u2026" if status == "checking"
    else "BACKEND CONNECTED" if status == "connected"
    else "BACKENDS OFFLINE \u2014 DEMO MODE"
)

st.markdown(f"""
<div class="scd-header">
  <div class="scd-header-inner">
    <div class="scd-logo-row">
      <div class="scd-logo-icon">&#x25CC;</div>
      <div>
        <p class="scd-title">SILENT CO-DRIVER</p>
        <p class="scd-subtitle">F1 DRIVER RADIO MOOD ANALYSIS</p>
      </div>
    </div>
    <div class="scd-status-pill">
      <span class="scd-dot {dot_cls}"></span>
      {status_text}
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# Demo banner
if is_demo:
    demo_msg = (
        "Backend unavailable \u2014 showing illustrative sample data."
        if status == "disconnected"
        else "Showing illustrative sample data \u2014 not from live backend."
    )
    st.markdown(f"""
    <div class="scd-demo-banner">
      <span style="color:var(--amber-400);">&#x2726;</span>
      <span class="scd-demo-badge">DEMO MODE</span>
      <span class="scd-demo-text">{demo_msg}</span>
    </div>
    """, unsafe_allow_html=True)

# ── DRIVER card ─────────────────────────────────────────────────
st.markdown(f"""
<div class="scd-card">
  <div class="scd-card-header">
    <div class="scd-card-title-row">
      <span class="scd-card-icon">&#x1F464;</span>
      <span class="scd-card-title">DRIVER</span>
    </div>
  </div>
  <div class="scd-card-body">
    <div class="scd-driver-row">
      <div class="scd-driver-num">{drv['num']}</div>
      <div>
        <p class="scd-driver-name">{drv['name']}</p>
        <p class="scd-driver-team">
          <span class="scd-driver-code">{drv['code']}</span>{drv['team']}
        </p>
      </div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── RADIO AUDIO | DETECTED MOOD ─────────────────────────────────
col_audio, col_mood = st.columns(2)

with col_audio:
    st.markdown(f"""
    <div class="scd-card">
      <div class="scd-card-header">
        <div class="scd-card-title-row">
          <span class="scd-card-icon">&#x25CE;</span>
          <span class="scd-card-title">RADIO AUDIO</span>
        </div>
        <span class="scd-card-badge">UPLOAD / ANALYZE</span>
      </div>
      <div class="scd-card-body">
        <div style="font-family:'JetBrains Mono',monospace;font-size:11px;color:var(--carbon-400);margin-bottom:10px;">&#x2022; {active_filename}</div>
    """, unsafe_allow_html=True)

    if active_audio:
        st.audio(active_audio, format="audio/wav")

    st.file_uploader(
        "Drag & drop radio audio",
        type=["wav", "mp3"],
        key="uploaded_audio_file",
        label_visibility="collapsed",
    )

    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("<p style='font-family:JetBrains Mono,monospace;font-size:10px;color:var(--carbon-500);margin-bottom:4px;'>.WAV / .MP3 &#x2014; click to browse</p>", unsafe_allow_html=True)
    with c2:
        if dataset and st.button("&#x1F3B2; Random Clip", use_container_width=True):
            st.session_state.dataset_clip_idx = random.randint(0, len(dataset) - 1)
            st.rerun()

    if st.session_state.get("uploaded_audio_file") and st.session_state.dataset_clip_idx is not None:
        st.markdown("<p style='font-family:JetBrains Mono,monospace;font-size:10px;color:var(--amber-400);'>Clear uploaded file (&#x2715;) to use random clips.</p>", unsafe_allow_html=True)

    if status == "disconnected":
        st.markdown("<p style='font-family:JetBrains Mono,monospace;font-size:10px;color:var(--carbon-500);margin-top:6px;'>Backend offline &#x2014; analysis disabled. Demo Mode is active.</p>", unsafe_allow_html=True)

    analyze_disabled = active_audio is None or status == "disconnected"
    if st.button("ANALYZE RADIO", use_container_width=True, type="primary", disabled=analyze_disabled):
        with st.spinner("Analyzing radio clip\u2026"):
            try:
                res = send_audio_for_analysis(
                    st.session_state.hf_backend_url, st.session_state.ngrok_backend_url, active_audio,
                    clip_id=active_clip_id, driver=drv["code"], hf_token=hf_token
                )
                res["isDemo"] = False
                st.session_state.analysis_result = res
                st.session_state.error_msg = None
                # Mark at least one as connected if it succeeded
                if st.session_state.hf_status != "connected" and st.session_state.ngrok_status != "connected":
                    st.session_state.ngrok_status = "connected"
                st.rerun()
            except Exception as e:
                st.session_state.error_msg = str(e)

    if st.session_state.error_msg:
        st.markdown(f"""
        <div class="scd-error">
          <span style="color:var(--racing-400);">&#x26A0;</span>
          <span class="scd-error-text">{st.session_state.error_msg}</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("</div></div>", unsafe_allow_html=True)

with col_mood:
    result = st.session_state.analysis_result
    mood = result.get("stress_label", "STRESSED").upper()
    mood_css = mood.lower() if mood in ("STRESSED", "TIRED", "CALM") else "unknown"
    dot_color = {"stressed": "var(--racing-500)", "tired": "var(--amber-500)",
                 "calm": "var(--emerald-500)", "unknown": "var(--carbon-500)"}[mood_css]

    st.markdown(f"""
    <div class="scd-card" style="height:100%;">
      <div class="scd-card-header">
        <div class="scd-card-title-row">
          <span class="scd-card-icon">&#x2665;</span>
          <span class="scd-card-title">DETECTED MOOD</span>
        </div>
      </div>
      <div class="scd-card-body">
        <div class="scd-mood-box scd-mood-{mood_css}">
          <span class="scd-mood-label">
            <span class="scd-mood-label-dot" style="background:{dot_color};"></span>
            DETECTED MOOD
          </span>
          <span class="scd-mood-value scd-mood-val-{mood_css}">{mood}</span>
        </div>
        
        <div style="margin-top: 16px; padding: 12px; background: rgba(0,0,0,0.2); border-radius: 6px; border: 1px solid var(--carbon-700);">
          <div style="display: flex; justify-content: space-between; font-family: 'JetBrains Mono', monospace; font-size: 10px; color: var(--carbon-400); margin-bottom: 6px;">
            <span>LABEL SOURCE</span>
            <span style="color: var(--carbon-200);">{str(result.get("stress_label_source", "acoustic")).upper()}</span>
          </div>
          <div style="display: flex; justify-content: space-between; font-family: 'JetBrains Mono', monospace; font-size: 10px; color: var(--carbon-400);">
            <span>TEXT EMOTION</span>
            <span style="color: var(--carbon-200);">{str(result.get("text_emotion", "N/A")).upper()}</span>
          </div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

# ── TRANSCRIPT ───────────────────────────────────────────────────
result = st.session_state.analysis_result
transcript = result.get("transcript", "")
conf_note = result.get("confidence_note")
clip_id_display = result.get("clip_id", active_clip_id)
is_demo_result = result.get("isDemo", True)

note_html = ""
if is_demo_result:
    note_html = "<p class='scd-confidence-note'><span style='color:var(--carbon-600);'>NOTE</span>&nbsp; Demo data &#x2014; illustrative values, not from live backend.</p>"
elif conf_note:
    note_html = f"<p class='scd-confidence-note'><span style='color:var(--carbon-600);'>NOTE</span>&nbsp; {conf_note}</p>"

empty_transcript = not transcript or not transcript.strip()
transcript_body = (
    "<p style='text-align:center;font-style:italic;color:var(--carbon-400);font-size:14px;margin:8px 0;'>No speech detected.</p>"
    if empty_transcript
    else f"<p class='scd-transcript-text'>{transcript}</p>"
)

st.markdown(f"""
<div class="scd-card">
  <div class="scd-card-header">
    <div class="scd-card-title-row">
      <span class="scd-card-icon">&#x1F4C4;</span>
      <span class="scd-card-title">DRIVER RADIO TRANSCRIPT</span>
    </div>
  </div>
  <div class="scd-card-body">
    <div class="scd-transcript-meta">
      <span class="scd-transcript-dot"></span>RADIO
      <span class="scd-transcript-code">{drv['code']}</span>
      <span style="color:var(--carbon-500);">CLIP {clip_id_display}</span>
    </div>
    <div class="scd-transcript-box">
      <span class="scd-transcript-quote">&#x201C;</span>
      {transcript_body}
    </div>
    {note_html}
  </div>
</div>
""", unsafe_allow_html=True)

# ── EMOTION METRICS | LAP TIMES ──────────────────────────────────
col_metrics, col_laps = st.columns(2)

with col_metrics:
    arousal   = result.get("arousal", 0.0)
    valence   = result.get("valence", 0.0)
    dominance = result.get("dominance", 0.0)

    def metric_bar(label: str, value: float, color: str) -> str:
        pct = max(0.0, min(1.0, value)) * 100
        return f"""
        <div class="scd-metric-row">
          <span class="scd-metric-label">{label}</span>
          <div class="scd-metric-track">
            <div class="scd-metric-fill" style="width:{pct:.1f}%;background:{color};"></div>
          </div>
          <span class="scd-metric-val">{value:.3f}</span>
        </div>"""

    bars = (
        metric_bar("AROUSAL",   arousal,   "#e10600") +
        metric_bar("VALENCE",   valence,   "#3b82f6") +
        metric_bar("DOMINANCE", dominance, "#a3e635")
    )

    st.markdown(f"""
    <div class="scd-card" style="height:100%;">
      <div class="scd-card-header">
        <div class="scd-card-title-row">
          <span class="scd-card-icon">&#x23F1;</span>
          <span class="scd-card-title">EMOTION METRICS</span>
        </div>
      </div>
      <div class="scd-card-body">{bars}</div>
    </div>
    """, unsafe_allow_html=True)

with col_laps:
    lap_df = fetch_lap_data(drv["num"]) if drv["num"] > 0 else None
    lap_source = "OPENF1 DATA" if lap_df is not None else "NO LAP DATA"

    st.markdown(f"""
    <div class="scd-card" style="height:100%;">
      <div class="scd-card-header">
        <div class="scd-card-title-row">
          <span class="scd-card-icon">&#x1F551;</span>
          <span class="scd-card-title">LAP TIMES</span>
        </div>
        <span class="scd-card-badge">{drv['code']} &#x2022; {lap_source}</span>
      </div>
      <div class="scd-card-body">
    """, unsafe_allow_html=True)

    if lap_df is not None and not lap_df.empty:
        event_lap = int(lap_df["lap_number"].median())
        event_row = lap_df[lap_df["lap_number"] == event_lap]

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=lap_df["lap_number"], y=lap_df["lap_duration"],
            mode="lines+markers",
            line=dict(color="#e10600", width=2, shape="spline"),
            marker=dict(size=3, color="#e10600"),
            name="Lap Time",
            hovertemplate="<b>Lap %{x}</b><br>%{y:.3f}s<extra></extra>",
        ))
        if not event_row.empty:
            fig.add_trace(go.Scatter(
                x=[event_lap], y=[event_row.iloc[0]["lap_duration"]],
                mode="markers",
                marker=dict(size=10, color="rgba(225,6,0,0)",
                            line=dict(color="#e10600", width=2)),
                name="Radio Event",
                hovertemplate="<b>Lap %{x}</b> &#x2014; Radio Event<extra></extra>",
            ))

        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="JetBrains Mono", color="#4a4a52", size=10),
            margin=dict(l=0, r=0, t=8, b=0),
            height=180, showlegend=False,
            xaxis=dict(showgrid=True, gridcolor="#26262b", tickprefix="L",
                       title=None, color="#4a4a52"),
            yaxis=dict(showgrid=True, gridcolor="#26262b",
                       title=None, color="#4a4a52", tickformat=".0f"),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        fastest = lap_df.loc[lap_df["lap_duration"].idxmin()]
        slowest = lap_df.loc[lap_df["lap_duration"].idxmax()]
        st.markdown(f"""
        <div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:var(--carbon-500);margin-top:6px;">
          Fastest: L{int(fastest['lap_number'])} &#x2022; {fastest['lap_duration']:.3f}s &nbsp;&nbsp;
          Slowest: L{int(slowest['lap_number'])} &#x2022; {slowest['lap_duration']:.3f}s
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(
            f"<p style='font-family:JetBrains Mono,monospace;font-size:11px;color:var(--carbon-500);'>No recent OpenF1 lap data for {drv['name']}.</p>",
            unsafe_allow_html=True
        )

    st.markdown("</div></div>", unsafe_allow_html=True)


# ── ADVANCED / DEVELOPER ─────────────────────────────────────────
with st.expander(">_ ADVANCED / DEVELOPER"):
    st.markdown("<p style='font-family:JetBrains Mono,monospace;font-size:10px;letter-spacing:0.16em;color:var(--carbon-500);margin-bottom:4px;'>HUGGING FACE URL (PRIMARY)</p>", unsafe_allow_html=True)
    st.text_input("HF Backend URL", key="hf_backend_url", label_visibility="collapsed")

    st.markdown("<p style='font-family:JetBrains Mono,monospace;font-size:10px;letter-spacing:0.16em;color:var(--carbon-500);margin:12px 0 4px;'>NGROK URL (BACKUP)</p>", unsafe_allow_html=True)
    st.text_input("Ngrok Backup URL", key="ngrok_backend_url", label_visibility="collapsed")

    st.markdown("<p style='font-family:JetBrains Mono,monospace;font-size:10px;letter-spacing:0.16em;color:var(--carbon-500);margin:12px 0 4px;'>CONNECTION CHECK</p>", unsafe_allow_html=True)
    
    col_hf, col_ngrok = st.columns(2)
    with col_hf:
        if st.button("&#x1F504; CHECK HF", use_container_width=True):
            with st.spinner("Checking HF..."):
                ok = check_backend_health(st.session_state.hf_backend_url, hf_token)
                st.session_state.hf_status = "connected" if ok else "disconnected"
                st.rerun()
        if st.session_state.hf_status == "connected":
            st.markdown("<span style='color:#34d399;font-family:JetBrains Mono,monospace;font-size:11px;'>&#x2713; HF ONLINE</span>", unsafe_allow_html=True)
        else:
            st.markdown("<span style='color:#ff5b5b;font-family:JetBrains Mono,monospace;font-size:11px;'>&#x2715; HF OFFLINE</span>", unsafe_allow_html=True)

    with col_ngrok:
        if st.button("&#x1F504; CHECK NGROK", use_container_width=True):
            with st.spinner("Checking Ngrok..."):
                ok = check_backend_health(st.session_state.ngrok_backend_url, hf_token)
                st.session_state.ngrok_status = "connected" if ok else "disconnected"
                st.rerun()
        if st.session_state.ngrok_status == "connected":
            st.markdown("<span style='color:#34d399;font-family:JetBrains Mono,monospace;font-size:11px;'>&#x2713; NGROK ONLINE</span>", unsafe_allow_html=True)
        else:
            st.markdown("<span style='color:#ff5b5b;font-family:JetBrains Mono,monospace;font-size:11px;'>&#x2715; NGROK OFFLINE</span>", unsafe_allow_html=True)

    st.markdown("<p style='font-family:JetBrains Mono,monospace;font-size:10px;letter-spacing:0.16em;color:var(--carbon-500);margin:12px 0 4px;'>RAW API RESPONSE</p>", unsafe_allow_html=True)
    if result.get("isDemo"):
        st.code("No analysis response yet. Run ANALYZE RADIO to see the raw backend JSON.", language="text")
    else:
        st.json({k: v for k, v in result.items() if k != "isDemo"})

# ── Footer ───────────────────────────────────────────────────────
st.markdown("""
<div class="scd-footer">SILENT CO-DRIVER &#xB7; F1 DRIVER RADIO MOOD ANALYSIS</div>
""", unsafe_allow_html=True)
