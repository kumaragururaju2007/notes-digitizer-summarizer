from contextlib import asynccontextmanager
import os
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.config import settings
from app.database.database import init_db, get_db
from app.database.seed import seed_demo_data
from app.auth.routes import router as auth_router
from app.api import (
    notes, ocr, summary, flashcards, quiz, tutor, voice, analytics, search, export, vocabulary, audio, translation
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_demo_data()
    yield

app = FastAPI(
    title=settings.APP_NAME,
    description="Turn handwritten notes into intelligent learning - AI powered platform",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Setup
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
    "http://localhost:5175",
    "http://127.0.0.1:5175",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:[0-9]+)?",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Mount Uploads and Processed static directories
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")
app.mount("/processed", StaticFiles(directory=settings.PROCESSED_DIR), name="processed")

# Register Routers
app.include_router(auth_router, prefix=f"{settings.API_PREFIX}/auth")
app.include_router(notes.router, prefix=settings.API_PREFIX)
app.include_router(ocr.router, prefix=settings.API_PREFIX)
app.include_router(summary.router, prefix=settings.API_PREFIX)
app.include_router(flashcards.router, prefix=settings.API_PREFIX)
app.include_router(quiz.router, prefix=settings.API_PREFIX)
app.include_router(tutor.router, prefix=settings.API_PREFIX)
app.include_router(voice.router, prefix=settings.API_PREFIX)
app.include_router(analytics.router, prefix=settings.API_PREFIX)
app.include_router(search.router, prefix=settings.API_PREFIX)
app.include_router(export.router, prefix=settings.API_PREFIX)
app.include_router(vocabulary.router, prefix=settings.API_PREFIX)
app.include_router(audio.router, prefix=settings.API_PREFIX)
app.include_router(translation.router, prefix=settings.API_PREFIX)


@app.get("/health")
@app.get(f"{settings.API_PREFIX}/health")
def health_check():
    return {
        "status": "ok",
        "service": "NoteWise AI API"
    }

@app.get(f"{settings.API_PREFIX}/history")
def get_global_history(db: Session = Depends(get_db)):
    from app.api.notes import get_processing_history
    return get_processing_history(db=db)

@app.get(f"{settings.API_PREFIX}/ai/ollama/status")
def get_ollama_status_alias():
    from app.ai.hf_provider import HuggingFaceSummaryProvider
    from app.ai.ollama_provider import OllamaProvider
    hf = HuggingFaceSummaryProvider()
    if hf.is_configured():
        return {
            "available": True,
            "model": hf.model,
            "installed_models": [hf.model],
            "message": "Hugging Face AI Engine ready (Qwen2.5-72B-Instruct)"
        }
    provider = OllamaProvider()
    return provider.check_health()

@app.get("/")
def root():
    return {
        "app": settings.APP_NAME,
        "tagline": "Turn handwritten notes into intelligent learning.",
        "status": "online",
        "demo_mode": settings.DEMO_MODE,
        "docs_url": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
