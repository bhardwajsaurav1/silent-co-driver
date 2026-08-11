# Phase 3 — Logic and Label Mapping (NOT YET IMPLEMENTED)

**Status:** scaffolding only.

## Scope (per project brief)
Map Pipeline B's continuous **Arousal** / **Valence** output to one of:
`"Stressed"`, `"Tired"`, `"Calm"`, and merge that label with Pipeline A's
Whisper transcript into a single JSON response, e.g.:

```json
{
  "clip_id": "9636_1_2024-12-08T13:21:04",
  "driver": "VER",
  "transcript": "Box this lap, box this lap",
  "arousal": 0.81,
  "valence": -0.22,
  "stress_label": "Stressed"
}
```

## Expected layout (create when Phase 3 starts)
```
src/logic/
└── stress_mapper.py   # map_arousal_valence(arousal, valence) -> Literal["Stressed","Tired","Calm"]
```

A reasonable starting quadrant heuristic (tune against real data before
trusting it):
- high arousal + negative valence -> Stressed
- low arousal + negative valence  -> Tired
- everything else                  -> Calm
