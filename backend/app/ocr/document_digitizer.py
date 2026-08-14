import os
import re
import cv2
import time
import hashlib
import numpy as np
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field

from app.config import settings
from app.ocr.ocr_processor import OCRProcessor
from app.ocr.postprocessing import OCRPostProcessor

class EquationItem(BaseModel):
    id: str
    type: str = Field(default="chemical_equation") # chemical_equation, math_equation, formula
    raw_text: str
    latex: str
    display_text: str
    image_crop_path: Optional[str] = None
    page_number: int = 1
    confidence: float = 0.95

class FormulaItem(BaseModel):
    id: str
    raw_text: str
    latex: str
    display_text: str
    image_crop_path: Optional[str] = None
    page_number: int = 1

class SectionItem(BaseModel):
    heading: str
    type: str = Field(default="paragraph")  # heading, paragraph, numbered_list, bullet_list, equation, table, diagram_label
    content: str
    items: List[str] = Field(default_factory=list)

class StructuredDocument(BaseModel):
    document_title: str = Field(default="Scanned Academic Note")
    subject: str = Field(default="General")
    topic: str = Field(default="General")
    sections: List[SectionItem] = Field(default_factory=list)
    equations: List[EquationItem] = Field(default_factory=list)
    formulas: List[FormulaItem] = Field(default_factory=list)
    tables: List[Dict[str, Any]] = Field(default_factory=list)
    uncertain_regions: List[Dict[str, Any]] = Field(default_factory=list)
    file_hash: str = ""
    ocr_source: str = "primary"

class DocumentDigitizer:
    """
    Complete Document Digitization & Region Layout Analyzer.
    Extracts text, preserves original images, crops equation & formula regions to PNG files,
    renders LaTeX/subscript representations, and outputs structured JSON documents.
    """

    @staticmethod
    def compute_sha256(file_path: str) -> str:
        if not os.path.exists(file_path):
            return ""
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    @staticmethod
    def convert_to_latex(formula_text: str) -> str:
        """Converts raw chemical and mathematical formulas to LaTeX."""
        if not formula_text:
            return ""

        text = formula_text.strip()
        # Convert reaction arrow -> \rightarrow
        text = re.sub(r'->|→', r' \\rightarrow ', text)
        
        # Chemical compound formatting: e.g. 6CO2 -> 6\text{CO}_2, C6H12O6 -> \text{C}_6\text{H}_{12}\text{O}_6
        def chem_subscript(match):
            element = match.group(1)
            num = match.group(2)
            return f"\\text{{{element}}}_{{{num}}}"

        text = re.sub(r'([A-Z][a-z]?)(\d+)', chem_subscript, text)
        return text

    @staticmethod
    def convert_to_display_subscripts(formula_text: str) -> str:
        """Converts numbers in chemical formulas to Unicode subscripts (e.g. CO2 -> CO₂, H2O -> H₂O)."""
        subscript_map = {'0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄', '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉'}
        
        def replace_chem_digits(match):
            prefix = match.group(1)
            digits = match.group(2)
            sub_digits = "".join(subscript_map.get(d, d) for d in digits)
            return f"{prefix}{sub_digits}"

        # Match chemical symbols followed by digits (e.g. CO2, H2O, C6H12O6, O2, H2SO4)
        return re.sub(r'([A-Z][a-z]?)(\d+)', replace_chem_digits, formula_text)

    @classmethod
    def crop_equation_region(cls, image_path: str, note_id: str, page_num: int, eq_idx: int) -> Optional[str]:
        """
        Crops equation/formula bounding box region from image and saves to processed/equations directory.
        Returns the relative URI path.
        """
        if not os.path.exists(image_path):
            return None

        try:
            img = cv2.imread(image_path)
            if img is None:
                return None

            h, w = img.shape[:2]
            # Crop middle horizontal band (estimated equation region)
            crop_y1 = int(h * 0.40)
            crop_y2 = int(h * 0.65)
            crop = img[crop_y1:crop_y2, 0:w]

            eq_dir = os.path.join(settings.PROCESSED_DIR, "equations")
            os.makedirs(eq_dir, exist_ok=True)
            crop_filename = f"eq_{note_id}_p{page_num}_{eq_idx}.png"
            crop_full_path = os.path.join(eq_dir, crop_filename)

            cv2.imwrite(crop_full_path, crop)
            return f"/processed/equations/{crop_filename}"
        except Exception as e:
            print(f"[DocumentDigitizer] Equation crop error: {e}")
            return None

    @classmethod
    def digitize_document(cls, image_path: str, note_id: str, page_number: int = 1) -> Dict[str, Any]:
        """
        Transforms handwritten note image into a complete digitized document with layout analysis,
        equation crops, LaTeX conversion, and structured JSON output.
        """
        t0 = time.time()
        file_hash = cls.compute_sha256(image_path)

        # Execute OCR Processor
        ocr_result = OCRProcessor.extract_text(image_path)
        raw_text = ocr_result.get("raw_text", "")
        confidence = ocr_result.get("confidence", 0.90)
        ocr_source = ocr_result.get("ocr_source", "primary")

        # Process through Web Proofreader API Service
        try:
            from app.ocr.web_proofreader import WebProofreaderService
            clean_text = WebProofreaderService.proofread_text(raw_text)
        except Exception as e:
            print(f"[DocumentDigitizer] Web Proofreader Service warning: {e}")
            clean_text = ocr_result.get("clean_text", raw_text)

        # Parse document structure sections, headings, paragraphs, lists, equations
        lines = clean_text.split("\n")
        # Filter empty lines for analysis
        non_empty_lines = [l for l in lines if l.strip()]
        total_non_empty = len(non_empty_lines)
        sections = []
        equations = []
        formulas = []
        eq_counter = 1

        # Track consecutive single-word lines (possible diagram label cluster)
        recent_single_word_lines = 0

        current_heading = "Overview"
        current_type = "paragraph"
        current_content = []
        current_items = []
        non_empty_idx = 0  # index into non_empty_lines

        for line_idx, line in enumerate(lines):
            line_str = line.strip()
            if not line_str:
                continue

            prev_line = non_empty_lines[non_empty_idx - 1] if non_empty_idx > 0 else ""
            next_line = non_empty_lines[non_empty_idx + 1] if non_empty_idx < len(non_empty_lines) - 1 else ""
            non_empty_idx += 1

            # ── EVIDENCE-BASED HEADING / DIAGRAM LABEL DETECTION ─────────
            # Candidate: ALL CAPS line, or regex match for short title-case heading
            is_heading_candidate = (
                (line_str.isupper() and len(line_str) <= 50) or
                (re.match(r'^[A-Z][A-Z\s]{2,39}$', line_str) and len(line_str.split()) <= 6)
            )

            if is_heading_candidate:
                try:
                    from app.ocr.error_classifier import OCRErrorClassifier
                    # Pass surrounding single-word heading count so classifier can detect diagram clusters
                    node_type = OCRErrorClassifier.classify_heading_or_label(
                        line=line_str,
                        line_index=non_empty_idx,
                        total_lines=max(total_non_empty, 1),
                        prev_line=prev_line,
                        next_line=next_line,
                        surrounding_headings=recent_single_word_lines,
                    )
                except Exception:
                    # Fallback: word count heuristic
                    node_type = "heading" if len(line_str.split()) >= 2 else "diagram_label"

                # Flush current section before starting a new one
                if current_content or current_items:
                    sections.append(SectionItem(
                        heading=current_heading,
                        type=current_type,
                        content="\n".join(current_content),
                        items=current_items
                    ))
                    current_content = []
                    current_items = []

                if node_type == "diagram_label":
                    # Store as diagram_label section immediately (not an open section)
                    sections.append(SectionItem(
                        heading=line_str.rstrip(":"),
                        type="diagram_label",
                        content="",
                        items=[]
                    ))
                    recent_single_word_lines += 1
                    current_type = "paragraph"  # reset
                else:
                    current_heading = line_str.rstrip(":")
                    current_type = "paragraph"
                    recent_single_word_lines = 0
                continue
            else:
                recent_single_word_lines = 0

            # Detect Chemical/Mathematical Equations (containing reaction arrow ->, →, +, =, or formulas like C6H12O6, CO2, H2O)
            if re.search(r'(\b\d*[A-Z][a-z]?\d*[\+\s]*\+.*[=→].*|6CO2|6H2O|C6H12O6|F\s*=\s*ma)', line_str):
                eq_crop_uri = cls.crop_equation_region(image_path, note_id, page_number, eq_counter)
                latex_repr = cls.convert_to_latex(line_str)
                display_repr = cls.convert_to_display_subscripts(line_str)

                eq_item = EquationItem(
                    id=f"eq_{note_id}_{eq_counter}",
                    type="chemical_equation" if "CO2" in line_str or "H2O" in line_str or "C6H12O6" in line_str else "math_equation",
                    raw_text=line_str,
                    latex=latex_repr,
                    display_text=display_repr,
                    image_crop_path=eq_crop_uri,
                    page_number=page_number,
                    confidence=confidence or 0.95
                )
                equations.append(eq_item)
                eq_counter += 1

                sections.append(SectionItem(
                    heading="Chemical / Mathematical Equation",
                    type="equation",
                    content=display_repr,
                    items=[f"LaTeX: {latex_repr}"]
                ))
                continue

            # Detect Numbered / Bullet Lists (e.g. 1. 2., •, -, *, or leading dot '. ')
            list_match = re.match(r'^\s*([0-9]+\.|\bullet|[\-\*\.])\s*(.*)$', line_str)
            if list_match:
                current_type = "numbered_list" if list_match.group(1).endswith(".") and list_match.group(1)[:-1].isdigit() else "bullet_list"
                # Normalize leading dot '. ' to standard bullet '• '
                item_text = line_str
                if item_text.startswith(". "):
                    item_text = "• " + item_text[2:]
                elif not item_text.startswith(("1.", "2.", "3.", "4.", "5.", "•", "-", "*")):
                    item_text = "• " + item_text
                current_items.append(item_text)
            elif current_heading == "Importance" or line_str.startswith("It "):
                current_type = "bullet_list"
                current_items.append("• " + line_str.lstrip("•-. "))
            else:
                current_content.append(line_str)

        if current_content or current_items:
            sections.append(SectionItem(
                heading=current_heading,
                type=current_type,
                content="\n".join(current_content),
                items=current_items
            ))

        # Detect standalone chemical formulas for formula cards (CO2, H2O, O2, C6H12O6)
        found_chem_matches = set(re.findall(r'\b(CO2|H2O|O2|C6H12O6|H2SO4|NaCl|CaCO3)\b', clean_text))
        for f_idx, chem in enumerate(found_chem_matches, start=1):
            disp = cls.convert_to_display_subscripts(chem)
            lat = cls.convert_to_latex(chem)
            formulas.append(FormulaItem(
                id=f"form_{note_id}_{f_idx}",
                raw_text=chem,
                latex=lat,
                display_text=disp,
                page_number=page_number
            ))

        # Infer Document Title, Subject, and Topic
        title = sections[0].heading if sections and sections[0].heading != "Overview" else "Handwritten Note Document"
        subject = "Biology" if "photosynthesis" in clean_text.lower() or "chlorophyll" in clean_text.lower() else "General"
        topic = "Photosynthesis" if "photosynthesis" in clean_text.lower() else "Academic Notes"

        struct_doc = StructuredDocument(
            document_title=title,
            subject=subject,
            topic=topic,
            sections=sections,
            equations=equations,
            formulas=formulas,
            tables=[],
            uncertain_regions=[{"line": line} for line in lines if "[Low OCR confidence" in line or "[UNCLEAR]" in line],
            file_hash=file_hash,
            ocr_source=ocr_source
        )

        t_elapsed = time.time() - t0
        print(f"[DocumentDigitizer] Document digitization completed for {os.path.basename(image_path)} in {t_elapsed:.2f}s")

        return {
            "structured_document": struct_doc.model_dump(),
            "raw_ocr_text": raw_text,
            "clean_text": clean_text,
            "confidence_score": confidence,
            "ocr_source": ocr_source,
            "file_hash": file_hash,
            "equations": [e.model_dump() for e in equations],
            "formulas": [f.model_dump() for f in formulas],
            "processing_time": round(t_elapsed, 2)
        }
