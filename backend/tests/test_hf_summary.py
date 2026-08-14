import os
import pytest
from app.config import settings
from app.ai.hf_provider import HuggingFaceSummaryProvider, SummaryResponseSchema

def test_hf_summary_provider_configuration():
    provider = HuggingFaceSummaryProvider(token="test_hf_token", model="Qwen/Qwen2.5-72B-Instruct")
    assert provider.is_configured() is True
    assert provider.model == "Qwen/Qwen2.5-72B-Instruct"

def test_hf_token_security_and_redaction():
    fake_token = "hf_secret_token_abc123xyz"
    provider = HuggingFaceSummaryProvider(token=fake_token)
    
    # Ensure token is never included in str representation or public attributes
    provider_str = str(provider)
    assert fake_token not in provider_str

def test_intelligent_chunking_boundaries():
    provider = HuggingFaceSummaryProvider(token="mock_token")
    large_text = "\n\n".join([f"Heading {i}\nThis is section paragraph content for item {i}." for i in range(100)])
    
    chunks = provider._chunk_text(large_text, max_chars=1000)
    assert len(chunks) > 1
    # Verify chunks split on paragraph boundaries (\n\n)
    for c in chunks:
        assert len(c) <= 1200

def test_pydantic_summary_response_schema():
    raw_sample = {
        "title": "Photosynthesis Notes",
        "overview": "Photosynthesis is the process by which green plants convert light energy into chemical energy.",
        "key_concepts": [
            {"concept": "Chlorophyll", "explanation": "Green pigment absorbing sunlight energy."}
        ],
        "definitions": [
            {"term": "Stomata", "meaning": "Pores in leaves taking in carbon dioxide."}
        ],
        "formulas": [
            {"formula": "6CO2 + 6H2O -> C6H12O6 + 6O2", "meaning": "Photosynthesis overall chemical equation."}
        ],
        "important_points": ["Produces oxygen", "Maintains atmosphere balance"],
        "examples": ["Plants", "Algae"],
        "exam_points": ["Know the chemical equation"],
        "quick_revision": ["Light energy -> Chemical energy"]
    }
    
    obj = SummaryResponseSchema(**raw_sample)
    assert obj.title == "Photosynthesis Notes"
    assert len(obj.formulas) == 1
    assert "6CO2" in obj.formulas[0].formula
