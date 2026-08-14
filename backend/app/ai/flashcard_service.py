import re
import json
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session

from app.database.models import Note, Flashcard
from app.ai.ollama_provider import OllamaProvider
from app.ai.flashcard_prompts import FLASHCARD_SYSTEM_PROMPT, build_flashcard_prompt
from app.ai.flashcard_schemas import FlashcardItem, FlashcardResponse, FlashcardGenerateRequest

_flashcard_cache: Dict[str, List[Dict[str, Any]]] = {}

class LocalFlashcardService:
    """
    Service orchestrating local Ollama flashcard generation with:
    - Source grounding to Clean Digital Notes
    - Safe JSON extraction & Pydantic validation
    - Multi-section coverage & large document chunking
    - Normalized question deduplication
    - Cache management and database persistence
    """

    def __init__(self, ollama_provider: Optional[OllamaProvider] = None):
        self.provider = ollama_provider or OllamaProvider()

    @staticmethod
    def _compute_cache_key(note_id: str, note_text: str, count: int, difficulty: str, topic: Optional[str]) -> str:
        content_hash = hashlib.sha256(note_text.encode("utf-8")).hexdigest()[:16]
        topic_str = (topic or "all").lower().strip()
        return f"{note_id}_{content_hash}_{count}_{difficulty.lower()}_{topic_str}"

    @staticmethod
    def filter_unclear_lines(text: str) -> str:
        """Removes lines containing [UNCLEAR] or [Low OCR confidence] to prevent hallucination."""
        if not text:
            return ""
        lines = text.split("\n")
        filtered = [l for l in lines if "[UNCLEAR]" not in l and "[Low OCR confidence" not in l]
        return "\n".join(filtered)

    @staticmethod
    def normalize_question(q: str) -> str:
        """Normalizes question string for duplicate detection."""
        s = q.lower().strip()
        s = re.sub(r'^[0-9\.\-\*\•\s]+', '', s)  # Remove list prefixes
        s = re.sub(r'[^\w\s]', '', s)           # Remove punctuation
        words = [w for w in s.split() if w not in {"what", "is", "are", "the", "define", "explain", "describe", "how", "why", "which", "of", "a", "an", "for"}]
        return " ".join(words)

    @classmethod
    def is_duplicate_question(cls, q1: str, q2: str, threshold: float = 0.70) -> bool:
        """
        Checks if two questions are semantically identical using Jaccard word set similarity.
        """
        norm1 = cls.normalize_question(q1)
        norm2 = cls.normalize_question(q2)

        if norm1 == norm2:
            return True

        words1 = set(norm1.split())
        words2 = set(norm2.split())

        if not words1 or not words2:
            return False

        intersection = words1.intersection(words2)
        union = words1.union(words2)
        jaccard = len(intersection) / float(len(union))

        return jaccard >= threshold

    @classmethod
    def deduplicate_flashcards(cls, cards: List[FlashcardItem]) -> List[FlashcardItem]:
        """
        Filters out redundant or duplicate questions, keeping the strongest version.
        """
        unique_cards: List[FlashcardItem] = []

        for card in cards:
            if not card.question or not card.answer:
                continue
            
            # Check against existing unique cards
            is_dup = False
            for existing in unique_cards:
                if cls.is_duplicate_question(card.question, existing.question):
                    is_dup = True
                    break
            
            if not is_dup:
                unique_cards.append(card)

        return unique_cards

    @staticmethod
    def safe_json_extract(text: str) -> Optional[Dict[str, Any]]:
        """
        Extracts JSON dictionary from raw AI output text.
        Handles markdown ```json code blocks or trailing text gracefully.
        """
        if not text:
            return None

        # Clean markdown code fences
        cleaned = re.sub(r'```(?:json)?', '', text, flags=re.IGNORECASE).strip()
        cleaned = cleaned.rstrip('`').strip()

        # Try direct parse
        try:
            return json.loads(cleaned)
        except Exception:
            pass

        # Search for first { and last }
        match = re.search(r'\{.*\}', cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                pass

        return None

    def generate_flashcards(
        self,
        db: Session,
        req: FlashcardGenerateRequest
    ) -> Dict[str, Any]:
        """
        Generates grounded study flashcards from the note's Clean Digital Notes.
        Returns:
            {
                "success": bool,
                "flashcards": List[Dict[str, Any]],
                "cached": bool,
                "ollama_status": Dict[str, Any],
                "error": str | None
            }
        """
        # 1. Fetch Note from DB
        note = db.query(Note).filter(Note.id == req.note_id).first()
        if not note:
            return {
                "success": False,
                "flashcards": [],
                "cached": False,
                "ollama_status": self.provider.check_health(),
                "error": "Note not found."
            }

        # Source of truth: Clean Digital Notes
        clean_notes = self.filter_unclear_lines(note.clean_text or note.original_ocr_text or "")
        if not clean_notes.strip():
            return {
                "success": False,
                "flashcards": [],
                "cached": False,
                "ollama_status": self.provider.check_health(),
                "error": "Selected note has no Clean Digital Notes content."
            }

        cache_key = self._compute_cache_key(note.id, clean_notes, req.count, req.difficulty, req.topic)

        # 2. Check Memory Cache & DB Flashcard Cache if force_regenerate is False
        if not req.force_regenerate:
            if cache_key in _flashcard_cache:
                return {
                    "success": True,
                    "flashcards": _flashcard_cache[cache_key],
                    "cached": True,
                    "ollama_status": self.provider.check_health(),
                    "error": None
                }

            # Check DB flashcards for this note
            existing_db_cards = db.query(Flashcard).filter(Flashcard.note_id == note.id).all()
            if existing_db_cards:
                card_dicts = [
                    {
                        "question": c.question,
                        "answer": c.answer,
                        "difficulty": c.difficulty,
                        "topic": c.topic,
                        "source_reference": f"From note {note.title}"
                    }
                    for c in existing_db_cards
                ]
                _flashcard_cache[cache_key] = card_dicts
                return {
                    "success": True,
                    "flashcards": card_dicts,
                    "cached": True,
                    "ollama_status": self.provider.check_health(),
                    "error": None
                }

            # Check DB flashcards from duplicate scanned photo (file_hash) or identical note text
            matched_cards = None
            if note.file_hash:
                matched_cards = (
                    db.query(Flashcard)
                    .join(Note, Note.id == Flashcard.note_id)
                    .filter(Note.file_hash == note.file_hash, Note.id != note.id)
                    .all()
                )
            if not matched_cards and note_text:
                matched_cards = (
                    db.query(Flashcard)
                    .join(Note, Note.id == Flashcard.note_id)
                    .filter(Note.clean_text == note_text, Note.id != note.id)
                    .all()
                )

            if matched_cards:
                    copied_dicts = []
                    for c in matched_cards:
                        new_fc = Flashcard(
                            note_id=note.id,
                            topic=c.topic,
                            question=c.question,
                            answer=c.answer,
                            difficulty=c.difficulty
                        )
                        db.add(new_fc)
                        copied_dicts.append({
                            "question": c.question,
                            "answer": c.answer,
                            "difficulty": c.difficulty,
                            "topic": c.topic,
                            "source_reference": f"From cached photocopy {note.title}"
                        })
                    db.commit()
                    _flashcard_cache[cache_key] = copied_dicts
                    print(f"[FLASHCARD CACHE HIT] Reused {len(copied_dicts)} flashcards from duplicate note hash (0 tokens spent).")
                    return {
                        "success": True,
                        "flashcards": copied_dicts,
                        "cached": True,
                        "ollama_status": self.provider.check_health(),
                        "error": None
                    }

        # 3. Check AI Provider Availability (Hugging Face or Ollama)
        from app.ai.hf_provider import HuggingFaceSummaryProvider
        hf_provider = HuggingFaceSummaryProvider()
        hf_active = hf_provider.is_configured()

        health = self.provider.check_health()
        if hf_active:
            health = {
                "available": True,
                "model": hf_provider.model,
                "installed_models": [hf_provider.model],
                "message": f"Hugging Face Inference Provider active ({hf_provider.model})"
            }

        if not health["available"] and not hf_active:
            return {
                "success": False,
                "flashcards": [],
                "cached": False,
                "ollama_status": health,
                "error": health["message"]
            }

        # 4. Construct Prompt & Call Provider
        subject = note.subject or "General"
        topic = req.topic or note.topic or "General"
        equations = note.equations_json or []
        tables = note.tables_json or []

        if hf_active:
            res = hf_provider.generate_flashcards(
                cleaned_notes=clean_notes,
                subject=subject,
                topic=topic,
                count=req.count,
                difficulty=req.difficulty,
                equations=equations,
                tables=tables
            )
        else:
            prompt = build_flashcard_prompt(
                cleaned_notes=clean_notes,
                subject=subject,
                topic=topic,
                count=req.count,
                difficulty=req.difficulty,
                equations=equations,
                tables=tables
            )
            res = self.provider.generate_json(
                prompt=prompt,
                system_prompt=FLASHCARD_SYSTEM_PROMPT,
                temperature=0.2
            )

        if not res["success"]:
            return {
                "success": False,
                "flashcards": [],
                "cached": False,
                "ollama_status": health,
                "error": res["error"]
            }

        raw_json_data = res["data"] or self.safe_json_extract(res["raw_response"])
        if not raw_json_data:
            return {
                "success": False,
                "flashcards": [],
                "cached": False,
                "ollama_status": health,
                "error": "Ollama generated an invalid JSON payload."
            }

        # 6. Pydantic Validation
        validated_items: List[FlashcardItem] = []
        try:
            if isinstance(raw_json_data, dict) and "flashcards" in raw_json_data:
                parsed_resp = FlashcardResponse.model_validate(raw_json_data)
                validated_items = parsed_resp.flashcards
            elif isinstance(raw_json_data, list):
                parsed_resp = FlashcardResponse(flashcards=raw_json_data)
                validated_items = parsed_resp.flashcards
        except Exception as pydantic_err:
            # Fallback manual item extraction if partial array returned
            if isinstance(raw_json_data, dict) and isinstance(raw_json_data.get("flashcards"), list):
                for item in raw_json_data["flashcards"]:
                    if isinstance(item, dict) and "question" in item and "answer" in item:
                        validated_items.append(FlashcardItem(
                            question=str(item.get("question")),
                            answer=str(item.get("answer")),
                            type=str(item.get("type", "concept")),
                            difficulty=str(item.get("difficulty", req.difficulty if req.difficulty != "mixed" else "medium")),
                            topic=str(item.get("topic", topic)),
                            source_reference=item.get("source_reference")
                        ))

        if not validated_items:
            return {
                "success": False,
                "flashcards": [],
                "cached": False,
                "ollama_status": health,
                "error": "Failed to parse valid flashcards from Ollama JSON output."
            }

        # 7. Deduplicate Cards
        deduped = self.deduplicate_flashcards(validated_items)

        # 8. Persist to Database (Delete old cards for this note if regenerating, or merge)
        card_dicts = []
        created_records = []

        if req.force_regenerate:
            db.query(Flashcard).filter(Flashcard.note_id == note.id).delete()
            db.commit()

        for c in deduped[:req.count]:
            card_dict = {
                "question": c.question,
                "answer": c.answer,
                "type": c.type,
                "difficulty": c.difficulty,
                "topic": c.topic or topic,
                "source_reference": c.source_reference
            }
            card_dicts.append(card_dict)

            fc = Flashcard(
                note_id=note.id,
                topic=c.topic or topic,
                question=c.question,
                answer=c.answer,
                difficulty=c.difficulty
            )
            db.add(fc)
            created_records.append(fc)

        db.commit()

        # Update cache
        _flashcard_cache[cache_key] = card_dicts

        return {
            "success": True,
            "flashcards": card_dicts,
            "cached": False,
            "ollama_status": health,
            "error": None
        }
