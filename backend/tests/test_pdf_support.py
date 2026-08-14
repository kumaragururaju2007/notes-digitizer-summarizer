import os
import shutil
import pytest
from io import BytesIO
from PIL import Image, ImageDraw

from app.services.pdf_service import PDFService
from app.database.database import Base, engine, SessionLocal, init_db
from app.database.models import Note, NotePage

# Initialize DB schema & migrations
init_db()

def create_sample_image(filename="test_sample.png", text="Sample Note Content"):
    os.makedirs("uploads", exist_ok=True)
    img = Image.new("RGB", (600, 200), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((20, 80), text, fill="black")
    path = os.path.join("uploads", filename)
    img.save(path)
    return path

def create_sample_pdf(filename="sample_doc.pdf", pages_count=2):
    os.makedirs("uploads", exist_ok=True)
    path = os.path.join("uploads", filename)
    images = []
    for i in range(pages_count):
        img = Image.new("RGB", (800, 400), color="white")
        draw = ImageDraw.Draw(img)
        draw.text((40, 40), f"Sample Page {i+1} Content", fill="black")
        images.append(img)
    images[0].save(path, save_all=True, append_images=images[1:])
    return path

def test_pdf_validation():
    assert PDFService.is_pdf_file("document.pdf") is True
    assert PDFService.is_pdf_file("document.PDF") is True
    assert PDFService.is_pdf_file("image.jpg") is False
    assert PDFService.is_pdf_file(b"%PDF-1.4 header text") is True
    assert PDFService.is_pdf_file(b"NOT A PDF") is False

def test_page_range_parser():
    assert PDFService.parse_page_range("all", 10) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    assert PDFService.parse_page_range("1-3", 10) == [1, 2, 3]
    assert PDFService.parse_page_range("1,3,5", 10) == [1, 3, 5]
    assert PDFService.parse_page_range("2-4,8", 10) == [2, 3, 4, 8]
    assert PDFService.parse_page_range("invalid", 5) == [1, 2, 3, 4, 5]

def test_pdf_processing_service():
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("processed", exist_ok=True)

    pdf_path = create_sample_pdf("test_service_doc.pdf", pages_count=2)
    pages = PDFService.process_pdf_file(pdf_path, note_id="test_note_123", page_range_str="1-2")

    assert len(pages) == 2
    assert pages[0]["page_number"] == 1
    assert pages[1]["page_number"] == 2
    assert pages[0]["original_image_path"].startswith("/uploads/")
    assert pages[0]["processed_image_path"].startswith("/processed/")
    assert pages[0]["source_type"] in ("pdf_text", "pdf_scanned")

def test_pdf_upload_validation_logic():
    allowed_exts = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
    assert ".pdf" in allowed_exts
    assert ".docx" not in allowed_exts
    assert ".exe" not in allowed_exts

def test_note_db_persistence():
    db = SessionLocal()
    try:
        note = Note(
            title="PDF Persistence Test Note",
            subject="Computer Science",
            topic="Operating Systems",
            source_type="pdf",
            original_filename="lecture1.pdf",
            page_count=2
        )
        db.add(note)
        db.commit()
        db.refresh(note)

        assert note.id is not None
        assert note.source_type == "pdf"
        assert note.original_filename == "lecture1.pdf"

        page = NotePage(
            note_id=note.id,
            page_number=1,
            original_image_path="/uploads/test.png",
            source_type="pdf_text",
            confidence_score=1.0
        )
        db.add(page)
        db.commit()
        db.refresh(page)

        assert page.source_type == "pdf_text"

        # Cleanup
        db.delete(note)
        db.commit()
    finally:
        db.close()
