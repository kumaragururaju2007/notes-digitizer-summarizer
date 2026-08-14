import os
import sys
import pytest
from fastapi.testclient import TestClient

# Ensure backend directory is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.config import settings

client = TestClient(app)

def test_translation_status_endpoint():
    """Verify GET /api/translation/status returns Hugging Face provider availability status."""
    res = client.get("/api/translation/status")
    assert res.status_code == 200
    data = res.json()
    assert "available" in data
    assert data["service"] == "Hugging Face Inference Providers"
    assert data["available"] is True

def test_get_translation_languages():
    """Verify GET /api/translate/languages returns supported language mapping."""
    res = client.get("/api/translate/languages")
    assert res.status_code == 200
    langs = res.json()
    assert isinstance(langs, list)
    codes = [l["code"] for l in langs]
    assert "auto" in codes
    assert "en" in codes
    assert "ta" in codes
    assert "hi" in codes
    assert "te" in codes

def test_word_translation_hello_world_hf():
    """Test 1: Hello world (English -> Tamil via Hugging Face)."""
    res = client.post("/api/translate", json={"text": "Hello world", "source": "en", "target": "ta"})
    assert res.status_code in (200, 503)
    if res.status_code == 200:
        data = res.json()
        assert "translated_text" in data
        assert len(data["translated_text"]) > 0
        assert data["source"] == "en"
        assert data["target"] == "ta"

def test_word_translation_photosynthesis_hf():
    """Test 2: photosynthesis (English -> Tamil via Hugging Face)."""
    res = client.post("/api/translate", json={"text": "photosynthesis", "source": "en", "target": "ta"})
    assert res.status_code in (200, 503)
    if res.status_code == 200:
        data = res.json()
        assert len(data["translated_text"]) > 0

def test_sentence_english_to_tamil_hf():
    """Test 3: Photosynthesis sentence (English -> Tamil via Hugging Face)."""
    sentence = "Photosynthesis is the process by which green plants use sunlight to produce food."
    res = client.post("/api/translate", json={"text": sentence, "source": "en", "target": "ta"})
    assert res.status_code in (200, 503)
    if res.status_code == 200:
        data = res.json()
        assert len(data["translated_text"]) > 0

def test_english_to_hindi_hf():
    """Test 4: photosynthesis (English -> Hindi via Hugging Face)."""
    res = client.post("/api/translate", json={"text": "photosynthesis", "source": "en", "target": "hi"})
    assert res.status_code in (200, 503)
    if res.status_code == 200:
        data = res.json()
        assert len(data["translated_text"]) > 0

def test_english_to_telugu_hf():
    """Test 5: photosynthesis (English -> Telugu via Hugging Face)."""
    res = client.post("/api/translate", json={"text": "photosynthesis", "source": "en", "target": "te"})
    assert res.status_code in (200, 503)
    if res.status_code == 200:
        data = res.json()
        assert len(data["translated_text"]) > 0

def test_tamil_to_english_hf():
    """Test 6: Tamil to English translation via Hugging Face."""
    res = client.post("/api/translate", json={"text": "வணக்கம் உலகம்", "source": "ta", "target": "en"})
    assert res.status_code in (200, 503)
    if res.status_code == 200:
        data = res.json()
        assert len(data["translated_text"]) > 0

def test_in_memory_caching_hf():
    """Verify repeated translation returns cached response."""
    res1 = client.post("/api/translate", json={"text": "photosynthesis", "source": "en", "target": "ta"})
    assert res1.status_code in (200, 503)
    if res1.status_code == 200:
        res2 = client.post("/api/translate", json={"text": "photosynthesis", "source": "en", "target": "ta"})
        assert res2.status_code == 200
        assert res2.json()["cached"] is True

def test_error_handling_identical_languages():
    """Verify error when source and target languages are identical."""
    res = client.post("/api/translate", json={"text": "Hello world", "source": "en", "target": "en"})
    assert res.status_code == 400
    assert "Source and target languages are the same" in res.json()["detail"]

def test_error_handling_empty_text():
    """Verify error when text is empty."""
    res = client.post("/api/translate", json={"text": "   ", "source": "en", "target": "ta"})
    assert res.status_code == 400
    assert "Please select some text to translate" in res.json()["detail"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
