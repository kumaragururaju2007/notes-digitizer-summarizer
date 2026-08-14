from typing import List, Dict, Any

class AdaptiveQuizEngine:
    @staticmethod
    def calculate_next_difficulty(current_difficulty: str, is_correct: bool, time_taken_seconds: int) -> str:
        """
        Dynamically adapts quiz difficulty based on response accuracy and speed.
        Easy -> Medium -> Hard (on correct & fast response)
        Hard -> Medium -> Easy (on incorrect response)
        """
        levels = ["easy", "medium", "hard"]
        idx = levels.index(current_difficulty) if current_difficulty in levels else 1

        if is_correct:
            if time_taken_seconds < 15 and idx < 2:
                return levels[idx + 1]
            return current_difficulty
        else:
            if idx > 0:
                return levels[idx - 1]
            return current_difficulty

    @staticmethod
    def identify_weak_topics(question_attempts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Analyzes performance by topic to spot weak areas (< 70% accuracy).
        """
        topic_stats = {}
        for attempt in question_attempts:
            topic = attempt.get("topic", "General")
            if topic not in topic_stats:
                topic_stats[topic] = {"total": 0, "correct": 0}
            topic_stats[topic]["total"] += 1
            if attempt.get("is_correct"):
                topic_stats[topic]["correct"] += 1

        weak = []
        strong = []
        for t_name, stat in topic_stats.items():
            acc = (stat["correct"] / stat["total"]) * 100 if stat["total"] > 0 else 0
            item = {"topic": t_name, "accuracy": round(acc, 1), "total_questions": stat["total"]}
            if acc < 70.0:
                weak.append(item)
            else:
                strong.append(item)

        return {"weak_topics": weak, "strong_topics": strong}
