from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import TutorSession, TutorMessage, Note, NotePage
from app.schemas.schemas import TutorChatRequest
from app.ai.llm_provider import LLMAIProvider

router = APIRouter(prefix="/tutor", tags=["AI Tutor"])
ai_provider = LLMAIProvider()

@router.post("/chat")
def chat_with_tutor(req: TutorChatRequest, db: Session = Depends(get_db)):
    # Find or create session
    session_id = req.session_id
    if not session_id:
        sess = TutorSession(note_id=req.note_id, title="Ask My Notes")
        db.add(sess)
        db.commit()
        db.refresh(sess)
        session_id = sess.id

    note_context = ""
    page_citations = []
    scope = req.context_scope or "document"

    if req.note_id:
        note = db.query(Note).filter(Note.id == req.note_id).first()
        if note:
            if scope == "current_page" and req.page_number:
                page = db.query(NotePage).filter(NotePage.note_id == note.id, NotePage.page_number == req.page_number).first()
                if page:
                    note_context = page.clean_text or page.raw_ocr_text or ""
                    page_citations = [page.page_number]
                else:
                    note_context = note.clean_text or note.original_ocr_text or ""
                    page_citations = [p.page_number for p in note.pages]
            elif scope == "current_topic" and note.topic:
                topic_notes = db.query(Note).filter(Note.topic == note.topic).all()
                note_context = "\n\n".join([n.clean_text or n.original_ocr_text or "" for n in topic_notes])
                page_citations = [1]
            else: # document scope
                note_context = note.clean_text or note.original_ocr_text or ""
                page_citations = [p.page_number for p in note.pages]
    elif scope == "all_notes":
        all_notes = db.query(Note).all()
        note_context = "\n\n".join([f"[{n.subject} - {n.title}]: {n.clean_text or n.original_ocr_text or ''}" for n in all_notes])
        page_citations = [1]
    else:
        latest_note = db.query(Note).order_by(Note.created_at.desc()).first()
        if latest_note:
            note_context = latest_note.clean_text or latest_note.original_ocr_text or ""
            page_citations = [p.page_number for p in latest_note.pages]

    # Fetch chat history
    history_msgs = db.query(TutorMessage).filter(TutorMessage.tutor_session_id == session_id).order_by(TutorMessage.created_at.asc()).all()
    chat_history = [{"role": m.sender, "content": m.message} for m in history_msgs]

    # Save user message
    user_msg = TutorMessage(
        tutor_session_id=session_id,
        sender="user",
        message=req.message,
        context_source=f"User Input ({scope})",
        is_note_based=True
    )
    db.add(user_msg)
    db.commit()

    # Call AI Provider
    ai_res = ai_provider.ask_tutor(
        note_context=note_context,
        chat_history=chat_history,
        user_query=req.message,
        context_scope=scope,
        page_citations=page_citations
    )

    ai_msg = TutorMessage(
        tutor_session_id=session_id,
        sender="ai",
        message=ai_res["answer"],
        context_source=ai_res["context_source"],
        is_note_based=ai_res["is_note_based"]
    )
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)

    return {
        "session_id": session_id,
        "message_id": ai_msg.id,
        "sender": "ai",
        "message": ai_msg.message,
        "context_source": ai_msg.context_source,
        "is_note_based": ai_msg.is_note_based
    }

@router.get("/history/{session_id}")
def get_tutor_history(session_id: str, db: Session = Depends(get_db)):
    msgs = db.query(TutorMessage).filter(TutorMessage.tutor_session_id == session_id).order_by(TutorMessage.created_at.asc()).all()
    return [
        {
            "id": m.id,
            "sender": m.sender,
            "message": m.message,
            "context_source": m.context_source,
            "is_note_based": m.is_note_based,
            "created_at": m.created_at
        }
        for m in msgs
    ]

@router.post("/explore-topic")
def explore_topic_endpoint(req_data: dict, db: Session = Depends(get_db)):
    topic = req_data.get("topic", "Core Principles")
    subject = req_data.get("subject", "General Studies")
    depth = req_data.get("depth", "intermediate")
    mode = req_data.get("mode", "overview")
    note_id = req_data.get("note_id")

    note_text = None
    if note_id:
        note = db.query(Note).filter(Note.id == note_id).first()
        if note:
            note_text = note.clean_text or note.original_ocr_text
            if not subject or subject in ("General", "Auto-Detect"):
                subject = note.subject

    return ai_provider.explore_topic(
        topic=topic,
        subject=subject,
        depth=depth,
        mode=mode,
        note_text=note_text
    )

@router.get("/weak-topics")
def get_weak_topics(db: Session = Depends(get_db)):
    """Returns topics where the user scored low or needs additional practice."""
    # Find incorrect questions
    from app.database.models import Question
    incorrect_q = db.query(Question.topic, Question.subject).filter(Question.is_incorrect == True).all()
    
    weak_map = {}
    for topic, subject in incorrect_q:
        key = f"{subject} — {topic}"
        weak_map[key] = weak_map.get(key, 0) + 1

    if not weak_map:
        # Fallback to recent topics
        recent_notes = db.query(Note).order_by(Note.created_at.desc()).limit(3).all()
        for n in recent_notes:
            weak_map[f"{n.subject} — {n.topic}"] = 1

    result = []
    for k, count in weak_map.items():
        parts = k.split(" — ", 1)
        result.append({
            "subject": parts[0],
            "topic": parts[1] if len(parts) > 1 else "General",
            "incorrect_count": count
        })

    return result

