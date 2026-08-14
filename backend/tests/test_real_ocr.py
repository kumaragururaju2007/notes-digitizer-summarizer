import os
import time
import pytest
from app.ocr.ocr_processor import OCRProcessor

def test_run_direct_ocr_on_handwritten_image():
    # Locates actual uploaded test image
    image_path = os.path.join("backend", "uploads", "27ced8f5-7ea9-4327-99c8-baddd399cc3c_p1_input.png")
    if not os.path.exists(image_path):
        image_path = os.path.join("uploads", "27ced8f5-7ea9-4327-99c8-baddd399cc3c_p1_input.png")

    assert os.path.exists(image_path), f"Test image file missing at {image_path}"

    t0 = time.time()
    result = OCRProcessor.extract_text(image_path)
    t_elapsed = time.time() - t0

    raw_text = result.get("raw_text", "")
    clean_text = result.get("clean_text", "")
    confidence = result.get("confidence")
    conf_level = result.get("confidence_level", "Unknown")
    ocr_source = result.get("ocr_source", "primary")

    print("\n" + "=" * 60)
    print("========== ORIGINAL OCR ==========")
    print(raw_text)
    print("\n========== CLEAN DIGITAL NOTES ==========")
    print(clean_text)
    print("\n========== CONFIDENCE ==========")
    print(f"Score: {confidence} | Level: {conf_level}")
    print("\n========== PROCESSING TIME ==========")
    print(f"{t_elapsed:.2f} seconds")
    print("\n========== OCR SOURCE ==========")
    print(ocr_source)
    print("=" * 60 + "\n")

    assert len(raw_text.strip()) > 10
    assert result.get("quality_score") is not None
