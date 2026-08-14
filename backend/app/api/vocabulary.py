from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import VocabularyItem, Note
from app.schemas.schemas import (
    WordMeaningRequest, WordMeaningResponse, VocabularyCreateRequest, VocabularyItemSchema
)
from app.ai.llm_provider import LLMAIProvider

router = APIRouter(prefix="/vocabulary", tags=["Vocabulary"])
ai_provider = LLMAIProvider()

@router.post("/explain", response_model=WordMeaningResponse)
def explain_word(req: WordMeaningRequest, db: Session = Depends(get_db)):
    note_text = None
    source_note_title = None

    if req.note_id:
        note = db.query(Note).filter(Note.id == req.note_id).first()
        if note:
            note_text = note.clean_text or note.original_ocr_text
            source_note_title = note.title
            if not req.subject or req.subject in ("General", "Auto-Detect"):
                req.subject = note.subject
            if not req.topic or req.topic in ("General", "Uncategorized", "Auto-Detect"):
                req.topic = note.topic

    result = ai_provider.explain_word(
        word=req.word,
        context_sentence=req.context_sentence,
        note_text=note_text,
        subject=req.subject,
        topic=req.topic,
        target_lang=req.target_lang
    )

    if req.note_id:
        result["source_note_id"] = req.note_id
        result["source_note_title"] = source_note_title

    return result

@router.post("", response_model=VocabularyItemSchema)
def save_vocabulary_item(req: VocabularyCreateRequest, db: Session = Depends(get_db)):
    # Check if already saved
    existing = db.query(VocabularyItem).filter(
        VocabularyItem.word.ilike(req.word.strip()),
        VocabularyItem.subject == (req.subject or "General")
    ).first()

    if existing:
        # Update existing record
        existing.meaning = req.meaning
        existing.simple_explanation = req.simple_explanation
        existing.contextual_meaning = req.contextual_meaning
        existing.example = req.example
        existing.pronunciation_text = req.pronunciation_text
        existing.topic = req.topic or "General"
        existing.context_sentence = req.context_sentence
        existing.from_note_definition = req.from_note_definition
        existing.ai_explanation = req.ai_explanation
        existing.translations_json = req.translations_json
        db.commit()
        db.refresh(existing)
        return existing

    vocab = VocabularyItem(
        word=req.word.strip(),
        meaning=req.meaning,
        simple_explanation=req.simple_explanation,
        contextual_meaning=req.contextual_meaning,
        example=req.example,
        pronunciation_text=req.pronunciation_text,
        subject=req.subject or "General",
        topic=req.topic or "General",
        context_sentence=req.context_sentence,
        from_note_definition=req.from_note_definition,
        ai_explanation=req.ai_explanation,
        source_note_id=req.source_note_id,
        source_note_title=req.source_note_title,
        translations_json=req.translations_json
    )
    db.add(vocab)
    db.commit()
    db.refresh(vocab)
    return vocab

@router.get("", response_model=List[VocabularyItemSchema])
def get_vocabulary_items(
    subject: Optional[str] = None,
    topic: Optional[str] = None,
    q: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(VocabularyItem)
    if subject and subject != "All Subjects":
        query = query.filter(VocabularyItem.subject.ilike(f"%{subject}%"))
    if topic and topic != "All Topics":
        query = query.filter(VocabularyItem.topic.ilike(f"%{topic}%"))
    if q:
        query = query.filter(
            (VocabularyItem.word.ilike(f"%{q}%")) |
            (VocabularyItem.meaning.ilike(f"%{q}%")) |
            (VocabularyItem.context_sentence.ilike(f"%{q}%"))
        )
    return query.order_by(VocabularyItem.created_at.desc()).all()

@router.delete("/{vocab_id}")
def delete_vocabulary_item(vocab_id: str, db: Session = Depends(get_db)):
    vocab = db.query(VocabularyItem).filter(VocabularyItem.id == vocab_id).first()
    if not vocab:
        raise HTTPException(status_code=404, detail="Vocabulary item not found")
    db.delete(vocab)
    db.commit()
    return {"message": "Vocabulary item deleted successfully", "id": vocab_id}

@router.get("/quiz")
def generate_vocabulary_quiz(
    subject: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(VocabularyItem)
    if subject and subject != "All Subjects":
        query = query.filter(VocabularyItem.subject.ilike(f"%{subject}%"))
    items = query.all()

    if not items:
        return {"flashcards": [], "questions": []}

    flashcards = []
    questions = []

    for item in items:
        flashcards.append({
            "id": f"vocab_fc_{item.id}",
            "word": item.word,
            "subject": item.subject,
            "topic": item.topic,
            "meaning": item.meaning,
            "simple_explanation": item.simple_explanation,
            "example": item.example,
            "context_sentence": item.context_sentence,
            "from_note_definition": item.from_note_definition
        })

        questions.append({
            "id": f"vocab_q_{item.id}",
            "word": item.word,
            "subject": item.subject,
            "question_text": f"What is the contextual meaning of '{item.word}' in {item.subject}?",
            "correct_answer": item.meaning,
            "options_json": [
                item.meaning,
                f"Unrelated definition for {item.word}",
                f"Opposite concept in {item.subject}",
                "General dictionary definition without subject context"
            ],
            "explanation": item.simple_explanation or item.meaning
        })

    return {
        "flashcards": flashcards,
        "questions": questions
    }
