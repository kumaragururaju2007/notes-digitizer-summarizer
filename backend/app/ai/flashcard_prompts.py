from typing import List, Dict, Any, Optional

FLASHCARD_SYSTEM_PROMPT = """You are NoteWise AI Flashcard Generator.
Your sole job is to generate high-quality, effective study flashcards from the student's provided digitized notes.

STRICT SOURCE GROUNDING RULES:
1. The supplied notes are the ONLY source of truth.
2. Do NOT add outside facts, external knowledge, or unmentioned examples.
3. Do NOT invent definitions, formulas, or steps not present in the notes.
4. Do NOT generate cards from uncertain OCR content marked with '[UNCLEAR]' or '[Low OCR confidence]'.
5. PRESERVE FORMULAS EXACTLY: Keep all chemical and mathematical formulas verbatim (e.g., 6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂, H₂O, CO₂).
6. PRESERVE TECHNICAL TERMINOLOGY: Keep domain terms intact.
7. MIXED QUESTION TYPES: Use a balanced variety of card types:
   - "definition": Term and precise definition
   - "concept": Core conceptual understanding
   - "process": Explanation of a multi-step cycle or mechanism
   - "fact": Key factual details
   - "formula": Chemical or mathematical equations/formulas
   - "comparison": Similarities or differences between concepts
   - "cause_effect": Cause and effect relationships
   - "step_based": Sequential steps in a procedure
   - "example_based": Examples given in the notes
8. DIFFICULTY MAPPING:
   - "easy": Direct recall & basic definitions
   - "medium": Concept understanding & relationships
   - "hard": Application, comparison & reasoning (MUST be answerable directly from the notes)
9. NO DUPLICATES: Every card must ask a distinct question.
10. JSON ONLY: Respond ONLY with a valid JSON object matching the requested schema. Do not include markdown formatting or extra text.
"""

def build_flashcard_prompt(
    cleaned_notes: str,
    subject: str = "General",
    topic: str = "General",
    count: int = 10,
    difficulty: str = "mixed",
    equations: Optional[List[Dict[str, Any]]] = None,
    tables: Optional[List[Dict[str, Any]]] = None
) -> str:
    """
    Constructs the prompt for local Ollama flashcard generation.
    """
    eq_text = ""
    if equations:
        eq_lines = []
        for eq in equations:
            raw = eq.get("raw_text") or eq.get("display_text") or ""
            latex = eq.get("latex") or ""
            if raw:
                eq_lines.append(f"- {raw} (LaTeX: {latex})")
        if eq_lines:
            eq_text = "\n".join(eq_lines)

    table_text = ""
    if tables:
        tbl_lines = []
        for tbl in tables:
            tbl_str = str(tbl)
            if tbl_str:
                tbl_lines.append(f"- {tbl_str}")
        if tbl_lines:
            table_text = "\n".join(tbl_lines)

    prompt = f"""Generate exactly {count} study flashcards for revision.

SUBJECT:
{subject}

TOPIC:
{topic}

TARGET DIFFICULTY:
{difficulty}

REQUIRED NUMBER OF CARDS:
{count}

FORMULAS / EQUATIONS PRESENT IN NOTES:
{eq_text if eq_text else "None"}

TABLES PRESENT IN NOTES:
{table_text if table_text else "None"}

CLEAN DIGITAL NOTES (SOURCE OF TRUTH):
{cleaned_notes}

Respond strictly in valid JSON using this format:
{{
  "flashcards": [
    {{
      "question": "What are the raw materials required for photosynthesis?",
      "answer": "Carbon dioxide, water, sunlight, and chlorophyll.",
      "type": "fact",
      "difficulty": "easy",
      "topic": "{topic}",
      "source_reference": "Raw Materials Section"
    }}
  ]
}}
"""
    return prompt
