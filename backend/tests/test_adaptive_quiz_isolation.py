import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database.database import SessionLocal, engine, Base, init_db
from app.database.models import Note, Question, QuizSession

client = TestClient(app)

def setup_function():
    # Ensure tables and columns exist
    init_db()

def test_quiz_session_isolation_photosynthesis_vs_dbms_vs_math():
    db = SessionLocal()
    
    # 1. Create Scan A: Photosynthesis
    scan_a = Note(
        id="scan_photo_101",
        title="Photosynthesis Notes",
        subject="Biology",
        topic="Photosynthesis",
        clean_text="Photosynthesis is the process by which green plants convert light energy into chemical energy to synthesize glucose using carbon dioxide and water."
    )
    # Remove existing if any
    db.query(Note).filter(Note.id.in_(["scan_photo_101", "scan_dbms_202", "scan_math_303"])).delete(synchronize_session=False)
    db.commit()

    db.add(scan_a)
    
    # 2. Create Scan B: DBMS
    scan_b = Note(
        id="scan_dbms_202",
        title="Database Management System",
        subject="Computer Science",
        topic="DBMS",
        clean_text="A Database Management System (DBMS) is software for storing and retrieving user data while considering appropriate security measures. SQL is used for querying relational databases."
    )
    db.add(scan_b)

    # 3. Create Scan C: Mathematics
    scan_c = Note(
        id="scan_math_303",
        title="Calculus Derivatives",
        subject="Mathematics",
        topic="Derivatives",
        clean_text="The derivative of a function measures the sensitivity to change of the function value with respect to a change in its argument. dy/dx of x^2 is 2x."
    )
    db.add(scan_c)
    db.commit()
    db.close()

    # -------------------------------------------------------------
    # TEST 1: Quiz for Scan A (Photosynthesis)
    # -------------------------------------------------------------
    res_a = client.post("/api/quiz/start", json={
        "scan_id": "scan_photo_101",
        "question_count": 3
    })
    assert res_a.status_code == 200
    data_a = res_a.json()
    assert data_a["scan_id"] == "scan_photo_101"
    assert data_a["current_scan_id"] == "scan_photo_101"
    assert len(data_a["questions"]) > 0

    for q in data_a["questions"]:
        assert q["scan_id"] == "scan_photo_101"
        assert "dbms" not in q["question_text"].lower()
        assert "derivative" not in q["question_text"].lower()

    # -------------------------------------------------------------
    # TEST 2: Quiz for Scan B (DBMS) - ZERO Photosynthesis questions
    # -------------------------------------------------------------
    res_b = client.post("/api/quiz/start", json={
        "scan_id": "scan_dbms_202",
        "question_count": 3
    })
    assert res_b.status_code == 200
    data_b = res_b.json()
    assert data_b["scan_id"] == "scan_dbms_202"
    assert data_b["current_scan_id"] == "scan_dbms_202"
    assert len(data_b["questions"]) > 0

    for q in data_b["questions"]:
        assert q["scan_id"] == "scan_dbms_202"
        assert "photosynthesis" not in q["question_text"].lower()
        assert "chlorophyll" not in q["question_text"].lower()
        assert "derivative" not in q["question_text"].lower()

    # -------------------------------------------------------------
    # TEST 3: Quiz for Scan C (Mathematics) - ZERO Photosynthesis or DBMS
    # -------------------------------------------------------------
    res_c = client.post("/api/quiz/start", json={
        "scan_id": "scan_math_303",
        "question_count": 3
    })
    assert res_c.status_code == 200
    data_c = res_c.json()
    assert data_c["scan_id"] == "scan_math_303"
    assert data_c["current_scan_id"] == "scan_math_303"
    assert len(data_c["questions"]) > 0

    for q in data_c["questions"]:
        assert q["scan_id"] == "scan_math_303"
        assert "photosynthesis" not in q["question_text"].lower()
        assert "dbms" not in q["question_text"].lower()

def test_missing_scan_source_validation():
    # Attempting to start quiz without scan_id or with invalid scan_id must reject cleanly
    res = client.post("/api/quiz/start", json={"question_count": 5})
    assert res.status_code == 400
    assert "Current scan is unavailable" in res.json()["detail"]

    res_invalid = client.post("/api/quiz/start", json={"scan_id": "non_existent_id"})
    assert res_invalid.status_code == 400
    assert "Current scan is unavailable" in res_invalid.json()["detail"]

def test_empty_scan_text_no_fallback():
    db = SessionLocal()
    db.query(Note).filter(Note.id == "empty_scan_404").delete(synchronize_session=False)
    db.commit()

    empty_scan = Note(
        id="empty_scan_404",
        title="Blank Scan",
        clean_text="",
        original_ocr_text=""
    )
    db.add(empty_scan)
    db.commit()
    db.close()

    res = client.post("/api/quiz/start", json={"scan_id": "empty_scan_404"})
    assert res.status_code == 400
    assert "The current scan does not contain enough readable information" in res.json()["detail"]
