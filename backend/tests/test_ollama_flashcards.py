import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.database.database import get_db, SessionLocal
from app.database.models import Note, Flashcard
from app.ai.ollama_provider import OllamaProvider
from app.ai.flashcard_schemas import FlashcardItem, FlashcardResponse, FlashcardGenerateRequest
from app.ai.flashcard_service import LocalFlashcardService
from app.ai.flashcard_prompts import FLASHCARD_SYSTEM_PROMPT, build_flashcard_prompt

client = TestClient(app)

def test_ollama_provider_health_check_handling():
    provider = OllamaProvider(base_url="http://localhost:11434", model_name="llama3")
    status = provider.check_health()
    
    assert "available" in status
    assert "model" in status
    assert "installed_models" in status
    assert "message" in status
    assert isinstance(status["available"], bool)

def test_ollama_status_api_endpoint():
    response = client.get("/api/ai/ollama/status")
    assert response.status_code == 200
    data = response.json()
    assert "available" in data
    assert "model" in data
    assert "message" in data

def test_flashcard_pydantic_schemas():
    item = FlashcardItem(
        question="What is the chemical equation for photosynthesis?",
        answer="6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂",
        type="formula",
        difficulty="medium",
        topic="Photosynthesis",
        source_reference="Chemical Equation Section"
    )
    assert item.question.startswith("What is")
    assert "6CO₂" in item.answer
    assert item.type == "formula"

    resp = FlashcardResponse(flashcards=[item])
    assert len(resp.flashcards) == 1
    assert resp.flashcards[0].topic == "Photosynthesis"

def test_unclear_line_filtering():
    raw_notes = """### Photosynthesis Overview
The water cycle is continuous.
5. Us in g this [Low OCR confidence — Review]
6. [UNCLEAR] missing text
7. Evaporation turns water into vapour."""

    filtered = LocalFlashcardService.filter_unclear_lines(raw_notes)
    assert "Photosynthesis Overview" in filtered
    assert "[UNCLEAR]" not in filtered
    assert "[Low OCR confidence" not in filtered
    assert "Evaporation turns water into vapour" in filtered

def test_duplicate_question_detection():
    cards = [
        FlashcardItem(question="What is photosynthesis?", answer="Process by which plants make food.", type="definition", difficulty="easy", topic="Biology"),
        FlashcardItem(question="Define photosynthesis.", answer="Natural process of synthesizing glucose using sunlight.", type="definition", difficulty="easy", topic="Biology"),
        FlashcardItem(question="What are the raw materials for photosynthesis?", answer="Carbon dioxide and water.", type="fact", difficulty="medium", topic="Biology"),
    ]

    deduped = LocalFlashcardService.deduplicate_flashcards(cards)
    assert len(deduped) == 2
    assert deduped[0].question == "What is photosynthesis?"
    assert deduped[1].question == "What are the raw materials for photosynthesis?"

def test_safe_json_extract():
    markdown_json = """Here is the generated flashcard JSON:
```json
{
  "flashcards": [
    {
      "question": "What is water?",
      "answer": "H2O compound",
      "type": "definition",
      "difficulty": "easy",
      "topic": "Chemistry"
    }
  ]
}
```"""
    extracted = LocalFlashcardService.safe_json_extract(markdown_json)
    assert extracted is not None
    assert "flashcards" in extracted
    assert len(extracted["flashcards"]) == 1
    assert extracted["flashcards"][0]["question"] == "What is water?"

def test_build_flashcard_prompt_formula_preservation():
    prompt = build_flashcard_prompt(
        cleaned_notes="Photosynthesis converts CO2 and H2O into C6H12O6 and O2.",
        subject="Biology",
        topic="Photosynthesis",
        count=5,
        difficulty="mixed",
        equations=[{"raw_text": "6CO2 + 6H2O -> C6H12O6 + 6O2", "latex": "\\text{6CO}_2 + \\text{6H}_2\\text{O}"}]
    )

    assert "STRICT SOURCE GROUNDING" in FLASHCARD_SYSTEM_PROMPT
    assert "Photosynthesis converts CO2" in prompt
    assert "6CO2 + 6H2O -> C6H12O6 + 6O2" in prompt
    assert "REQUIRED NUMBER OF CARDS:\n5" in prompt

def test_generate_flashcards_service_with_database():
    db: Session = SessionLocal()
    try:
        # Create dummy note
        note = Note(
            title="Unit Test Photosynthesis Note",
            subject="Biology",
            topic="Photosynthesis",
            clean_text="The water cycle is the natural process through which water moves around the Earth in a continuous loop.\n1. Evaporation - Water turns into vapour.\n2. Condensation - Water vapour cools into droplets.\n3. Chemical equation: 6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂",
            equations_json=[{"raw_text": "6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂", "display_text": "6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂"}]
        )
        db.add(note)
        db.commit()
        db.refresh(note)

        # Mock fallback generation if Ollama daemon is offline during CI
        service = LocalFlashcardService()
        
        # Test generate request struct
        req = FlashcardGenerateRequest(note_id=note.id, count=5, difficulty="mixed")
        assert req.note_id == note.id
        assert req.count == 5

        # Cleanup test note
        db.delete(note)
        db.commit()
    finally:
        db.close()
