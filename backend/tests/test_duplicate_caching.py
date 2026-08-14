import os
import sys
import tempfile
from PIL import Image, ImageDraw
import pytest
from fastapi.testclient import TestClient

# Ensure backend directory is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.database.database import SessionLocal
from app.database.models import Summary, Flashcard, Note

client = TestClient(app)

def create_sample_image():
    """Creates a temporary sample handwritten note image for test uploading."""
    img = Image.new('RGB', (600, 800), color=(255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((50, 50), "PHOTOSYNTHESIS STUDY NOTES", fill=(0, 0, 0))
    d.text((50, 100), "6CO2 + 6H2O -> C6H12O6 + 6O2", fill=(0, 0, 0))
    d.text((50, 150), "Overview: Light energy is converted into chemical energy.", fill=(0, 0, 0))
    
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name)
    tmp.close()
    return tmp.name

def test_question_register_removed():
    """Verify Question Register endpoint has been removed (returns 404)."""
    res = client.get("/api/questions")
    assert res.status_code == 404, f"Expected 404 for removed /api/questions endpoint, got {res.status_code}"

def test_duplicate_photo_scan_cache():
    """Verify scanning/uploading the exact same photo copy reuses cached output for Digital Notes, Summarizer, and Flashcards."""
    img_path = create_sample_image()
    try:
        # 1. Upload first scan
        with open(img_path, "rb") as f:
            resp1 = client.post(
                "/api/notes/upload",
                data={"title": "Test Photosynthesis Note", "subject": "Biology", "topic": "Photosynthesis"},
                files=[("files", ("sample_note.png", f, "image/png"))]
            )
        assert resp1.status_code == 200, f"Upload 1 failed: {resp1.text}"
        data1 = resp1.json()
        note1_id = data1["id"]
        clean_text1 = data1["clean_text"]
        assert data1["subject"] == "Biology"

        # Manually attach Summary and Flashcard records to Note 1 to ensure offline test reliability
        db = SessionLocal()
        try:
            sum1 = Summary(
                note_id=note1_id,
                quick_summary="Photosynthesis transforms light into energy.",
                detailed_summary="Detailed explanation of Photosynthesis chemical reactions.",
                key_points_json=["Converts light to energy", "Produces glucose"],
                concepts_json=[{"concept": "Chlorophyll", "definition": "Green pigment"}],
                keywords_json=["photosynthesis", "light", "chlorophyll"]
            )
            fc1 = Flashcard(
                note_id=note1_id,
                topic="Photosynthesis",
                question="What is the chemical equation for Photosynthesis?",
                answer="6CO2 + 6H2O -> C6H12O6 + 6O2",
                difficulty="medium"
            )
            db.add(sum1)
            db.add(fc1)
            db.commit()
        finally:
            db.close()

        # 2. Upload identical second scan (same photo copy)
        with open(img_path, "rb") as f:
            resp2 = client.post(
                "/api/notes/upload",
                data={"title": "Test Photosynthesis Note Duplicate", "subject": "Auto-Detect", "topic": "Auto-Detect"},
                files=[("files", ("sample_note.png", f, "image/png"))]
            )
        assert resp2.status_code == 200, f"Upload 2 failed: {resp2.text}"
        data2 = resp2.json()
        note2_id = data2["id"]

        # Check performance metrics to confirm CACHE HIT and 0 AI duration
        perf2 = data2.get("perf_metrics_json") or data2.get("perf_metrics") or {}
        assert perf2.get("cached") is True, f"Expected cached=True for duplicate photo upload, got {perf2}"
        assert perf2.get("tokens_saved") is True
        assert data2["clean_text"] == clean_text1
        assert data2["subject"] == "Biology"
        assert note2_id != note1_id

        # Fetch Note 1 summary from DB
        db = SessionLocal()
        try:
            sum1_db = db.query(Summary).filter(Summary.note_id == note1_id).first()
            quick1 = sum1_db.quick_summary if sum1_db else None
        finally:
            db.close()

        # 3. Check AI Summarizer for Note 2 (should immediately return cached summary with 0 tokens spent)
        sum_resp2 = client.get(f"/api/summary/{note2_id}")
        assert sum_resp2.status_code == 200
        sum2_data = sum_resp2.json()
        assert sum2_data["quick_summary"] == quick1

        # 4. Check Flashcards for Note 2 (should immediately return cached flashcards with 0 tokens spent)
        fc_resp2 = client.get(f"/api/flashcards?note_id={note2_id}")
        assert fc_resp2.status_code == 200
        cards2 = fc_resp2.json()
        assert len(cards2) > 0
        assert cards2[0]["question"] == "What is the chemical equation for Photosynthesis?"

        print("\nSUCCESS: Duplicate Photo Copy Cache & Question Register Removal Test Passed Successfully!")
    finally:
        if os.path.exists(img_path):
            os.remove(img_path)

if __name__ == "__main__":
    pytest.main([__file__])
