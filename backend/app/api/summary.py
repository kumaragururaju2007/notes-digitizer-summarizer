from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import Note, Summary
from app.schemas.schemas import SummarySchema
from app.ai.llm_provider import LLMAIProvider

router = APIRouter(prefix="/summary", tags=["Summary"])
ai_provider = LLMAIProvider()

def _create_or_update_summary(note: Note, db: Session, force_regenerate: bool = False) -> Summary:
    summary = db.query(Summary).filter(Summary.note_id == note.id).first()
    if summary and not force_regenerate:
        return summary

    # Check for matching cached summary from duplicate photo hash or identical note text
    if not force_regenerate:
        matched_sum = None
        if note.file_hash:
            matched_sum = (
                db.query(Summary)
                .join(Note, Note.id == Summary.note_id)
                .filter(Note.file_hash == note.file_hash, Note.id != note.id)
                .order_by(Summary.generated_at.desc())
                .first()
            )
        note_text_clean = note.clean_text or note.original_ocr_text or ""
        if not matched_sum and note_text_clean:
            matched_sum = (
                db.query(Summary)
                .join(Note, Note.id == Summary.note_id)
                .filter(Note.clean_text == note_text_clean, Note.id != note.id)
                .order_by(Summary.generated_at.desc())
                .first()
            )

        if matched_sum:
            if summary:
                summary.quick_summary = matched_sum.quick_summary
                summary.detailed_summary = matched_sum.detailed_summary
                summary.key_points_json = matched_sum.key_points_json
                summary.concepts_json = matched_sum.concepts_json
                summary.keywords_json = matched_sum.keywords_json
            else:
                summary = Summary(
                    note_id=note.id,
                    quick_summary=matched_sum.quick_summary,
                    detailed_summary=matched_sum.detailed_summary,
                    key_points_json=matched_sum.key_points_json,
                    concepts_json=matched_sum.concepts_json,
                    keywords_json=matched_sum.keywords_json
                )
                db.add(summary)
            db.commit()
            db.refresh(summary)
            print(f"[SUMMARY CACHE HIT] Reused summary from duplicate note hash for note {note.id} (0 tokens spent).")
            return summary

    note_text = note.clean_text or note.original_ocr_text or ""
    if not note_text.strip():
        raise HTTPException(status_code=400, detail="Selected note has no scanned OCR text content.")

    sum_data = ai_provider.generate_summary(
        note_text=note_text,
        subject=note.subject,
        topic=note.topic,
        equations=note.equations_json,
        tables=note.tables_json
    )
    
    summary = db.query(Summary).filter(Summary.note_id == note.id).first()
    if summary:
        summary.quick_summary = sum_data["quick_summary"]
        summary.detailed_summary = sum_data["detailed_summary"]
        summary.key_points_json = sum_data["key_points_json"]
        summary.concepts_json = sum_data["concepts_json"]
        summary.keywords_json = sum_data["keywords_json"]
    else:
        summary = Summary(
            note_id=note.id,
            quick_summary=sum_data["quick_summary"],
            detailed_summary=sum_data["detailed_summary"],
            key_points_json=sum_data["key_points_json"],
            concepts_json=sum_data["concepts_json"],
            keywords_json=sum_data["keywords_json"]
        )
        db.add(summary)

    db.commit()
    db.refresh(summary)
    return summary

@router.get("/{note_id}", response_model=SummarySchema)
def get_note_summary(note_id: str, db: Session = Depends(get_db)):
    summary = db.query(Summary).filter(Summary.note_id == note_id).first()
    if summary:
        return summary

    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    return _create_or_update_summary(note, db)

@router.post("/generate/{note_id}", response_model=SummarySchema)
def generate_summary(note_id: str, db: Session = Depends(get_db)):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return _create_or_update_summary(note, db, force_regenerate=False)

@router.post("/regenerate/{note_id}", response_model=SummarySchema)
def regenerate_summary(note_id: str, db: Session = Depends(get_db)):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return _create_or_update_summary(note, db, force_regenerate=True)
