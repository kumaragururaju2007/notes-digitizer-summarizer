import re
import math
import time
import logging
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from app.ai.openrouter_provider import OpenRouterProvider
from app.ai.prompts import (
    SUMMARY_SYSTEM_PROMPT, build_summary_prompt,
    FLASHCARD_SYSTEM_PROMPT, build_flashcard_prompt,
    TUTOR_SYSTEM_PROMPT, build_tutor_user_prompt,
    QUIZ_SYSTEM_PROMPT, build_quiz_prompt,
    WORD_MEANING_SYSTEM_PROMPT, build_word_meaning_prompt,
    TOPIC_EXPLORATION_SYSTEM_PROMPT, build_topic_exploration_prompt
)

logger = logging.getLogger("notewise.ai")

class ConceptItem(BaseModel):
    term: str
    meaning: str

class SummaryResponseModel(BaseModel):
    title: str = Field(default="Note Summary")
    overview: str = Field(default="Overview of scanned notes.")
    key_concepts: List[str] = Field(default_factory=list)
    definitions: List[ConceptItem] = Field(default_factory=list)
    formulas: List[str] = Field(default_factory=list)
    important_examples: List[str] = Field(default_factory=list)
    exam_points: List[str] = Field(default_factory=list)
    quick_revision: List[str] = Field(default_factory=list)

class FlashcardItemModel(BaseModel):
    question: str
    answer: str
    difficulty: str = Field(default="medium")
    topic: str = Field(default="General")

class FlashcardsResponseModel(BaseModel):
    flashcards: List[FlashcardItemModel] = Field(default_factory=list)

class QuizQuestionModel(BaseModel):
    question_text: str
    options_json: List[str] = Field(default_factory=list)
    correct_answer: str
    explanation: str = Field(default="")
    question_type: str = Field(default="mcq")
    difficulty: str = Field(default="medium")
    subject: str = Field(default="General")
    topic: str = Field(default="General")

class TutorResponseModel(BaseModel):
    answer: str
    topic: str = Field(default="General")
    related_concepts: List[str] = Field(default_factory=list)
    suggested_followups: List[str] = Field(default_factory=list)

class ContentGenerator:
    """
    High-level content generator for NoteWise AI.
    Orchestrates OpenRouter AI, prompt construction, Pydantic validation, intelligent chunking, and logging.
    """
    def __init__(self, provider: Optional[OpenRouterProvider] = None):
        self.provider = provider or OpenRouterProvider()

    def clean_and_trim_text(self, text: str, max_chars: int = 16000) -> str:
        """
        Pre-processes text before sending to AI:
        - Removes consecutive duplicate blank lines
        - Strips whitespace while preserving markdown headers and formulas
        - Caps maximum characters safely
        """
        if not text:
            return ""
        
        # Replace 3+ consecutive newlines with 2 newlines
        cleaned = re.sub(r'\n{3,}', '\n\n', text.strip())
        
        if len(cleaned) > max_chars:
            part1_len = int(max_chars * 0.8)
            part2_len = max_chars - part1_len
            cleaned = cleaned[:part1_len] + "\n\n[... Note content truncated for length ...]\n\n" + cleaned[-part2_len:]
            
        return cleaned

    def chunk_text_by_sections(self, text: str, target_chunk_size: int = 4000) -> List[str]:
        """
        Splits large documents into meaningful section chunks along page boundaries
        or heading lines ('---', '#', 'Page') to preserve context integrity.
        """
        if len(text) <= target_chunk_size:
            return [text]

        # Non-capturing split by page boundaries or markdown headings
        raw_sections = re.split(r'\n(?=---|\#|\bPage\b)', text)
        chunks = []
        current_chunk = []
        current_len = 0

        for sec in raw_sections:
            if not sec:
                continue
            if current_len + len(sec) > target_chunk_size and current_chunk:
                chunks.append("\n".join(current_chunk).strip())
                current_chunk = [sec]
                current_len = len(sec)
            else:
                current_chunk.append(sec)
                current_len += len(sec)

        if current_chunk:
            chunks.append("\n".join(current_chunk).strip())

        return chunks if chunks else [text]

    def calculate_card_count(self, note_text: str) -> int:
        """Determines flashcard count based on note length: short (5), medium (10), long (15)."""
        char_count = len(note_text.strip())
        if char_count < 500:
            return 5
        elif char_count <= 1500:
            return 10
        else:
            return 15

    def _parse_and_validate_summary_json(self, raw_json: Dict[str, Any], subject: str, topic: str) -> SummaryResponseModel:
        try:
            return SummaryResponseModel(**raw_json)
        except Exception:
            return SummaryResponseModel(
                title=raw_json.get("title") or f"{subject}: {topic}",
                overview=raw_json.get("overview") or raw_json.get("quick_summary") or "Overview of scanned notes.",
                key_concepts=raw_json.get("key_concepts") or [],
                definitions=[
                    ConceptItem(term=d.get("term", d.get("concept", "Term")), meaning=d.get("meaning", d.get("definition", "")))
                    for d in raw_json.get("definitions", []) if isinstance(d, dict)
                ],
                formulas=raw_json.get("formulas") or [],
                important_examples=raw_json.get("important_examples") or raw_json.get("examples") or [],
                exam_points=raw_json.get("exam_points") or [],
                quick_revision=raw_json.get("quick_revision") or raw_json.get("key_points") or []
            )

    def generate_summary(self, note_text: str, subject: str = "General", topic: str = "General") -> Dict[str, Any]:
        t0 = time.time()
        prepared_text = self.clean_and_trim_text(note_text)

        # Chunking strategy for large documents (>10,000 chars)
        if len(prepared_text) > 10000:
            chunks = self.chunk_text_by_sections(prepared_text, target_chunk_size=4500)
            logger.info(f"[SUMMARY] Document size {len(prepared_text)} chars requires chunking into {len(chunks)} sections.")
            
            chunk_models: List[SummaryResponseModel] = []
            for idx, chunk_text in enumerate(chunks):
                p_chunk = build_summary_prompt(subject=subject, topic=f"{topic} (Part {idx + 1})", cleaned_note_text=chunk_text)
                raw_chunk_json = self.provider.generate_structured(p_chunk, system_prompt=SUMMARY_SYSTEM_PROMPT, temperature=0.2)
                chunk_models.append(self._parse_and_validate_summary_json(raw_chunk_json, subject, topic))

            # Synthesize chunk summaries into a final master summary
            combined_overview = " ".join([m.overview for m in chunk_models if m.overview])
            combined_concepts = list(dict.fromkeys([c for m in chunk_models for c in m.key_concepts]))
            combined_defs = [d for m in chunk_models for d in m.definitions]
            combined_formulas = list(dict.fromkeys([f for m in chunk_models for f in m.formulas]))
            combined_examples = list(dict.fromkeys([e for m in chunk_models for e in m.important_examples]))
            combined_exam = list(dict.fromkeys([p for m in chunk_models for p in m.exam_points]))
            combined_revision = list(dict.fromkeys([r for m in chunk_models for r in m.quick_revision]))

            validated = SummaryResponseModel(
                title=chunk_models[0].title if chunk_models else f"{subject}: {topic}",
                overview=combined_overview[:500],
                key_concepts=combined_concepts[:10],
                definitions=combined_defs[:10],
                formulas=combined_formulas[:8],
                important_examples=combined_examples[:8],
                exam_points=combined_exam[:8],
                quick_revision=combined_revision[:10]
            )
        else:
            prompt = build_summary_prompt(subject=subject, topic=topic, cleaned_note_text=prepared_text)
            raw_json = self.provider.generate_structured(prompt, system_prompt=SUMMARY_SYSTEM_PROMPT, temperature=0.2)
            validated = self._parse_and_validate_summary_json(raw_json, subject, topic)

        # Construct detailed markdown summary for UI
        detailed_parts = []
        if validated.title:
            detailed_parts.append(f"# {validated.title}\n")
        if validated.overview:
            detailed_parts.append(f"### OVERVIEW\n{validated.overview}\n")
        if validated.key_concepts:
            detailed_parts.append("### KEY CONCEPTS\n" + "\n".join([f"- **{c}**" for c in validated.key_concepts]))
        if validated.definitions:
            def_lines = [f"- **{d.term}**: {d.meaning}" for d in validated.definitions if d.term and d.meaning]
            if def_lines:
                detailed_parts.append("\n### IMPORTANT DEFINITIONS\n" + "\n".join(def_lines))
        if validated.formulas:
            detailed_parts.append("\n### FORMULAS / RULES\n" + "\n".join([f"- `{f}`" for f in validated.formulas]))
        if validated.important_examples:
            detailed_parts.append("\n### IMPORTANT EXAMPLES\n" + "\n".join([f"- {e}" for e in validated.important_examples]))
        if validated.exam_points:
            detailed_parts.append("\n### EXAM POINTS\n" + "\n".join([f"- 📌 {p}" for p in validated.exam_points]))
        if validated.quick_revision:
            detailed_parts.append("\n### QUICK REVISION\n" + "\n".join([f"- {r}" for r in validated.quick_revision]))

        detailed_summary = "\n\n".join(detailed_parts) if detailed_parts else validated.overview
        t_elapsed = time.time() - t0
        logger.info(f"[SUMMARY] Structured summary completed in {t_elapsed:.2f}s")

        return {
            "quick_summary": validated.overview,
            "detailed_summary": detailed_summary,
            "key_points_json": validated.quick_revision or validated.key_concepts,
            "concepts_json": [{"concept": d.term, "definition": d.meaning} for d in validated.definitions] or [{"concept": c, "definition": "Key note concept"} for c in validated.key_concepts],
            "keywords_json": validated.key_concepts + [d.term for d in validated.definitions],
            "formulas_json": validated.formulas,
            "overview": validated.overview,
            "quick_revision": validated.quick_revision
        }

    def generate_flashcards(
        self, note_text: str, subject: str = "General", topic: str = "General", count: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        t0 = time.time()
        prepared_text = self.clean_and_trim_text(note_text)
        target_count = count or self.calculate_card_count(prepared_text)
        prompt = build_flashcard_prompt(subject=subject, topic=topic, cleaned_note_text=prepared_text, count=target_count)
        raw_json = self.provider.generate_structured(prompt, system_prompt=FLASHCARD_SYSTEM_PROMPT, temperature=0.3)

        cards_raw = raw_json.get("flashcards", raw_json if isinstance(raw_json, list) else [])
        validated_cards = []
        for c in cards_raw:
            if isinstance(c, dict) and "question" in c and "answer" in c:
                diff = str(c.get("difficulty", "medium")).lower()
                if diff not in ("easy", "medium", "hard"):
                    diff = "medium"
                validated_cards.append({
                    "question": str(c["question"]).strip(),
                    "answer": str(c["answer"]).strip(),
                    "difficulty": diff,
                    "topic": str(c.get("topic") or topic or "General").strip(),
                    "subject": subject
                })

        t_elapsed = time.time() - t0
        logger.info(f"[FLASHCARDS] Generated {len(validated_cards)} flashcards in {t_elapsed:.2f}s")
        return validated_cards

    def generate_questions(
        self, note_text: str, subject: str = "General", topic: str = "General", count: int = 5, difficulty: str = "medium"
    ) -> List[Dict[str, Any]]:
        t0 = time.time()
        prepared_text = self.clean_and_trim_text(note_text)
        prompt = build_quiz_prompt(subject=subject, topic=topic, cleaned_note_text=prepared_text, count=count, difficulty=difficulty)
        raw_json = self.provider.generate_structured(prompt, system_prompt=QUIZ_SYSTEM_PROMPT, temperature=0.3)

        questions_raw = raw_json.get("questions", raw_json if isinstance(raw_json, list) else [])
        validated_questions = []

        for q in questions_raw:
            if isinstance(q, dict) and "question_text" in q and "correct_answer" in q:
                q_text = str(q["question_text"]).strip()
                correct_ans = str(q["correct_answer"]).strip()
                options = q.get("options_json", q.get("options", []))

                if not isinstance(options, list):
                    options = []

                clean_opts = [str(opt).strip() for opt in options if str(opt).strip()]
                if correct_ans not in clean_opts:
                    clean_opts.insert(0, correct_ans)

                clean_opts = list(dict.fromkeys(clean_opts))
                while len(clean_opts) < 4:
                    clean_opts.append(f"Option {len(clean_opts) + 1}")

                clean_opts = clean_opts[:4]
                explanation = str(q.get("explanation", f"Grounded in note content for {topic}.")).strip()

                diff = str(q.get("difficulty", difficulty)).lower()
                if diff not in ("easy", "medium", "hard"):
                    diff = difficulty

                validated_questions.append({
                    "question_text": q_text,
                    "options_json": clean_opts,
                    "correct_answer": correct_ans,
                    "explanation": explanation,
                    "question_type": str(q.get("question_type", "mcq")),
                    "difficulty": diff,
                    "subject": subject,
                    "topic": topic
                })

        t_elapsed = time.time() - t0
        logger.info(f"[QUIZ] Generated {len(validated_questions)} quiz questions in {t_elapsed:.2f}s")
        return validated_questions

    def ask_tutor(
        self,
        note_context: str,
        chat_history: List[Dict[str, str]],
        user_query: str,
        subject: str = "General",
        topic: str = "General"
    ) -> Dict[str, Any]:
        prepared_context = self.clean_and_trim_text(note_context, max_chars=8000)
        
        history_str = ""
        if chat_history:
            recent = chat_history[-6:]
            history_lines = [f"{msg.get('role', 'user').upper()}: {msg.get('content', '')}" for msg in recent]
            history_str = "\n".join(history_lines)

        prompt = build_tutor_user_prompt(
            subject=subject,
            topic=topic,
            cleaned_note_text=prepared_context,
            conversation_history=history_str,
            user_question=user_query
        )

        raw_json = self.provider.generate_structured(prompt, system_prompt=TUTOR_SYSTEM_PROMPT, temperature=0.4)

        answer_text = raw_json.get("answer", "")
        if not answer_text and isinstance(raw_json, str):
            answer_text = raw_json

        return {
            "answer": answer_text or "I am here to help you understand your notes! Please ask a question about your study material.",
            "topic": raw_json.get("topic", topic or "General"),
            "related_concepts": raw_json.get("related_concepts", []),
            "suggested_followups": raw_json.get("suggested_followups", [
                "Explain this with an example",
                "Quiz me on this topic",
                "Explain it more simply"
            ]),
            "context_source": "From your notes (OpenRouter AI)",
            "is_note_based": True
        }

    def explain_word(
        self,
        word: str,
        context_sentence: Optional[str] = None,
        note_text: Optional[str] = None,
        subject: Optional[str] = None,
        topic: Optional[str] = None
    ) -> Dict[str, Any]:
        prepared_note = self.clean_and_trim_text(note_text or "", max_chars=4000)
        prompt = build_word_meaning_prompt(
            word=word,
            context_sentence=context_sentence or "",
            note_excerpt=prepared_note,
            subject=subject or "General",
            topic=topic or "General"
        )
        return self.provider.generate_structured(prompt, system_prompt=WORD_MEANING_SYSTEM_PROMPT, temperature=0.3)

    def explore_topic(
        self,
        topic: str,
        subject: Optional[str] = None,
        depth: str = "intermediate",
        note_text: Optional[str] = None
    ) -> Dict[str, Any]:
        prepared_note = self.clean_and_trim_text(note_text or "", max_chars=4000)
        prompt = build_topic_exploration_prompt(
            topic=topic,
            subject=subject or "General",
            depth=depth,
            note_excerpt=prepared_note
        )
        return self.provider.generate_structured(prompt, system_prompt=TOPIC_EXPLORATION_SYSTEM_PROMPT, temperature=0.3)
