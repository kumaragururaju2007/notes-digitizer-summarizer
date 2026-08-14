from typing import List, Optional
from pydantic import BaseModel, Field

class FlashcardItem(BaseModel):
    question: str = Field(..., description="The study question on the front of the flashcard.")
    answer: str = Field(..., description="The concise, complete answer on the back of the flashcard.")
    type: str = Field(
        default="concept",
        description="Type of card: definition, concept, process, fact, formula, comparison, cause_effect, step_based, example_based"
    )
    difficulty: str = Field(default="medium", description="Difficulty level: easy, medium, hard")
    topic: str = Field(default="General", description="Topic or subject section of the flashcard.")
    source_reference: Optional[str] = Field(None, description="Reference to the note section, heading, or equation.")

class FlashcardResponse(BaseModel):
    flashcards: List[FlashcardItem] = Field(default_factory=list)

class FlashcardGenerateRequest(BaseModel):
    note_id: str
    count: int = Field(default=10, ge=5, le=30)
    difficulty: str = Field(default="mixed")  # easy, medium, hard, mixed
    topic: Optional[str] = None
    force_regenerate: bool = False

class OllamaStatusResponse(BaseModel):
    available: bool
    model: str
    installed_models: List[str] = Field(default_factory=list)
    message: str
