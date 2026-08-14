import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.database import init_db

init_db()
client = TestClient(app)

def test_explore_topic_modes_and_depths():
    # Test beginner depth
    res_beg = client.post("/api/tutor/explore-topic", json={
        "topic": "Photosynthesis",
        "subject": "Biology",
        "depth": "beginner"
    })
    assert res_beg.status_code == 200
    data_beg = res_beg.json()
    assert data_beg["topic"] == "Photosynthesis"
    assert data_beg["depth"] == "beginner"
    assert "additional_ai_knowledge" in data_beg
    assert "related_topics" in data_beg
    assert "deep_dive" in data_beg
    assert len(data_beg["deep_dive"]) >= 8

    # Test advanced depth
    res_adv = client.post("/api/tutor/explore-topic", json={
        "topic": "SQL Joins",
        "subject": "Computer Science",
        "depth": "advanced"
    })
    assert res_adv.status_code == 200
    data_adv = res_adv.json()
    assert data_adv["depth"] == "advanced"
    assert len(data_adv["next_learning_steps"]) >= 3

def test_get_weak_topics():
    res = client.get("/api/tutor/weak-topics")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
