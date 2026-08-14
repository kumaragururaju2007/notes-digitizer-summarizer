import pytest
from app.ocr.postprocessing import OCRPostProcessor
from app.ocr.ocr_processor import OCRProcessor

def test_photosynthesis_split_word_restitching():
    # Test photosynthesis, carbon dioxide, atmosphere, other, organisms
    raw = "Photosynthes is the process by which plants and ot her organ isms convert light energy. They take carb on dioxide from the at mosp here."
    clean = OCRPostProcessor.restitch_split_words(raw)

    assert "Photosynthesis" in clean
    assert "other" in clean
    assert "organisms" in clean
    assert "carbon" in clean
    assert "atmosphere" in clean

def test_chemical_formula_normalization():
    # Test H20, C02, cO2, 02, Cc H12 O6
    raw_formulas = "Plants consume C02 and H20 with light to produce C6H12O6 and release 02 gas."
    cleaned = OCRPostProcessor.clean_chemical_formulas(raw_formulas)

    assert "CO2" in cleaned
    assert "H2O" in cleaned
    assert "C6H12O6" in cleaned
    assert "O2" in cleaned

def test_guardrails_preserve_legitimate_spaces_and_equations():
    # Test multi-word phrases (New York, machine learning) & Equations (F = ma)
    text = "We visited New York to study machine learning. Newton's second law is F = ma."
    processed = OCRPostProcessor.restitch_split_words(text)

    assert "New York" in processed
    assert "machine learning" in processed
    assert "F = ma" in processed

def test_corrupted_list_item_flagging():
    # Test 5. Us in g this in a numbered list
    list_text = """1. Light reaction occurs in thylakoid
2. Dark reaction occurs in stroma
3. Water molecules are split
4. Oxygen is released
5. Us in g this
6. Glucose is synthesized"""

    cleaned = OCRPostProcessor.detect_low_confidence_lines(list_text)

    assert "5. Us in g this [Low OCR confidence — Review]" in cleaned
    assert "1. Light reaction" in cleaned
    assert "6. Glucose" in cleaned
    # Ensure raw text does not contain low confidence tag
    assert "[Low OCR confidence — Review]" not in list_text

def test_ocr_processor_preserves_raw_and_clean_texts():
    raw_sample = "Photosynthes is using H20 and C02"
    clean_sample = OCRPostProcessor.process_clean_text(raw_sample)

    assert "Photosynthesis" in clean_sample
    assert "H2O" in clean_sample
    assert "CO2" in clean_sample
