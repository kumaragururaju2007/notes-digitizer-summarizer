from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel, Field

from app.services.translation_service import TranslationService

router = APIRouter(tags=["Translation"])

class TranslationRequest(BaseModel):
    text: str = Field(..., description="Selected text or sentence to translate")
    source: Optional[str] = Field(default="auto", description="Source language (e.g. 'en', 'auto')")
    target: str = Field(default="ta", description="Target language (e.g. 'ta', 'hi', 'en')")

class TranslationResponse(BaseModel):
    translated_text: str
    source: str
    target: str
    cached: bool = False

@router.get("/translation/status")
@router.get("/translate/status")
def get_translation_status():
    """
    Health check endpoint for MyMemory Translation API.
    """
    return TranslationService.check_health()

@router.get("/translate/languages")
@router.get("/translation/languages")
def get_translation_languages():
    """
    Returns supported language mapping list.
    """
    return TranslationService.get_supported_languages()

@router.post("/translate", response_model=TranslationResponse)
def translate_text(req: TranslationRequest):
    """
    Translates selected word or sentence/paragraph via MyMemory API.
    """
    res = TranslationService.translate_text(
        text=req.text,
        source_language=req.source or "auto",
        target_language=req.target or "ta"
    )
    return TranslationResponse(
        translated_text=res["translated_text"],
        source=res["source"],
        target=res["target"],
        cached=res.get("cached", False)
    )
