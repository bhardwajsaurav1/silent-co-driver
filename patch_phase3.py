import os

filepath = r"c:\silent-co-driver\src\frontend\app.py"
with open(filepath, "r", encoding="utf-8") as f:
    content = f.read()

old_demo = """DEMO_ANALYSIS = {
    "clip_id": "demo-ver-lap42",
    "driver": "VER",
    "transcript": "The rear tyres are completely gone. I cannot drive this anymore.",
    "arousal": 0.740,
    "valence": 0.280,
    "dominance": 0.610,
    "stress_label": "STRESSED",
    "confidence_note": None,
    "isDemo": True,
}"""

new_demo = """DEMO_ANALYSIS = {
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
}"""

old_mood = """      <div class="scd-card-body">
        <div class="scd-mood-box scd-mood-{mood_css}">
          <span class="scd-mood-label">
            <span class="scd-mood-label-dot" style="background:{dot_color};"></span>
            DETECTED MOOD
          </span>
          <span class="scd-mood-value scd-mood-val-{mood_css}">{mood}</span>
        </div>
      </div>"""

new_mood = """      <div class="scd-card-body">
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
      </div>"""

if old_demo in content:
    content = content.replace(old_demo, new_demo)
else:
    print("WARNING: Could not find old_demo")
    
if old_mood in content:
    content = content.replace(old_mood, new_mood)
else:
    print("WARNING: Could not find old_mood")

with open(filepath, "w", encoding="utf-8") as f:
    f.write(content)

print("Updated app.py with Phase 3 metadata")
