from datetime import datetime, timedelta
from typing import List, Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import User, Note, Flashcard, Question, QuizSession, TutorSession, LearningProgress

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("")
def get_analytics(db: Session = Depends(get_db)):
    """
    Returns 100% REAL student analytics calculated strictly from actual database records.
    Returns zero/empty state if no learning activity has occurred yet.
    """
    user = db.query(User).first()
    notes = db.query(Note).all()
    notes_count = len(notes)
    
    flashcards = db.query(Flashcard).all()
    flashcards_count = len(flashcards)
    flashcards_mastered = db.query(Flashcard).filter(Flashcard.status == "mastered").count()
    
    quizzes = db.query(QuizSession).all()
    total_quizzes = len(quizzes)
    
    questions_attempted = sum(q.total_questions for q in quizzes if q.total_questions)
    total_correct_score = sum(q.score for q in quizzes if q.score)

    # Real Quiz Accuracy (Requirement 3 & 4)
    if questions_attempted > 0:
        quiz_accuracy = round((total_correct_score / questions_attempted) * 100, 1)
    else:
        quiz_accuracy = 0.0

    # Real Study Streak Calculation (Requirement 2)
    # Collect timestamps from real learning activities (notes, quizzes, tutor sessions)
    activity_dates = set()
    
    for n in notes:
        if hasattr(n, 'created_at') and n.created_at:
            activity_dates.add(n.created_at.date())
            
    for q in quizzes:
        if hasattr(q, 'created_at') and q.created_at:
            activity_dates.add(q.created_at.date())

    tutor_sessions = db.query(TutorSession).all()
    for t in tutor_sessions:
        if hasattr(t, 'created_at') and t.created_at:
            activity_dates.add(t.created_at.date())

    today = datetime.utcnow().date()
    yesterday = today - timedelta(days=1)
    
    streak_days = 0
    if today in activity_dates:
        streak_days = 1
        curr = yesterday
        while curr in activity_dates:
            streak_days += 1
            curr -= timedelta(days=1)
    elif yesterday in activity_dates:
        streak_days = 1
        curr = yesterday - timedelta(days=1)
        while curr in activity_dates:
            streak_days += 1
            curr -= timedelta(days=1)

    # Real Subject Mastery Breakdown (Requirement 6)
    # Only derive subjects from actual uploaded notes
    subjects_data = []
    distinct_subjects = db.query(Note.subject).filter(Note.subject.isnot(None), Note.subject != "").distinct().all()
    
    for (sub_name,) in distinct_subjects:
        if not sub_name or sub_name.strip() in ("", "General"):
            continue
            
        sub_notes_count = db.query(Note).filter(Note.subject == sub_name).count()
        sub_flash_count = db.query(Flashcard).filter(Flashcard.topic == sub_name).count()
        sub_quizzes = db.query(QuizSession).filter(QuizSession.subject == sub_name).all()
        
        sub_attempted = sum(q.total_questions for q in sub_quizzes if q.total_questions)
        sub_score = sum(q.score for q in sub_quizzes if q.score)
        
        if sub_attempted > 0:
            sub_mastery = round((sub_score / sub_attempted) * 100, 1)
        else:
            sub_mastery = 0.0

        subjects_data.append({
            "subject": sub_name,
            "total_notes": sub_notes_count,
            "total_flashcards": sub_flash_count,
            "mastery_percentage": sub_mastery
        })

    return {
        "user_name": user.name if user else "Student",
        "streak_days": streak_days,
        "total_study_time_minutes": user.total_study_time_minutes if user else 0,
        "notes_processed": notes_count,
        "flashcards_created": flashcards_count,
        "flashcards_mastered": flashcards_mastered,
        "questions_attempted": questions_attempted,
        "quizzes_completed": total_quizzes,
        "quiz_accuracy": quiz_accuracy,
        "subjects": subjects_data
    }
