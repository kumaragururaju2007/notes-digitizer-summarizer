from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.database.models import Base

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)
    with engine.connect() as conn:
        for col_def in [
            ("users", "password_hash", "VARCHAR"),
            ("users", "college", "VARCHAR"),
            ("users", "student_id", "VARCHAR"),
            ("users", "avatar", "VARCHAR DEFAULT '🎓'"),
            ("users", "streak_days", "INTEGER DEFAULT 5"),
            ("users", "total_study_time_minutes", "INTEGER DEFAULT 145"),
            ("users", "is_active", "BOOLEAN DEFAULT 1"),
            ("users", "last_login_at", "DATETIME"),
            ("users", "created_at", "DATETIME"),
            ("users", "updated_at", "DATETIME"),
            ("notes", "user_id", "VARCHAR"),
            ("flashcards", "user_id", "VARCHAR"),
            ("questions", "user_id", "VARCHAR"),
            ("quiz_sessions", "user_id", "VARCHAR"),
            ("tutor_sessions", "user_id", "VARCHAR"),
            ("vocabulary_items", "user_id", "VARCHAR"),
            ("notes", "subject_confidence", "VARCHAR DEFAULT 'high'"),
            ("notes", "source_type", "VARCHAR DEFAULT 'image'"),
            ("notes", "original_filename", "VARCHAR"),
            ("notes", "file_hash", "VARCHAR"),
            ("notes", "document_structure_json", "JSON"),
            ("notes", "equations_json", "JSON"),
            ("notes", "formulas_json", "JSON"),
            ("notes", "tables_json", "JSON"),
            ("notes", "ocr_source", "VARCHAR DEFAULT 'primary'"),
            ("notes", "perf_metrics_json", "JSON"),
            ("note_pages", "source_type", "VARCHAR DEFAULT 'image'"),
            ("note_pages", "file_hash", "VARCHAR"),
            ("note_pages", "document_structure_json", "JSON"),
            ("note_pages", "equations_json", "JSON"),
            ("note_pages", "formulas_json", "JSON"),
            ("note_pages", "ocr_source", "VARCHAR DEFAULT 'primary'"),
            ("questions", "scan_id", "VARCHAR"),
            ("quiz_sessions", "scan_id", "VARCHAR"),
            ("quiz_sessions", "note_id", "VARCHAR")
        ]:
            try:
                table, col, col_type = col_def
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))
                conn.commit()
            except Exception:
                pass

# Auto-initialize DB schema and migration on load
init_db()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
