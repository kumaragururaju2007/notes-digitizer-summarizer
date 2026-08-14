import os
import shutil
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import Note, NotePage, Summary, Flashcard, Question
from app.schemas.schemas import NoteSchema, NotePageSchema, NoteUpdateSchema
from app.config import settings
from app.ocr.preprocessing import ImagePreprocessor
from app.ocr.ocr_processor import OCRProcessor
from app.ai.llm_provider import LLMAIProvider

from app.services.pdf_service import PDFService

router = APIRouter(prefix="/notes", tags=["Notes"])
ai_provider = LLMAIProvider()

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024 # 50 MB

@router.get("", response_model=List[NoteSchema])
def get_all_notes(subject: Optional[str] = None, favorite_only: bool = False, db: Session = Depends(get_db)):
    query = db.query(Note)
    if subject and subject != "All Subjects":
        query = query.filter(Note.subject.ilike(f"%{subject}%"))
    if favorite_only:
        query = query.filter(Note.is_favorite == True)
    return query.order_by(Note.created_at.desc()).all()

@router.get("/subjects", response_model=List[str])
def get_distinct_subjects(db: Session = Depends(get_db)):
    """Returns dynamic list of distinct subjects present in uploaded notes."""
    subjects = db.query(Note.subject).distinct().all()
    cleaned_subjects = sorted(list({s[0] for s in subjects if s[0]}))
    return cleaned_subjects if cleaned_subjects else []

@router.get("/history")
def get_processing_history(db: Session = Depends(get_db)):
    """Returns 100% REAL processing sessions from actual uploaded Note records in DB."""
    notes = db.query(Note).order_by(Note.created_at.desc()).all()
    history_items = []
    for note in notes:
        date_str = note.created_at.strftime("%b %d, %Y %I:%M %p") if (hasattr(note, "created_at") and note.created_at) else "Recently"
        history_items.append({
            "id": note.id,
            "title": note.title or "Untitled Document",
            "subject": note.subject or "Subject not identified",
            "pages": note.page_count or 1,
            "date": date_str,
            "created_at": note.created_at.isoformat() if (hasattr(note, "created_at") and note.created_at) else None,
            "status": "Completed" if (note.status or "").lower() in ("completed", "processed") else "Processing"
        })
    return {"items": history_items}

@router.get("/{note_id}", response_model=NoteSchema)
def get_note_by_id(note_id: str, db: Session = Depends(get_db)):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return note

@router.post("/upload", response_model=NoteSchema)
async def upload_multi_page_note(
    title: Optional[str] = Form(None),
    subject: Optional[str] = Form(None),
    topic: Optional[str] = Form(None),
    process_as_one_topic: bool = Form(True),
    page_range: Optional[str] = Form("all"),
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    import time
    from concurrent.futures import ThreadPoolExecutor, as_completed

    t0_start = time.time()

    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")

    # Validate file formats & sizes
    for f in files:
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Unsupported file type '{ext}'. Allowed types: JPG, PNG, WEBP, PDF.")
        
        # Check size
        f.file.seek(0, os.SEEK_END)
        size = f.file.tell()
        f.file.seek(0)
        if size > MAX_FILE_SIZE_BYTES:
            raise HTTPException(status_code=400, detail=f"File '{f.filename}' exceeds the allowed limit of 50 MB.")

    import hashlib

    primary_filename = files[0].filename if files else "Uploaded Document"

    # Compute SHA-256 hash of all uploaded files combined
    hasher = hashlib.sha256()
    for f in files:
        f.file.seek(0)
        file_bytes = f.file.read()
        hasher.update(file_bytes)
        f.file.seek(0)
    combined_hash = hasher.hexdigest()

    # Check if this exact photocopy / image content was already scanned
    existing_note = db.query(Note).filter(
        Note.file_hash == combined_hash,
        Note.status == "completed"
    ).order_by(Note.created_at.desc()).first()

    if existing_note:
        resolved_subject = subject if subject and subject not in ("Auto-Detect", "General", "") else existing_note.subject
        resolved_topic = topic if topic and topic not in ("Auto-Detect", "Uncategorized", "") else existing_note.topic
        resolved_title = title if title and title not in ("Uploaded Notes", "Handwritten Notes", "") else existing_note.title

        # Fast path: reuse existing note OCR, clean text, subject, topic, summary, and flashcards (0 AI tokens used)
        note = Note(
            title=resolved_title,
            subject=resolved_subject,
            topic=resolved_topic,
            original_filename=primary_filename,
            page_count=existing_note.page_count or len(files),
            status="completed",
            source_type=existing_note.source_type,
            original_ocr_text=existing_note.original_ocr_text,
            clean_text=existing_note.clean_text,
            is_favorite=False,
            subject_confidence=existing_note.subject_confidence,
            file_hash=combined_hash,
            document_structure_json=existing_note.document_structure_json,
            equations_json=existing_note.equations_json,
            formulas_json=existing_note.formulas_json,
            tables_json=existing_note.tables_json,
            ocr_source=existing_note.ocr_source
        )
        db.add(note)
        db.commit()
        db.refresh(note)

        # Save files to disk and link page records
        for p_idx, file_obj in enumerate(files, start=1):
            filename = f"{note.id}_p{p_idx}_{file_obj.filename}"
            orig_path = os.path.join(settings.UPLOAD_DIR, filename)
            proc_path = os.path.join(settings.PROCESSED_DIR, f"proc_{filename}")
            with open(orig_path, "wb") as buffer:
                file_obj.file.seek(0)
                shutil.copyfileobj(file_obj.file, buffer)
            shutil.copy(orig_path, proc_path)

            orig_page = existing_note.pages[p_idx - 1] if p_idx <= len(existing_note.pages) else (existing_note.pages[0] if existing_note.pages else None)
            
            db_page = NotePage(
                note_id=note.id,
                page_number=p_idx,
                original_image_path=f"/uploads/{filename}",
                processed_image_path=f"/processed/proc_{filename}",
                raw_ocr_text=orig_page.raw_ocr_text if orig_page else existing_note.original_ocr_text,
                clean_text=orig_page.clean_text if orig_page else existing_note.clean_text,
                confidence_score=orig_page.confidence_score if orig_page else 1.0,
                source_type="image",
                status="processed",
                file_hash=combined_hash,
                document_structure_json=orig_page.document_structure_json if orig_page else existing_note.document_structure_json,
                equations_json=orig_page.equations_json if orig_page else existing_note.equations_json,
                formulas_json=orig_page.formulas_json if orig_page else existing_note.formulas_json,
                ocr_source=orig_page.ocr_source if orig_page else "cached"
            )
            db.add(db_page)

        # Copy existing Summary if present
        cached_sum = db.query(Summary).filter(Summary.note_id == existing_note.id).first()
        if cached_sum:
            new_sum = Summary(
                note_id=note.id,
                quick_summary=cached_sum.quick_summary,
                detailed_summary=cached_sum.detailed_summary,
                key_points_json=cached_sum.key_points_json,
                concepts_json=cached_sum.concepts_json,
                keywords_json=cached_sum.keywords_json
            )
            db.add(new_sum)

        # Copy existing Flashcards if present
        if existing_note.flashcards:
            for card in existing_note.flashcards:
                new_card = Flashcard(
                    note_id=note.id,
                    topic=card.topic,
                    question=card.question,
                    answer=card.answer,
                    difficulty=card.difficulty
                )
                db.add(new_card)

        # Copy existing Quiz Questions if present
        existing_questions = db.query(Question).filter(Question.note_id == existing_note.id).all()
        if existing_questions:
            for q in existing_questions:
                new_q = Question(
                    note_id=note.id,
                    scan_id=note.id,
                    subject=q.subject,
                    topic=q.topic,
                    question_text=q.question_text,
                    options_json=q.options_json,
                    correct_answer=q.correct_answer,
                    explanation=q.explanation,
                    question_type=q.question_type,
                    difficulty=q.difficulty
                )
                db.add(new_q)

        total_duration = round(time.time() - t0_start, 2)
        note.perf_metrics = {
            "cached": True,
            "tokens_saved": True,
            "total_time": total_duration,
            "pages": note.page_count,
            "validation_time": 0.01,
            "ocr_processing_time": 0.0,
            "ai_processing_time": 0.0,
            "database_time": 0.01
        }
        db.commit()
        db.refresh(note)
        print(f"[CACHE HIT] Duplicate photocopy detected ({note.page_count} pages). Reused cached digital notes, summary, flashcards, and questions in {total_duration}s with 0 AI tokens spent.")
        return note

    # Create initial Note record
    note = Note(
        title=title or "Uploaded Notes",
        subject=subject or "Auto-Detect",
        topic=topic or "Auto-Detect",
        original_filename=primary_filename,
        page_count=0,
        status="processing",
        file_hash=combined_hash
    )
    db.add(note)
    db.commit()
    db.refresh(note)

    t_validation = time.time() - t0_start
    t_ocr_start = time.time()

    raw_texts = []
    page_counter = 1
    detected_source_types = set()
    db_pages_to_add = []

    # Separate image files from PDF files
    image_files = []
    pdf_files = []
    for f in files:
        ext = os.path.splitext(f.filename)[1].lower()
        if ext == ".pdf":
            pdf_files.append(f)
        else:
            image_files.append(f)

    # Process PDFs
    for file in pdf_files:
        detected_source_types.add("pdf")
        temp_pdf_filename = f"{note.id}_temp_{file.filename}"
        temp_pdf_path = os.path.join(settings.UPLOAD_DIR, temp_pdf_filename)

        with open(temp_pdf_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        try:
            pdf_pages = PDFService.process_pdf_file(
                pdf_path=temp_pdf_path,
                note_id=note.id,
                start_page_index=page_counter,
                page_range_str=page_range
            )
        except ValueError as ve:
            db.delete(note)
            db.commit()
            if os.path.exists(temp_pdf_path):
                os.remove(temp_pdf_path)
            raise HTTPException(status_code=400, detail=str(ve))
        except Exception as e:
            db.delete(note)
            db.commit()
            if os.path.exists(temp_pdf_path):
                os.remove(temp_pdf_path)
            raise HTTPException(status_code=500, detail=f"PDF processing error: {str(e)}")

        for p_info in pdf_pages:
            raw_texts.append(f"--- {p_info['source_label']} ---\n{p_info['raw_text']}")
            db_page = NotePage(
                note_id=note.id,
                page_number=p_info["page_number"],
                original_image_path=p_info["original_image_path"],
                processed_image_path=p_info["processed_image_path"],
                raw_ocr_text=p_info["raw_text"],
                clean_text=p_info["clean_text"],
                confidence_score=p_info["confidence_score"],
                source_type=p_info["source_type"],
                status="processed"
            )
            db_pages_to_add.append(db_page)
            page_counter += 1

        if os.path.exists(temp_pdf_path):
            try:
                os.remove(temp_pdf_path)
            except Exception:
                pass

    # Process Image Files in parallel
    if image_files:
        detected_source_types.add("image")
        
        def _process_image_file(item_tuple):
            p_num, file_obj = item_tuple
            filename = f"{note.id}_p{p_num}_{file_obj.filename}"
            orig_path = os.path.join(settings.UPLOAD_DIR, filename)
            proc_path = os.path.join(settings.PROCESSED_DIR, f"proc_{filename}")

            with open(orig_path, "wb") as buffer:
                file_obj.file.seek(0)
                shutil.copyfileobj(file_obj.file, buffer)

            try:
                ImagePreprocessor.process_image(orig_path, proc_path, auto_enhance=True)
            except Exception:
                shutil.copy(orig_path, proc_path)

            try:
                from app.ocr.document_digitizer import DocumentDigitizer
                dig_res = DocumentDigitizer.digitize_document(proc_path, note.id, p_num)
            except Exception as e:
                print(f"[notes.py] DocumentDigitizer warning: {e}")
                ocr_res = OCRProcessor.extract_text(proc_path)
                dig_res = {
                    "structured_document": {},
                    "raw_ocr_text": ocr_res["raw_text"],
                    "clean_text": ocr_res.get("clean_text", ocr_res["raw_text"]),
                    "confidence_score": ocr_res["confidence"],
                    "ocr_source": ocr_res.get("ocr_source", "primary"),
                    "file_hash": "",
                    "equations": [],
                    "formulas": []
                }
            return p_num, filename, dig_res

        image_items = list(enumerate(image_files, start=page_counter))
        max_workers = min(4, max(1, len(image_items)))

        img_results_map = {}
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_map = {executor.submit(_process_image_file, item): item[0] for item in image_items}
            for future in as_completed(future_map):
                p_num = future_map[future]
                img_results_map[p_num] = future.result()

        all_equations = []
        all_formulas = []
        all_structures = []

        # Re-assemble images in order
        for p_num in sorted(img_results_map.keys()):
            _, filename, dig_res = img_results_map[p_num]
            raw_text = dig_res["raw_ocr_text"]
            clean_text_page = dig_res["clean_text"]
            raw_texts.append(f"--- OCR from Scanned Image (Page {p_num}) ---\n{raw_text}")

            if dig_res.get("equations"):
                all_equations.extend(dig_res["equations"])
            if dig_res.get("formulas"):
                all_formulas.extend(dig_res["formulas"])
            if dig_res.get("structured_document"):
                all_structures.append(dig_res["structured_document"])

            db_page = NotePage(
                note_id=note.id,
                page_number=p_num,
                original_image_path=f"/uploads/{filename}",
                processed_image_path=f"/processed/proc_{filename}",
                raw_ocr_text=raw_text,
                clean_text=clean_text_page,
                confidence_score=dig_res["confidence_score"],
                source_type="image",
                status="processed",
                file_hash=dig_res.get("file_hash"),
                document_structure_json=dig_res.get("structured_document"),
                equations_json=dig_res.get("equations"),
                formulas_json=dig_res.get("formulas"),
                ocr_source=dig_res.get("ocr_source", "primary")
            )
            db_pages_to_add.append(db_page)
            page_counter += 1

        note.equations_json = all_equations
        note.formulas_json = all_formulas
        note.document_structure_json = all_structures[0] if all_structures else {}
        note.ocr_source = all_structures[0].get("ocr_source", "primary") if all_structures else "primary"

    t_ocr_duration = time.time() - t_ocr_start

    # Batch add all NotePage records
    for db_page in db_pages_to_add:
        db.add(db_page)

    # Determine overall document source_type
    if "pdf" in detected_source_types and "image" in detected_source_types:
        note.source_type = "mixed"
    elif "pdf" in detected_source_types:
        note.source_type = "pdf"
    else:
        note.source_type = "image"

    note.page_count = page_counter - 1
    full_raw_ocr = "\n\n".join(raw_texts)
    note.original_ocr_text = full_raw_ocr

    # Automatic Subject & Topic Detection (Use first 2000 characters for fast compact AI detection)
    t_ai_start = time.time()
    sample_text_for_detection = full_raw_ocr[:2000] if len(full_raw_ocr) > 2000 else full_raw_ocr
    detection = ai_provider.detect_subject_and_topic(sample_text_for_detection)

    if not subject or subject in ("Auto-Detect", "General", ""):
        note.subject = detection.get("subject", "Subject could not be confidently identified.")
        note.subject_confidence = detection.get("subject_confidence", "high" if detection.get("is_confident") else "low")
    else:
        note.subject = subject
        note.subject_confidence = "high"

    if not topic or topic in ("Auto-Detect", "Uncategorized", ""):
        note.topic = detection.get("topic", "Core Principles")
    else:
        note.topic = topic

    if not title or title in ("Uploaded Notes", "Handwritten Notes", ""):
        note.title = f"{note.subject}: {note.topic}" if note.subject != "Subject could not be confidently identified." else f"Document Notes ({note.topic})"

    # Clean Notes text formatting
    clean_digital = ai_provider.clean_notes(full_raw_ocr)
    note.clean_text = clean_digital
    note.status = "completed"

    t_ai_duration = time.time() - t_ai_start

    # Batch DB commit
    t_db_start = time.time()
    db.commit()
    db.refresh(note)
    t_db_duration = time.time() - t_db_start

    total_duration = round(time.time() - t0_start, 2)

    perf_metrics = {
        "total_time": total_duration,
        "pages": note.page_count,
        "validation_time": round(t_validation, 2),
        "ocr_processing_time": round(t_ocr_duration, 2),
        "ai_processing_time": round(t_ai_duration, 2),
        "database_time": round(t_db_duration, 2)
    }
    
    print(f"[PERF] Upload Note complete ({note.page_count} pages): Total={total_duration}s | OCR={t_ocr_duration:.2f}s | AI={t_ai_duration:.2f}s | DB={t_db_duration:.2f}s")
    
    note.perf_metrics = perf_metrics
    return note

@router.put("/{note_id}", response_model=NoteSchema)
def update_note(note_id: str, update_data: NoteUpdateSchema, db: Session = Depends(get_db)):
    """User Metadata Override: Edit Subject, Topic, Title, and Clean Text."""
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    if update_data.title is not None:
        note.title = update_data.title
    if update_data.subject is not None:
        note.subject = update_data.subject
        note.subject_confidence = "high"
        # Update associated questions and flashcards to match user override
        db.query(Question).filter(Question.note_id == note_id).update({"subject": update_data.subject})
    if update_data.topic is not None:
        note.topic = update_data.topic
        db.query(Flashcard).filter(Flashcard.note_id == note_id).update({"topic": update_data.topic})
        db.query(Question).filter(Question.note_id == note_id).update({"topic": update_data.topic})
    if update_data.clean_text is not None and update_data.clean_text != note.clean_text:
        note.clean_text = update_data.clean_text
        # Invalidate AI cache for this note
        db.query(Summary).filter(Summary.note_id == note_id).delete()
    if update_data.is_favorite is not None:
        note.is_favorite = update_data.is_favorite

    db.commit()
    db.refresh(note)
    return note

@router.delete("/{note_id}")
def delete_note(note_id: str, db: Session = Depends(get_db)):
    """Permanently deletes a note, its pages, summaries, flashcards, questions, and physical image files from disk."""
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    # Clean up physical files on disk for each page
    for page in note.pages:
        if page.original_image_path:
            orig_disk_path = os.path.join(settings.UPLOAD_DIR, os.path.basename(page.original_image_path))
            if os.path.exists(orig_disk_path):
                try:
                    os.remove(orig_disk_path)
                except Exception as e:
                    print(f"[delete_note] Error deleting file {orig_disk_path}: {e}")

        if page.processed_image_path:
            proc_disk_path = os.path.join(settings.PROCESSED_DIR, os.path.basename(page.processed_image_path))
            if os.path.exists(proc_disk_path):
                try:
                    os.remove(proc_disk_path)
                except Exception as e:
                    print(f"[delete_note] Error deleting file {proc_disk_path}: {e}")

    # Clean up equation crops if present
    if note.equations_json:
        for eq in note.equations_json:
            crop_rel = eq.get("image_crop_path")
            if crop_rel:
                crop_disk = os.path.join(settings.PROCESSED_DIR, "equations", os.path.basename(crop_rel))
                if os.path.exists(crop_disk):
                    try:
                        os.remove(crop_disk)
                    except Exception as e:
                        print(f"[delete_note] Error deleting equation crop {crop_disk}: {e}")

    db.delete(note)
    db.commit()
    return {"message": "Note permanently deleted from database and disk.", "id": note_id}

@router.post("/{note_id}/reprocess", response_model=NoteSchema)
def reprocess_note(note_id: str, db: Session = Depends(get_db)):
    """Forces enhanced document digitization re-processing for a note while bypassing cache."""
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    from app.ocr.document_digitizer import DocumentDigitizer
    all_raw = []
    all_clean = []
    all_eq = []
    all_form = []

    for page in note.pages:
        img_path = os.path.join(settings.UPLOAD_DIR, os.path.basename(page.original_image_path))
        if not os.path.exists(img_path):
            img_path = os.path.join(settings.PROCESSED_DIR, os.path.basename(page.processed_image_path or ""))

        if os.path.exists(img_path):
            dig_res = DocumentDigitizer.digitize_document(img_path, note.id, page.page_number)
            page.raw_ocr_text = dig_res["raw_ocr_text"]
            page.clean_text = dig_res["clean_text"]
            page.confidence_score = dig_res["confidence_score"]
            page.ocr_source = dig_res["ocr_source"]
            page.document_structure_json = dig_res["structured_document"]
            page.equations_json = dig_res["equations"]
            page.formulas_json = dig_res["formulas"]

            all_raw.append(dig_res["raw_ocr_text"])
            all_clean.append(dig_res["clean_text"])
            all_eq.extend(dig_res["equations"])
            all_form.extend(dig_res["formulas"])

    if all_clean:
        note.original_ocr_text = "\n\n".join(all_raw)
        note.clean_text = "\n\n".join(all_clean)
        note.equations_json = all_eq
        note.formulas_json = all_form
        # Invalidate AI cache for this note
        db.query(Summary).filter(Summary.note_id == note_id).delete()

    db.commit()
    db.refresh(note)
    return note
