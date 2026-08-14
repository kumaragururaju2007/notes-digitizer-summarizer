from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict
from datetime import datetime

class NotePageSchema(BaseModel):
    id: str
    page_number: int
    original_image_path: str
    processed_image_path: Optional[str] = None
    raw_ocr_text: Optional[str] = None
    clean_text: Optional[str] = None
    confidence_score: Optional[float] = None
    source_type: Optional[str] = "image"
    status: str = "processed"

class SummarySchema(BaseModel):
    quick_summary: str
    detailed_summary: str
    key_points_json: Optional[List[str]] = []
    concepts_json: Optional[List[Dict[str, Any]]] = []
    keywords_json: Optional[List[str]] = []

class FlashcardSchema(BaseModel):
    id: str
    note_id: Optional[str] = None
    topic: str
    question: str
    answer: str
    difficulty: str
    status: str
    ease_factor: float
    interval: int
    repetitions: int
    next_review_at: datetime

class QuestionSchema(BaseModel):
    id: str
    note_id: Optional[str] = None
    subject: str
    topic: str
    question_text: str
    options_json: Optional[List[str]] = None
    correct_answer: str
    explanation: Optional[str] = None
    question_type: str
    difficulty: str
    is_favorite: bool = False
    is_incorrect: bool = False
    needs_revision: bool = False

class NoteSchema(BaseModel):
    id: str
    title: str
    subject: str
    topic: str
    page_count: int
    status: str
    source_type: Optional[str] = "image"
    original_filename: Optional[str] = None
    original_ocr_text: Optional[str] = None
    clean_text: Optional[str] = None
    is_favorite: bool = False
    subject_confidence: Optional[str] = "high"
    created_at: datetime
    pages: List[NotePageSchema] = []
    summary: Optional[SummarySchema] = None
    perf_metrics: Optional[Dict[str, Any]] = None

class NoteUpdateSchema(BaseModel):
    title: Optional[str] = None
    subject: Optional[str] = None
    topic: Optional[str] = None
    clean_text: Optional[str] = None
    is_favorite: Optional[bool] = None
    subject_confidence: Optional[str] = None

class OCRProcessRequest(BaseModel):
    note_id: str
    auto_enhance: bool = True
    grayscale: bool = True
    denoise: bool = True
    contrast: bool = True
    threshold: bool = False
    deskew: bool = True

class FlashcardReviewRequest(BaseModel):
    rating: str # again, hard, good, easy
    time_taken_seconds: int = 5

class QuizStartRequest(BaseModel):
    scan_id: Optional[str] = None
    note_id: Optional[str] = None
    subject: Optional[str] = None
    difficulty: str = "adaptive"
    question_count: int = 5
    topic: Optional[str] = None

class QuizAnswerRequest(BaseModel):
    quiz_session_id: str
    question_id: str
    user_answer: str
    time_taken_seconds: int = 10

class TutorChatRequest(BaseModel):
    note_id: Optional[str] = None
    session_id: Optional[str] = None
    message: str
    context_scope: str = "document" # current_page, current_topic, current_document, all_notes
    page_number: Optional[int] = None

class SearchResultSchema(BaseModel):
    notes: List[Dict[str, Any]] = []
    summaries: List[Dict[str, Any]] = []
    flashcards: List[Dict[str, Any]] = []
    questions: List[Dict[str, Any]] = []

class SubjectTopicDetectionResponse(BaseModel):
    subject: str
    topic: str
    subtopics: List[str] = []
    concepts: List[Dict[str, Any]] = []
    keywords: List[str] = []
    formulas: List[str] = []
    subject_confidence: str = "high"
    is_confident: bool = True

class WordMeaningRequest(BaseModel):
    word: str
    context_sentence: Optional[str] = None
    note_id: Optional[str] = None
    subject: Optional[str] = None
    topic: Optional[str] = None
    target_lang: Optional[str] = None

class WordMeaningResponse(BaseModel):
    word: str
    meaning: str
    simple_explanation: Optional[str] = None
    contextual_meaning: Optional[str] = None
    example: Optional[str] = None
    pronunciation_text: Optional[str] = None
    subject: str = "General"
    topic: str = "General"
    context_sentence: Optional[str] = None
    from_note_definition: Optional[str] = None
    ai_explanation: Optional[str] = None
    translations_json: Optional[Dict[str, str]] = None
    source_note_id: Optional[str] = None
    source_note_title: Optional[str] = None

class VocabularyCreateRequest(BaseModel):
    word: str
    meaning: str
    simple_explanation: Optional[str] = None
    contextual_meaning: Optional[str] = None
    example: Optional[str] = None
    pronunciation_text: Optional[str] = None
    subject: Optional[str] = "General"
    topic: Optional[str] = "General"
    context_sentence: Optional[str] = None
    from_note_definition: Optional[str] = None
    ai_explanation: Optional[str] = None
    source_note_id: Optional[str] = None
    source_note_title: Optional[str] = None
    translations_json: Optional[Dict[str, str]] = None

class VocabularyItemSchema(BaseModel):
    id: str
    word: str
    meaning: str
    simple_explanation: Optional[str] = None
    contextual_meaning: Optional[str] = None
    example: Optional[str] = None
    pronunciation_text: Optional[str] = None
    subject: str
    topic: str
    context_sentence: Optional[str] = None
    from_note_definition: Optional[str] = None
    ai_explanation: Optional[str] = None
    source_note_id: Optional[str] = None
    source_note_title: Optional[str] = None
    translations_json: Optional[Dict[str, str]] = None
    created_at: datetime

class TopicExploreRequest(BaseModel):
    topic: str
    subject: Optional[str] = None
    depth: str = "intermediate" # beginner, intermediate, advanced, exam
    mode: str = "overview" # overview, deep_dive, next_steps
    note_id: Optional[str] = None

class TopicExploreResponse(BaseModel):
    topic: str
    subject: str
    depth: str = "intermediate"
    from_notes: Optional[str] = None
    additional_ai_knowledge: str
    overview: str
    detailed_explanation: str
    key_concepts: List[Any] = []
    applications: List[str] = []
    examples: List[str] = []
    common_mistakes: List[str] = []
    related_topics: List[str] = []
    next_learning_steps: List[str] = []
    deep_dive: Optional[Dict[str, Any]] = None

class AudioTranscribeRequest(BaseModel):
    audio_base64: Optional[str] = None
    language: Optional[str] = "en"
    clean_fillers: bool = True

class AudioTranscribeResponse(BaseModel):
    raw_transcript: str
    clean_transcript: str
    fillers_removed: List[str] = []
    duration_seconds: float = 0.0
    detected_subject: str = "General"
    detected_topic: str = "Lecture Recording"
    bullet_points: List[str] = []

class AudioCreateNoteRequest(BaseModel):
    title: str = "Voice Lecture Note"
    subject: str = "General"
    topic: str = "Audio Recording"
    transcript: str
    auto_generate_all: bool = True



