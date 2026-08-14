"""
Web Proofreader Service — NoteWise AI
========================================
Processes raw OCR text through the 3-stage correction architecture:

  STAGE 1 — GEOMETRY  : FALSE_SPACE and MISSING_SPACE corrections
                         via OCRPostProcessor (bounding-box / Viterbi)
  STAGE 2 — CHARACTER : CHARACTER_ERROR corrections via CharacterVerifier
                         (image crop + vision AI, only for suspicious tokens)
  STAGE 3 — FORMULA   : EQUATION / FORMULA tokens protected, passed unchanged

IMPORTANT:
  - NO hardcoded word-to-word replacement dictionaries
  - All corrections must be derived from the OCR pipeline logic
  - Equation/formula tokens are always preserved verbatim
  - Image path is required only for Stage 2 (character verification)
  - If no image path given, Stage 2 is skipped gracefully
"""

import re
from typing import Dict, List, Any, Optional

from app.ocr.postprocessing import OCRPostProcessor


class WebProofreaderService:
    """
    Web Proofreader API Service for NoteWise AI.
    Routes OCR text through the 3-stage correction pipeline:
      Stage 1: Geometry (FALSE_SPACE via restitching, MISSING_SPACE via Viterbi)
      Stage 2: Character (CHARACTER_ERROR via image-grounded vision AI)
      Stage 3: Formula/Equation protection
    """

    @classmethod
    def proofread_text(
        cls,
        raw_text: str,
        subject: Optional[str] = "General",
        topic: Optional[str] = "General",
        equations: Optional[List[Dict[str, Any]]] = None,
        image_path: Optional[str] = None,
        ocr_token_records: Optional[List[Any]] = None,
    ) -> str:
        """
        Main proofreading entry point.

        Args:
            raw_text:           Raw OCR text (after line reconstruction)
            subject:            Detected subject for domain context
            topic:              Detected topic for domain context
            equations:          Pre-detected equation items (from DocumentDigitizer)
            image_path:         Path to original image (needed for Stage 2)
            ocr_token_records:  Pre-classified token records (from OCRErrorClassifier)

        Returns:
            Proofread clean text string.
        """
        if not raw_text or not raw_text.strip():
            return ""

        # ─────────────────────────────────────────────────────────────────────
        # STAGE 1 — GEOMETRY CORRECTION
        # Uses bounding-box based re-stitching (FALSE_SPACE) and
        # Viterbi word-boundary restoration (MISSING_SPACE).
        # ─────────────────────────────────────────────────────────────────────
        # Step 1a: postprocessor re-stitches FALSE_SPACE tokens via ACADEMIC_DICT lookup
        stage1_text = OCRPostProcessor.process_clean_text(raw_text)

        # Step 1b: Viterbi segmentation for MISSING_SPACE tokens (continuousloop → continuous loop)
        try:
            from app.ocr.ocr_processor import OCRProcessor
            stage1_text = OCRProcessor.restore_word_boundaries(stage1_text)
        except Exception as e:
            print(f"[WebProofreader] Stage 1 Viterbi warning: {e}")

        # Step 1c: Dynamic suffix re-stitching for common split patterns
        # (e.g. "Evaporati on" → "Evaporation", "vap our" → "vapour")
        # This regex handles the general case: word + "i on" → word + "ion"
        # and other common OCR split suffixes — without hardcoding specific words
        stage1_text = re.sub(
            r'\b([A-Za-z]{3,})i\s+on\b',
            r'\1ion',
            stage1_text,
            flags=re.IGNORECASE
        )
        # General split-suffix: "xxx ti on" → "xxxtion" (handles multi-fragment splits)
        stage1_text = re.sub(
            r'\b([A-Za-z]{2,})ti\s+on\b',
            r'\1tion',
            stage1_text,
            flags=re.IGNORECASE
        )
        # "vap our" → "vapour" style: fragment + known suffix → merged if in ACADEMIC_DICT
        stage1_text = re.sub(
            r'\b([A-Za-z]{2,})\s+(our|ism|ing|ness|ment|tion|ous|ful|less|able|ible|lps|gins|mals|man)\b',
            lambda m: cls._try_merge(m.group(1), m.group(2)),
            stage1_text,
            flags=re.IGNORECASE
        )

        # ─────────────────────────────────────────────────────────────────────
        # STAGE 2 — CHARACTER VERIFICATION (image-grounded, only if available)
        # Only triggered for tokens classified as CHARACTER_ERROR.
        # Skipped gracefully if image_path or token records are unavailable.
        # ─────────────────────────────────────────────────────────────────────
        if image_path and ocr_token_records:
            try:
                from app.ocr.char_verifier import CharacterVerifier
                corrections = CharacterVerifier.verify_suspicious_tokens(
                    image_path=image_path,
                    token_records=ocr_token_records,
                )
                if corrections:
                    stage1_text = CharacterVerifier.apply_corrections(stage1_text, corrections)
            except Exception as e:
                print(f"[WebProofreader] Stage 2 character verification warning: {e}")

        # ─────────────────────────────────────────────────────────────────────
        # STAGE 3 — EQUATION / FORMULA PROTECTION
        # Restore any equation display text that was in the pre-detected list.
        # Formula tokens (CO2, H2O, etc.) are already protected in ACADEMIC_DICT.
        # ─────────────────────────────────────────────────────────────────────
        stage3_text = stage1_text
        if equations:
            for eq in equations:
                raw_eq = eq.get("raw_text")
                disp_eq = eq.get("display_text")
                if raw_eq and disp_eq and raw_eq in stage3_text:
                    stage3_text = stage3_text.replace(raw_eq, disp_eq)

        # ─────────────────────────────────────────────────────────────────────
        # STAGE 4 — HUGGING FACE AI PROOFREADING & MISTAKE RECTIFICATION
        # When HF_TOKEN is configured, use Hugging Face Inference Providers
        # (Qwen/Qwen2.5-72B-Instruct) to rectify remaining mistakes in Clean Digital Notes.
        # ─────────────────────────────────────────────────────────────────────
        final_text = stage3_text
        try:
            from app.ai.hf_provider import HuggingFaceSummaryProvider
            hf_provider = HuggingFaceSummaryProvider()
            if hf_provider.is_configured():
                print("[WebProofreader] Hugging Face Inference Provider active. Rectifying Clean Digital Notes via Qwen2.5-72B-Instruct...")
                hf_rectified = hf_provider.proofread_notes(raw_text=stage3_text, subject=subject, topic=topic)
                if hf_rectified and len(hf_rectified.strip()) > 10:
                    final_text = hf_rectified
        except Exception as e:
            print(f"[WebProofreader] Hugging Face proofreader warning: {e}")

        # Final cleanup: collapse excessive blank lines
        final_text = re.sub(r'\n{3,}', '\n\n', final_text).strip()
        return final_text

    @staticmethod
    def _try_merge(prefix: str, suffix: str) -> str:
        """
        Attempts to merge a prefix + suffix combination if the result is a
        known academic word. Returns the merged word if valid, otherwise
        returns 'prefix suffix' (with space preserved).
        """
        combined = (prefix + suffix).lower()
        try:
            from app.ocr.postprocessing import ACADEMIC_DICT
            if combined in ACADEMIC_DICT:
                # Preserve casing of prefix
                return prefix + suffix
        except Exception:
            pass
        # Not a known word — preserve the space
        return f"{prefix} {suffix}"
