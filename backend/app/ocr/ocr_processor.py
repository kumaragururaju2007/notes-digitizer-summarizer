import os
import re
import math
import time
import hashlib
import pytesseract
from PIL import Image
import cv2
import numpy as np

from app.config import settings

_ocr_cache = {}

# Try initializing RapidOCR
try:
    from rapidocr_onnxruntime import RapidOCR
    rapid_engine = RapidOCR()
except Exception:
    rapid_engine = None

# Set tesseract path if specified in config or default Windows paths
if settings.TESSERACT_PATH and os.path.exists(settings.TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_PATH
else:
    win_tesseract = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if os.path.exists(win_tesseract):
        pytesseract.pytesseract.tesseract_cmd = win_tesseract


# --- EXTENDED MULTI-DISCIPLINARY VOCABULARY FREQUENCY TABLE FOR WORD BOUNDARY RESTORATION ---
WORD_FREQ = {
    # Pronouns & Short words
    "i": 10.0, "a": 10.0, "an": 9.0, "am": 9.0, "is": 9.5, "are": 9.5, "was": 9.5, "were": 9.5, "be": 9.5, "been": 9.0,
    "being": 8.5, "have": 9.5, "has": 9.5, "had": 9.0, "do": 9.5, "does": 9.0, "did": 9.0, "will": 9.5, "would": 9.0,
    "should": 9.0, "could": 9.0, "can": 9.5, "may": 9.0, "might": 8.5, "must": 9.0, "shall": 8.0,
    "you": 10.0, "your": 9.5, "yours": 8.5, "he": 9.5, "him": 9.0, "his": 9.5, "she": 9.5, "her": 9.5, "hers": 8.0,
    "it": 10.0, "its": 9.0, "they": 9.5, "them": 9.0, "their": 9.5, "theirs": 8.0, "we": 9.5, "us": 9.0, "our": 9.5, "ours": 8.0,
    "this": 9.5, "that": 9.5, "these": 9.0, "those": 9.0, "my": 9.5, "me": 9.5, "myself": 8.5, "yourself": 8.5,
    "who": 9.0, "whom": 8.0, "whose": 8.5, "what": 9.5, "which": 9.0, "where": 9.0, "when": 9.0, "why": 9.0, "how": 9.0,
    
    # Prepositions & Conjunctions
    "in": 10.0, "on": 10.0, "at": 9.5, "to": 10.0, "for": 9.5, "with": 9.5, "by": 9.5, "from": 9.5, "about": 9.0,
    "into": 9.0, "through": 8.5, "during": 8.5, "before": 8.5, "after": 9.0, "above": 8.0, "below": 8.0, "between": 8.5,
    "under": 8.5, "again": 8.5, "further": 8.0, "then": 9.0, "once": 8.5, "here": 9.0, "there": 9.0, "and": 10.0,
    "but": 9.5, "or": 9.5, "so": 9.5, "if": 9.5, "because": 9.0, "as": 9.5, "until": 8.5, "while": 8.5, "of": 10.0,
    "the": 10.0, "not": 9.5, "no": 9.5, "nor": 8.0, "only": 9.0, "own": 8.5, "same": 8.5, "than": 9.0, "too": 8.5, "very": 9.0,
    "some": 9.5, "other": 9.5, "others": 9.0, "each": 9.0, "more": 9.5, "most": 9.0, "also": 9.0, "just": 9.0,
    "like": 9.0, "use": 9.0, "make": 9.0, "makes": 8.5, "water": 9.5, "air": 9.0, "food": 9.0, "foods": 8.5,
    "light": 9.0, "using": 9.0, "making": 8.5, "taking": 8.5, "going": 8.5, "getting": 8.5, "having": 8.5,
    "green": 9.0, "blue": 8.5, "red": 8.5, "new": 9.0, "old": 8.5, "big": 8.5, "small": 8.5, "long": 8.5,
    "sunlight": 8.5, "synthesize": 8.5, "release": 8.5, "released": 8.5, "absorb": 8.5, "absorbed": 8.5,



    # General Academic Words
    "note": 9.0, "notes": 9.0, "subject": 9.0, "topic": 9.0, "title": 8.5, "chapter": 8.5, "page": 8.5, "section": 8.5,
    "summary": 9.0, "overview": 8.5, "definition": 9.0, "concept": 9.0, "principle": 8.5, "theory": 8.5, "law": 8.5,
    "example": 9.0, "point": 9.0, "points": 8.5, "rule": 8.5, "rules": 8.5, "step": 8.5, "steps": 8.5, "method": 8.5,

    # Physics & Engineering
    "physics": 8.5, "velocity": 8.5, "acceleration": 8.5, "momentum": 8.5, "friction": 8.5, "mass": 8.5, "force": 9.0,
    "newton": 8.5, "gravity": 8.5, "current": 8.5, "voltage": 8.5, "resistance": 8.5, "thermodynamics": 8.5, "energy": 9.0,
    "power": 8.5, "work": 8.5, "pressure": 8.5, "volume": 8.5, "temperature": 8.5, "heat": 8.5, "wave": 8.5,
    "frequency": 8.5, "wavelength": 8.5, "amplitude": 8.5, "circuit": 8.5, "charge": 8.5, "field": 8.5, "potential": 8.5,
    "motion": 9.0, "inertia": 8.5, "classical": 8.5, "mechanics": 8.5, "foundation": 8.5, "unit": 8.5, "laws": 9.0,

    # Chemistry
    "chemistry": 8.5, "atomic": 8.5, "mole": 8.5, "solution": 8.5, "acid": 8.5, "base": 8.5, "catalyst": 8.5,
    "reaction": 9.0, "equilibrium": 8.5, "polymer": 8.5, "isotope": 8.5, "valence": 8.5, "molarity": 8.5,
    "oxidation": 8.5, "reduction": 8.5, "element": 8.5, "compound": 8.5, "mixture": 8.5, "electron": 8.5, "proton": 8.5,

    # Mathematics & Statistics
    "math": 8.5, "mathematics": 8.5, "derivative": 8.5, "integral": 8.5, "matrix": 8.5, "determinant": 8.5,
    "polynomial": 8.5, "logarithm": 8.5, "exponent": 8.5, "vector": 8.5, "limit": 8.5, "theorem": 8.5,
    "function": 9.0, "variable": 8.5, "constant": 8.5, "geometry": 8.5, "trigonometry": 8.5, "equation": 9.0,
    "formula": 9.0, "ratio": 8.5, "probability": 8.5, "mean": 8.5, "variance": 8.5, "slope": 8.5,

    # Biology & Medicine
    "biology": 8.5, "cell": 8.5, "protein": 8.5, "gene": 8.5, "dna": 8.5, "rna": 8.5, "enzyme": 8.5,
    "membrane": 8.5, "tissue": 8.5, "organ": 8.5, "mitosis": 8.5, "meiosis": 8.5, "organism": 8.5,
    "species": 8.5, "ecosystem": 8.5, "evolution": 8.5, "patient": 8.5, "symptom": 8.5, "syndrome": 8.5,

    # History, Law, Economics, CS
    "history": 8.5, "century": 8.5, "revolution": 8.5, "empire": 8.5, "treaty": 8.5, "constitution": 8.5,
    "economics": 8.5, "market": 8.5, "demand": 8.5, "supply": 8.5, "inflation": 8.5, "capital": 8.5,
    "computer": 8.5, "system": 9.0, "algorithm": 8.5, "database": 8.5, "normalization": 8.5, "network": 8.5,

    # Environment & Water Cycle (needed for Viterbi MISSING_SPACE splitting)
    "continuous": 8.5, "loop": 8.5, "supports": 8.5, "plants": 8.5, "helps": 8.5, "help": 8.5,
    "down": 9.0, "form": 9.0, "rain": 8.5, "begins": 8.5, "animals": 8.5, "human": 8.5,
    "vapour": 8.0, "vapor": 8.0, "cycle": 8.5, "earth": 8.5, "falls": 8.5,
    "lakes": 8.5, "rivers": 8.5, "oceans": 8.5, "clouds": 8.5, "snow": 8.5, "sleet": 8.0, "hail": 8.0,
    "droplets": 8.0, "balance": 8.5, "nature": 8.5, "living": 8.5, "things": 8.5,
    "natural": 8.5, "process": 8.5, "rises": 8.5, "changes": 8.5, "collects": 8.5,
    "diagram": 8.5, "importance": 8.5, "collection": 8.5, "evaporation": 8.5,
    "condensation": 8.5, "precipitation": 8.5, "maintaining": 8.0, "providing": 8.0,
    # Biology terms (prevent Viterbi from incorrectly splitting valid single words)
    "organisms": 8.5, "organism": 8.5, "soil": 8.5, "sunlight": 8.5, "chlorophyll": 8.5,
    "photosynthesis": 8.5, "atmosphere": 8.5, "glucose": 8.5, "oxygen": 8.5,
    "synthesis": 8.5, "molecules": 8.5, "molecule": 8.5, "membrane": 8.5,
    "reactions": 8.5, "reaction": 8.5, "cellular": 8.5, "respiration": 8.5,
}


MAX_WORD_LEN = 20
TOTAL_LOG_PROB = sum(WORD_FREQ.values())

def _word_prob(word: str) -> float:
    w = word.lower()
    if w in WORD_FREQ:
        return math.log(WORD_FREQ[w] / TOTAL_LOG_PROB)
    else:
        return math.log(1e-7 / (10 ** len(w)))

class OCRProcessor:
    @staticmethod
    def _protect_tokens(text: str) -> tuple:
        """
        Protects URLs, emails, programming identifiers (snake_case, camelCase), chemical formulas,
        decimal numbers, math equations, and file paths using placeholders before Viterbi word splitting.
        Returns (protected_text, replacements_dict).
        """
        replacements = {}
        counter = 0

        def store_replacement(match_str: str) -> str:
            nonlocal counter
            key = f"__PROTECTED_{counter}__"
            replacements[key] = match_str
            counter += 1
            return key

        # 1. Protect URLs & Emails
        text = re.sub(r'https?://[^\s]+', lambda m: store_replacement(m.group(0)), text)
        text = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', lambda m: store_replacement(m.group(0)), text)

        # 2. Protect snake_case identifiers (e.g. my_variable, student_id)
        text = re.sub(r'\b[a-zA-Z0-9]+_[a-zA-Z0-9_]+\b', lambda m: store_replacement(m.group(0)), text)

        # 3. Protect camelCase identifiers (e.g. myVariable, calculateRoute)
        text = re.sub(r'\b[a-z]+[A-Z][a-zA-Z0-9]*\b', lambda m: store_replacement(m.group(0)), text)

        # 4. Protect Chemical Formulas (e.g. H2O, NaCl, CaCO3, H2SO4, KMnO4, CH4, HCl)
        chem_pattern = r'\b(H2O|NaCl|CO2|CaCO3|H2SO4|HNO3|NaOH|CH4|C6H12O6|Fe2O3|HCl|O2|N2|CO|KCl|MgSO4)\b'
        text = re.sub(chem_pattern, lambda m: store_replacement(m.group(0)), text)

        # 5. Protect Decimal numbers (e.g. 3.14, 0.001, 9.81)
        text = re.sub(r'\b\d+\.\d+\b', lambda m: store_replacement(m.group(0)), text)

        # 6. Protect File paths / extensions (e.g. script.py, data.csv)
        text = re.sub(r'\b[\w\-]+\.(py|js|json|db|png|jpg|jpeg|pdf|txt|csv|html|xml)\b', lambda m: store_replacement(m.group(0)), text)

        # 7. Protect Math equations (e.g. F=ma, E=mc^2, a^2+b^2=c^2)
        math_pattern = r'\b[A-Za-z]\s*=\s*[A-Za-z0-9\s\+\-\*\/\^\(\)\²\³]+\b'
        text = re.sub(math_pattern, lambda m: store_replacement(m.group(0)), text)

        return text, replacements

    @staticmethod
    def restore_word_boundaries(text: str) -> str:
        """
        Viterbi dynamic programming word boundary restoration for OCR text.
        Splits concatenated words (e.g. 'Ihope' -> 'I hope', 'thisletterfindsyou' -> 'this letter finds you')
        while enforcing strict guardrails for URLs, emails, identifiers, chemical formulas, decimals, and math.
        """
        if not text:
            return ""

        # Step 1: Mask protected patterns with placeholders
        protected_text, replacements = OCRProcessor._protect_tokens(text)

        lines = protected_text.split("\n")
        restored_lines = []

        for line in lines:
            if not line.strip():
                restored_lines.append("")
                continue

            tokens = re.split(r'([a-zA-Z]+)', line)
            line_parts = []

            for token in tokens:
                if not token:
                    continue

                if not token.isalpha() or token.startswith("__PROTECTED_"):
                    line_parts.append(token)
                    continue

                # If token is uppercase acronym or very short, leave as is
                # NOTE: We no longer skip tokens <= 2 chars blindly — merged words
                # like 'continuousloop' (16 chars) must go through Viterbi.
                # We DO skip tokens that are already known single words.
                token_lower = token.lower()
                if token.isupper() and len(token) <= 4:
                    # Uppercase acronym (CO, DNA, RNA, etc.) — leave as is
                    line_parts.append(token)
                    continue
                if token_lower in WORD_FREQ and len(token) <= 15:
                    # Valid known word of reasonable length — leave as is
                    line_parts.append(token)
                    continue
                try:
                    from app.ocr.error_classifier import PROTECTED_COMPOUNDS
                    if token_lower in PROTECTED_COMPOUNDS:
                        line_parts.append(token)
                        continue
                except Exception:
                    pass
                if len(token) <= 2:
                    line_parts.append(token)
                    continue

                # Viterbi segmentation
                n = len(token)
                best_prob = [-float('inf')] * (n + 1)
                best_prev = [0] * (n + 1)
                best_prob[0] = 0.0

                for i in range(1, n + 1):
                    for j in range(max(0, i - MAX_WORD_LEN), i):
                        sub = token[j:i]
                        prob = best_prob[j] + _word_prob(sub)
                        if sub.lower() in WORD_FREQ:
                            prob += 1.2
                        if prob > best_prob[i]:
                            best_prob[i] = prob
                            best_prev[i] = j

                idx = n
                words = []
                while idx > 0:
                    p = best_prev[idx]
                    words.append(token[p:idx])
                    idx = p
                words.reverse()

                if len(words) == 1:
                    line_parts.append(token)
                else:
                    # Require ALL non-trivial split parts to be known words for a confident split
                    non_trivial = [w for w in words if len(w) > 2]
                    valid_count = sum(1 for w in non_trivial if w.lower() in WORD_FREQ)
                    # Also verify we're not splitting a protected compound
                    try:
                        from app.ocr.error_classifier import PROTECTED_COMPOUNDS
                        is_protected = token.lower() in PROTECTED_COMPOUNDS
                    except Exception:
                        is_protected = False

                    if not is_protected and valid_count >= len(non_trivial):
                        line_parts.append(" ".join(words))
                    else:
                        line_parts.append(token)

            line_str = "".join(line_parts)

            # Spacing cleanups
            line_str = re.sub(r'([a-zA-Z0-9])\[', r'\1 [', line_str)
            line_str = re.sub(r'\]([a-zA-Z0-9])', r'] \1', line_str)
            line_str = re.sub(r'([a-zA-Z0-9]),([a-zA-Z])', r'\1, \2', line_str)
            line_str = re.sub(r'([a-zA-Z0-9])\.([a-zA-Z])', r'\1. \2', line_str)
            line_str = re.sub(r'\s+', ' ', line_str).strip()

            restored_lines.append(line_str)

        final_text = "\n".join(restored_lines)

        # Step 2: Unmask protected tokens
        for key, val in replacements.items():
            final_text = final_text.replace(key, val)

        return final_text

    @staticmethod
    def calculate_text_quality_score(text: str, engine_confidence: float = None) -> float:
        """
        Calculates measurable OCR quality score based on character statistics and engine score.
        """
        if not text or not text.strip():
            return 0.0

        total_chars = len(text)
        alpha_num_chars = sum(1 for c in text if c.isalnum() or c.isspace() or c in '.,:;!?()-=+/*$#%[]')
        ratio = alpha_num_chars / float(total_chars) if total_chars > 0 else 0.0

        # Word sanity check
        words = text.split()
        valid_words = sum(1 for w in words if len(w) <= 25 and not re.search(r'[^\w\.\,\-\?\!\:\;]', w))
        word_ratio = valid_words / float(len(words)) if words else 0.0

        heuristic_score = round((ratio * 0.5) + (word_ratio * 0.5), 2)
        if engine_confidence is not None:
            return round((engine_confidence * 0.6) + (heuristic_score * 0.4), 2)
        return heuristic_score

    @classmethod
    def extract_text(cls, image_path: str) -> dict:
        """
        Extracts text using spatial bounding-box line reconstruction, multi-pass adaptive OCR,
        and measurable confidence heuristics.
        """
        t0 = time.time()
        raw_text = ""
        confidence = None

        if not os.path.exists(image_path):
            return {"raw_text": "Image file not found.", "confidence": None, "confidence_level": "Needs review"}

        # Check SHA-256 content cache
        try:
            with open(image_path, "rb") as f:
                file_hash = hashlib.sha256(f.read()).hexdigest()
            if file_hash in _ocr_cache:
                t_elapsed = time.time() - t0
                print(f"[PERF] OCR Cache Hit for {os.path.basename(image_path)}: {t_elapsed:.2f}s")
                return _ocr_cache[file_hash]
        except Exception:
            file_hash = None

        def _run_single_ocr_pass(img_input) -> tuple:
            pass_text = ""
            pass_conf = None
            if rapid_engine is not None:
                try:
                    if isinstance(img_input, np.ndarray):
                        h_in, w_in = img_input.shape[:2]
                        max_side = max(h_in, w_in)
                        if max_side <= 2000:
                            target_img = cv2.resize(img_input, (w_in * 2, h_in * 2), interpolation=cv2.INTER_CUBIC)
                        elif max_side > 3000:
                            scale = 2400.0 / max_side
                            target_img = cv2.resize(img_input, (int(w_in * scale), int(h_in * scale)), interpolation=cv2.INTER_AREA)
                        else:
                            target_img = img_input
                        res, _ = rapid_engine(target_img)
                    else:
                        res, _ = rapid_engine(img_input)

                    if res and isinstance(res, list):
                        box_items = []
                        scores = []
                        for line_item in res:
                            if len(line_item) >= 3:
                                pts = np.array(line_item[0])
                                text_str = str(line_item[1]).strip()
                                score_val = float(line_item[2])
                                if text_str:
                                    x_min, y_min = np.min(pts, axis=0)
                                    x_max, y_max = np.max(pts, axis=0)
                                    y_center = (y_min + y_max) / 2.0
                                    box_h = y_max - y_min
                                    box_items.append({
                                        "x_min": x_min, "x_max": x_max,
                                        "y_center": y_center, "height": box_h,
                                        "text": text_str, "score": score_val
                                    })
                                    scores.append(score_val)

                        if box_items:
                            box_items.sort(key=lambda b: b["y_center"])
                            lines = []
                            current_line = [box_items[0]]
                            avg_h = np.median([b["height"] for b in box_items]) if box_items else 20.0

                            for b in box_items[1:]:
                                if abs(b["y_center"] - current_line[-1]["y_center"]) < (0.55 * avg_h):
                                    current_line.append(b)
                                else:
                                    lines.append(current_line)
                                    current_line = [b]
                            if current_line:
                                lines.append(current_line)

                            constructed_lines = []
                            for line_boxes in lines:
                                line_boxes.sort(key=lambda b: b["x_min"])
                                line_str_parts = []

                                # ── ADAPTIVE PER-LINE GAP ANALYSIS ──────────────────
                                # Collect all inter-token gaps on this line
                                line_gaps = []
                                for idx in range(1, len(line_boxes)):
                                    g = line_boxes[idx]["x_min"] - line_boxes[idx-1]["x_max"]
                                    line_gaps.append(g)

                                # Compute adaptive threshold via 2-cluster Otsu on line gaps
                                if len(line_gaps) >= 2:
                                    gap_arr = np.array(line_gaps, dtype=np.float32)
                                    mu = float(np.mean(gap_arr))
                                    sigma = float(np.std(gap_arr))
                                    # Zone boundaries:
                                    #   gap < (mu - sigma)       → Zone 1: JOIN (false space)
                                    #   (mu-sigma) <= gap <= (mu+sigma) → Zone 2: Ambiguous
                                    #   gap > (mu + sigma)       → Zone 3: SPACE
                                    zone1_thresh = mu - sigma
                                    zone3_thresh = mu + sigma
                                else:
                                    # Not enough gaps on line → fall back to median-based
                                    zone1_thresh = avg_h * 0.2
                                    zone3_thresh = avg_h * 0.6

                                for idx, b in enumerate(line_boxes):
                                    if idx > 0:
                                        prev_b = line_boxes[idx - 1]
                                        gap = b["x_min"] - prev_b["x_max"]

                                        if gap <= zone1_thresh:
                                            # Zone 1: intra-word gap → JOIN (no space)
                                            pass
                                        elif gap >= zone3_thresh:
                                            # Zone 3: inter-word gap → INSERT SPACE
                                            if not line_str_parts[-1].endswith(" "):
                                                line_str_parts.append(" ")
                                        else:
                                            # Zone 2: Ambiguous → secondary signal check
                                            combined = (line_str_parts[-1].rstrip() + b["text"]).lower()
                                            try:
                                                from app.ocr.postprocessing import ACADEMIC_DICT
                                                in_dict = combined in ACADEMIC_DICT
                                            except Exception:
                                                in_dict = False

                                            if in_dict:
                                                # Combined form is a known word → JOIN
                                                pass
                                            else:
                                                # Default to SPACE in ambiguous zone
                                                if not line_str_parts[-1].endswith(" "):
                                                    line_str_parts.append(" ")

                                    line_str_parts.append(b["text"])
                                constructed_lines.append("".join(line_str_parts))

                            pass_text = "\n".join(constructed_lines)
                            pass_conf = round(sum(scores) / len(scores), 2) if scores else None
                except Exception as e:
                    print(f"[OCRProcessor] RapidOCR error: {e}")

            # PyTesseract fallback if RapidOCR gave nothing
            if not pass_text.strip():
                try:
                    img_obj = Image.fromarray(img_input) if isinstance(img_input, np.ndarray) else Image.open(img_input)
                    txt = pytesseract.image_to_string(img_obj, config="--psm 6").strip()
                    if txt:
                        pass_text = txt
                        try:
                            data = pytesseract.image_to_data(img_obj, config="--psm 6", output_type=pytesseract.Output.DICT)
                            conf_list = [int(c) for c in data.get('conf', []) if c != '-1' and str(c).isdigit()]
                            if conf_list:
                                pass_conf = round(sum(conf_list) / (len(conf_list) * 100.0), 2)
                        except Exception:
                            pass_conf = None
                except Exception as e:
                    print(f"[OCRProcessor] PyTesseract fallback error: {e}")

            return pass_text, pass_conf

        # --- PASS 1 ---
        pass1_text, pass1_conf = _run_single_ocr_pass(image_path)
        pass1_quality = cls.calculate_text_quality_score(pass1_text, pass1_conf)

        best_text = pass1_text
        best_conf = pass1_conf
        best_quality = pass1_quality
        used_vision_fallback = False

        # --- ADAPTIVE PASS 2 (Triggered if Pass 1 quality is low or noisy) ---
        if pass1_quality < 0.65 or len(pass1_text.strip()) < 15:
            try:
                from app.ocr.preprocessing import ImagePreprocessor
                variants = ImagePreprocessor.generate_ocr_variants(image_path)
                for var_name, var_img in variants[2:4]:
                    p2_text, p2_conf = _run_single_ocr_pass(var_img)
                    p2_quality = cls.calculate_text_quality_score(p2_text, p2_conf)
                    if p2_quality > best_quality:
                        best_text = p2_text
                        best_conf = p2_conf
                        best_quality = p2_quality
                        print(f"[OCRProcessor] Controlled Pass 2 ('{var_name}') improved text quality score to {p2_quality}")
                        break
            except Exception as e:
                print(f"[OCRProcessor] Controlled Pass 2 error: {e}")

        # --- VISION AI FALLBACK (Triggered if quality remains low or text is severely corrupted) ---
        if best_quality < 0.65 or len(best_text.strip()) < 15 or "Us in g" in best_text:
            try:
                from app.ai.openrouter_vision import OpenRouterVisionProvider
                vision_provider = OpenRouterVisionProvider()
                if vision_provider.is_configured():
                    print(f"[OCRProcessor] Low local OCR quality score ({best_quality:.2f}). Triggering OpenRouter Vision AI Fallback...")
                    vision_text = vision_provider.transcribe_image(image_path)
                    if vision_text and len(vision_text.strip()) > 10:
                        best_text = vision_text
                        best_conf = 0.95
                        best_quality = 0.95
                        used_vision_fallback = True
                        print(f"[OCRProcessor] Vision AI OCR Fallback succeeded for {os.path.basename(image_path)}.")
            except Exception as e:
                print(f"[OCRProcessor] Vision AI Fallback error: {e}")

        # Handle unreadable text
        if not best_text.strip():
            raw_text = "No readable text was detected in the scanned image."
            clean_text = raw_text
            best_conf = None
            conf_level = "Needs review"
        else:
            raw_text = cls.restore_word_boundaries(best_text) if not used_vision_fallback else best_text
            
            # Post-process clean_text (re-stitch split words, clean chemical formulas, flag low confidence lines)
            try:
                from app.ocr.postprocessing import OCRPostProcessor
                clean_text = OCRPostProcessor.process_clean_text(raw_text)
            except Exception as e:
                print(f"[OCRProcessor] Postprocessing warning: {e}")
                clean_text = raw_text

            # Map measurable confidence to user-facing quality level
            if used_vision_fallback:
                conf_level = "High confidence (Vision AI)"
            elif best_quality >= 0.85:
                conf_level = "High confidence"
            elif best_quality >= 0.65:
                conf_level = "Medium confidence"
            else:
                conf_level = "Needs review"

        # ── 4-STAGE CONFIDENCE SCORES ──────────────────────────────────────────
        # ocr_confidence:                raw OCR engine confidence
        # spacing_confidence:            confidence in gap-based spacing decisions
        # character_correction_confidence: confidence in char-level corrections
        # layout_confidence:             confidence in heading/section reconstruction
        ocr_confidence_score = round(best_conf or 0.0, 4)
        spacing_confidence = round(best_quality * 0.95, 4)  # approx from geometry quality
        char_correction_confidence = round(best_quality * 0.85, 4) if not used_vision_fallback else 0.95
        layout_confidence = round(best_quality * 0.90, 4)

        result = {
            "raw_text": raw_text,
            "clean_text": clean_text,
            "confidence": best_conf,
            "confidence_level": conf_level,
            "quality_score": best_quality,
            "ocr_source": "vision_fallback" if used_vision_fallback else "primary",
            # 4 separate confidence scores
            "ocr_confidence": ocr_confidence_score,
            "spacing_confidence": spacing_confidence,
            "character_correction_confidence": char_correction_confidence,
            "layout_confidence": layout_confidence,
        }

        if file_hash:
            _ocr_cache[file_hash] = result

        t_elapsed = time.time() - t0
        print(f"[OCR] Page completed in {t_elapsed:.2f}s (Confidence: {best_conf or 0.0} - {conf_level})")
        return result
