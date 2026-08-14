import os
import sys
import pytest
from fastapi.testclient import TestClient

# Ensure backend directory is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.database.database import SessionLocal
from app.database.models import Note, Flashcard, QuizSession, User, TutorSession

client = TestClient(app)

def test_empty_database_analytics_and_history():
    """Verify empty database returns strictly ZERO metrics and empty lists (Requirement 7 & 22)."""
    db = SessionLocal()
    try:
        # Clear existing tables for pure clean state test
        db.query(QuizSession).delete()
        db.query(Flashcard).delete()
        db.query(Note).delete()
        db.query(TutorSession).delete()
        db.commit()
    finally:
        db.close()

    # Test GET /api/analytics
    res = client.get("/api/analytics")
    assert res.status_code == 200
    data = res.json()
    assert data["streak_days"] == 0
    assert data["quiz_accuracy"] == 0.0
    assert data["questions_attempted"] == 0
    assert data["flashcards_mastered"] == 0
    assert data["notes_processed"] == 0
    assert data["subjects"] == []

    # Test GET /api/history
    history_res = client.get("/api/history")
    assert history_res.status_code == 200
    h_data = history_res.json()
    assert h_data["items"] == []


def test_real_note_creation_history_tracking():
    """Verify uploading a note creates exactly 1 real history item with actual title (Requirement 8 & 19)."""
    db = SessionLocal()
    try:
        note = Note(
            id="note-real-test-01",
            title="Photosynthesis Lab Notes.pdf",
            subject="Biology",
            topic="Plant Physiology",
            page_count=2,
            status="completed"
        )
        db.add(note)
        db.commit()
    finally:
        db.close()

    # Verify history returns real uploaded document
    history_res = client.get("/api/history")
    assert history_res.status_code == 200
    items = history_res.json()["items"]
    assert len(items) == 1
    assert items[0]["title"] == "Photosynthesis Lab Notes.pdf"
    assert items[0]["subject"] == "Biology"
    assert items[0]["pages"] == 2

    # Verify analytics reflects Biology subject only (no fake DBMS/Python/CN)
    analytics_res = client.get("/api/analytics")
    assert analytics_res.status_code == 200
    a_data = analytics_res.json()
    assert a_data["notes_processed"] == 1
    assert len(a_data["subjects"]) == 1
    assert a_data["subjects"][0]["subject"] == "Biology"


def test_real_quiz_completion_analytics():
    """Verify completing a real quiz updates quiz accuracy and questions attempted from DB (Requirement 3 & 4)."""
    db = SessionLocal()
    try:
        quiz = QuizSession(
            id="quiz-real-01",
            subject="Biology",
            title="Biology Photosynthesis Quiz",
            total_questions=10,
            score=8,
            accuracy=80.0
        )
        db.add(quiz)
        db.commit()
    finally:
        db.close()

    analytics_res = client.get("/api/analytics")
    assert analytics_res.status_code == 200
    a_data = analytics_res.json()
    assert a_data["questions_attempted"] == 10
    assert a_data["quiz_accuracy"] == 80.0
    assert a_data["quizzes_completed"] == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
