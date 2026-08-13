import os

filepath = r"c:\silent-co-driver\src\frontend\app.py"
with open(filepath, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update check_backend_health
old_check = """def check_backend_health(base_url: str, hf_token: str | None = None) -> bool:
    try:
        url = base_url or DEFAULT_HF_SPACE
        if _is_ngrok_or_local(url):
            r = requests.get(f"{url}/health",
                             headers={"ngrok-skip-browser-warning": "true"}, timeout=8)
            return r.status_code == 200
        else:
            from gradio_client import Client
            Client(_normalize_hf_url(url), token=hf_token)
            return True
    except Exception:
        return False"""

new_check = """def check_backend_health(url: str, hf_token: str | None = None) -> bool:
    try:
        if not url: return False
        if _is_ngrok_or_local(url):
            r = requests.get(f"{url}/health",
                             headers={"ngrok-skip-browser-warning": "true"}, timeout=8)
            return r.status_code == 200
        else:
            from gradio_client import Client
            Client(_normalize_hf_url(url), token=hf_token)
            return True
    except Exception:
        return False"""

content = content.replace(old_check, new_check)

# 2. Update send_audio_for_analysis
old_send = """def send_audio_for_analysis(base_url: str, audio_bytes: bytes,
                             clip_id: str = "", driver: str = "",
                             hf_token: str | None = None) -> dict:
    url = base_url or DEFAULT_HF_SPACE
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
            client = Client(hf_id, token=hf_token)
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
                os.remove(tmp)"""

new_send = """def _send_to_url(url: str, audio_bytes: bytes, clip_id: str, driver: str, hf_token: str | None) -> dict:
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
            client = Client(hf_id, token=hf_token)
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
            
    raise RuntimeError(f"Both backends failed. {error_msg}")"""

content = content.replace(old_send, new_send)

# 3. Update defaults
old_defaults = """defaults = {
    "backend_url": DEFAULT_HF_SPACE,
    "analysis_result": DEMO_ANALYSIS,
    "dataset_clip_idx": None,
    "error_msg": None,
    "backend_status": "checking",
}"""

new_defaults = """defaults = {
    "hf_backend_url": DEFAULT_HF_SPACE,
    "ngrok_backend_url": "https://professed-unsworn-musky.ngrok-free.dev",
    "analysis_result": DEMO_ANALYSIS,
    "dataset_clip_idx": None,
    "error_msg": None,
    "hf_status": "checking",
    "ngrok_status": "checking",
}"""

content = content.replace(old_defaults, new_defaults)

# 4. Update Auto-ping
old_ping = """# Auto-ping backend once per session
if st.session_state.backend_status == "checking":
    ok = check_backend_health(st.session_state.backend_url, hf_token)
    st.session_state.backend_status = "connected" if ok else "disconnected\""""

new_ping = """# Auto-ping backend once per session
if st.session_state.hf_status == "checking":
    ok_hf = check_backend_health(st.session_state.hf_backend_url, hf_token)
    st.session_state.hf_status = "connected" if ok_hf else "disconnected"
if st.session_state.ngrok_status == "checking":
    ok_ngrok = check_backend_health(st.session_state.ngrok_backend_url, hf_token)
    st.session_state.ngrok_status = "connected" if ok_ngrok else "disconnected\""""

content = content.replace(old_ping, new_ping)

# 5. Update header status
old_status = """status = st.session_state.backend_status
dot_cls = (
    "scd-dot-amber" if status == "checking"
    else "scd-dot-green" if status == "connected"
    else "scd-dot-red"
)
status_text = (
    "CHECKING BACKEND\\u2026" if status == "checking"
    else "BACKEND CONNECTED" if status == "connected"
    else "BACKEND OFFLINE \\u2014 DEMO MODE"
)"""

new_status = """any_checking = st.session_state.hf_status == "checking" or st.session_state.ngrok_status == "checking"
any_connected = st.session_state.hf_status == "connected" or st.session_state.ngrok_status == "connected"
status = "checking" if any_checking and not any_connected else "connected" if any_connected else "disconnected"

dot_cls = (
    "scd-dot-amber" if status == "checking"
    else "scd-dot-green" if status == "connected"
    else "scd-dot-red"
)
status_text = (
    "CHECKING BACKENDS\\u2026" if status == "checking"
    else "BACKEND CONNECTED" if status == "connected"
    else "BACKENDS OFFLINE \\u2014 DEMO MODE"
)"""

content = content.replace(old_status, new_status)

# 6. Update analyze button logic
old_analyze_btn = """            try:
                res = send_audio_for_analysis(
                    st.session_state.backend_url, active_audio,
                    clip_id=active_clip_id, driver=drv["code"], hf_token=hf_token
                )
                res["isDemo"] = False
                st.session_state.analysis_result = res
                st.session_state.error_msg = None
                st.session_state.backend_status = "connected"
                st.rerun()"""

new_analyze_btn = """            try:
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
                st.rerun()"""

content = content.replace(old_analyze_btn, new_analyze_btn)

# 7. Update Advanced Developer panel
old_advanced = """# ── ADVANCED / DEVELOPER ─────────────────────────────────────────
with st.expander(">_ ADVANCED / DEVELOPER"):
    st.markdown("<p style='font-family:JetBrains Mono,monospace;font-size:10px;letter-spacing:0.16em;color:var(--carbon-500);margin-bottom:4px;'>BACKEND URL</p>", unsafe_allow_html=True)
    st.text_input("Backend URL", key="backend_url", label_visibility="collapsed")

    st.markdown("<p style='font-family:JetBrains Mono,monospace;font-size:10px;letter-spacing:0.16em;color:var(--carbon-500);margin:12px 0 4px;'>CONNECTION CHECK</p>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1.2, 0.8, 4])
    with c1:
        check_clicked = st.button("&#x1F504; CHECK CONNECTION", use_container_width=True)
    if check_clicked:
        with st.spinner("Checking\\u2026"):
            ok = check_backend_health(st.session_state.backend_url, hf_token)
        st.session_state.backend_status = "connected" if ok else "disconnected"
        st.rerun()
    with c2:
        if st.session_state.backend_status == "connected":
            st.markdown("<span style='color:#34d399;font-family:JetBrains Mono,monospace;font-size:11px;'>&#x2713; ONLINE</span>", unsafe_allow_html=True)
        else:
            st.markdown("<span style='color:#ff5b5b;font-family:JetBrains Mono,monospace;font-size:11px;'>&#x2715; OFFLINE</span>", unsafe_allow_html=True)
    with c3:
        st.markdown(f"<span style='color:var(--carbon-500);font-family:JetBrains Mono,monospace;font-size:10px;'>Current: {st.session_state.backend_status}</span>", unsafe_allow_html=True)"""

new_advanced = """# ── ADVANCED / DEVELOPER ─────────────────────────────────────────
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
            st.markdown("<span style='color:#ff5b5b;font-family:JetBrains Mono,monospace;font-size:11px;'>&#x2715; NGROK OFFLINE</span>", unsafe_allow_html=True)"""

content = content.replace(old_advanced, new_advanced)

with open(filepath, "w", encoding="utf-8") as f:
    f.write(content)

print("Patch applied successfully.")
