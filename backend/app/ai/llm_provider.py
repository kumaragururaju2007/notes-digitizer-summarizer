import json
from typing import Dict, List, Any, Optional
from fastapi import HTTPException
from app.config import settings
from app.ai.base import BaseAIProvider
from app.ai.demo_provider import DemoAIProvider
from app.ai.openrouter_provider import OpenRouterProvider
from app.ai.hf_provider import HuggingFaceSummaryProvider
from app.ai.content_generator import ContentGenerator

class LLMAIProvider(BaseAIProvider):
    """
    Centralized AI Provider for NoteWise AI.
    Routes AI Summarization to Hugging Face Inference Providers when HF_TOKEN is configured.
    Routes Flashcards, AI Tutor, Adaptive Quiz, and Topic Exploration to OpenRouter AI.
    Falls back to intelligent demo mode when keys are absent.
    """
    def __init__(self):
        self.demo = DemoAIProvider()
        self.openrouter = OpenRouterProvider()
        self.hf_summary = HuggingFaceSummaryProvider()
        self.content_gen = ContentGenerator(provider=self.openrouter)

    def is_openrouter_active(self) -> bool:
        return self.openrouter.is_configured()

    def is_hf_active(self) -> bool:
        return self.hf_summary.is_configured()

    def detect_subject_and_topic(self, raw_text: str) -> Dict[str, Any]:
        if self.is_openrouter_active():
            prompt = (
                "Analyze the following raw OCR text from scanned notes.\n"
                "Determine the Subject, Main Topic, Subtopics, Concepts (with definitions), Keywords, and Formulas.\n"
                "Return raw JSON format:\n"
                "{\n"
                '  "subject": "...",\n'
                '  "topic": "...",\n'
                '  "subtopics": ["..."],\n'
                '  "concepts": [{"concept": "...", "definition": "..."}],\n'
                '  "keywords": ["..."],\n'
                '  "definitions": ["..."],\n'
                '  "formulas": ["..."]\n'
                "}\n\n"
                f"OCR Text:\n{raw_text}"
            )
            try:
                return self.openrouter.generate_structured(prompt, temperature=0.2)
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"OpenRouter subject detection failed: {str(e)}")

        return self.demo.detect_subject_and_topic(raw_text)

    def clean_notes(self, raw_ocr_text: str, subject: Optional[str] = "General", topic: Optional[str] = "General") -> str:
        if self.is_hf_active():
            try:
                print(f"[LLMAIProvider] Rectifying Clean Digital Notes via Hugging Face Inference Providers (model: {self.hf_summary.model})...")
                return self.hf_summary.proofread_notes(raw_text=raw_ocr_text, subject=subject, topic=topic)
            except Exception as e:
                print(f"[LLMAIProvider] Hugging Face proofreader fallback: {e}")

        if self.is_openrouter_active():
            prompt = (
                "Clean the following raw OCR text from handwritten notes:\n"
                "- Fix OCR typos, missing spaces, and punctuation.\n"
                "- Format markdown headers, bullet points, and numbered lists cleanly.\n"
                "- Preserve accurate mathematical formulas, terms, and definitions.\n"
                "- Do NOT invent information.\n\n"
                f"Raw OCR Text:\n{raw_ocr_text}"
            )
            try:
                return self.openrouter.generate_text(prompt, temperature=0.2)
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"OpenRouter note cleaning failed: {str(e)}")

        return self.demo.clean_notes(raw_ocr_text)

    def generate_summary(
        self, note_text: str, page_citations: Optional[List[int]] = None,
        subject: Optional[str] = "General", topic: Optional[str] = "General",
        equations: Optional[List[Dict[str, Any]]] = None, tables: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        if self.is_hf_active():
            try:
                print(f"[LLMAIProvider] Generating summary via Hugging Face Inference Providers (model: {self.hf_summary.model})...")
                return self.hf_summary.generate_summary(
                    note_text=note_text,
                    subject=subject or "General",
                    topic=topic or "General",
                    equations=equations,
                    tables=tables
                )
            except Exception as e:
                print(f"[LLMAIProvider] Hugging Face summary fallback to OpenRouter: {e}")

        if self.is_openrouter_active():
            return self.content_gen.generate_summary(note_text=note_text, subject=subject or "General", topic=topic or "General")

        return self.demo.generate_summary(note_text, page_citations)

    def generate_flashcards(
        self, note_text: str, count: int = 5, page_citations: Optional[List[int]] = None,
        subject: Optional[str] = None, topic: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        if self.is_openrouter_active():
            return self.content_gen.generate_flashcards(
                note_text=note_text, subject=subject or "General", topic=topic or "General", count=count
            )

        return self.demo.generate_flashcards(note_text, count, page_citations, subject, topic)

    def generate_questions(
        self, note_text: str, count: int = 5, difficulty: str = "medium",
        page_citations: Optional[List[int]] = None, subject: Optional[str] = None, topic: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        if self.is_hf_active():
            try:
                print(f"[LLMAIProvider] Generating quiz questions via Hugging Face Inference Providers (model: {self.hf_summary.model})...")
                return self.hf_summary.generate_questions(
                    note_text=note_text,
                    subject=subject or "General",
                    topic=topic or "General",
                    count=count,
                    difficulty=difficulty
                )
            except Exception as e:
                print(f"[LLMAIProvider] Hugging Face quiz generation fallback: {e}")

        if self.is_openrouter_active():
            return self.content_gen.generate_questions(
                note_text=note_text, subject=subject or "General", topic=topic or "General", count=count, difficulty=difficulty
            )

        return self.demo.generate_questions(note_text, count, difficulty, page_citations, subject, topic)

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
        if self.is_hf_active():
            try:
                print(f"[LLMAIProvider] Querying AI Tutor via Hugging Face Inference Providers (model: {self.hf_summary.model})...")
                return self.hf_summary.ask_tutor(
                    note_context=note_context,
                    chat_history=chat_history,
                    user_query=user_query,
                    subject=subject or "General",
                    topic=topic or "General"
                )
            except Exception as e:
                print(f"[LLMAIProvider] Hugging Face AI Tutor fallback: {e}")

        if self.is_openrouter_active():
            return self.content_gen.ask_tutor(
                note_context=note_context,
                chat_history=chat_history,
                user_query=user_query,
                subject=subject or "General",
                topic=topic or "General"
            )

        return self.demo.ask_tutor(note_context, chat_history, user_query, context_scope, page_citations)

    def explain_word(
        self,
        word: str,
        context_sentence: Optional[str] = None,
        note_text: Optional[str] = None,
        subject: Optional[str] = None,
        topic: Optional[str] = None,
        target_lang: Optional[str] = None
    ) -> Dict[str, Any]:
        if self.is_openrouter_active():
            data = self.content_gen.explain_word(
                word=word,
                context_sentence=context_sentence,
                note_text=note_text,
                subject=subject,
                topic=topic
            )
            data["subject"] = subject or "General"
            data["topic"] = topic or "General"
            return data

        return self.demo.explain_word(word, context_sentence, note_text, subject, topic, target_lang)

    def explore_topic(
        self,
        topic: str,
        subject: Optional[str] = None,
        depth: str = "intermediate",
        mode: str = "overview",
        note_text: Optional[str] = None
    ) -> Dict[str, Any]:
        if self.is_openrouter_active():
            return self.content_gen.explore_topic(
                topic=topic,
                subject=subject,
                depth=depth,
                note_text=note_text
            )

        return self.demo.explore_topic(topic, subject, depth, mode, note_text)
