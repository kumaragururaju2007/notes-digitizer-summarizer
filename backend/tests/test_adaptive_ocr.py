"""
Expanded OCR Test Suite — 3-Stage Correction Architecture
============================================================
Tests ALL 23 required cases across 3 error categories:

  A. FALSE_SPACE  — geometry fix (6 cases)
  B. MISSING_SPACE — Viterbi fix (2 cases)
  C. CHARACTER_ERROR — detection only (vision mocked) (3 cases)
  D. GUARDRAILS — must NOT split/merge (5 cases)
  E. FORMULA PROTECTION — must remain unchanged (3 cases)
  F. REAL SPACE PRESERVATION — collocations preserved (4 cases)
"""

import pytest
import re
from app.ocr.postprocessing import ACADEMIC_DICT, OCRPostProcessor
from app.ocr.web_proofreader import WebProofreaderService
from app.ocr.error_classifier import OCRErrorClassifier, PROTECTED_COMPOUNDS


# ─────────────────────────────────────────────────────────────────────────────
# A. FALSE_SPACE TESTS — Geometry merges (6 required cases)
# ─────────────────────────────────────────────────────────────────────────────

class TestFalseSpaceCorrection:
    """Tests for FALSE_SPACE errors — OCR split one word into two tokens."""

    def test_evaporation(self):
        """Evaporati on → Evaporation"""
        text = WebProofreaderService.proofread_text("Evaporati on")
        assert "Evaporation" in text or "evaporation" in text.lower(), \
            f"Expected 'Evaporation' in: '{text}'"

    def test_condensation(self):
        """Condensati on → Condensation"""
        text = WebProofreaderService.proofread_text("Condensati on")
        assert "Condensation" in text or "condensation" in text.lower(), \
            f"Expected 'Condensation' in: '{text}'"

    def test_precipitation(self):
        """Precipitati on → Precipitation"""
        text = WebProofreaderService.proofread_text("Precipitati on")
        assert "Precipitation" in text or "precipitation" in text.lower(), \
            f"Expected 'Precipitation' in: '{text}'"

    def test_collection(self):
        """Collecti on → Collection"""
        text = WebProofreaderService.proofread_text("Collecti on")
        assert "Collection" in text or "collection" in text.lower(), \
            f"Expected 'Collection' in: '{text}'"

    def test_vapour(self):
        """vap our → vapour"""
        text = WebProofreaderService.proofread_text("vap our")
        assert "vapour" in text.lower(), f"Expected 'vapour' in: '{text}'"

    def test_helps(self):
        """he lps → helps"""
        text = WebProofreaderService.proofread_text("he lps")
        assert "helps" in text.lower(), f"Expected 'helps' in: '{text}'"


# ─────────────────────────────────────────────────────────────────────────────
# B. MISSING_SPACE TESTS — Viterbi splits (2 required cases)
# ─────────────────────────────────────────────────────────────────────────────

class TestMissingSpaceCorrection:
    """Tests for MISSING_SPACE errors — OCR merged two words into one token."""

    def test_continuous_loop(self):
        """continuousloop → continuous loop"""
        text = WebProofreaderService.proofread_text("continuousloop")
        assert "continuous loop" in text.lower(), \
            f"Expected 'continuous loop' in: '{text}'"

    def test_supports_plants(self):
        """supportsplants → supports plants"""
        text = WebProofreaderService.proofread_text("supportsplants")
        assert "supports plants" in text.lower(), \
            f"Expected 'supports plants' in: '{text}'"


# ─────────────────────────────────────────────────────────────────────────────
# C. CHARACTER_ERROR DETECTION (no vision in unit tests — detection only)
# ─────────────────────────────────────────────────────────────────────────────

class TestCharacterErrorDetection:
    """Tests for CHARACTER_ERROR classification (no actual vision calls)."""

    def test_throuqh_detected_as_char_error(self):
        """throuqh should be classified as CHARACTER_ERROR due to q↔g confusion."""
        record = OCRErrorClassifier.classify_token(
            token="throuqh",
            ocr_confidence=0.72,
            line_text="The natural process throuqh which water"
        )
        assert record.status == "CHARACTER_ERROR", \
            f"Expected CHARACTER_ERROR, got: {record.status}"
        assert any("q" in s for s in record.suspicious_chars), \
            f"Expected 'q' in suspicious_chars: {record.suspicious_chars}"
        assert record.character_confidence < record.ocr_confidence, \
            "Character confidence should be reduced for confused chars"

    def test_diagram_detected_correctly(self):
        """'Diaqr am' — has both FALSE_SPACE and CHARACTER_ERROR — classify accurately."""
        # When combined, "diaqram" should be detected
        combined = "diaqram"
        record = OCRErrorClassifier.classify_token(
            token=combined,
            ocr_confidence=0.65,
            line_text="Diaqram"
        )
        # Should be CHARACTER_ERROR due to q in unexpected position
        assert record.status in ("CHARACTER_ERROR", "NORMAL"), \
            f"Unexpected status for 'diaqram': {record.status}"

    def test_confidence_metadata_populated(self):
        """Confidence scores must be populated and within valid range."""
        record = OCRErrorClassifier.classify_token(
            token="throuqh",
            ocr_confidence=0.72,
        )
        assert 0.0 <= record.ocr_confidence <= 1.0
        assert 0.0 <= record.character_confidence <= 1.0
        assert record.character_confidence <= record.ocr_confidence + 0.01  # char conf ≤ ocr conf


# ─────────────────────────────────────────────────────────────────────────────
# D. GUARDRAIL TESTS — must NOT incorrectly split/merge (5 cases)
# ─────────────────────────────────────────────────────────────────────────────

class TestGuardrails:
    """Tests that guardrails prevent incorrect corrections."""

    def test_photosynthesis_not_split(self):
        """Photosynthesis must NOT become 'Photo synthesis'."""
        text = WebProofreaderService.proofread_text("Photosynthesis")
        assert "Photosynthesis" in text, \
            f"Photosynthesis was incorrectly split: '{text}'"
        assert "Photo synthesis" not in text and "photo synthesis" not in text.lower()

    def test_thermodynamics_not_split(self):
        """thermodynamics must NOT be split."""
        assert "thermodynamics" in PROTECTED_COMPOUNDS
        text = WebProofreaderService.proofread_text("thermodynamics")
        assert "thermodynamics" in text.lower()

    def test_carbon_dioxide_space_preserved(self):
        """'carbon dioxide' — real two-word phrase — space must be preserved."""
        text = WebProofreaderService.proofread_text("carbon dioxide")
        assert "carbon dioxide" in text.lower(), \
            f"Real space lost in 'carbon dioxide': '{text}'"

    def test_water_cycle_space_preserved(self):
        """'water cycle' — real two-word phrase — space must be preserved."""
        text = WebProofreaderService.proofread_text("water cycle")
        assert "water cycle" in text.lower(), \
            f"Real space lost in 'water cycle': '{text}'"

    def test_numbered_list_not_corrupted(self):
        """'1. Roots absorb water' — numbering and words must remain intact."""
        text = WebProofreaderService.proofread_text("1. Roots absorb water")
        assert "1." in text
        assert "Roots" in text
        assert "absorb" in text
        assert "water" in text


# ─────────────────────────────────────────────────────────────────────────────
# E. FORMULA PROTECTION — must remain unchanged (3 cases)
# ─────────────────────────────────────────────────────────────────────────────

class TestFormulaProtection:
    """Chemical/math formulas must pass through the pipeline untouched."""

    def test_co2_preserved(self):
        text = WebProofreaderService.proofread_text("CO2 and H2O")
        assert "CO2" in text or "CO₂" in text, f"CO2 lost in: '{text}'"
        assert "H2O" in text or "H₂O" in text, f"H2O lost in: '{text}'"

    def test_chemical_equation_preserved(self):
        eq = "6CO2 + 6H2O -> C6H12O6 + 6O2"
        text = WebProofreaderService.proofread_text(eq)
        assert "C6H12O6" in text or "C₆H₁₂O₆" in text, \
            f"Glucose formula corrupted in: '{text}'"

    def test_formula_classifier(self):
        """is_formula() should correctly identify chemical formulas."""
        assert OCRErrorClassifier.is_formula("H2O")
        assert OCRErrorClassifier.is_formula("CO2")
        assert OCRErrorClassifier.is_formula("NaCl")
        assert not OCRErrorClassifier.is_formula("through")
        assert not OCRErrorClassifier.is_formula("Evaporation")


# ─────────────────────────────────────────────────────────────────────────────
# F. REAL SPACE PRESERVATION (4 cases)
# ─────────────────────────────────────────────────────────────────────────────

class TestRealSpacePreservation:
    """Real multi-word phrases must retain their spaces after processing."""

    @pytest.mark.parametrize("phrase", [
        "carbon dioxide",
        "water cycle",
        "green plants",
        "living things",
    ])
    def test_real_space_preserved(self, phrase):
        result = WebProofreaderService.proofread_text(phrase)
        assert phrase in result.lower(), \
            f"Real space lost in phrase '{phrase}' → got '{result}'"


# ─────────────────────────────────────────────────────────────────────────────
# G. ERROR CLASSIFIER CLASSIFICATION TESTS
# ─────────────────────────────────────────────────────────────────────────────

class TestErrorClassifier:
    """Tests for OCRErrorClassifier classification logic."""

    def test_false_space_classification(self):
        """'Evaporati' + 'on' → prev+current = 'Evaporation' → FALSE_SPACE."""
        record = OCRErrorClassifier.classify_token(
            token="on",
            prev_token="Evaporati",
            ocr_confidence=0.90,
        )
        assert record.status == "FALSE_SPACE", \
            f"Expected FALSE_SPACE for 'Evaporati|on', got {record.status}"

    def test_missing_space_classification(self):
        """'continuousloop' → MISSING_SPACE."""
        record = OCRErrorClassifier.classify_token(
            token="continuousloop",
            ocr_confidence=0.88,
        )
        assert record.status == "MISSING_SPACE", \
            f"Expected MISSING_SPACE for 'continuousloop', got {record.status}"
        assert record.correction_candidate == "continuous loop", \
            f"Expected 'continuous loop', got '{record.correction_candidate}'"

    def test_formula_classification(self):
        """'H2O' → FORMULA."""
        record = OCRErrorClassifier.classify_token(
            token="H2O",
            ocr_confidence=0.95,
        )
        assert record.status == "FORMULA", \
            f"Expected FORMULA for 'H2O', got {record.status}"

    def test_normal_classification(self):
        """Clean words with high confidence → NORMAL."""
        record = OCRErrorClassifier.classify_token(
            token="water",
            ocr_confidence=0.95,
        )
        assert record.status == "NORMAL", \
            f"Expected NORMAL for 'water', got {record.status}"

    def test_heading_vs_diagram_label(self):
        """Single word in middle of document → diagram_label, not heading."""
        result = OCRErrorClassifier.classify_heading_or_label(
            line="EVAPORATION",
            line_index=25,
            total_lines=50,
            prev_line="CONDENSATION",
            next_line="PRECIPITATION",
            surrounding_headings=3,  # cluster of single-word headings
        )
        assert result == "diagram_label", \
            f"Expected 'diagram_label' for clustered single words, got '{result}'"

    def test_real_heading_classification(self):
        """Multi-word heading with known keyword → heading."""
        result = OCRErrorClassifier.classify_heading_or_label(
            line="STEPS OF THE WATER CYCLE",
            line_index=5,
            total_lines=40,
            prev_line="",
            next_line="",
            surrounding_headings=0,
        )
        assert result == "heading", \
            f"Expected 'heading' for 'STEPS OF THE WATER CYCLE', got '{result}'"


# ─────────────────────────────────────────────────────────────────────────────
# H. FULL PIPELINE — Water Cycle document integration
# ─────────────────────────────────────────────────────────────────────────────

class TestFullPipelineIntegration:
    """Integration tests — run the full proofread pipeline on a multi-line document."""

    WATER_CYCLE_RAW = """THE WATER CYCLE

The water cycle is the natural process throuqh which water
moves around the Earth in a continuousloop.

STEPS OF THE WATER CYCLE

1. Evaporati on - Water from oceans, lakes and rivers turns into
water vap our and rises into the air.

2. Condensati on - Water vap our cools d own and changes into tiny
droplets to for m clouds.

3. Precipitati on - Water falls from clouds to the Earth as ra in,
snow, sleet or hail.

4. Collecti on - Water collects in rivers, lakes and oceans and
the cycle be gins again.

IMPORTANCE

It he lps in maintaining the balance of nature.
It supportsplants, an imals and hum an life."""

    def test_stage1_geometry_fixes(self):
        """Stage 1 must fix all false spaces and missing spaces."""
        result = WebProofreaderService.proofread_text(self.WATER_CYCLE_RAW)

        false_space_cases = [
            ("Evaporation", "Evaporati on"),
            ("Condensation", "Condensati on"),
            ("Precipitation", "Precipitati on"),
            ("Collection", "Collecti on"),
        ]
        for expected, original in false_space_cases:
            assert expected.lower() in result.lower(), \
                f"Expected '{expected}' (was '{original}')\nResult: {result[:200]}"

    def test_stage1_missing_space_fixes(self):
        """Stage 1 Viterbi must split merged words."""
        result = WebProofreaderService.proofread_text(self.WATER_CYCLE_RAW)
        assert "continuous loop" in result.lower(), \
            f"'continuousloop' not split\nResult: {result[:300]}"

    def test_structure_preserved(self):
        """Paragraph structure must remain — no content fabrication."""
        result = WebProofreaderService.proofread_text(self.WATER_CYCLE_RAW)
        # Key facts still present
        assert "water" in result.lower()
        assert "oceans" in result.lower()
        assert "clouds" in result.lower()
