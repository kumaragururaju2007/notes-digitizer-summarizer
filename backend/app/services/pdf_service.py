import os
import shutil
import re
import time
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
try:
    import pypdfium2 as pdfium
except ImportError:
    pdfium = None

from app.config import settings
from app.ocr.preprocessing import ImagePreprocessor
from app.ocr.ocr_processor import OCRProcessor

class PDFService:
    @staticmethod
    def is_pdf_file(filename_or_bytes: Any) -> bool:
        """
        Validates if a file is a PDF based on extension or magic header bytes (%PDF-).
        """
        if isinstance(filename_or_bytes, (str, bytes)):
            if isinstance(filename_or_bytes, str):
                if filename_or_bytes.lower().endswith(".pdf"):
                    return True
                # Check header if it's a path that exists
                if os.path.exists(filename_or_bytes):
                    try:
                        with open(filename_or_bytes, "rb") as f:
                            header = f.read(5)
                            return header.startswith(b"%PDF-")
                    except Exception:
                        return False
            elif isinstance(filename_or_bytes, bytes):
                return filename_or_bytes.startswith(b"%PDF-")
        return False

    @staticmethod
    def parse_page_range(range_str: Optional[str], total_pages: int) -> List[int]:
        """
        Parses page selection strings such as 'all', '1-10', '1,3,5', '2-5,8'.
        Returns 1-indexed list of page numbers within [1, total_pages].
        """
        if not range_str or range_str.strip().lower() in ("all", "*", ""):
            return list(range(1, total_pages + 1))
        
        pages = set()
        parts = range_str.split(",")
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                try:
                    start_s, end_s = part.split("-", 1)
                    start = int(start_s.strip())
                    end = int(end_s.strip())
                    for p in range(start, end + 1):
                        if 1 <= p <= total_pages:
                            pages.add(p)
                except ValueError:
                    continue
            else:
                try:
                    p = int(part)
                    if 1 <= p <= total_pages:
                        pages.add(p)
                except ValueError:
                    continue
        
        sorted_pages = sorted(list(pages))
        return sorted_pages if sorted_pages else list(range(1, total_pages + 1))

    @staticmethod
    def process_pdf_file(
        pdf_path: str,
        note_id: str,
        start_page_index: int = 1,
        page_range_str: Optional[str] = "all"
    ) -> List[Dict[str, Any]]:
        """
        Processes a PDF document:
        - Safely opens and validates PDF structure
        - Extracts selectable text if available (TYPE A - Text PDF)
        - Otherwise renders high-res page image & executes OpenCV+OCR (TYPE B - Scanned PDF)
        - Generates rendered page preview images for OCR Review workspace
        - Returns page dictionaries with metadata, paths, text, confidence, and source type
        """
        t_start = time.time()
        if pdfium is None:
            raise ValueError("PDF engine (pypdfium2) is not installed.")
        try:
            doc = pdfium.PdfDocument(pdf_path)
        except Exception as e:
            raise ValueError(f"PDF is corrupted or cannot be opened: {str(e)}")

        total_pages = len(doc)
        if total_pages == 0:
            raise ValueError("PDF contains no readable content.")

        selected_page_indices = PDFService.parse_page_range(page_range_str, total_pages)
        
        # Intermediate structure to maintain page order
        page_tasks = []
        current_page_num = start_page_index

        for pdf_page_num in selected_page_indices:
            page = doc[pdf_page_num - 1]

            img_filename = f"{note_id}_p{current_page_num}_pdfpage{pdf_page_num}.png"
            orig_path = os.path.join(settings.UPLOAD_DIR, img_filename)
            proc_path = os.path.join(settings.PROCESSED_DIR, f"proc_{img_filename}")

            # Render page at high-resolution scale=2.0 (optimal for handwriting geometry)
            try:
                rendered_img = page.render(scale=2.0).to_pil()
                rendered_img.save(orig_path, format="PNG")
            except Exception as e:
                raise ValueError(f"Failed to render PDF page {pdf_page_num}: {str(e)}")

            # Check for embedded text
            extracted_text = ""
            try:
                textpage = page.get_textpage()
                extracted_text = textpage.get_text_range() or ""
            except Exception:
                extracted_text = ""

            clean_extracted_text = extracted_text.strip()
            is_text_pdf_page = len(clean_extracted_text) >= 30

            page_tasks.append({
                "current_page_num": current_page_num,
                "pdf_page_num": pdf_page_num,
                "img_filename": img_filename,
                "orig_path": orig_path,
                "proc_path": proc_path,
                "is_text_pdf": is_text_pdf_page,
                "clean_text": clean_extracted_text
            })
            current_page_num += 1

        doc.close()

        def _process_single_page_ocr(item: Dict[str, Any]) -> Dict[str, Any]:
            c_num = item["current_page_num"]
            p_idx = item["pdf_page_num"]
            orig_path = item["orig_path"]
            proc_path = item["proc_path"]
            img_filename = item["img_filename"]

            if item["is_text_pdf"]:
                shutil.copy(orig_path, proc_path)
                return {
                    "page_number": c_num,
                    "pdf_page_index": p_idx,
                    "original_image_path": f"/uploads/{img_filename}",
                    "processed_image_path": f"/processed/proc_{img_filename}",
                    "raw_text": item["clean_text"],
                    "clean_text": item["clean_text"],
                    "confidence_score": 1.0,
                    "source_type": "pdf_text",
                    "source_label": f"Text Extracted from PDF (Page {c_num})"
                }

            # Scanned PDF page -> preprocess & run OCR
            try:
                ImagePreprocessor.process_image(orig_path, proc_path, auto_enhance=True)
            except Exception:
                shutil.copy(orig_path, proc_path)

            ocr_res = OCRProcessor.extract_text(proc_path)
            return {
                "page_number": c_num,
                "pdf_page_index": p_idx,
                "original_image_path": f"/uploads/{img_filename}",
                "processed_image_path": f"/processed/proc_{img_filename}",
                "raw_text": ocr_res["raw_text"],
                "clean_text": ocr_res["raw_text"],
                "confidence_score": ocr_res["confidence"],
                "source_type": "pdf_scanned",
                "source_label": f"OCR from Scanned PDF (Page {c_num})"
            }

        # Bounded concurrency for multi-page scanned PDF OCR (2-4 workers)
        processed_pages_map = {}
        max_workers = min(4, max(1, len(page_tasks)))
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_idx = {executor.submit(_process_single_page_ocr, item): idx for idx, item in enumerate(page_tasks)}
            for future in as_completed(future_to_idx):
                idx = future_to_idx[future]
                processed_pages_map[idx] = future.result()

        # Preserve original page order
        processed_pages = [processed_pages_map[idx] for idx in range(len(page_tasks))]

        t_elapsed = time.time() - t_start
        print(f"[PERF] PDF document processing completed ({len(processed_pages)} pages): {t_elapsed:.2f}s")
        return processed_pages

    @staticmethod
    def inspect_and_process_pdf(
        pdf_path: str,
        note_id: str,
        start_page_index: int = 1,
        page_range_str: Optional[str] = "all"
    ) -> List[Dict[str, Any]]:
        """Alias for process_pdf_file."""
        return PDFService.process_pdf_file(
            pdf_path=pdf_path,
            note_id=note_id,
            start_page_index=start_page_index,
            page_range_str=page_range_str
        )
