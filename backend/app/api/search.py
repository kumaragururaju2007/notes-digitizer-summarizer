from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import Note, Summary, Flashcard, Question

router = APIRouter(prefix="/search", tags=["Global Search"])

@router.get("")
def global_search(q: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    term = f"%{q}%"

    matched_notes = db.query(Note).filter(
        (Note.title.ilike(term)) | (Note.subject.ilike(term)) | (Note.clean_text.ilike(term))
    ).limit(5).all()

    matched_cards = db.query(Flashcard).filter(
        (Flashcard.question.ilike(term)) | (Flashcard.answer.ilike(term)) | (Flashcard.topic.ilike(term))
    ).limit(5).all()

    matched_questions = db.query(Question).filter(
        (Question.question_text.ilike(term)) | (Question.explanation.ilike(term)) | (Question.topic.ilike(term))
    ).limit(5).all()

    matched_summaries = db.query(Summary).filter(
        (Summary.quick_summary.ilike(term)) | (Summary.detailed_summary.ilike(term))
    ).limit(5).all()

    return {
        "query": q,
        "notes": [{"id": n.id, "title": n.title, "subject": n.subject, "snippet": (n.clean_text or "")[:120]} for n in matched_notes],
        "flashcards": [{"id": f.id, "question": f.question, "answer": f.answer, "topic": f.topic} for f in matched_cards],
        "questions": [{"id": q_item.id, "question_text": q_item.question_text, "topic": q_item.topic} for q_item in matched_questions],
        "summaries": [{"id": s.id, "note_id": s.note_id, "quick_summary": s.quick_summary} for s in matched_summaries]
    }
