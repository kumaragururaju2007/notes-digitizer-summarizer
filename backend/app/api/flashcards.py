from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import Flashcard, FlashcardReview, Note
from app.schemas.schemas import FlashcardSchema, FlashcardReviewRequest
from app.services.flashcard_service import FlashcardService
from app.ai.ollama_provider import OllamaProvider
from app.ai.flashcard_service import LocalFlashcardService
from app.ai.flashcard_schemas import FlashcardGenerateRequest, OllamaStatusResponse

router = APIRouter(prefix="/flashcards", tags=["Flashcards"])

ollama_provider = OllamaProvider()
local_flashcard_service = LocalFlashcardService(ollama_provider)

# Health & Status Endpoint for Local Ollama
@router.get("/ollama-status", response_model=OllamaStatusResponse)
@router.get("/status", response_model=OllamaStatusResponse)
def get_ollama_status():
    """
    Returns the health status of local Ollama / Hugging Face AI engine for flashcards.
    Does NOT throw 500 error if Ollama is not running.
    """
    from app.ai.hf_provider import HuggingFaceSummaryProvider
    hf_provider = HuggingFaceSummaryProvider()
    if hf_provider.is_configured():
        return OllamaStatusResponse(
            available=True,
            model=hf_provider.model,
            installed_models=[hf_provider.model],
            message="Hugging Face AI Engine ready (Qwen2.5-72B-Instruct)"
        )

    status = ollama_provider.check_health()
    return OllamaStatusResponse(
        available=status["available"],
        model=status["model"],
        installed_models=status["installed_models"],
        message=status["message"]
    )

# Get Flashcards list
@router.get("", response_model=List[FlashcardSchema])
def get_flashcards(
    topic: Optional[str] = None,
    due_only: bool = False,
    note_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Flashcard)
    if topic:
        query = query.filter(Flashcard.topic.ilike(f"%{topic}%"))
    if note_id:
        query = query.filter(Flashcard.note_id == note_id)
    if due_only:
        query = query.filter(Flashcard.next_review_at <= datetime.utcnow())

    cards = query.order_by(Flashcard.created_at.desc()).all()

    # If filtering by note_id and no flashcards exist yet, generate them via Local Ollama
    if note_id and not cards:
        note = db.query(Note).filter(Note.id == note_id).first()
        if note and (note.clean_text or note.original_ocr_text):
            req = FlashcardGenerateRequest(note_id=note_id, count=10, difficulty="mixed")
            res = local_flashcard_service.generate_flashcards(db=db, req=req)
            if res["success"]:
                # Re-fetch created records from DB
                return db.query(Flashcard).filter(Flashcard.note_id == note_id).order_by(Flashcard.created_at.desc()).all()

    return cards

# Primary Ollama Flashcard Generator Endpoint
@router.post("/generate", response_model=Dict[str, Any])
def generate_flashcards_post(
    req: FlashcardGenerateRequest,
    db: Session = Depends(get_db)
):
    """
    Generates study flashcards strictly grounded in Clean Digital Notes using Local Ollama.
    """
    result = local_flashcard_service.generate_flashcards(db=db, req=req)
    if not result["success"]:
        raise HTTPException(
            status_code=503 if not result["ollama_status"]["available"] else 400,
            detail=result["error"] or "Flashcard generation failed."
        )
    return result

# Path-based Generate Endpoint for compatibility
@router.post("/generate/{note_id}", response_model=List[FlashcardSchema])
def generate_more_flashcards(
    note_id: str,
    count: int = 10,
    difficulty: str = "mixed",
    force_regenerate: bool = True,
    db: Session = Depends(get_db)
):
    """
    Path-based endpoint to generate flashcards from note using Local Ollama.
    """
    req = FlashcardGenerateRequest(
        note_id=note_id,
        count=count,
        difficulty=difficulty,
        force_regenerate=force_regenerate
    )
    result = local_flashcard_service.generate_flashcards(db=db, req=req)
    if not result["success"]:
        raise HTTPException(
            status_code=503 if not result["ollama_status"]["available"] else 400,
            detail=result["error"] or "Flashcard generation failed."
        )

    # Return refreshed database Flashcard records
    return db.query(Flashcard).filter(Flashcard.note_id == note_id).order_by(Flashcard.created_at.desc()).all()

# Review Endpoint (SM-2 Spaced Repetition)
@router.post("/review/{card_id}", response_model=FlashcardSchema)
def review_flashcard(card_id: str, req: FlashcardReviewRequest, db: Session = Depends(get_db)):
    card = db.query(Flashcard).filter(Flashcard.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found")

    res = FlashcardService.calculate_srs(
        rating=req.rating,
        current_ease=card.ease_factor,
        current_interval=card.interval,
        repetitions=card.repetitions
    )

    card.ease_factor = res["ease_factor"]
    card.interval = res["interval"]
    card.repetitions = res["repetitions"]
    card.next_review_at = res["next_review_at"]
    card.status = res["status"]

    review_log = FlashcardReview(
        flashcard_id=card.id,
        rating=req.rating,
        time_taken_seconds=req.time_taken_seconds
    )
    db.add(review_log)
    db.commit()
    db.refresh(card)
    return card

# Edit Flashcard
@router.put("/{card_id}", response_model=FlashcardSchema)
def edit_flashcard(
    card_id: str,
    question: Optional[str] = Body(None),
    answer: Optional[str] = Body(None),
    topic: Optional[str] = Body(None),
    difficulty: Optional[str] = Body(None),
    db: Session = Depends(get_db)
):
    card = db.query(Flashcard).filter(Flashcard.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found")

    if question:
        card.question = question
    if answer:
        card.answer = answer
    if topic:
        card.topic = topic
    if difficulty:
        card.difficulty = difficulty

    db.commit()
    db.refresh(card)
    return card

# Delete Flashcard
@router.delete("/{card_id}")
def delete_flashcard(card_id: str, db: Session = Depends(get_db)):
    card = db.query(Flashcard).filter(Flashcard.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found")

    db.delete(card)
    db.commit()
    return {"message": "Flashcard permanently deleted", "id": card_id}
