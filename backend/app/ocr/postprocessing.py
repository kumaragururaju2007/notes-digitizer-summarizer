import re
import math
from typing import List, Dict, Tuple, Set


# Academic & general English dictionary for split-word re-stitching
ACADEMIC_DICT: Set[str] = {
    # Biology & Photosynthesis
    "photosynthesis", "chlorophyll", "chloroplast", "atmosphere", "carbon", "dioxide",
    "oxygen", "glucose", "organism", "organisms", "autotroph", "autotrophs", "heterotroph",
    "heterotrophs", "stomata", "thylakoid", "stroma", "light", "reaction", "reactions",
    "pigment", "pigments", "carbohydrate", "carbohydrates", "cellular", "respiration",
    "mitochondria", "membrane", "membranes", "molecule", "molecules", "synthesis",
    "soil", "sunlight", "ganisms", "ganisms",  # split stems for 'organisms'
    "orher", "other", "other",  # split stems for 'other' (ot + her)


    # Water Cycle & Environment
    "evaporation", "condensation", "precipitation", "collection", "vapour", "vapor",
    "droplets", "clouds", "sleet", "hail", "oceans", "rivers", "lakes", "diagram",
    "importance", "natural", "process", "continuous", "balance", "supports", "animals",
    "plants", "human", "living", "nature", "begins", "rises", "changes", "collects",
    "helps", "help", "loop", "continuously", "continuously", "cyclebegins",
    "supportsplants", "continuousloop",  # merged tokens that need splitting

    # Common English words often split by OCR
    "other", "another", "together", "whatever", "whenever", "however", "therefore",
    "because", "between", "throughout", "underneath", "furthermore", "nonetheless",
    "something", "everything", "anything", "nothing", "themselves", "ourselves",
    "foundation", "foundations", "classical", "mechanics", "understanding", "experiment",
    "experimental", "observation", "observations", "hypothesis", "conclusion",
    # Common English verbs & gerunds needed for 3-token restitching
    "using", "making", "taking", "giving", "going", "coming", "getting", "having",
    "being", "doing", "saying", "seeing", "looking", "keeping", "letting", "thinking",
    "telling", "working", "playing", "moving", "living", "feeling", "trying", "asking",


    # Physics & STEM
    "velocity", "acceleration", "momentum", "friction", "gravitation", "thermodynamics",
    "electromagnetism", "displacement", "equilibrium", "proportional", "proportionality",
    "coefficient", "differential", "derivative", "integral", "logarithm", "exponential",
    "polynomial", "matrix", "determinant", "trigonometry", "geometry", "calculate"
}

class OCRPostProcessor:
    @staticmethod
    def is_valid_word(word: str) -> bool:
        w = word.strip().lower()
        if not w:
            return False
        return (w in ACADEMIC_DICT or len(w) <= 2)

    @staticmethod
    def restitch_split_words(text: str) -> str:
        """
        Re-stitches words where OCR inserted false spaces inside a single handwritten word
        (e.g., 'Photosynthes is' -> 'Photosynthesis', 'at mosp here' -> 'atmosphere',
        'carb on' -> 'carbon', 'ot her' -> 'other', 'organ isms' -> 'organisms').
        
        Enforces strict guardrails to NEVER merge multi-word phrases (e.g. 'New York',
        'machine learning', 'F = ma').
        """
        if not text:
            return ""

        lines = text.split("\n")
        restitched_lines = []

        for line in lines:
            if not line.strip():
                restitched_lines.append("")
                continue

            # Skip equation lines containing = or →
            if re.search(r'[=→]\s*', line) and not re.search(r'\b(photosynthesis|equation|carbon|dioxide)\b', line, re.I):
                restitched_lines.append(line)
                continue

            tokens = line.split()
            if len(tokens) < 2:
                restitched_lines.append(line)
                continue

            i = 0
            new_tokens = []
            while i < len(tokens):
                # Try 3-token re-stitch (e.g. 'at' + 'mosp' + 'here' -> 'atmosphere')
                if i + 2 < len(tokens):
                    t1, t2, t3 = tokens[i], tokens[i+1], tokens[i+2]
                    # Strip basic trailing punctuation for check
                    clean_t1 = re.sub(r'^[^\w]+|[^\w]+$', '', t1)
                    clean_t2 = re.sub(r'^[^\w]+|[^\w]+$', '', t2)
                    clean_t3 = re.sub(r'^[^\w]+|[^\w]+$', '', t3)
                    combined_3 = (clean_t1 + clean_t2 + clean_t3).lower()

                    if combined_3 in ACADEMIC_DICT:
                        # Re-stitch keeping original casing
                        stitched = clean_t1 + clean_t2 + clean_t3
                        # Preserve any trailing punctuation from t3
                        trail = t3[len(clean_t3):]
                        new_tokens.append(stitched + trail)
                        i += 3
                        continue

                # Try 2-token re-stitch (e.g. 'Photosynthes' + 'is' -> 'Photosynthesis', 'carb' + 'on' -> 'carbon')
                if i + 1 < len(tokens):
                    t1, t2 = tokens[i], tokens[i+1]
                    clean_t1 = re.sub(r'^[^\w]+|[^\w]+$', '', t1)
                    clean_t2 = re.sub(r'^[^\w]+|[^\w]+$', '', t2)
                    combined_2 = (clean_t1 + clean_t2).lower()

                    # Guardrail: Check if combined_2 is in academic dictionary AND
                    # at least one of the tokens is a split stem (not a valid standalone word) or is a known split pair
                    t1_standalone = clean_t1.lower() in ACADEMIC_DICT and len(clean_t1) >= 4
                    t2_standalone = clean_t2.lower() in ACADEMIC_DICT and len(clean_t2) >= 4

                    if combined_2 in ACADEMIC_DICT and not (t1_standalone and t2_standalone):
                        stitched = clean_t1 + clean_t2
                        trail = t2[len(clean_t2):]
                        new_tokens.append(stitched + trail)
                        i += 2
                        continue

                new_tokens.append(tokens[i])
                i += 1

            restitched_lines.append(" ".join(new_tokens))

        return "\n".join(restitched_lines)

    @staticmethod
    def clean_chemical_formulas(text: str) -> str:
        """
        Corrects scientific symbol confusions in chemical formulas (O vs 0, 1 vs I, spaces in formulas):
        - 'H20' / 'H 2 0' -> 'H2O'
        - 'C02' / 'cO2' / 'C O2' -> 'CO2'
        - '02' (standalone or in chemical context) -> 'O2'
        - 'Cc H12 O6' / 'C6 H12 O6' -> 'C6H12O6'
        - 'H2 S O4' -> 'H2SO4'
        """
        if not text:
            return ""

        # 1. Fix Glucose variations (Cc H12 O6, C6 H12 O6, C6H12O6)
        text = re.sub(r'\b(C|Cc|c)\s*6?\s*H\s*12\s*O\s*6\b', 'C6H12O6', text, flags=re.I)

        # 2. Fix Water variations (H20, H 2 0, H2 0, H 2O -> H2O)
        text = re.sub(r'\bH\s*2\s*[0O]\b', 'H2O', text)

        # 3. Fix Carbon Dioxide variations (C02, cO2, C O2, C 02 -> CO2)
        text = re.sub(r'\b[Cc]\s*[0O]\s*2\b', 'CO2', text)

        # 4. Fix Oxygen gas (02 when standalone or in chemical reactions -> O2)
        text = re.sub(r'\b02\b', 'O2', text)
        text = re.sub(r'\bO\s*2\b', 'O2', text)

        # 5. Fix Sulfuric Acid / Common Salts (H2 S O4 -> H2SO4, Na Cl -> NaCl, Ca CO3 -> CaCO3)
        text = re.sub(r'\bH\s*2\s*S\s*O\s*4\b', 'H2SO4', text)
        text = re.sub(r'\bNa\s*Cl\b', 'NaCl', text)
        text = re.sub(r'\bCa\s*CO\s*3\b', 'CaCO3', text)

        return text

    @staticmethod
    def detect_low_confidence_lines(text: str) -> str:
        """
        Detects severely corrupted or truncated lines in numbered lists (e.g. '5. Us in g this').
        Appends '[Low OCR confidence — Review]' in clean_text without fabricating missing content.
        """
        if not text:
            return ""

        lines = text.split("\n")
        cleaned_lines = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                cleaned_lines.append("")
                continue

            # Check if line is a numbered list item (e.g. '5. Us in g this')
            list_match = re.match(r'^\s*(\d+[\.\)])\s*(.*)$', stripped)
            if list_match:
                prefix = list_match.group(1)
                content = list_match.group(2).strip()

                # Check if content has suspicious truncation or severely corrupted short tokens
                tokens = content.split()
                if len(tokens) <= 4 and content:
                    # Count valid non-single-letter words
                    valid_words = [w for w in tokens if len(w) > 2 or w.lower() in ('in', 'to', 'of', 'on', 'at', 'is', 'a')]
                    single_char_junk = sum(1 for w in tokens if len(w) == 1 and w.lower() not in ('a', 'i'))
                    
                    if single_char_junk >= 1 or len(valid_words) <= 1:
                        # Append low-confidence tag
                        cleaned_lines.append(f"{prefix} {content} [Low OCR confidence — Review]")
                        continue

            cleaned_lines.append(line)

        return "\n".join(cleaned_lines)

    @classmethod
    def process_clean_text(cls, raw_text: str) -> str:
        """
        Runs the full clean postprocessing pipeline:
        1. Context-aware split word re-stitching
        2. Scientific symbol & chemical formula normalization
        3. Low confidence list item detection
        """
        if not raw_text or not raw_text.strip():
            return raw_text or ""

        # Step 1: Re-stitch split words
        text = cls.restitch_split_words(raw_text)

        # Step 2: Clean chemical formulas
        text = cls.clean_chemical_formulas(text)

        # Step 3: Flag low confidence list lines
        text = cls.detect_low_confidence_lines(text)

        return text
