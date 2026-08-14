from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import NotePage, Note
from app.schemas.schemas import OCRProcessRequest
from app.ocr.preprocessing import ImagePreprocessor
from app.ocr.ocr_processor import OCRProcessor
from app.ai.llm_provider import LLMAIProvider

router = APIRouter(prefix="/ocr", tags=["OCR"])
ai_provider = LLMAIProvider()

@router.post("/process-page/{page_id}")
def process_ocr_page(page_id: str, req: OCRProcessRequest, db: Session = Depends(get_db)):
    page = db.query(NotePage).filter(NotePage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Note page not found")

    # Image enhancement
    raw_path = page.original_image_path.lstrip("/")
    proc_path = page.processed_image_path.lstrip("/") if page.processed_image_path else raw_path
    
    try:
        ImagePreprocessor.process_image(
            image_path=raw_path,
            output_path=proc_path,
            auto_enhance=req.auto_enhance,
            grayscale=req.grayscale,
            denoise=req.denoise,
            contrast=req.contrast,
            threshold=req.threshold,
            deskew=req.deskew
        )
    except Exception:
        pass

    # Extract OCR
    ocr_res = OCRProcessor.extract_text(proc_path)
    page.raw_ocr_text = ocr_res["raw_text"]
    page.clean_text = ai_provider.clean_notes(ocr_res["raw_text"])
    page.confidence_score = ocr_res["confidence"]
    
    db.commit()
    db.refresh(page)
    return {
        "page_id": page.id,
        "raw_ocr_text": page.raw_ocr_text,
        "clean_text": page.clean_text,
        "confidence_score": page.confidence_score
    }
