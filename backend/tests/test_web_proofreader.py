import os
import pytest
from app.ocr.web_proofreader import WebProofreaderService
from app.ai.hf_provider import HuggingFaceSummaryProvider, SummaryResponseSchema

def test_web_proofreader_split_words_and_formulas():
    raw_ocr_input = (
        "PHOTOSYNTHESIS\n"
        "Photosynthes is is the process by which green plants and some ot her\n"
        "or ganisms us e sunlight to synthesize foods with the he lp of chlorophyll.\n\n"
        "IMPORTANCE\n"
        "It he lps in maintaining the balance of oxygen and carb on dioxide in the at mosp here.\n\n"
        "RAW MATERIALS\n"
        "1. Carb on dioxide (cO2)\n"
        "2. Water (H20)\n"
        "3. Sunlight\n\n"
        "CHEMICAL EQUATION\n"
        "6C02 + 6H20 Sunlight Cc H12 O6 + 602\n\n"
        "PROCESS\n"
        "1. Roots absorb water from the so il.\n"
        "2. Us in g this\n"
        "3. Oxygen is released into the at mosp here."
    )

    proofread_output = WebProofreaderService.proofread_text(raw_ocr_input)

    # Assert Web Proofreader corrects split words into Clean Digital Notes
    assert "Photosynthesis" in proofread_output
    assert "atmosphere" in proofread_output
    assert "carbon dioxide" in proofread_output
    assert "organisms" in proofread_output
    assert "other" in proofread_output
    assert "soil" in proofread_output
    assert "Using this" in proofread_output
    assert "CO2" in proofread_output
    assert "H2O" in proofread_output

def test_hugging_face_summarizes_proofread_clean_notes():
    # Verify HuggingFaceSummaryProvider receives clean proofread text
    raw_ocr = "Photosynthes is at mosp here carb on dioxide H20"
    clean_notes = WebProofreaderService.proofread_text(raw_ocr)

    provider = HuggingFaceSummaryProvider(token="mock_token_for_test")
    chunks = provider._chunk_text(clean_notes)

    assert "Photosynthesis" in clean_notes
    assert "atmosphere" in clean_notes
    assert len(chunks) >= 1
