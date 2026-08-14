"""
OCR Error Classifier — NoteWise AI
====================================
Classifies each OCR token or token-pair into one of the following categories:

  FALSE_SPACE      — OCR inserted a space inside a single word  (Evaporati on)
  MISSING_SPACE    — OCR merged two separate words              (continuousloop)
  CHARACTER_ERROR  — OCR misrecognized one or more characters   (throuqh → through)
  EQUATION         — Mathematical/chemical equation token
  FORMULA          — Standalone chemical formula (CO2, H2O)
  DIAGRAM_LABEL    — Label associated with a diagram region
  TABLE            — Table cell token
  NORMAL           — Correctly recognized token

This classifier NEVER makes corrections itself.
It produces classification records that downstream stages use to decide:
  - Geometry stage:   FALSE_SPACE, MISSING_SPACE  → fix via bounding-box gap analysis
  - Verifier stage:   CHARACTER_ERROR             → fix via image crop + vision AI
  - Layout stage:     DIAGRAM_LABEL               → store as diagram_label, not heading
  - Protected:        EQUATION, FORMULA           → pass through unchanged
"""

import re
import math
from typing import List, Dict, Any, Optional

# ──────────────────────────────────────────────────────────────────────────────
# Common OCR character confusion patterns (detection only — not auto-correction)
# ──────────────────────────────────────────────────────────────────────────────
CHAR_CONFUSION_PAIRS = [
    ("q", "g"),   # throuqh → through
    ("0", "O"),   # C0₂ → CO₂
    ("l", "1"),   # l vs 1
    ("l", "I"),   # l vs I
    ("S", "5"),   # S vs 5
    ("B", "8"),   # B vs 8
    ("rn", "m"),  # rn vs m (two chars → one)
    ("cl", "d"),  # cl vs d
    ("u", "v"),   # u vs v
    ("n", "h"),   # n vs h
    ("c", "e"),   # c vs e
    ("vv", "w"),  # vv vs w
    ("ii", "u"),  # ii vs u
]

# Suspicious character patterns compiled as regex
CHAR_CONFUSION_PATTERNS = [
    re.compile(r'q(?=[^aeiouqQAEIOU\s])', re.I),   # q not followed by vowel/qu
    re.compile(r'(?<=[a-z])0(?=[a-z])', re.I),      # digit 0 inside a word
    re.compile(r'(?<=[A-Z])0(?=[a-z0-9])', re.I),   # capital then 0 (e.g. C0₂)
    re.compile(r'[A-Z]{1,2}\d+[A-Z]\d+', re.I),     # chem formula candidates
]

# Chemical formula pattern
FORMULA_PATTERN = re.compile(
    r'^(\d*[A-Z][a-z]?\d*)+([+\-→=]\s*(\d*[A-Z][a-z]?\d*)+)*$'
)

# Known protected compounds — must NEVER be split by Viterbi
PROTECTED_COMPOUNDS = {
    "photosynthesis", "thermodynamics", "electromagnetism", "glycolysis",
    "mitochondria", "chloroplast", "chlorophyll", "hypothesis", "nevertheless",
    "furthermore", "nonetheless", "throughout", "altogether", "underneath",
    "straightforward", "photovoltaic", "bioinformatics", "nanotechnology",
    "microorganism", "microorganisms", "electromagnetic", "telecommunications",
    "semiconductors", "semiconductor", "calculus", "parabola", "hypotenuse",
    "perpendicular", "circumference", "trigonometry", "differentiation",
    "integration", "phenomenon", "phenomena", "characteristic", "characteristics",
    "approximately", "approximately", "concentration", "administration",
    "infrastructure", "cardiovascular", "photosynthetic", "evapotranspiration",
}

# High-frequency two-word collocations — must NOT be merged
KNOWN_COLLOCATIONS = {
    "carbon dioxide", "water cycle", "water vapour", "water vapor",
    "green plants", "living things", "balance of", "natural process",
    "food chain", "energy transfer", "cell membrane", "blood pressure",
    "heart rate", "solar energy", "kinetic energy", "potential energy",
    "chemical reaction", "chemical equation", "electric current", "magnetic field",
    "data structure", "machine learning", "neural network", "binary tree",
    "supply chain", "gross domestic", "per capita",
}

# Evidence patterns for TRUE headings (not diagram labels)
HEADING_KEYWORDS = {
    "introduction", "overview", "summary", "conclusion", "definition",
    "steps", "importance", "types", "causes", "effects", "applications",
    "properties", "characteristics", "examples", "methods", "results",
    "analysis", "discussion", "background", "objectives", "references",
    "chapter", "section", "part", "unit", "topic", "subject",
}

# ──────────────────────────────────────────────────────────────────────────────
# Token classification record
# ──────────────────────────────────────────────────────────────────────────────

class TokenRecord:
    """Immutable classification record for a single OCR token or token-pair."""

    __slots__ = (
        "text", "ocr_confidence", "character_confidence",
        "status", "suspicious_chars", "bounding_box",
        "line_index", "token_index", "correction_candidate",
    )

    def __init__(
        self,
        text: str,
        ocr_confidence: float = 1.0,
        character_confidence: float = 1.0,
        status: str = "NORMAL",
        suspicious_chars: Optional[List[str]] = None,
        bounding_box: Optional[List[float]] = None,
        line_index: int = 0,
        token_index: int = 0,
        correction_candidate: Optional[str] = None,
    ):
        self.text = text
        self.ocr_confidence = round(ocr_confidence, 4)
        self.character_confidence = round(character_confidence, 4)
        self.status = status
        self.suspicious_chars = suspicious_chars or []
        self.bounding_box = bounding_box or []
        self.line_index = line_index
        self.token_index = token_index
        self.correction_candidate = correction_candidate

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "ocr_confidence": self.ocr_confidence,
            "character_confidence": self.character_confidence,
            "status": self.status,
            "suspicious_chars": self.suspicious_chars,
            "bounding_box": self.bounding_box,
            "line_index": self.line_index,
            "token_index": self.token_index,
            "correction_candidate": self.correction_candidate,
        }


# ──────────────────────────────────────────────────────────────────────────────
# Main Classifier
# ──────────────────────────────────────────────────────────────────────────────

class OCRErrorClassifier:
    """
    Classifies OCR tokens by error type.
    Does NOT correct text — only produces classification metadata.
    """

    # ---------------------------------------------------------------------------
    # 1. Formula / Equation detection
    # ---------------------------------------------------------------------------

    @staticmethod
    def is_formula(token: str) -> bool:
        """Returns True if token looks like a chemical formula (H2O, CO2, C6H12O6)."""
        t = token.strip()
        if FORMULA_PATTERN.match(t):
            return True
        # Named common formulas
        named = {"h2o", "co2", "o2", "n2", "co", "ch4", "nacl", "caco3",
                  "h2so4", "hcl", "koh", "naoh", "c6h12o6", "hno3"}
        return t.lower() in named

    @staticmethod
    def is_equation_line(line: str) -> bool:
        """Returns True if the line looks like a chemical/math equation."""
        return bool(re.search(r'[=→+\-]{1}', line) and
                    re.search(r'[A-Z][a-z]?\d', line))

    # ---------------------------------------------------------------------------
    # 2. Character confusion detection
    # ---------------------------------------------------------------------------

    @staticmethod
    def detect_char_confusion(token: str, ocr_confidence: float = 1.0) -> tuple:
        """
        Detects suspicious character patterns in a token.
        Returns (has_confusion: bool, suspicious_chars: List[str], char_confidence: float).
        """
        suspicious = []
        token_lower = token.lower()

        # Pattern: 'q' not preceded by a vowel and not followed by 'u' in normal position
        # (OCR often reads 'g' as 'q' in handwriting)
        for i, ch in enumerate(token_lower):
            if ch == 'q':
                prev = token_lower[i-1] if i > 0 else ''
                nxt = token_lower[i+1] if i < len(token_lower) - 1 else ''
                if nxt != 'u':  # 'qu' is normal; standalone q is suspicious
                    suspicious.append(f"q@{i}")

            # Digit 0 inside alphabetic context
            if ch == '0':
                prev = token_lower[i-1] if i > 0 else ''
                nxt = token_lower[i+1] if i < len(token_lower) - 1 else ''
                if prev.isalpha() and nxt.isalpha():
                    suspicious.append(f"0→O@{i}")

        # Check for 'rn' that could be 'm'
        if 'rn' in token_lower:
            suspicious.append("rn→m")

        # Check for 'cl' that could be 'd'
        if re.search(r'cl(?=[aeiou])', token_lower):
            suspicious.append("cl→d")

        has_confusion = len(suspicious) > 0

        # Adjust character confidence based on findings + ocr_confidence
        if has_confusion:
            penalty = 0.15 * len(suspicious)
            char_conf = max(0.1, ocr_confidence - penalty)
        else:
            char_conf = ocr_confidence

        return has_confusion, suspicious, round(char_conf, 4)

    # ---------------------------------------------------------------------------
    # 3. Missing space detection (merged words)
    # ---------------------------------------------------------------------------

    @staticmethod
    def detect_missing_space(token: str, word_freq: Optional[Dict[str, float]] = None) -> tuple:
        """
        Detects whether a token is actually two merged words.
        Returns (is_merged: bool, split_point: int, left: str, right: str).

        Uses simple max-scoring forward scan with dictionary lookup.
        """
        t = token.lower().strip()
        n = len(t)

        # Very short tokens can't be merged words
        if n < 6:
            return False, -1, token, ""

        # Protected compounds must never be split
        if t in PROTECTED_COMPOUNDS:
            return False, -1, token, ""

        # Use a minimal built-in frequency table if none provided
        if word_freq is None:
            from app.ocr.ocr_processor import WORD_FREQ as wf
            word_freq = wf

        best_score = -1e9
        best_split = -1

        for split in range(3, n - 2):  # minimum 3 chars on each side
            left = t[:split]
            right = t[split:]

            left_score = math.log(word_freq.get(left, 1e-8))
            right_score = math.log(word_freq.get(right, 1e-8))
            total = left_score + right_score

            # Both must be real words (in freq table) for a confident split
            if left in word_freq and right in word_freq:
                total += 3.0  # strong bonus for both sides being known words

            if total > best_score:
                best_score = total
                best_split = split

        # Only split if both halves are known words and score is meaningful
        if best_split > 0:
            left = t[:best_split]
            right = t[best_split:]
            if left in word_freq and right in word_freq and best_score > -5.0:
                # Preserve original casing
                orig_left = token[:best_split]
                orig_right = token[best_split:]
                return True, best_split, orig_left, orig_right

        return False, -1, token, ""

    # ---------------------------------------------------------------------------
    # 4. Heading vs Diagram Label classification
    # ---------------------------------------------------------------------------

    @staticmethod
    def classify_heading_or_label(
        line: str,
        line_index: int,
        total_lines: int,
        prev_line: str = "",
        next_line: str = "",
        surrounding_headings: int = 0,
    ) -> str:
        """
        Determines whether a short ALL-CAPS or Title Case line is:
          'heading'       — genuine section heading
          'diagram_label' — label for a diagram region
          'caption'       — figure/table caption

        Evidence-based: requires at least 2 signals for heading classification.
        """
        stripped = line.strip()
        word_count = len(stripped.split())
        lower = stripped.lower().rstrip(":")

        heading_signals = 0

        # Signal 1: Line contains a known heading keyword
        if any(kw in lower for kw in HEADING_KEYWORDS):
            heading_signals += 1

        # Signal 2: Line is surrounded by blank lines (structural separation)
        if not prev_line.strip() and not next_line.strip():
            heading_signals += 1

        # Signal 3: Multi-word heading (3+ words suggests actual section title)
        if word_count >= 3:
            heading_signals += 1

        # Signal 4: Line appears near the top (first 20%) of document
        if line_index < total_lines * 0.20:
            heading_signals += 1

        # Signal 5: Line ends with a colon
        if stripped.endswith(":"):
            heading_signals += 1

        # Diagram label signals
        diagram_signals = 0

        # Signal D1: Single word (e.g. "Condensation", "Evaporation")
        if word_count == 1:
            diagram_signals += 1

        # Signal D2: Multiple adjacent similar single-word "headings" = diagram labels
        if surrounding_headings >= 2:
            diagram_signals += 2

        # Signal D3: Line appears in the lower-middle of document (diagram area)
        if 0.30 < (line_index / max(total_lines, 1)) < 0.75:
            diagram_signals += 1

        # Decision
        if heading_signals >= 2 and heading_signals > diagram_signals:
            return "heading"
        elif diagram_signals >= 2:
            return "diagram_label"
        elif word_count == 1 and lower not in HEADING_KEYWORDS:
            return "diagram_label"
        else:
            return "heading"

    # ---------------------------------------------------------------------------
    # 5. Main classification entry point
    # ---------------------------------------------------------------------------

    @classmethod
    def classify_token(
        cls,
        token: str,
        ocr_confidence: float = 1.0,
        prev_token: str = "",
        next_token: str = "",
        line_text: str = "",
        line_index: int = 0,
        token_index: int = 0,
        bounding_box: Optional[List[float]] = None,
    ) -> TokenRecord:
        """
        Classifies a single OCR token and returns a TokenRecord.
        """
        t = token.strip()

        # --- EQUATION ---
        if cls.is_equation_line(line_text):
            return TokenRecord(
                text=token, status="EQUATION",
                ocr_confidence=ocr_confidence,
                character_confidence=ocr_confidence,
                line_index=line_index, token_index=token_index,
                bounding_box=bounding_box,
            )

        # --- FORMULA (standalone) ---
        if cls.is_formula(t):
            return TokenRecord(
                text=token, status="FORMULA",
                ocr_confidence=ocr_confidence,
                character_confidence=ocr_confidence,
                line_index=line_index, token_index=token_index,
                bounding_box=bounding_box,
            )

        # --- FALSE_SPACE: check if prev_token + token forms a known compound ---
        if prev_token:
            combined_2 = (re.sub(r'[^\w]', '', prev_token) +
                          re.sub(r'[^\w]', '', t)).lower()
            if len(combined_2) <= 25:
                from app.ocr.postprocessing import ACADEMIC_DICT
                if combined_2 in ACADEMIC_DICT:
                    # Both tokens together form a real word → prev token is a FALSE_SPACE victim
                    return TokenRecord(
                        text=token, status="FALSE_SPACE",
                        ocr_confidence=ocr_confidence,
                        character_confidence=ocr_confidence,
                        line_index=line_index, token_index=token_index,
                        bounding_box=bounding_box,
                        correction_candidate=combined_2,
                    )

        # --- MISSING_SPACE: check if token is two merged words ---
        is_merged, split_pt, left, right = cls.detect_missing_space(t)
        if is_merged:
            return TokenRecord(
                text=token, status="MISSING_SPACE",
                ocr_confidence=ocr_confidence,
                character_confidence=ocr_confidence,
                line_index=line_index, token_index=token_index,
                bounding_box=bounding_box,
                correction_candidate=f"{left} {right}",
            )

        # --- CHARACTER_ERROR: check for confusion patterns ---
        has_confusion, suspicious_chars, char_conf = cls.detect_char_confusion(t, ocr_confidence)
        if has_confusion or ocr_confidence < 0.72:
            return TokenRecord(
                text=token, status="CHARACTER_ERROR",
                ocr_confidence=ocr_confidence,
                character_confidence=char_conf,
                suspicious_chars=suspicious_chars,
                line_index=line_index, token_index=token_index,
                bounding_box=bounding_box,
            )

        # --- NORMAL ---
        return TokenRecord(
            text=token, status="NORMAL",
            ocr_confidence=ocr_confidence,
            character_confidence=ocr_confidence,
            line_index=line_index, token_index=token_index,
            bounding_box=bounding_box,
        )

    @classmethod
    def classify_tokens(
        cls,
        tokens: List[Dict[str, Any]],
        line_text: str = "",
        line_index: int = 0,
    ) -> List[TokenRecord]:
        """
        Classifies a full list of token dicts (each with 'text' and optionally 'confidence').
        Returns list of TokenRecord objects.
        """
        records = []
        for i, tok in enumerate(tokens):
            text = tok.get("text", "")
            conf = float(tok.get("confidence", 1.0))
            bbox = tok.get("bounding_box", [])
            prev_t = tokens[i-1].get("text", "") if i > 0 else ""
            next_t = tokens[i+1].get("text", "") if i < len(tokens) - 1 else ""

            record = cls.classify_token(
                token=text,
                ocr_confidence=conf,
                prev_token=prev_t,
                next_token=next_t,
                line_text=line_text,
                line_index=line_index,
                token_index=i,
                bounding_box=bbox,
            )
            records.append(record)

        return records

    @classmethod
    def classify_text_lines(cls, text: str) -> Dict[str, Any]:
        """
        Quick text-based classification (no bounding boxes).
        Splits text into lines and tokens, classifies each token.
        Returns summary report with per-line classifications.
        """
        lines = text.split("\n")
        report = {
            "total_lines": len(lines),
            "total_tokens": 0,
            "false_spaces": [],
            "missing_spaces": [],
            "character_errors": [],
            "equations": [],
            "formulas": [],
            "normal": [],
        }

        for li, line in enumerate(lines):
            tokens_raw = line.split()
            token_dicts = [{"text": t, "confidence": 1.0} for t in tokens_raw]
            records = cls.classify_tokens(token_dicts, line_text=line, line_index=li)

            for rec in records:
                report["total_tokens"] += 1
                key = rec.status.lower() + "s" if rec.status != "NORMAL" else "normal"
                bucket = report.get(key, report["normal"])
                bucket.append(rec.to_dict())

        return report
