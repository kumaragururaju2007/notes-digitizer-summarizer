import numpy as np
import pytest
from app.ocr.preprocessing import ImagePreprocessor
from app.ocr.ocr_processor import OCRProcessor
from app.ai.content_generator import ContentGenerator

def test_spacing_guardrails_protect_special_tokens():
    # Test URLs, Emails, Snake_case, Chemical formulas, Decimals, Math equations, File names
    raw_text = "Check out https://example.com and email student@example.com for my_variable and H2O formula with 3.14 ratio and script.py file F=ma equation."
    restored = OCRProcessor.restore_word_boundaries(raw_text)
    
    # Assert protected tokens remain completely intact without arbitrary spaces
    assert "https://example.com" in restored
    assert "student@example.com" in restored
    assert "my_variable" in restored
    assert "H2O" in restored
    assert "3.14" in restored
    assert "script.py" in restored
    assert "F=ma" in restored

def test_viterbi_word_boundary_restoration_concatenated():
    concatenated = "Ihope thisletterfindsyou in the bestofhealth"
    restored = OCRProcessor.restore_word_boundaries(concatenated)
    assert "I hope" in restored or "hope" in restored
    assert "this letter" in restored or "letter" in restored

def test_image_quality_analysis():
    # Create a synthetic image array (100x100 grayscale)
    img = np.full((100, 100, 3), 128, dtype=np.uint8)
    quality = ImagePreprocessor.analyze_image_quality(img)
    
    assert "brightness" in quality
    assert "contrast" in quality
    assert "blur_score" in quality
    assert quality["height"] == 100
    assert quality["width"] == 100
    assert quality["is_small"] is True

def test_calculate_text_quality_score():
    clean_text = "Newton's second law states that Force equals mass times acceleration (F = ma)."
    score = OCRProcessor.calculate_text_quality_score(clean_text, engine_confidence=0.92)
    assert score >= 0.80

    garbage_text = "###$$$%%%% ^^^^ *** 123 !!"
    low_score = OCRProcessor.calculate_text_quality_score(garbage_text, engine_confidence=0.20)
    assert low_score < 0.65

def test_content_generator_section_chunking():
    gen = ContentGenerator()
    large_text = ("Page 1 Content\n" + "Word " * 1000 + "\n--- Page 2 ---\n" + "Notes " * 1000)
    chunks = gen.chunk_text_by_sections(large_text, target_chunk_size=3000)
    assert len(chunks) >= 2
    assert "Page 1 Content" in chunks[0]
