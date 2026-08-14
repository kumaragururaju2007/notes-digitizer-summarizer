import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.ai.demo_provider import DemoAIProvider

client = TestClient(app)
ai_provider = DemoAIProvider()

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["app"] == "NoteWise AI"

def test_get_notes():
    response = client.get("/api/notes")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0

def test_get_distinct_subjects():
    response = client.get("/api/notes/subjects")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0

def test_auto_subject_detection_physics():
    text = "Faraday's Law of Induction. The induced voltage EMF = - d(Phi)/dt in a magnetic field circuit."
    detection = ai_provider.detect_subject_and_topic(text)
    assert detection["subject"] in ("Physics", "Electronics & Electrical")
    assert len(detection["formulas"]) > 0

def test_auto_subject_detection_chemistry():
    text = "Organic Chemistry: Synthesis of benzene from alkynes using catalyst reaction."
    detection = ai_provider.detect_subject_and_topic(text)
    assert detection["subject"] == "Chemistry"

def test_user_metadata_override():
    notes_res = client.get("/api/notes").json()
    note_id = notes_res[0]["id"]
    
    # Perform user metadata override
    update_res = client.put(f"/api/notes/{note_id}", json={
        "subject": "Advanced Engineering",
        "topic": "System Optimizations"
    })
    assert update_res.status_code == 200
    updated_data = update_res.json()
    assert updated_data["subject"] == "Advanced Engineering"
    assert updated_data["topic"] == "System Optimizations"

def test_tutor_with_context_scope():
    response = client.post("/api/tutor/chat", json={
        "message": "Explain the key formulas in my notes",
        "context_scope": "all_notes"
    })
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "context_source" in data

def test_get_flashcards():
    response = client.get("/api/flashcards")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0

def test_get_questions_endpoint_removed():
    response = client.get("/api/questions")
    assert response.status_code == 404

def test_analytics():
    response = client.get("/api/analytics")
    assert response.status_code == 200
    data = response.json()
    assert "streak_days" in data
    assert "quiz_accuracy" in data

def test_global_search():
    response = client.get("/api/search?q=Law")
    assert response.status_code == 200
    data = response.json()
    assert "notes" in data

def test_audio_transcribe():
    response = client.post("/api/audio/transcribe", data={"raw_text": "Um like basically machine learning uses loss functions to optimize model weights right."})
    assert response.status_code == 200
    data = response.json()
    assert "raw_transcript" in data
    assert "clean_transcript" in data
    assert "machine learning" in data["clean_transcript"].lower()

def test_audio_create_note():
    response = client.post("/api/audio/create-note", json={
        "title": "Operating Systems Voice Note",
        "subject": "Computer Science",
        "topic": "Process Scheduling",
        "transcript": "Process scheduling manages CPU time using round robin and priority queues.",
        "auto_generate_all": True
    })
    assert response.status_code == 200
    data = response.json()
    assert "note_id" in data
    assert data["title"] == "Operating Systems Voice Note"

