from datetime import datetime, timedelta
from typing import Dict, Any

class FlashcardService:
    @staticmethod
    def calculate_srs(rating: str, current_ease: float, current_interval: int, repetitions: int) -> Dict[str, Any]:
        """
        SuperMemo SM-2 spaced repetition algorithm for flashcard revision interval calculation.
        """
        rating_clean = rating.lower().strip()
        
        if rating_clean == "again":
            repetitions = 0
            interval = 1
            new_ease = max(1.3, current_ease - 0.2)
            status = "needs_revision"
        elif rating_clean == "hard":
            repetitions += 1
            interval = max(1, int(current_interval * 1.2))
            new_ease = max(1.3, current_ease - 0.15)
            status = "learning"
        elif rating_clean == "good":
            repetitions += 1
            if repetitions == 1:
                interval = 1
            elif repetitions == 2:
                interval = 3
            else:
                interval = int(current_interval * current_ease)
            new_ease = current_ease
            status = "learning" if repetitions < 3 else "mastered"
        elif rating_clean == "easy":
            repetitions += 1
            if repetitions == 1:
                interval = 3
            elif repetitions == 2:
                interval = 7
            else:
                interval = int(current_interval * current_ease * 1.3)
            new_ease = min(3.0, current_ease + 0.15)
            status = "mastered"
        else:
            interval = current_interval
            new_ease = current_ease
            status = "learning"

        next_review = datetime.utcnow() + timedelta(days=interval)

        return {
            "ease_factor": round(new_ease, 2),
            "interval": interval,
            "repetitions": repetitions,
            "next_review_at": next_review,
            "status": status
        }
