from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import Note, Summary, Flashcard, Question

router = APIRouter(prefix="/export", tags=["Export"])

@router.get("/note/{note_id}")
def export_note(note_id: str, format: str = "markdown", db: Session = Depends(get_db)):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    summary = db.query(Summary).filter(Summary.note_id == note_id).first()
    cards = db.query(Flashcard).filter(Flashcard.note_id == note_id).all()
    questions = db.query(Question).filter(Question.note_id == note_id).all()

    if format == "markdown" or format == "md":
        content = f"# {note.title}\n\n"
        content += f"**Subject:** {note.subject} | **Topic:** {note.topic}\n\n"
        content += "--- \n\n## Clean Digital Notes\n\n"
        content += f"{note.clean_text or note.original_ocr_text}\n\n"
        
        if summary:
            content += "---\n\n## Summary\n\n"
            content += f"{summary.quick_summary}\n\n"
            content += f"### Detailed Overview\n{summary.detailed_summary}\n\n"
            content += "### Key Takeaways\n"
            for k in summary.key_points_json or []:
                content += f"- {k}\n"

        if cards:
            content += "\n---\n\n## Flashcards\n\n"
            for idx, c in enumerate(cards, start=1):
                content += f"**Q{idx}: {c.question}**\n*A: {c.answer}*\n\n"

        return Response(content=content, media_type="text/markdown", headers={"Content-Disposition": f"attachment; filename={note.title}.md"})

    elif format == "txt":
        content = f"{note.title}\nSubject: {note.subject}\n\n"
        content += f"CLEAN DIGITAL NOTES:\n{note.clean_text or note.original_ocr_text}\n\n"
        if summary:
            content += f"SUMMARY:\n{summary.quick_summary}\n"
        return Response(content=content, media_type="text/plain", headers={"Content-Disposition": f"attachment; filename={note.title}.txt"})

    raise HTTPException(status_code=400, detail="Unsupported export format. Choose 'markdown' or 'txt'.")
