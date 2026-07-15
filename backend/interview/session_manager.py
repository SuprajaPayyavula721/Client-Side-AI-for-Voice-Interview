import uuid
from datetime import datetime
from typing import Dict, Optional

# ── In-memory session store ────────────────────────────────────────────────────
_sessions: Dict[str, dict] = {}
_current_questions: Dict[str, dict] = {}  # session_id -> {question, topics}


def create_session(role: str, level: str, name: str) -> str:
    sid = str(uuid.uuid4())
    _sessions[sid] = {
        "id": sid,
        "name": name,
        "role": role,
        "level": level,
        "created_at": datetime.now(),
        "history": [],          # [{question, answer, score, sentiment}]
        "scores": [],
        "sentiments": [],       # compound scores over time
        "topics_covered": [],
        "security_events": 0,
        "question_number": 0,
    }
    return sid


def store_question(session_id: str, question: str, topics: list):
    _current_questions[session_id] = {"question": question, "topics": topics}


def get_current_question(session_id: str) -> dict:
    return _current_questions.get(session_id, {"question": "Tell me about yourself.", "topics": ["General"]})


def get_session(session_id: str) -> Optional[dict]:
    return _sessions.get(session_id)


def record_answer(session_id: str, question: str, answer: str, score: float, sentiment: dict, new_topics: list):
    s = _sessions.get(session_id)
    if not s:
        return
    s["history"].append({"question": question, "answer": answer, "score": score, "sentiment": sentiment})
    s["scores"].append(score)
    s["sentiments"].append(sentiment.get("compound_score", 0.0))
    # Merge new topics (deduplicated)
    for t in new_topics:
        if t and t not in s["topics_covered"]:
            s["topics_covered"].append(t)
    s["question_number"] += 1


def flag_security_event(session_id: str):
    s = _sessions.get(session_id)
    if s:
        s["security_events"] += 1
