# Phase 4 — Frontend Visualization (NOT YET IMPLEMENTED)

**Status:** scaffolding only.

## Scope (per project brief)
Streamlit or React dashboard to upload/stream audio and display lap
times mapped against stress levels (output of Phase 3).

- **If Streamlit:** put the app in `src/frontend/streamlit_app.py`,
  add deps to `requirements/phase4-frontend.txt`.
- **If React:** scaffold a separate `src/frontend/web/` with its own
  `package.json` (npm, not pip) so it doesn't collide with the Python
  requirements files.

Consumes Phase 2/3's backend, typically via `POST /analyze`
(see `src/backend/README.md`).
