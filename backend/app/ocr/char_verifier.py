"""
Character Verifier — NoteWise AI
===================================
Image-grounded verification for suspicious OCR character errors.

Architecture:
  Suspicious token (e.g. "throuqh")
       ↓
  Crop original image around token's bounding box
       ↓
  Send crop to OpenRouter Vision AI with targeted prompt
       ↓
  Accept correction only if:
     - Vision response differs from original
     - Response is a plausible English word (Levenshtein distance ≤ 3)
     - Character-level confidence > ACCEPT_THRESHOLD
       ↓
  If uncertain → keep original, mark [REVIEW]

IMPORTANT:
  - This module is ONLY called for tokens classified as CHARACTER_ERROR
  - NOT called for FALSE_SPACE or MISSING_SPACE tokens (geometry handles those)
  - NOT called for EQUATION or FORMULA tokens
  - Caches results by bounding-box image hash to avoid redundant vision calls
  - Performance: typical document has ~5-30 suspicious tokens, not 10,000
"""

import os
import re
import hashlib
import tempfile
import math
from typing import Optional, Dict, Any, List, Tuple

import cv2
import numpy as np

# ──────────────────────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────────────────────
ACCEPT_THRESHOLD = 0.75   # minimum confidence to auto-accept a vision correction
REVIEW_THRESHOLD = 0.50   # below this → mark [REVIEW] for user decision
MAX_EDIT_DISTANCE = 3     # max Levenshtein distance from original to accept
BBOX_PADDING_RATIO = 0.30  # padding around bounding box crop (30%)

# In-memory cache: image_crop_hash → verified result
_verification_cache: Dict[str, Dict[str, Any]] = {}


# ──────────────────────────────────────────────────────────────────────────────
# Levenshtein Distance
# ──────────────────────────────────────────────────────────────────────────────

def levenshtein(s1: str, s2: str) -> int:
    """Compute Levenshtein edit distance between two strings."""
    s1, s2 = s1.lower(), s2.lower()
    if s1 == s2:
        return 0
    m, n = len(s1), len(s2)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[:]
        dp[0] = i
        for j in range(1, n + 1):
            cost = 0 if s1[i-1] == s2[j-1] else 1
            dp[j] = min(dp[j] + 1, dp[j-1] + 1, prev[j-1] + cost)
    return dp[n]


# ──────────────────────────────────────────────────────────────────────────────
# Image Cropping
# ──────────────────────────────────────────────────────────────────────────────

def crop_token_region(
    image_path: str,
    bounding_box: List[float],
    padding_ratio: float = BBOX_PADDING_RATIO,
) -> Optional[np.ndarray]:
    """
    Crops the region of an image around a token bounding box.

    Args:
        image_path:   Path to the original image
        bounding_box: [x_min, y_min, x_max, y_max] in pixels
        padding_ratio: Fractional padding around the bounding box

    Returns:
        Cropped numpy array, or None if crop failed.
    """
    if not os.path.exists(image_path):
        return None

    try:
        img = cv2.imread(image_path)
        if img is None:
            return None

        h, w = img.shape[:2]
        x_min, y_min, x_max, y_max = [float(v) for v in bounding_box]

        # Apply padding
        box_w = x_max - x_min
        box_h = y_max - y_min
        pad_x = box_w * padding_ratio
        pad_y = box_h * padding_ratio

        cx1 = max(0, int(x_min - pad_x))
        cy1 = max(0, int(y_min - pad_y))
        cx2 = min(w, int(x_max + pad_x))
        cy2 = min(h, int(y_max + pad_y))

        if cx2 <= cx1 or cy2 <= cy1:
            return None

        crop = img[cy1:cy2, cx1:cx2]
        return crop

    except Exception as e:
        print(f"[CharVerifier] Crop error: {e}")
        return None


def save_crop_temp(crop: np.ndarray) -> Optional[str]:
    """Save a crop array to a temporary PNG file. Returns file path."""
    try:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            path = tmp.name
        cv2.imwrite(path, crop)
        return path
    except Exception as e:
        print(f"[CharVerifier] Save crop error: {e}")
        return None


def hash_crop(crop: np.ndarray) -> str:
    """Compute a SHA-256 hash of a crop array for caching."""
    return hashlib.sha256(crop.tobytes()).hexdigest()


# ──────────────────────────────────────────────────────────────────────────────
# Vision Verification
# ──────────────────────────────────────────────────────────────────────────────

def _call_vision_api(crop_path: str, ocr_token: str) -> Tuple[Optional[str], float]:
    """
    Sends a cropped image to OpenRouterVisionProvider with a targeted prompt.

    Returns:
        (corrected_word, confidence)  or  (None, 0.0) on failure
    """
    try:
        from app.ai.openrouter_vision import OpenRouterVisionProvider
        provider = OpenRouterVisionProvider()
        if not provider.is_configured():
            return None, 0.0

        prompt = (
            f"This is a crop from a handwritten academic note. "
            f"The OCR system read the word as: '{ocr_token}'. "
            f"Look carefully at the actual handwriting in this image. "
            f"What is the correct word written here? "
            f"Reply with ONLY the corrected single word. "
            f"If you cannot read it clearly, reply exactly: [UNCLEAR]"
        )

        # Use transcribe_image if it accepts a custom prompt, else use base call
        if hasattr(provider, 'transcribe_image_with_prompt'):
            result = provider.transcribe_image_with_prompt(crop_path, prompt)
        else:
            result = provider.transcribe_image(crop_path)

        if not result or not result.strip():
            return None, 0.0

        # Clean the response — extract just the word
        result = result.strip().strip('"\'').strip()
        result = re.sub(r'\s+', ' ', result).strip()

        # If response contains multiple words, take only the first
        words = result.split()
        if len(words) == 1:
            corrected = words[0]
        elif len(words) <= 3 and words[0].lower() != "[unclear]":
            # Accept short multi-word if it looks like a single compound
            corrected = words[0]
        else:
            corrected = words[0] if words else None

        if not corrected:
            return None, 0.0

        # Estimate confidence based on edit distance
        edit_dist = levenshtein(ocr_token, corrected)
        if corrected.lower() == "[unclear]":
            return "[UNCLEAR]", 0.0
        elif edit_dist == 0:
            # Vision agrees with OCR → high confidence the OCR was correct
            return corrected, 0.95
        elif edit_dist <= 1:
            confidence = 0.90
        elif edit_dist <= 2:
            confidence = 0.80
        elif edit_dist <= MAX_EDIT_DISTANCE:
            confidence = 0.70
        else:
            # Too different — likely a hallucination
            return None, 0.0

        return corrected, confidence

    except Exception as e:
        print(f"[CharVerifier] Vision API error: {e}")
        return None, 0.0


# ──────────────────────────────────────────────────────────────────────────────
# Main CharacterVerifier
# ──────────────────────────────────────────────────────────────────────────────

class CharacterVerifier:
    """
    Image-grounded character error verifier.

    Workflow:
    1. Receives a list of CHARACTER_ERROR token records
    2. Crops each token from the original image
    3. Sends crop to vision AI with targeted prompt
    4. Accepts corrections meeting confidence threshold
    5. Marks uncertain tokens as [REVIEW]
    6. Caches results to avoid redundant vision calls
    """

    @staticmethod
    def verify_token(
        image_path: str,
        token_text: str,
        bounding_box: Optional[List[float]] = None,
        ocr_confidence: float = 1.0,
    ) -> Dict[str, Any]:
        """
        Verifies a single suspicious token using image crop + vision AI.

        Returns:
            {
                "original": str,
                "corrected": str | None,
                "status": "ACCEPTED" | "REVIEW" | "UNCLEAR" | "NO_CHANGE" | "SKIPPED",
                "confidence": float,
                "method": "vision" | "cached" | "geometry_only",
                "image_crop_path": str | None,
            }
        """
        result = {
            "original": token_text,
            "corrected": None,
            "status": "SKIPPED",
            "confidence": ocr_confidence,
            "method": "geometry_only",
            "image_crop_path": None,
        }

        # If no bounding box available, skip vision (cannot crop)
        if not bounding_box or len(bounding_box) < 4:
            result["status"] = "SKIPPED"
            result["corrected"] = token_text
            return result

        # Attempt image crop
        crop = crop_token_region(image_path, bounding_box)
        if crop is None:
            result["status"] = "SKIPPED"
            result["corrected"] = token_text
            return result

        # Check cache
        crop_hash = hash_crop(crop)
        if crop_hash in _verification_cache:
            cached = _verification_cache[crop_hash]
            cached["method"] = "cached"
            return cached

        # Save crop to temp file
        crop_path = save_crop_temp(crop)
        if not crop_path:
            result["status"] = "SKIPPED"
            result["corrected"] = token_text
            return result

        result["image_crop_path"] = crop_path

        try:
            # Call vision API
            corrected, confidence = _call_vision_api(crop_path, token_text)
            result["method"] = "vision"
            result["confidence"] = confidence

            if corrected == "[UNCLEAR]" or corrected is None:
                result["status"] = "UNCLEAR"
                result["corrected"] = f"{token_text} [REVIEW]"

            elif corrected.lower() == token_text.lower():
                # Vision agrees OCR was correct
                result["status"] = "NO_CHANGE"
                result["corrected"] = token_text

            elif confidence >= ACCEPT_THRESHOLD:
                # High confidence correction
                edit_dist = levenshtein(token_text, corrected)
                if edit_dist <= MAX_EDIT_DISTANCE:
                    result["status"] = "ACCEPTED"
                    # Preserve original casing style
                    if token_text[0].isupper() and corrected:
                        corrected = corrected[0].upper() + corrected[1:]
                    result["corrected"] = corrected
                else:
                    result["status"] = "REVIEW"
                    result["corrected"] = f"{token_text} [REVIEW]"

            elif confidence >= REVIEW_THRESHOLD:
                # Medium confidence — flag for user review
                result["status"] = "REVIEW"
                result["corrected"] = f"{token_text} [REVIEW]"

            else:
                # Low confidence — keep original, no change
                result["status"] = "NO_CHANGE"
                result["corrected"] = token_text

        finally:
            # Clean up temp file
            try:
                if crop_path and os.path.exists(crop_path):
                    os.unlink(crop_path)
            except Exception:
                pass

        # Cache and return
        _verification_cache[crop_hash] = result
        return result

    @classmethod
    def verify_suspicious_tokens(
        cls,
        image_path: str,
        token_records: List[Any],  # List of TokenRecord from error_classifier
        max_tokens: int = 50,     # safety limit — don't send 10k tokens to vision
    ) -> Dict[str, str]:
        """
        Batch-verifies a list of CHARACTER_ERROR token records.
        Only processes tokens with status == 'CHARACTER_ERROR'.
        Returns a mapping of {original_token → corrected_token}.
        """
        corrections: Dict[str, str] = {}
        processed = 0

        for record in token_records:
            # Only process character errors
            if getattr(record, "status", "") != "CHARACTER_ERROR":
                continue

            if processed >= max_tokens:
                print(f"[CharVerifier] Reached max token limit ({max_tokens}), stopping.")
                break

            token_text = record.text
            bbox = getattr(record, "bounding_box", [])
            conf = getattr(record, "ocr_confidence", 1.0)

            result = cls.verify_token(image_path, token_text, bbox, conf)
            corrected = result.get("corrected", token_text)

            if corrected and corrected != token_text:
                corrections[token_text] = corrected

            processed += 1
            print(
                f"[CharVerifier] '{token_text}' → '{corrected}' "
                f"(status={result['status']}, conf={result['confidence']:.2f}, "
                f"method={result['method']})"
            )

        return corrections

    @classmethod
    def apply_corrections(cls, text: str, corrections: Dict[str, str]) -> str:
        """
        Applies verified corrections to text, using whole-word replacement.
        Preserves all uncorrected text exactly.
        """
        if not corrections:
            return text

        for original, corrected in corrections.items():
            # Whole-word replacement, case-sensitive
            text = re.sub(
                r'\b' + re.escape(original) + r'\b',
                corrected,
                text
            )

        return text

    @staticmethod
    def clear_cache():
        """Clears the in-memory verification cache."""
        _verification_cache.clear()
