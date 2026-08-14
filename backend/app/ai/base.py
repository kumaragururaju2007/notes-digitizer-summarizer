from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional

class BaseAIProvider(ABC):
    @abstractmethod
    def detect_subject_and_topic(self, raw_text: str) -> Dict[str, Any]:
        """Automatically detects subject, topic, subtopics, keywords, and formulas from raw text."""
        pass

    @abstractmethod
    def clean_notes(self, raw_ocr_text: str) -> str:
        """Corrects OCR errors, fixes punctuation and formats headings/bullets."""
        pass

    @abstractmethod
    def generate_summary(self, note_text: str, page_citations: Optional[List[int]] = None) -> Dict[str, Any]:
        """Generates quick summary, detailed summary, key points, concepts, and keywords grounded in notes."""
        pass

    @abstractmethod
    def generate_flashcards(
        self, note_text: str, count: int = 5, page_citations: Optional[List[int]] = None,
        subject: Optional[str] = None, topic: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Generates front/back concept flashcards grounded in scanned content."""
        pass

    @abstractmethod
    def generate_questions(
        self, note_text: str, count: int = 5, difficulty: str = "medium",
        page_citations: Optional[List[int]] = None, subject: Optional[str] = None, topic: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Generates subject-adapted questions (math -> numericals/formulas, bio -> process, history -> facts, etc.)."""
        pass

    @abstractmethod
    def ask_tutor(
        self,
        note_context: str,
        chat_history: List[Dict[str, str]],
        user_query: str,
        context_scope: str = "document",
        page_citations: Optional[List[int]] = None,
        subject: Optional[str] = "General",
        topic: Optional[str] = "General"
    ) -> Dict[str, Any]:
        """RAG-grounded tutor answering questions based on selected note context."""
        pass

    @abstractmethod
    def explain_word(
        self,
        word: str,
        context_sentence: Optional[str] = None,
        note_text: Optional[str] = None,
        subject: Optional[str] = None,
        topic: Optional[str] = None,
        target_lang: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generates instant word meaning, simple explanation, subject example, note-based definition, and translations."""
        pass

    @abstractmethod
    def explore_topic(
        self,
        topic: str,
        subject: Optional[str] = None,
        depth: str = "intermediate",
        mode: str = "overview",
        note_text: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generates topic exploration, depth control, 10-point deep dive, related topics, and next steps."""
        pass


