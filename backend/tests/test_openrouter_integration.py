import pytest
from fastapi import HTTPException
from app.config import settings
from app.ai.openrouter_provider import OpenRouterProvider
from app.ai.content_generator import ContentGenerator
from app.ai.llm_provider import LLMAIProvider

def test_openrouter_provider_configuration():
    provider = OpenRouterProvider(api_key="test_key", model="openrouter/free")
    assert provider.is_configured() is True
    assert provider.model == "openrouter/free"
    headers = provider._get_headers()
    assert headers["Authorization"] == "Bearer test_key"

def test_openrouter_provider_unconfigured():
    provider = OpenRouterProvider(api_key="")
    assert provider.is_configured() is False
    with pytest.raises(HTTPException) as exc:
        provider._get_headers()
    assert exc.value.status_code == 400

def test_content_generator_text_trimming():
    gen = ContentGenerator()
    text = "Line 1\n\n\n\nLine 2"
    cleaned = gen.clean_and_trim_text(text)
    assert "\n\n\n" not in cleaned
    assert "Line 1" in cleaned and "Line 2" in cleaned

def test_content_generator_card_count_calculation():
    gen = ContentGenerator()
    assert gen.calculate_card_count("Short text") == 5
    assert gen.calculate_card_count("Medium text " * 50) == 10
    assert gen.calculate_card_count("Long note text content " * 150) == 15

def test_json_extraction_from_markdown():
    provider = OpenRouterProvider(api_key="test_key")
    raw_markdown = """
    Here is your summary:
    ```json
    {
      "title": "DBMS Normalization",
      "overview": "Process of organizing data to reduce redundancy."
    }
    ```
    """
    extracted = provider._extract_json(raw_markdown)
    assert extracted["title"] == "DBMS Normalization"
    assert "redundancy" in extracted["overview"]

def test_llm_provider_routing():
    provider = LLMAIProvider()
    assert hasattr(provider, 'generate_summary')
    assert hasattr(provider, 'generate_flashcards')
    assert hasattr(provider, 'generate_questions')
    assert hasattr(provider, 'ask_tutor')
    assert hasattr(provider, 'explain_word')
    assert hasattr(provider, 'explore_topic')
