import os
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_real_ocr_pipeline_with_handwritten_image():
    image_path = os.path.join("backend", "uploads", "27ced8f5-7ea9-4327-99c8-baddd399cc3c_p1_input.png")
    if not os.path.exists(image_path):
        image_path = os.path.join("uploads", "27ced8f5-7ea9-4327-99c8-baddd399cc3c_p1_input.png")
    assert os.path.exists(image_path), f"Test image missing at {image_path}"

    with open(image_path, "rb") as img_file:
        files = [("files", ("handwritten_test.png", img_file, "image/png"))]
        data = {
            "title": "Auto-Detect",
            "subject": "Auto-Detect",
            "topic": "Auto-Detect",
            "process_as_one_topic": "true"
        }
        response = client.post("/api/notes/upload", data=data, files=files)

    assert response.status_code == 200, f"Upload failed: {response.text}"
    note = response.json()

    # 1. Subject must NOT default to Computer Science / Engineering
    assert note["subject"] == "Physics", f"Expected Physics, got {note['subject']}"

    # 2. Topic must be dynamically inferred from handwritten text
    assert "Newton" in note["topic"], f"Expected Newton in topic, got {note['topic']}"

    # 3. Raw OCR text must contain real handwriting text from image
    ocr_text = note["original_ocr_text"]
    ocr_upper = ocr_text.upper()
    assert "FIRST LAW" in ocr_upper
    assert "NEWTON" in ocr_upper
    assert "FORCE" in ocr_upper or "CLASSICAL" in ocr_upper or "MECHANICS" in ocr_upper

    # 4. Must NOT contain fake hardcoded Computer Science demo content
    assert "System Architecture" not in ocr_text
    assert "Memory caching" not in ocr_text
    assert "End-to-end encryption" not in ocr_text
    assert "Computer Science / Engineering" not in ocr_text

    # 5. Page image paths and genuine confidence score
    assert len(note["pages"]) == 1
    page = note["pages"][0]
    assert page["original_image_path"].startswith("/uploads/")
    assert page["confidence_score"] is not None
    assert page["confidence_score"] > 0.80
    assert page["confidence_score"] != 0.92  # Must not be hardcoded 0.92 default
