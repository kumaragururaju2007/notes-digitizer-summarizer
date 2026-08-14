import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "NoteWise AI"
    API_PREFIX: str = "/api"
    DEBUG: bool = True
    
    # Storage
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    UPLOAD_DIR: str = os.path.join(BASE_DIR, "uploads")
    PROCESSED_DIR: str = os.path.join(BASE_DIR, "processed")
    DATABASE_URL: str = f"sqlite:///{os.path.join(BASE_DIR, 'notewise.db')}"

    # AI & OCR Keys (Optional - Intelligent Demo Fallback activated if missing)
    TESSERACT_PATH: str = ""
    OPENAI_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "openrouter/free"
    OPENROUTER_FALLBACK_MODEL: str = "google/gemini-2.0-flash-exp:free"
    
    # Hugging Face Inference Providers for AI Summarization & Translation
    HF_TOKEN: str = ""
    HF_SUMMARY_MODEL: str = "Qwen/Qwen2.5-72B-Instruct"
    HF_TRANSLATION_MODEL: str = "Qwen/Qwen2.5-72B-Instruct"
    HF_SUMMARY_PROVIDER: str = "fastest"

    # Local Ollama Provider for Flashcards
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_FLASHCARD_MODEL: str = "llama3"
    OLLAMA_TIMEOUT_SECONDS: int = 60

    # MyMemory Translation API for Text & Sentence Translation
    MYMEMORY_API_URL: str = "https://api.mymemory.translated.net"

    # Authentication & JWT Security
    JWT_SECRET_KEY: str = "notewise-ai-production-secure-jwt-secret-key-2026-auth"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    DEMO_MODE: bool = True

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"),
        extra="allow"
    )

settings = Settings()

# Ensure directories exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.PROCESSED_DIR, exist_ok=True)
