"""
🏎️ Silent Co-Driver — Phase 4 Streamlit Dashboard

A premium F1 team-radio analysis dashboard that connects to the
Kaggle GPU backend (via ngrok) to transcribe driver radio and
detect stress levels in real-time.

Run with:
    streamlit run src/frontend/app.py
"""
from __future__ import annotations

import io
import json
import os
import random
import sys
import tempfile
import time
from pathlib import Path

# Fix Windows charmap encoding issue with gradio_client Unicode output
os.environ["PYTHONIOENCODING"] = "utf-8"
if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

import numpy as np
import requests
import soundfile as sf
import streamlit as st
from dotenv import load_dotenv
import plotly.graph_objects as go

# Load environment variables from .env file
load_dotenv()

# ─── Page Config ────────────────────────────────────────────────
st.set_page_config(
    page_title="Silent Co-Driver | F1 Stress Analysis",
    page_icon="🏎️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ─────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
    --bg-primary: #0a0a0f;
    --bg-secondary: #12121a;
    --bg-card: #1a1a2e;
    --border-color: #2a2a3e;
    --text-primary: #e8e8f0;
    --text-secondary: #8888a8;
    --accent-red: #ff3a3a;
    --accent-blue: #3a8bff;
    --accent-green: #00d47e;
    --accent-yellow: #ffba08;
    --accent-purple: #8b5cf6;
    --gradient-stressed: linear-gradient(135deg, #ff3a3a 0%, #ff6b35 100%);
    --gradient-tired: linear-gradient(135deg, #ffba08 0%, #ff8c00 100%);
    --gradient-calm: linear-gradient(135deg, #00d47e 0%, #3a8bff 100%);
}

/* Global */
.stApp {
    background: var(--bg-primary) !important;
    font-family: 'Inter', sans-serif !important;
}

/* Hide default Streamlit elements */
#MainMenu, footer, header { visibility: hidden; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: var(--bg-secondary) !important;
    border-right: 1px solid var(--border-color) !important;
}

section[data-testid="stSidebar"] .stMarkdown p,
section[data-testid="stSidebar"] .stMarkdown li,
section[data-testid="stSidebar"] label {
    color: var(--text-secondary) !important;
    font-family: 'Inter', sans-serif !important;
}

/* Header */
.hero-title {
    font-family: 'Inter', sans-serif;
    font-weight: 900;
    font-size: 2.6rem;
    background: linear-gradient(135deg, #ff3a3a 0%, #ffba08 30%, #00d47e 60%, #3a8bff 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 0;
    letter-spacing: -1px;
    line-height: 1.1;
}

.hero-subtitle {
    font-family: 'Inter', sans-serif;
    color: var(--text-secondary);
    font-size: 1rem;
    font-weight: 400;
    margin-top: 4px;
    letter-spacing: 2px;
    text-transform: uppercase;
}

/* Cards */
.glass-card {
    background: rgba(26, 26, 46, 0.7);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 16px;
    transition: all 0.3s ease;
}

.glass-card:hover {
    border-color: rgba(255,255,255,0.12);
    box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}

/* Status badges */
.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 16px;
    border-radius: 100px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 1px;
    text-transform: uppercase;
}

.status-online {
    background: rgba(0, 212, 126, 0.12);
    color: #00d47e;
    border: 1px solid rgba(0, 212, 126, 0.25);
}

.status-offline {
    background: rgba(255, 58, 58, 0.12);
    color: #ff3a3a;
    border: 1px solid rgba(255, 58, 58, 0.25);
}

/* Stress label display */
.stress-label-container {
    text-align: center;
    padding: 32px 24px;
    border-radius: 20px;
    position: relative;
    overflow: hidden;
}

.stress-label-container::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; bottom: 0;
    opacity: 0.08;
    border-radius: 20px;
}

.stress-stressed { background: rgba(255, 58, 58, 0.08); border: 1px solid rgba(255, 58, 58, 0.2); }
.stress-stressed::before { background: var(--gradient-stressed); }
.stress-tired { background: rgba(255, 186, 8, 0.08); border: 1px solid rgba(255, 186, 8, 0.2); }
.stress-tired::before { background: var(--gradient-tired); }
.stress-calm { background: rgba(0, 212, 126, 0.08); border: 1px solid rgba(0, 212, 126, 0.2); }
.stress-calm::before { background: var(--gradient-calm); }

.stress-emoji {
    font-size: 3.5rem;
    margin-bottom: 8px;
    display: block;
    filter: drop-shadow(0 4px 12px rgba(0,0,0,0.3));
}

.stress-text {
    font-family: 'Inter', sans-serif;
    font-weight: 800;
    font-size: 1.8rem;
    letter-spacing: 2px;
    text-transform: uppercase;
}

.stress-text-stressed { color: #ff3a3a; }
.stress-text-tired { color: #ffba08; }
.stress-text-calm { color: #00d47e; }

/* Transcript box */
.transcript-box {
    background: rgba(26, 26, 46, 0.9);
    border: 1px solid var(--border-color);
    border-radius: 12px;
    padding: 20px 24px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 1rem;
    line-height: 1.8;
    color: var(--text-primary);
    position: relative;
}

.transcript-box::before {
    content: '📻 TRANSCRIPT';
    position: absolute;
    top: -10px;
    left: 16px;
    background: var(--bg-primary);
    padding: 0 8px;
    font-size: 0.65rem;
    letter-spacing: 2px;
    color: var(--text-secondary);
    font-family: 'Inter', sans-serif;
    font-weight: 700;
}

/* Metric cards */
.metric-card {
    background: rgba(26, 26, 46, 0.5);
    border: 1px solid var(--border-color);
    border-radius: 12px;
    padding: 16px;
    text-align: center;
}

.metric-label {
    font-family: 'Inter', sans-serif;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: var(--text-secondary);
    margin-bottom: 6px;
}

.metric-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.6rem;
    font-weight: 600;
}

/* Clip info */
.clip-info {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.85rem;
    color: var(--text-secondary);
    line-height: 1.8;
}

.clip-info strong {
    color: var(--text-primary);
    font-weight: 600;
}

/* Pulse animation for live indicator */
@keyframes pulse {
    0% { box-shadow: 0 0 0 0 rgba(0, 212, 126, 0.5); }
    70% { box-shadow: 0 0 0 6px rgba(0, 212, 126, 0); }
    100% { box-shadow: 0 0 0 0 rgba(0, 212, 126, 0); }
}

.pulse-dot {
    width: 8px;
    height: 8px;
    background: #00d47e;
    border-radius: 50%;
    display: inline-block;
    animation: pulse 2s infinite;
}

/* Section headers */
.section-header {
    font-family: 'Inter', sans-serif;
    font-weight: 700;
    font-size: 0.75rem;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: var(--text-secondary);
    margin-bottom: 16px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border-color);
}

/* Audio player styling */
audio {
    width: 100% !important;
    border-radius: 8px !important;
}

/* Divider */
.custom-divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, var(--border-color), transparent);
    margin: 24px 0;
}
</style>
""", unsafe_allow_html=True)


# ─── Helper Functions ───────────────────────────────────────────
@st.cache_resource(show_spinner=False)
def load_f1_dataset():
    """Load the locally-saved MikCil/f1-team-radio dataset."""
    from datasets import load_from_disk
    dataset_path = Path("datasets/f1-team-radio")
    if not dataset_path.exists():
        return None
    ds = load_from_disk(str(dataset_path))
    return ds["train"]


def _is_ngrok_or_local(url: str) -> bool:
    """Check if the URL is a local or ngrok backend."""
    return any(kw in url for kw in ("ngrok", "localhost", "127.0.0.1"))


def _normalize_hf_url(url: str) -> str:
    """Convert any HF Space URL format to the short 'owner/space' format.
    
    Accepts:
        https://huggingface.co/spaces/Navneet17/silent-co-driver
        https://Navneet17-silent-co-driver.hf.space
        Navneet17/silent-co-driver
    Returns:
        Navneet17/silent-co-driver
    """
    url = url.strip().rstrip("/")
    # Full HF URL: https://huggingface.co/spaces/Owner/Name
    if "huggingface.co/spaces/" in url:
        parts = url.split("huggingface.co/spaces/")[-1]
        return parts
    # HF subdomain: https://Owner-Name.hf.space
    if ".hf.space" in url:
        subdomain = url.split("//")[-1].split(".hf.space")[0]
        # The first segment before '-' is the owner, rest is the space name
        # But this is ambiguous, so just return the subdomain URL as-is
        return url
    # Already in short format
    return url


def check_backend_health(base_url: str, hf_token: str | None = None) -> dict | None:
    """Ping the backend (supports both FastAPI/ngrok and Hugging Face Spaces)."""
    try:
        if _is_ngrok_or_local(base_url):
            headers = {"ngrok-skip-browser-warning": "true"}
            r = requests.get(f"{base_url}/health", headers=headers, timeout=8)
            r.raise_for_status()
            return r.json()
        else:
            # Hugging Face Space (Gradio)
            from gradio_client import Client
            hf_id = _normalize_hf_url(base_url)
            client = Client(hf_id, hf_token=hf_token or None)
            return {"status": "ok", "device": "HF ZeroGPU"}
    except Exception as e:
        return None


def send_audio_for_analysis(
    base_url: str,
    audio_bytes: bytes,
    clip_id: str = "dashboard-clip",
    driver: str | None = None,
    hf_token: str | None = None,
) -> dict:
    """POST audio to the backend (supports both FastAPI and HF Spaces)."""
    if _is_ngrok_or_local(base_url):
        headers = {"ngrok-skip-browser-warning": "true"}
        files = {"audio_file": ("clip.wav", audio_bytes, "audio/wav")}
        data = {"clip_id": clip_id}
        if driver:
            data["driver"] = driver
        r = requests.post(
            f"{base_url}/analyze",
            headers=headers,
            files=files,
            data=data,
            timeout=120,
        )
        r.raise_for_status()
        return r.json()
    else:
        # Hugging Face Space (Gradio)
        from gradio_client import Client, handle_file
        
        hf_id = _normalize_hf_url(base_url)
        tmp_path = ""
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                f.write(audio_bytes)
                tmp_path = f.name
                
            client = Client(hf_id, hf_token=hf_token or None)
            
            # Try to discover the correct api_name
            api_info = client.view_api(return_format="dict")
            named_endpoints = api_info.get("named_endpoints", {})
            unnamed_endpoints = api_info.get("unnamed_endpoints", {})
            
            # Pick the first available endpoint
            if named_endpoints:
                api_name = list(named_endpoints.keys())[0]
            elif unnamed_endpoints:
                api_name = list(unnamed_endpoints.keys())[0]
            else:
                api_name = "/predict"
            
            result_str = client.predict(
                handle_file(tmp_path),   # audio (positional)
                clip_id,                  # clip_id (positional)
                driver or "",             # driver (positional)
                api_name=api_name,
            )
            if isinstance(result_str, str):
                return json.loads(result_str)
            elif isinstance(result_str, dict):
                return result_str
            else:
                return json.loads(str(result_str))
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)


def audio_array_to_wav_bytes(audio_array: np.ndarray, sr: int) -> bytes:
    """Convert a numpy waveform to WAV bytes for upload and playback."""
    buf = io.BytesIO()
    sf.write(buf, audio_array, sr, format="WAV", subtype="PCM_16")
    buf.seek(0)
    return buf.read()


def make_gauge(value: float, title: str, color: str) -> go.Figure:
    """Create a sleek plotly gauge chart."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number={"font": {"size": 28, "color": color, "family": "JetBrains Mono"}},
        title={"text": title, "font": {"size": 13, "color": "#8888a8", "family": "Inter"}},
        gauge={
            "axis": {
                "range": [0, 1],
                "tickwidth": 0,
                "tickcolor": "#2a2a3e",
                "dtick": 0.25,
                "tickfont": {"size": 9, "color": "#555"},
            },
            "bar": {"color": color, "thickness": 0.35},
            "bgcolor": "#1a1a2e",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 0.33], "color": "rgba(255,255,255,0.02)"},
                {"range": [0.33, 0.66], "color": "rgba(255,255,255,0.04)"},
                {"range": [0.66, 1], "color": "rgba(255,255,255,0.06)"},
            ],
        },
    ))
    fig.update_layout(
        height=180,
        margin=dict(l=20, r=20, t=40, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Inter"},
    )
    return fig


DRIVER_MAP = {
    "HAMLER01": "Lewis Hamilton",
    "VERMAX01": "Max Verstappen",
    "LECCHA01": "Charles Leclerc",
    "NORLAN01": "Lando Norris",
    "SAINCAR01": "Carlos Sainz",
    "RUSGER01": "George Russell",
    "PIAOCS01": "Oscar Piastri",
    "ALOFER01": "Fernando Alonso",
    "STRLAN01": "Lance Stroll",
    "GASPIA01": "Pierre Gasly",
    "OCOEST01": "Esteban Ocon",
    "TSUYU01": "Yuki Tsunoda",
    "RICDAN01": "Daniel Ricciardo",
    "HULNIC01": "Nico Hulkenberg",
    "BOTVAL01": "Valtteri Bottas",
    "ZHOGUN01": "Guanyu Zhou",
    "MAGNKE01": "Kevin Magnussen",
    "ALBALE01": "Alex Albon",
    "SARLOG01": "Logan Sargeant",
    "DEVNYE01": "Nyck de Vries",
    "LAWLIA01": "Liam Lawson",
    "BREHAR01": "Brendon Hartley",
}


def get_driver_name(driver_id: str) -> str:
    """Resolve driver code to full name."""
    return DRIVER_MAP.get(driver_id, driver_id)


# ─── Sidebar ────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center; margin-bottom: 24px;">
        <span style="font-size: 2.5rem;">🏎️</span><br>
        <span style="font-family: Inter; font-weight: 800; font-size: 1.2rem;
              background: linear-gradient(135deg, #ff3a3a, #3a8bff);
              -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
            SILENT CO-DRIVER
        </span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<p class="section-header">⚙️ Backend Configuration</p>', unsafe_allow_html=True)

    backend_url = st.text_input(
        "Backend URL",
        value="Navneet17/silent-co-driver",
        help="Paste ngrok URL, HF Space ID (e.g. Navneet17/silent-co-driver), or full HF URL.",
        label_visibility="collapsed",
        placeholder="Navneet17/silent-co-driver",
    )
    backend_url = backend_url.rstrip("/")

    hf_token = st.text_input(
        "HF Token (for private spaces)",
        value=os.getenv("HF_TOKEN", ""),
        type="password",
        help="Required only if your HF Space is private. You can also set HF_TOKEN in a .env file.",
        label_visibility="collapsed",
        placeholder="hf_... (optional, for private spaces)",
    )
    if not hf_token:
        hf_token = None

    # Health check
    if st.button("🔍 Check Connection", use_container_width=True):
        with st.spinner("Pinging backend..."):
            health = check_backend_health(backend_url, hf_token=hf_token)
        if health and health.get("status") == "ok":
            device = health.get("device", "unknown")
            st.markdown(
                f'<span class="status-badge status-online">'
                f'<span class="pulse-dot"></span> CONNECTED · {device.upper()}</span>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<span class="status-badge status-offline">⬤ OFFLINE</span>',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)
    st.markdown('<p class="section-header">📂 Dataset</p>', unsafe_allow_html=True)

    dataset = load_f1_dataset()
    if dataset is None:
        st.error("Dataset not found at `datasets/f1-team-radio`.")
        st.stop()

    total_clips = len(dataset)
    st.markdown(f"<p style='color:#8888a8; font-size:0.85rem;'>"
                f"Loaded <strong style='color:#e8e8f0;'>{total_clips:,}</strong> F1 radio clips</p>",
                unsafe_allow_html=True)

    # Gather unique drivers
    unique_drivers = sorted(set(dataset["driver_id"]))
    driver_display = ["🎲 Random Driver"] + [
        f"{get_driver_name(d)} ({d})" for d in unique_drivers
    ]
    selected_driver_display = st.selectbox("Select Driver", driver_display, index=0)

    if st.button("🎙️ Load Random Clip", use_container_width=True, type="primary"):
        if selected_driver_display == "🎲 Random Driver":
            idx = random.randint(0, total_clips - 1)
        else:
            # Extract driver_id from display string
            driver_code = selected_driver_display.split("(")[-1].rstrip(")")
            driver_indices = [i for i, d in enumerate(dataset["driver_id"]) if d == driver_code]
            idx = random.choice(driver_indices) if driver_indices else random.randint(0, total_clips - 1)
        st.session_state["selected_clip_idx"] = idx

    st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)
    st.markdown(
        "<p style='color:#555; font-size:0.7rem; text-align:center; margin-top:32px;'>"
        "Silent Co-Driver v0.1.0<br>Phase 4 · Streamlit Dashboard</p>",
        unsafe_allow_html=True,
    )


# ─── Main Content ───────────────────────────────────────────────
st.markdown("""
<div style="margin-bottom: 32px;">
    <p class="hero-title">Silent Co-Driver</p>
    <p class="hero-subtitle">F1 Team Radio · Speech & Stress Analysis</p>
</div>
""", unsafe_allow_html=True)


# ─── Clip Section ───────────────────────────────────────────────
if "selected_clip_idx" not in st.session_state:
    st.markdown("""
    <div class="glass-card" style="text-align:center; padding: 60px 24px;">
        <span style="font-size: 4rem; display:block; margin-bottom: 16px;">📻</span>
        <p style="color: var(--text-primary); font-size: 1.1rem; font-weight: 600; margin-bottom: 8px;">
            No clip selected
        </p>
        <p style="color: var(--text-secondary); font-size: 0.9rem;">
            Use the sidebar to select a driver and click <strong>Load Random Clip</strong> to get started.
        </p>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# Load the selected clip
idx = st.session_state["selected_clip_idx"]
sample = dataset[idx]
audio_field = sample["audio"]
audio_array = np.array(audio_field["array"], dtype=np.float32)
sr = audio_field["sampling_rate"]
wav_bytes = audio_array_to_wav_bytes(audio_array, sr)

driver_id = sample.get("driver_id", "Unknown")
driver_name = get_driver_name(driver_id)
gp = sample.get("grand_prix", "Unknown GP")
session_date = sample.get("session_date", "")
ground_truth = sample.get("transcription", "")
duration = len(audio_array) / sr

# Clip info + audio player
col_info, col_player = st.columns([1, 1])

with col_info:
    st.markdown(f"""
    <div class="glass-card">
        <p class="section-header">🏁 Clip Information</p>
        <div class="clip-info">
            <strong>🏎️ Driver:</strong> {driver_name}<br>
            <strong>🏆 Grand Prix:</strong> {gp}<br>
            <strong>📅 Session:</strong> {session_date}<br>
            <strong>⏱️ Duration:</strong> {duration:.2f}s @ {sr} Hz<br>
            <strong>📝 Ground Truth:</strong> <em>"{ground_truth}"</em>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col_player:
    st.markdown("""
    <div class="glass-card">
        <p class="section-header">🔊 Audio Playback</p>
    """, unsafe_allow_html=True)
    st.audio(wav_bytes, format="audio/wav")
    st.markdown("</div>", unsafe_allow_html=True)

# ─── Analyze Button ─────────────────────────────────────────────
st.markdown("<div style='height: 8px'></div>", unsafe_allow_html=True)

analyze_col1, analyze_col2, analyze_col3 = st.columns([1, 2, 1])
with analyze_col2:
    analyze_clicked = st.button(
        "🧠  Analyze with AI",
        use_container_width=True,
        type="primary",
    )

if analyze_clicked:
    with st.spinner("🏎️ Sending audio to Kaggle GPU backend..."):
        t0 = time.perf_counter()
        try:
            result = send_audio_for_analysis(
                backend_url,
                wav_bytes,
                clip_id=f"clip-{idx}",
                driver=driver_id,
                hf_token=hf_token,
            )
            elapsed = time.perf_counter() - t0
            st.session_state["analysis_result"] = result
            st.session_state["analysis_time"] = elapsed
        except requests.exceptions.ConnectionError:
            st.error("❌ Could not connect to backend. Is the Kaggle notebook running?")
            st.stop()
        except requests.exceptions.HTTPError as e:
            st.error(f"❌ Backend returned an error: {e}")
            st.stop()
        except Exception as e:
            st.error(f"❌ Unexpected error: {e}")
            st.stop()

# ─── Results Display ────────────────────────────────────────────
if "analysis_result" in st.session_state:
    result = st.session_state["analysis_result"]
    elapsed = st.session_state.get("analysis_time", 0)

    st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)

    stress = result.get("stress_label", "Calm")
    transcript = result.get("transcript", "")
    arousal = result.get("arousal", 0)
    dominance = result.get("dominance", 0)
    valence = result.get("valence", 0)

    stress_lower = stress.lower()
    stress_emoji_map = {"stressed": "🔴", "tired": "🟡", "calm": "🟢"}
    stress_emoji = stress_emoji_map.get(stress_lower, "⚪")

    # Results header
    st.markdown(f"""
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
        <p class="section-header" style="margin:0; border:none; padding:0;">📊 Analysis Results</p>
        <span style="font-family: 'JetBrains Mono'; font-size: 0.75rem; color: #555;">
            ⚡ {elapsed:.2f}s inference
        </span>
    </div>
    """, unsafe_allow_html=True)

    # Stress Label + Transcript
    col_stress, col_transcript = st.columns([1, 2])

    with col_stress:
        st.markdown(f"""
        <div class="stress-label-container stress-{stress_lower}">
            <span class="stress-emoji">{stress_emoji}</span>
            <span class="stress-text stress-text-{stress_lower}">{stress}</span>
        </div>
        """, unsafe_allow_html=True)

    with col_transcript:
        display_transcript = transcript if transcript else "<em style='color:#555;'>No speech detected</em>"
        st.markdown(f"""
        <div class="transcript-box">
            {display_transcript}
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 16px'></div>", unsafe_allow_html=True)

    # Gauge charts
    g1, g2, g3 = st.columns(3)

    with g1:
        arousal_color = "#ff3a3a" if arousal > 0.55 else ("#ffba08" if arousal > 0.4 else "#3a8bff")
        fig = make_gauge(arousal, "AROUSAL", arousal_color)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with g2:
        dom_color = "#8b5cf6"
        fig = make_gauge(dominance, "DOMINANCE", dom_color)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    with g3:
        val_color = "#00d47e" if valence > 0.45 else "#ff3a3a"
        fig = make_gauge(valence, "VALENCE", val_color)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    # Confidence note
    note = result.get("confidence_note")
    if note:
        st.markdown(f"""
        <div style="background: rgba(255,186,8,0.08); border: 1px solid rgba(255,186,8,0.2);
                    border-radius: 8px; padding: 12px 16px; margin-top: 8px;">
            <span style="color: #ffba08; font-size: 0.85rem;">⚠️ {note}</span>
        </div>
        """, unsafe_allow_html=True)

    # Raw JSON expander
    with st.expander("🔧 Raw API Response"):
        st.json(result)
