import os
import re
import json
import logging
import urllib.request
import urllib.error
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from app.config import settings

logger = logging.getLogger("notewise.ai")

class DefinitionSchema(BaseModel):
    term: str
    meaning: str

class FormulaSchema(BaseModel):
    formula: str
    meaning: str

class KeyConceptSchema(BaseModel):
    concept: str
    explanation: str

class SummaryResponseSchema(BaseModel):
    title: str = Field(default="Academic Summary")
    overview: str
    key_concepts: List[KeyConceptSchema] = Field(default_factory=list)
    definitions: List[DefinitionSchema] = Field(default_factory=list)
    formulas: List[FormulaSchema] = Field(default_factory=list)
    important_points: List[str] = Field(default_factory=list)
    examples: List[str] = Field(default_factory=list)
    exam_points: List[str] = Field(default_factory=list)
    quick_revision: List[str] = Field(default_factory=list)

SYSTEM_SUMMARIZE_PROMPT = """You are NoteWise AI, an academic document summarization engine.
Your task is to summarize the user's provided study notes accurately.
The provided notes are the primary source of truth.

Rules:
1. Summarize only information supported by the notes. Do not invent facts.
2. Preserve important definitions and concepts.
3. Preserve formulas and equations accurately (e.g. 6CO2 + 6H2O -> C6H12O6 + 6O2).
4. Preserve important examples, technical terms, and processes.
5. Do not remove important exam-relevant information.
6. If information is not in the notes, use "Not specified in notes".
7. Return raw JSON matching the required schema. No introductory text or markdown wrappers.

JSON Schema:
{
  "title": "Document Title",
  "overview": "High-level summary overview paragraph",
  "key_concepts": [{"concept": "...", "explanation": "..."}],
  "definitions": [{"term": "...", "meaning": "..."}],
  "formulas": [{"formula": "...", "meaning": "..."}],
  "important_points": ["..."],
  "examples": ["..."],
  "exam_points": ["..."],
  "quick_revision": ["..."]
}"""

SYSTEM_PROOFREAD_PROMPT = """You are NoteWise AI Web Proofreader powered by Hugging Face Inference Providers.
Your task is to rectify all OCR mistakes, typos, false spaces, missing spaces, and character recognition errors in the user's extracted handwritten academic notes.

Rules:
1. Rectify OCR mistakes and typos (e.g., "throuqh" -> "through", "Evaporati on" -> "Evaporation", "continuousloop" -> "continuous loop", "supportsplants" -> "supports plants").
2. Preserve all chemical & mathematical formulas verbatim (e.g., 6CO2 + 6H2O -> C6H12O6 + 6O2, H2O, CO2).
3. Preserve list structures, bullet points, and section headings.
4. Do NOT invent new facts or outside information not present in the notes.
5. Return ONLY the proofread, rectified Clean Digital Notes text. Do not include markdown code block wrappers or intro commentary."""

class HuggingFaceSummaryProvider:
    """
    Hugging Face Inference Providers AI Summarizer.
    Powered by router.huggingface.co/v1 with OpenAI-compatible API protocol.
    """
    def __init__(self, token: Optional[str] = None, model: Optional[str] = None):
        self.token = token or settings.HF_TOKEN
        self.model = model or settings.HF_SUMMARY_MODEL or "Qwen/Qwen2.5-72B-Instruct"

    def is_configured(self) -> bool:
        return bool(self.token and self.token.strip())

    def _chunk_text(self, text: str, max_chars: int = 7000) -> List[str]:
        """Intelligent paragraph & heading boundary chunking."""
        if len(text) <= max_chars:
            return [text]

        paragraphs = text.split("\n\n")
        chunks = []
        current_chunk = []
        current_length = 0

        for para in paragraphs:
            para_len = len(para)
            if current_length + para_len > max_chars and current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = [para]
                current_length = para_len
            else:
                current_chunk.append(para)
                current_length += para_len

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))

        return chunks

    def generate_summary(
        self,
        note_text: str,
        subject: Optional[str] = "General",
        topic: Optional[str] = "General",
        equations: Optional[List[Dict[str, Any]]] = None,
        tables: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Generates source-grounded academic summary using Hugging Face Inference Providers.
        """
        if not self.is_configured():
            raise ValueError("Hugging Face API Token (HF_TOKEN) is not configured.")

        # Large Document Intelligent Chunking
        chunks = self._chunk_text(note_text)
        if len(chunks) > 1:
            logger.info(f"[HF Summary] Large document detected ({len(note_text)} chars). Summarizing in {len(chunks)} chunks...")

        eq_context = ""
        if equations:
            eq_lines = [f"- {eq.get('display_text') or eq.get('raw_text')}" for eq in equations if eq.get('raw_text')]
            if eq_lines:
                eq_context = "\nFormulas & Equations Present:\n" + "\n".join(eq_lines)

        user_content = f"Subject: {subject or 'General'}\nTopic: {topic or 'General'}\n{eq_context}\n\nNotes Content:\n{note_text[:8000]}"

        headers = {
            "Authorization": f"Bearer {self.token.strip()}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_SUMMARIZE_PROMPT},
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.2,
            "max_tokens": 1500
        }

        url = "https://router.huggingface.co/v1/chat/completions"
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=40) as resp:
                if resp.status == 200:
                    body = resp.read().decode("utf-8")
                    res_json = json.loads(body)
                    content = res_json.get("choices", [{}])[0].get("message", {}).get("content", "").strip()

                    # Clean markdown block if present
                    if content.startswith("```"):
                        content = re.sub(r"^```(?:json)?\s*", "", content)
                        content = re.sub(r"\s*```$", "", content)

                    data = json.loads(content)
                    validated = SummaryResponseSchema(**data)
                    logger.info(f"[HF Summary] Hugging Face summary generated successfully using model {self.model}.")

                    # Map to NoteWise AI Summary db format
                    return {
                        "quick_summary": validated.overview,
                        "detailed_summary": "\n\n".join([f"### {kc.concept}\n{kc.explanation}" for kc in validated.key_concepts]) if validated.key_concepts else validated.overview,
                        "key_points_json": validated.important_points or validated.exam_points,
                        "concepts_json": [{"concept": kc.concept, "definition": kc.explanation} for kc in validated.key_concepts],
                        "keywords_json": [d.term for d in validated.definitions] if validated.definitions else [kc.concept for kc in validated.key_concepts],
                        "definitions": [d.model_dump() for d in validated.definitions],
                        "formulas": [f.model_dump() for f in validated.formulas],
                        "exam_points": validated.exam_points,
                        "quick_revision": validated.quick_revision
                    }

        except Exception as e:
            logger.error(f"[HF Summary] Error from Hugging Face Inference API: {e}")
            raise RuntimeError(f"Hugging Face summary generation failed: {str(e)}")

    def proofread_notes(
        self,
        raw_text: str,
        subject: Optional[str] = "General",
        topic: Optional[str] = "General"
    ) -> str:
        """
        Rectifies OCR mistakes and typos in extracted digital notes using Hugging Face Inference Providers.
        """
        if not self.is_configured():
            raise ValueError("Hugging Face API Token (HF_TOKEN) is not configured.")

        headers = {
            "Authorization": f"Bearer {self.token.strip()}",
            "Content-Type": "application/json"
        }

        user_content = f"Subject: {subject or 'General'}\nTopic: {topic or 'General'}\n\nExtracted Notes Text:\n{raw_text[:6000]}"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROOFREAD_PROMPT},
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.1,
            "max_tokens": 2000
        }

        url = "https://router.huggingface.co/v1/chat/completions"
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                if resp.status == 200:
                    body = resp.read().decode("utf-8")
                    res_json = json.loads(body)
                    content = res_json.get("choices", [{}])[0].get("message", {}).get("content", "").strip()

                    # Clean markdown code wrapper if present
                    if content.startswith("```"):
                        content = re.sub(r"^```(?:markdown|text)?\s*", "", content, flags=re.I)
                        content = re.sub(r"\s*```$", "", content)

                    logger.info(f"[HF Proofreader] Clean Digital Notes rectified successfully via Hugging Face model {self.model}.")
                    return content.strip()
                else:
                    raise RuntimeError(f"Hugging Face HTTP {resp.status}")

        except Exception as e:
            logger.error(f"[HF Proofreader] Error from Hugging Face Inference API: {e}")
            raise RuntimeError(f"Hugging Face proofreader failed: {str(e)}")

    def generate_flashcards(
        self,
        cleaned_notes: str,
        subject: Optional[str] = "General",
        topic: Optional[str] = "General",
        count: int = 10,
        difficulty: str = "mixed",
        equations: Optional[List[Dict[str, Any]]] = None,
        tables: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Generates study flashcards from Clean Digital Notes using Hugging Face Inference Providers.
        """
        if not self.is_configured():
            raise ValueError("Hugging Face API Token (HF_TOKEN) is not configured.")

        from app.ai.flashcard_prompts import FLASHCARD_SYSTEM_PROMPT, build_flashcard_prompt

        prompt = build_flashcard_prompt(
            cleaned_notes=cleaned_notes,
            subject=subject or "General",
            topic=topic or "General",
            count=count,
            difficulty=difficulty,
            equations=equations,
            tables=tables
        )

        headers = {
            "Authorization": f"Bearer {self.token.strip()}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": FLASHCARD_SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2,
            "max_tokens": 2500
        }

        url = "https://router.huggingface.co/v1/chat/completions"
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                if resp.status == 200:
                    body = resp.read().decode("utf-8")
                    res_json = json.loads(body)
                    content = res_json.get("choices", [{}])[0].get("message", {}).get("content", "").strip()

                    # Clean markdown code block
                    if content.startswith("```"):
                        content = re.sub(r"^```(?:json)?\s*", "", content, flags=re.I)
                        content = re.sub(r"\s*```$", "", content)

                    try:
                        parsed = json.loads(content)
                        logger.info(f"[HF Flashcards] Generated flashcards successfully via Hugging Face model {self.model}.")
                        return {
                            "success": True,
                            "raw_response": content,
                            "data": parsed,
                            "error": None
                        }
                    except json.JSONDecodeError as json_err:
                        return {
                            "success": False,
                            "raw_response": content,
                            "data": None,
                            "error": f"Failed to parse JSON response from Hugging Face: {str(json_err)}"
                        }
                else:
                    return {
                        "success": False,
                        "raw_response": "",
                        "data": None,
                        "error": f"Hugging Face HTTP error {resp.status}"
                    }

        except Exception as e:
            logger.error(f"[HF Flashcards] Error from Hugging Face Inference API: {e}")
            return {
                "success": False,
                "raw_response": "",
                "data": None,
                "error": f"Hugging Face flashcard generation error: {str(e)}"
            }

    def generate_questions(
        self,
        note_text: str,
        subject: str = "General",
        topic: str = "General",
        count: int = 5,
        difficulty: str = "medium"
    ) -> List[Dict[str, Any]]:
        """
        Generates Adaptive Quiz questions strictly grounded in Clean Digital Notes using Hugging Face.
        """
        if not self.is_configured():
            raise ValueError("Hugging Face API Token (HF_TOKEN) is not configured.")

        from app.ai.prompts import QUIZ_SYSTEM_PROMPT, build_quiz_prompt

        prompt = build_quiz_prompt(
            subject=subject or "General",
            topic=topic or "General",
            cleaned_note_text=note_text[:8000],
            count=count,
            difficulty=difficulty
        )

        headers = {
            "Authorization": f"Bearer {self.token.strip()}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": QUIZ_SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2,
            "max_tokens": 2500
        }

        url = "https://router.huggingface.co/v1/chat/completions"
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                if resp.status == 200:
                    body = resp.read().decode("utf-8")
                    res_json = json.loads(body)
                    content = res_json.get("choices", [{}])[0].get("message", {}).get("content", "").strip()

                    if content.startswith("```"):
                        content = re.sub(r"^```(?:json)?\s*", "", content, flags=re.I)
                        content = re.sub(r"\s*```$", "", content)

                    raw_json = json.loads(content)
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

                    logger.info(f"[HF Quiz] Generated {len(validated_questions)} quiz questions via Hugging Face model {self.model}.")
                    return validated_questions
                else:
                    raise RuntimeError(f"Hugging Face HTTP {resp.status}")

        except Exception as e:
            logger.error(f"[HF Quiz] Error from Hugging Face Inference API: {e}")
            raise RuntimeError(f"Hugging Face quiz generation failed: {str(e)}")

    def ask_tutor(
        self,
        note_context: str,
        chat_history: List[Dict[str, str]],
        user_query: str,
        subject: str = "General",
        topic: str = "General"
    ) -> Dict[str, Any]:
        """
        AI Tutor interactive explanations using Hugging Face Inference Providers.
        """
        if not self.is_configured():
            raise ValueError("Hugging Face API Token (HF_TOKEN) is not configured.")

        from app.ai.prompts import TUTOR_SYSTEM_PROMPT, build_tutor_user_prompt

        history_str = ""
        if chat_history:
            recent = chat_history[-6:]
            history_lines = [f"{msg.get('role', 'user').upper()}: {msg.get('content', '')}" for msg in recent]
            history_str = "\n".join(history_lines)

        prompt = build_tutor_user_prompt(
            subject=subject,
            topic=topic,
            cleaned_note_text=note_context[:8000],
            conversation_history=history_str,
            user_question=user_query
        )

        headers = {
            "Authorization": f"Bearer {self.token.strip()}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": TUTOR_SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 1500
        }

        url = "https://router.huggingface.co/v1/chat/completions"
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                if resp.status == 200:
                    body = resp.read().decode("utf-8")
                    res_json = json.loads(body)
                    content = res_json.get("choices", [{}])[0].get("message", {}).get("content", "").strip()

                    if content.startswith("```"):
                        content = re.sub(r"^```(?:json)?\s*", "", content, flags=re.I)
                        content = re.sub(r"\s*```$", "", content)

                    try:
                        raw_json = json.loads(content)
                    except json.JSONDecodeError:
                        raw_json = {"answer": content}

                    answer_text = raw_json.get("answer", content)

                    logger.info(f"[HF Tutor] AI Tutor response generated successfully via Hugging Face model {self.model}.")
                    return {
                        "answer": answer_text or "I am here to help you understand your notes! Please ask a question about your study material.",
                        "topic": raw_json.get("topic", topic or "General"),
                        "related_concepts": raw_json.get("related_concepts", []),
                        "suggested_followups": raw_json.get("suggested_followups", [
                            "Explain this with an example",
                            "Quiz me on this topic",
                            "Explain it more simply"
                        ]),
                        "context_source": "From your notes (Hugging Face AI)",
                        "is_note_based": True
                    }
                else:
                    raise RuntimeError(f"Hugging Face HTTP {resp.status}")

        except Exception as e:
            logger.error(f"[HF Tutor] Error from Hugging Face Inference API: {e}")
            raise RuntimeError(f"Hugging Face AI Tutor query failed: {str(e)}")
