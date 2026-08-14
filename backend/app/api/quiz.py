from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from app.database.database import get_db
from app.database.models import Question, QuizSession, QuestionAttempt, QuizQuestion, Note
from app.schemas.schemas import QuizStartRequest, QuizAnswerRequest
from app.ai.adaptive_engine import AdaptiveQuizEngine
from app.ai.llm_provider import LLMAIProvider

router = APIRouter(prefix="/quiz", tags=["Adaptive Quiz"])
ai_provider = LLMAIProvider()

@router.post("/generate")
@router.post("/generate/{note_id}")
def generate_quiz_for_note(
    note_id: Optional[str] = None,
    scan_id: Optional[str] = None,
    count: int = 5,
    difficulty: str = "medium",
    db: Session = Depends(get_db)
):
    """
    Generates quiz questions strictly grounded in the CURRENT scan (scan_id / note_id).
    Does NOT use previous documents, old notes, or global note search.
    """
    target_id = scan_id or note_id
    if not target_id:
        raise HTTPException(
            status_code=400,
            detail="Current scan is unavailable. Please scan the document again."
        )

    note = db.query(Note).filter(Note.id == target_id).first()
    if not note:
        raise HTTPException(
            status_code=400,
            detail="Current scan is unavailable. Please scan the document again."
        )

    clean_text = note.clean_text or note.original_ocr_text or ""
    if not clean_text or not clean_text.strip():
        raise HTTPException(
            status_code=400,
            detail="The current scan does not contain enough readable information to generate a reliable question. Please scan the page again."
        )

    # Check for cached questions from duplicate image file_hash or identical note text
    matched_questions = None
    if note.file_hash:
        matched_questions = (
            db.query(Question)
            .join(Note, Note.id == Question.note_id)
            .filter(Note.file_hash == note.file_hash, Note.id != note.id)
            .all()
        )
    if not matched_questions and clean_text:
        matched_questions = (
            db.query(Question)
            .join(Note, Note.id == Question.note_id)
            .filter(Note.clean_text == clean_text, Note.id != note.id)
            .all()
        )

    if matched_questions:
        created_questions = []
        for mq in matched_questions:
            rec = Question(
                note_id=note.id,
                scan_id=note.id,
                subject=note.subject or mq.subject or "General",
                topic=note.topic or mq.topic or "General",
                question_text=mq.question_text,
                options_json=mq.options_json,
                correct_answer=mq.correct_answer,
                explanation=mq.explanation,
                question_type=mq.question_type,
                difficulty=mq.difficulty
            )
            db.add(rec)
            created_questions.append(rec)
        db.commit()
        for r in created_questions:
            db.refresh(r)
        print(f"[QUIZ CACHE HIT] Reused {len(created_questions)} questions from duplicate image/content (0 HuggingFace tokens consumed).")
    else:
        # Generate questions via Hugging Face / LLMAIProvider strictly grounded in current scan text
        questions = ai_provider.generate_questions(
            note_text=clean_text,
            count=count,
            difficulty=difficulty,
            subject=note.subject or "General",
            topic=note.topic or "General"
        )

        created_questions = []
        for q in questions:
            rec = Question(
                note_id=note.id,
                scan_id=note.id,
                subject=note.subject or "General",
                topic=note.topic or "General",
                question_text=q["question_text"],
                options_json=q.get("options_json"),
                correct_answer=q["correct_answer"],
                explanation=q.get("explanation"),
                question_type=q.get("question_type", "mcq"),
                difficulty=q.get("difficulty", difficulty)
            )
            db.add(rec)
            created_questions.append(rec)

        db.commit()
        for r in created_questions:
            db.refresh(r)

    return {
        "status": "success",
        "scan_id": note.id,
        "count": len(created_questions),
        "questions": [
            {
                "id": q.id,
                "question_text": q.question_text,
                "options": q.options_json,
                "correct_answer": q.correct_answer,
                "explanation": q.explanation,
                "question_type": q.question_type,
                "difficulty": q.difficulty,
                "topic": q.topic,
                "subject": q.subject,
                "scan_id": q.scan_id
            }
            for q in created_questions
        ]
    }

@router.post("/start")
def start_quiz(req: QuizStartRequest, db: Session = Depends(get_db)):
    """
    Starts a unique Adaptive Quiz Session strictly associated with the CURRENT scan_id.
    Never uses global note search, old notes, or previous sessions.
    """
    current_scan_id = req.scan_id or req.note_id
    if not current_scan_id:
        raise HTTPException(
            status_code=400,
            detail="Current scan is unavailable. Please scan the document again."
        )

    # 1. Fetch current scan document
    note = db.query(Note).filter(Note.id == current_scan_id).first()
    if not note:
        raise HTTPException(
            status_code=400,
            detail="Current scan is unavailable. Please scan the document again."
        )

    clean_text = note.clean_text or note.original_ocr_text or ""
    if not clean_text or not clean_text.strip():
        raise HTTPException(
            status_code=400,
            detail="The current scan does not contain enough readable information to generate a reliable question. Please scan the page again."
        )

    # 2. Query questions strictly belonging to THIS current_scan_id
    questions = db.query(Question).filter(Question.scan_id == current_scan_id).all()

    # 3. If no questions exist yet for THIS current scan, generate or reuse cached
    if not questions:
        # Check for cached questions from duplicate image file_hash or identical note text
        matched_questions = None
        if note.file_hash:
            matched_questions = (
                db.query(Question)
                .join(Note, Note.id == Question.note_id)
                .filter(Note.file_hash == note.file_hash, Note.id != note.id)
                .all()
            )
        if not matched_questions and clean_text:
            matched_questions = (
                db.query(Question)
                .join(Note, Note.id == Question.note_id)
                .filter(Note.clean_text == clean_text, Note.id != note.id)
                .all()
            )

        if matched_questions:
            for mq in matched_questions:
                rec = Question(
                    note_id=note.id,
                    scan_id=note.id,
                    subject=note.subject or mq.subject or "General",
                    topic=note.topic or mq.topic or "General",
                    question_text=mq.question_text,
                    options_json=mq.options_json,
                    correct_answer=mq.correct_answer,
                    explanation=mq.explanation,
                    question_type=mq.question_type,
                    difficulty=mq.difficulty
                )
                db.add(rec)
            db.commit()
            print(f"[QUIZ CACHE HIT] Reused {len(matched_questions)} questions for session from duplicate image/content (0 HuggingFace tokens consumed).")
        else:
            q_list = ai_provider.generate_questions(
                note_text=clean_text,
                count=req.question_count,
                difficulty=req.difficulty,
                subject=note.subject or "General",
                topic=note.topic or "General"
            )
            if not q_list:
                raise HTTPException(
                    status_code=400,
                    detail="The current scan does not contain enough readable information to generate a reliable question. Please scan the page again."
                )

            for q in q_list:
                rec = Question(
                    note_id=note.id,
                    scan_id=note.id,
                    subject=note.subject or "General",
                    topic=note.topic or "General",
                    question_text=q["question_text"],
                    options_json=q.get("options_json"),
                    correct_answer=q["correct_answer"],
                    explanation=q.get("explanation"),
                    question_type=q.get("question_type", "mcq"),
                    difficulty=q.get("difficulty", req.difficulty)
                )
                db.add(rec)
            db.commit()

        questions = db.query(Question).filter(Question.scan_id == current_scan_id).all()

    if not questions:
        raise HTTPException(
            status_code=400,
            detail="The current scan does not contain enough readable information to generate a reliable question. Please scan the page again."
        )

    # Filter strictly for questions matching THIS current_scan_id
    selected = [q for q in questions if q.scan_id == current_scan_id][:req.question_count]
    if not selected:
        raise HTTPException(
            status_code=400,
            detail="The current scan does not contain enough readable information to generate a reliable question. Please scan the page again."
        )

    # 4. Create isolated QuizSession tied to current_scan_id
    session = QuizSession(
        note_id=note.id,
        scan_id=note.id,
        subject=note.subject or "General",
        title=f"Quiz — {note.title}",
        difficulty=req.difficulty,
        total_questions=len(selected)
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    for idx, q in enumerate(selected):
        db.add(QuizQuestion(
            quiz_session_id=session.id,
            question_id=q.id,
            order_index=idx
        ))

    db.commit()

    return {
        "quiz_session_id": session.id,
        "session_id": session.id,
        "scan_id": note.id,
        "current_scan_id": note.id,
        "title": session.title,
        "subject": session.subject,
        "difficulty": session.difficulty,
        "total_questions": len(selected),
        "questions": [
            {
                "id": q.id,
                "question_text": q.question_text,
                "options": q.options_json or [],
                "question_type": q.question_type,
                "difficulty": q.difficulty,
                "topic": q.topic,
                "scan_id": q.scan_id
            }
            for q in selected
        ]
    }

@router.post("/answer")
@router.post("/submit")
def submit_quiz_answer(req: QuizAnswerRequest, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == req.question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    is_correct = (req.user_answer.strip().lower() == q.correct_answer.strip().lower())
    
    # Calculate next recommended difficulty
    next_diff = AdaptiveQuizEngine.calculate_next_difficulty(
        current_difficulty=q.difficulty,
        is_correct=is_correct,
        time_taken_seconds=req.time_taken_seconds
    )

    attempt = QuestionAttempt(
        question_id=q.id,
        quiz_session_id=req.quiz_session_id,
        user_answer=req.user_answer,
        is_correct=is_correct,
        time_taken_seconds=req.time_taken_seconds
    )
    db.add(attempt)

    if not is_correct:
        q.is_incorrect = True
        q.needs_revision = True

    db.commit()

    return {
        "is_correct": is_correct,
        "correct_answer": q.correct_answer,
        "explanation": q.explanation,
        "recommended_next_difficulty": next_diff
    }

@router.post("/complete/{session_id}")
def complete_quiz(session_id: str, db: Session = Depends(get_db)):
    session = db.query(QuizSession).filter(QuizSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Quiz session not found")

    attempts = db.query(QuestionAttempt).filter(QuestionAttempt.quiz_session_id == session_id).all()
    
    correct_count = sum(1 for a in attempts if a.is_correct)
    total_time = sum(a.time_taken_seconds for a in attempts)
    accuracy = (correct_count / len(attempts) * 100) if attempts else 0.0

    attempt_dicts = []
    for a in attempts:
        q = db.query(Question).filter(Question.id == a.question_id).first()
        topic_name = q.topic if q else "General"
        attempt_dicts.append({"topic": topic_name, "is_correct": a.is_correct})

    topic_analysis = AdaptiveQuizEngine.identify_weak_topics(attempt_dicts)

    session.score = correct_count
    session.accuracy = round(accuracy, 1)
    session.time_taken_seconds = total_time
    session.weak_topics_json = topic_analysis["weak_topics"]
    session.strong_topics_json = topic_analysis["strong_topics"]
    session.completed_at = datetime.utcnow()

    db.commit()
    db.refresh(session)

    return {
        "session_id": session.id,
        "title": session.title,
        "score": session.score,
        "total_questions": session.total_questions,
        "accuracy": session.accuracy,
        "time_taken_seconds": session.time_taken_seconds,
        "weak_topics": session.weak_topics_json,
        "strong_topics": session.strong_topics_json
    }
