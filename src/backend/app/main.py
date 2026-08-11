"""
FastAPI application entry point for the Silent Co-Driver backend.

Starts both AI pipelines at startup, mounts the /analyze route, and
serves on the configured host/port. For the Kaggle hybrid setup, the
kaggle_backend_server.ipynb notebook runs an equivalent of this inline;
this file exists for local development (with a GPU) or future
deployment.
"""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.backend.app.pipelines.asr_pipeline import ASRPipeline
from src.backend.app.pipelines.emotion_pipeline import EmotionPipeline
from src.backend.app.routes.analyze import init_pipelines, router as analyze_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load models once at startup, release on shutdown."""
    logger.info("=== Silent Co-Driver backend starting ===")
    asr = ASRPipeline()
    emotion = EmotionPipeline()
    asr.load()
    emotion.load()
    init_pipelines(asr, emotion)
    logger.info("=== Both pipelines ready ===")
    yield
    logger.info("=== Shutting down ===")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Silent Co-Driver",
        description="F1 team-radio analysis: Speech-to-Text + Stress Detection",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(analyze_router)

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "silent-co-driver"}

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.backend.app.main:app",
        host=os.getenv("BACKEND_HOST", "0.0.0.0"),
        port=int(os.getenv("BACKEND_PORT", "8000")),
        reload=False,
    )
