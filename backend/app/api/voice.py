from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import Note, Summary, Flashcard, Question

router = APIRouter(prefix="/voice", tags=["Voice Reader"])

@router.get("/payload/{note_id}")
def get_voice_payload(note_id: str, mode: str = "summary", db: Session = Depends(get_db)):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    text_content = ""
    title = note.title

    if mode == "summary":
        summary = db.query(Summary).filter(Summary.note_id == note_id).first()
        if summary:
            text_content = f"{summary.quick_summary}\n\nKey Takeaways:\n" + "\n".join(summary.key_points_json or [])
        else:
            text_content = note.clean_text or note.original_ocr_text or ""
    elif mode == "full":
        text_content = note.clean_text or note.original_ocr_text or ""
    elif mode == "ocr_raw":
        text_content = note.original_ocr_text or note.clean_text or ""
    elif mode == "key_points":
        summary = db.query(Summary).filter(Summary.note_id == note_id).first()
        if summary and summary.key_points_json:
            text_content = "\n".join(summary.key_points_json)
        else:
            text_content = note.clean_text or ""
    elif mode == "flashcards":
        cards = db.query(Flashcard).filter(Flashcard.note_id == note_id).all()
        if cards:
            text_content = "\n".join([f"Question: {c.question} Answer: {c.answer}" for c in cards])
        else:
            text_content = note.clean_text or ""
    elif mode == "questions":
        questions = db.query(Question).filter(Question.note_id == note_id).all()
        if questions:
            text_content = "\n".join([f"Question: {q.question_text} Correct Answer: {q.correct_answer}" for q in questions])
        else:
            text_content = note.clean_text or ""

    sentences = [s.strip() for s in text_content.replace("\n", " ").split(".") if s.strip()]

    return {
        "note_id": note.id,
        "title": title,
        "mode": mode,
        "full_text": text_content,
        "sentences": sentences,
        "sentence_count": len(sentences)
    }
