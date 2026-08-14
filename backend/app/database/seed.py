import os
from datetime import datetime
from app.database.database import SessionLocal, init_db
from app.database.models import User, VoiceSetting

def seed_demo_data():
    """
    Initializes database schema and ensures a clean User profile.
    NO FAKE / DEMO notes, flashcards, quiz sessions, or learning progress are created.
    Analytics and History reflect 100% real student database activity.
    """
    init_db()
    db = SessionLocal()

    try:
        # Check if base user profile exists
        existing_user = db.query(User).first()
        if not existing_user:
            user = User(
                name="Student",
                email="student@notewise.ai",
                avatar="🎓",
                streak_days=0,
                total_study_time_minutes=0
            )
            db.add(user)
            db.commit()

        # Ensure default voice settings exist
        if not db.query(VoiceSetting).first():
            voice = VoiceSetting(
                voice_name="Google UK English Female",
                pitch=1.0,
                speed=0.9,
                auto_read_summary=False
            )
            db.add(voice)
            db.commit()

    except Exception as e:
        db.rollback()
        print(f"[Seed] Database initialization note: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_demo_data()
