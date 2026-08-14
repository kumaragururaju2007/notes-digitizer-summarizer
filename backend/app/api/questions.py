from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import Question, Note
from app.schemas.schemas import QuestionSchema
from app.ai.llm_provider import LLMAIProvider

router = APIRouter(prefix="/questions", tags=["Questions"])
ai_provider = LLMAIProvider()

@router.get("", response_model=List[QuestionSchema])
def get_questions(
    subject: Optional[str] = None,
    topic: Optional[str] = None,
    difficulty: Optional[str] = None,
    question_type: Optional[str] = None,
    favorites_only: bool = False,
    incorrect_only: bool = False,
    needs_revision_only: bool = False,
    note_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Question)
    if subject:
        query = query.filter(Question.subject.ilike(f"%{subject}%"))
    if topic:
        query = query.filter(Question.topic.ilike(f"%{topic}%"))
    if difficulty:
        query = query.filter(Question.difficulty == difficulty)
    if question_type:
        query = query.filter(Question.question_type == question_type)
    if favorites_only:
        query = query.filter(Question.is_favorite == True)
    if incorrect_only:
        query = query.filter(Question.is_incorrect == True)
    if needs_revision_only:
        query = query.filter(Question.needs_revision == True)
    if note_id:
        query = query.filter(Question.note_id == note_id)

    q_records = query.order_by(Question.created_at.desc()).all()

    # Lazy generation for note_id if no questions exist yet
    if note_id and not q_records:
        note = db.query(Note).filter(Note.id == note_id).first()
        if note and (note.clean_text or note.original_ocr_text):
            q_list = ai_provider.generate_questions(note.clean_text or note.original_ocr_text or "", count=5, subject=note.subject, topic=note.topic)
            created = []
            for q in q_list:
                rec = Question(
                    note_id=note.id,
                    subject=note.subject,
                    topic=note.topic,
                    question_text=q["question_text"],
                    options_json=q.get("options_json"),
                    correct_answer=q["correct_answer"],
                    explanation=q.get("explanation"),
                    question_type=q.get("question_type", "mcq"),
                    difficulty=q.get("difficulty", "medium")
                )
                db.add(rec)
                created.append(rec)
            db.commit()
            for r in created:
                db.refresh(r)
            return created

    return q_records

@router.post("/generate/{note_id}", response_model=List[QuestionSchema])
def generate_questions(note_id: str, count: int = 5, difficulty: str = "medium", db: Session = Depends(get_db)):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    q_list = ai_provider.generate_questions(note.clean_text or note.original_ocr_text or "", count=count, difficulty=difficulty)
    created = []
    for q in q_list:
        rec = Question(
            note_id=note.id,
            subject=note.subject,
            topic=note.topic,
            question_text=q["question_text"],
            options_json=q.get("options_json"),
            correct_answer=q["correct_answer"],
            explanation=q.get("explanation"),
            question_type=q.get("question_type", "mcq"),
            difficulty=q.get("difficulty", "medium")
        )
        db.add(rec)
        created.append(rec)

    db.commit()
    for r in created:
        db.refresh(r)

    return created

@router.put("/{question_id}", response_model=QuestionSchema)
def update_question(
    question_id: str,
    is_favorite: Optional[bool] = None,
    is_incorrect: Optional[bool] = None,
    needs_revision: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    if is_favorite is not None:
        q.is_favorite = is_favorite
    if is_incorrect is not None:
        q.is_incorrect = is_incorrect
    if needs_revision is not None:
        q.needs_revision = needs_revision

    db.commit()
    db.refresh(q)
    return q

@router.delete("/{question_id}")
def delete_question(question_id: str, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    db.delete(q)
    db.commit()
    return {"message": "Question deleted", "id": question_id}
