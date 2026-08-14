import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.database import init_db

init_db()
client = TestClient(app)

def test_explain_word():
    res = client.post("/api/vocabulary/explain", json={
        "word": "mitochondria",
        "context_sentence": "Mitochondria are membrane-bound cell organelles that generate chemical energy.",
        "subject": "Biology",
        "topic": "Cellular Biology"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["word"] == "mitochondria"
    assert "energy" in data["meaning"].lower() or "atp" in data["meaning"].lower() or "cell" in data["meaning"].lower()
    assert data["subject"] == "Biology"
    assert "Tamil" in data["translations_json"]

def test_save_and_get_vocabulary():
    save_res = client.post("/api/vocabulary", json={
        "word": "encapsulation",
        "meaning": "Bundling data and methods together inside a single unit.",
        "simple_explanation": "Like a capsule containing medicine.",
        "subject": "Computer Science",
        "topic": "OOP"
    })
    assert save_res.status_code == 200
    saved_item = save_res.json()
    assert saved_item["word"] == "encapsulation"

    get_res = client.get("/api/vocabulary?subject=Computer Science")
    assert get_res.status_code == 200
    items = get_res.json()
    assert len(items) >= 1
    assert any(i["word"] == "encapsulation" for i in items)

def test_vocabulary_quiz():
    quiz_res = client.get("/api/vocabulary/quiz")
    assert quiz_res.status_code == 200
    data = quiz_res.json()
    assert "flashcards" in data
    assert "questions" in data
