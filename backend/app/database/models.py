import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, Boolean, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, default="Student")
    email = Column(String, default="student@notewise.ai", unique=True, index=True)
    password_hash = Column(String, nullable=True)
    college = Column(String, nullable=True)
    student_id = Column(String, nullable=True)
    avatar = Column(String, default="🎓")
    streak_days = Column(Integer, default=5)
    total_study_time_minutes = Column(Integer, default=145)
    is_active = Column(Boolean, default=True)
    last_login_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Note(Base):
    __tablename__ = "notes"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    title = Column(String, nullable=False)
    subject = Column(String, default="General")
    topic = Column(String, default="Uncategorized")
    page_count = Column(Integer, default=1)
    status = Column(String, default="completed")  # uploading, processing, completed, error
    source_type = Column(String, default="image")  # image, pdf, mixed
    original_filename = Column(String, nullable=True)
    original_ocr_text = Column(Text, nullable=True)
    clean_text = Column(Text, nullable=True)
    is_favorite = Column(Boolean, default=False)
    subject_confidence = Column(String, default="high")  # high, low
    file_hash = Column(String, nullable=True, index=True)
    document_structure_json = Column(JSON, nullable=True)
    equations_json = Column(JSON, nullable=True)
    formulas_json = Column(JSON, nullable=True)
    tables_json = Column(JSON, nullable=True)
    ocr_source = Column(String, default="primary")
    perf_metrics_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    pages = relationship("NotePage", back_populates="note", cascade="all, delete-orphan")
    summary = relationship("Summary", back_populates="note", uselist=False, cascade="all, delete-orphan")
    flashcards = relationship("Flashcard", back_populates="note", cascade="all, delete-orphan")
    questions = relationship("Question", back_populates="note", cascade="all, delete-orphan")

class NotePage(Base):
    __tablename__ = "note_pages"

    id = Column(String, primary_key=True, default=generate_uuid)
    note_id = Column(String, ForeignKey("notes.id"), nullable=False)
    page_number = Column(Integer, nullable=False)
    original_image_path = Column(String, nullable=False)
    processed_image_path = Column(String, nullable=True)
    raw_ocr_text = Column(Text, nullable=True)
    clean_text = Column(Text, nullable=True)
    confidence_score = Column(Float, nullable=True)
    source_type = Column(String, default="image")  # image, pdf_text, pdf_scanned
    status = Column(String, default="processed")
    file_hash = Column(String, nullable=True)
    document_structure_json = Column(JSON, nullable=True)
    equations_json = Column(JSON, nullable=True)
    formulas_json = Column(JSON, nullable=True)
    ocr_source = Column(String, default="primary")

    note = relationship("Note", back_populates="pages")
    ocr_result = relationship("OCRResult", back_populates="note_page", uselist=False, cascade="all, delete-orphan")

class OCRResult(Base):
    __tablename__ = "ocr_results"

    id = Column(String, primary_key=True, default=generate_uuid)
    note_page_id = Column(String, ForeignKey("note_pages.id"), nullable=False)
    raw_text = Column(Text, nullable=True)
    clean_text = Column(Text, nullable=True)
    bounding_boxes_json = Column(JSON, nullable=True)
    confidence = Column(Float, nullable=True)
    processed_at = Column(DateTime, default=datetime.utcnow)

    note_page = relationship("NotePage", back_populates="ocr_result")

class Summary(Base):
    __tablename__ = "summaries"

    id = Column(String, primary_key=True, default=generate_uuid)
    note_id = Column(String, ForeignKey("notes.id"), nullable=False)
    quick_summary = Column(Text, nullable=False)
    detailed_summary = Column(Text, nullable=False)
    key_points_json = Column(JSON, nullable=True)  # List of strings
    concepts_json = Column(JSON, nullable=True)   # List of dicts {concept, definition}
    keywords_json = Column(JSON, nullable=True)   # List of strings
    generated_at = Column(DateTime, default=datetime.utcnow)

    note = relationship("Note", back_populates="summary")

class Topic(Base):
    __tablename__ = "topics"

    id = Column(String, primary_key=True, default=generate_uuid)
    subject = Column(String, nullable=False)
    name = Column(String, nullable=False)
    mastery_score = Column(Float, default=0.75) # 0 to 1
    notes_count = Column(Integer, default=1)
    total_quizzes = Column(Integer, default=0)
    correct_answers = Column(Integer, default=0)

class Flashcard(Base):
    __tablename__ = "flashcards"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    note_id = Column(String, ForeignKey("notes.id"), nullable=True)
    topic = Column(String, default="General")
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    difficulty = Column(String, default="medium")  # easy, medium, hard
    status = Column(String, default="new")        # new, learning, mastered, needs_revision
    ease_factor = Column(Float, default=2.5)      # SM-2 SRS ease factor
    interval = Column(Integer, default=1)         # days until next review
    repetitions = Column(Integer, default=0)
    next_review_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    note = relationship("Note", back_populates="flashcards")
    reviews = relationship("FlashcardReview", back_populates="flashcard", cascade="all, delete-orphan")

class FlashcardReview(Base):
    __tablename__ = "flashcard_reviews"

    id = Column(String, primary_key=True, default=generate_uuid)
    flashcard_id = Column(String, ForeignKey("flashcards.id"), nullable=False)
    rating = Column(String, nullable=False) # again, hard, good, easy
    review_date = Column(DateTime, default=datetime.utcnow)
    time_taken_seconds = Column(Integer, default=5)

    flashcard = relationship("Flashcard", back_populates="reviews")

class Question(Base):
    __tablename__ = "questions"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    note_id = Column(String, ForeignKey("notes.id"), nullable=True)
    scan_id = Column(String, nullable=True, index=True)
    subject = Column(String, default="General")
    topic = Column(String, default="General")
    question_text = Column(Text, nullable=False)
    options_json = Column(JSON, nullable=True)  # List of strings for MCQs
    correct_answer = Column(Text, nullable=False)
    explanation = Column(Text, nullable=True)
    question_type = Column(String, default="mcq") # mcq, short, long, concept, exam
    difficulty = Column(String, default="medium") # easy, medium, hard
    is_favorite = Column(Boolean, default=False)
    is_incorrect = Column(Boolean, default=False)
    needs_revision = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    note = relationship("Note", back_populates="questions")

class QuestionAttempt(Base):
    __tablename__ = "question_attempts"

    id = Column(String, primary_key=True, default=generate_uuid)
    question_id = Column(String, ForeignKey("questions.id"), nullable=False)
    quiz_session_id = Column(String, ForeignKey("quiz_sessions.id"), nullable=True)
    user_answer = Column(Text, nullable=False)
    is_correct = Column(Boolean, nullable=False)
    time_taken_seconds = Column(Integer, default=10)
    attempted_at = Column(DateTime, default=datetime.utcnow)

class QuizSession(Base):
    __tablename__ = "quiz_sessions"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    note_id = Column(String, nullable=True)
    scan_id = Column(String, nullable=True, index=True)
    subject = Column(String, default="General")
    title = Column(String, default="Adaptive Quiz")
    difficulty = Column(String, default="adaptive") # easy, medium, hard, adaptive
    total_questions = Column(Integer, default=5)
    score = Column(Integer, default=0)
    accuracy = Column(Float, default=0.0) # 0 to 100%
    time_taken_seconds = Column(Integer, default=0)
    weak_topics_json = Column(JSON, nullable=True)
    strong_topics_json = Column(JSON, nullable=True)
    completed_at = Column(DateTime, default=datetime.utcnow)

class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id = Column(String, primary_key=True, default=generate_uuid)
    quiz_session_id = Column(String, ForeignKey("quiz_sessions.id"), nullable=False)
    question_id = Column(String, ForeignKey("questions.id"), nullable=False)
    order_index = Column(Integer, default=0)

class TutorSession(Base):
    __tablename__ = "tutor_sessions"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    note_id = Column(String, ForeignKey("notes.id"), nullable=True)
    title = Column(String, default="Ask My Notes")
    created_at = Column(DateTime, default=datetime.utcnow)

    messages = relationship("TutorMessage", back_populates="session", cascade="all, delete-orphan")

class TutorMessage(Base):
    __tablename__ = "tutor_messages"

    id = Column(String, primary_key=True, default=generate_uuid)
    tutor_session_id = Column(String, ForeignKey("tutor_sessions.id"), nullable=False)
    sender = Column(String, nullable=False) # user, ai
    message = Column(Text, nullable=False)
    context_source = Column(String, default="From your notes") # From your notes, Additional explanation
    is_note_based = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("TutorSession", back_populates="messages")

class VoiceSetting(Base):
    __tablename__ = "voice_settings"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, default="default_user")
    voice_name = Column(String, default="Standard Natural")
    speech_rate = Column(Float, default=1.0)
    pitch = Column(Float, default=1.0)
    volume = Column(Float, default=1.0)

class LearningProgress(Base):
    __tablename__ = "learning_progress"

    id = Column(String, primary_key=True, default=generate_uuid)
    subject = Column(String, nullable=False, unique=True)
    total_notes = Column(Integer, default=0)
    total_flashcards = Column(Integer, default=0)
    total_quizzes = Column(Integer, default=0)
    mastery_percentage = Column(Float, default=75.0)
    updated_at = Column(DateTime, default=datetime.utcnow)

class RevisionSchedule(Base):
    __tablename__ = "revision_schedule"

    id = Column(String, primary_key=True, default=generate_uuid)
    item_type = Column(String, nullable=False) # flashcard, topic, question, summary
    item_id = Column(String, nullable=False)
    scheduled_date = Column(DateTime, default=datetime.utcnow)
    topic = Column(String, default="General")
    priority = Column(String, default="medium") # high, medium, low
    is_completed = Column(Boolean, default=False)

class VocabularyItem(Base):
    __tablename__ = "vocabulary_items"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    word = Column(String, nullable=False, index=True)
    meaning = Column(Text, nullable=False)
    simple_explanation = Column(Text, nullable=True)
    contextual_meaning = Column(Text, nullable=True)
    example = Column(Text, nullable=True)
    pronunciation_text = Column(String, nullable=True)
    subject = Column(String, default="General")
    topic = Column(String, default="General")
    context_sentence = Column(Text, nullable=True)
    from_note_definition = Column(Text, nullable=True)
    ai_explanation = Column(Text, nullable=True)
    source_note_id = Column(String, ForeignKey("notes.id"), nullable=True)
    source_note_title = Column(String, nullable=True)
    translations_json = Column(JSON, nullable=True) # Dict of lang -> text
    created_at = Column(DateTime, default=datetime.utcnow)


