from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from interview.session_manager import (
    create_session, get_session, get_current_question,
    store_question, record_answer, flag_security_event,
)
from interview.groq_client import generate_first_question, evaluate_and_next, generate_report
from sentiment.analyzer import analyze_sentiment
from security.scanner import scan_input, get_all_events, get_event_count
from config import MAX_QUESTIONS

router = APIRouter()


# ── Request models ─────────────────────────────────────────────────────────────
class StartRequest(BaseModel):
    role: str
    level: str
    name: Optional[str] = "Candidate"


class AnswerRequest(BaseModel):
    answer: str


# ── Routes ─────────────────────────────────────────────────────────────────────

@router.get("/health")
async def health():
    return {"status": "ok", "service": "SecureAI Guardian"}


@router.post("/session/start")
async def start_session(req: StartRequest):
    sid = create_session(req.role, req.level, req.name or "Candidate")
    question, topics = generate_first_question(req.role, req.level, req.name or "Candidate")
    store_question(sid, question, topics)
    return {
        "session_id": sid,
        "question": question,
        "question_number": 1,
        "total_questions": MAX_QUESTIONS,
        "topics": topics,
        "greeting": f"Welcome, {req.name}! Your {req.level}-level {req.role} interview has begun. Good luck! 🚀",
    }


@router.post("/session/{session_id}/answer")
async def submit_answer(session_id: str, req: AnswerRequest):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found. Please start a new session.")

    current_q = get_current_question(session_id)
    current_question = current_q["question"]

    # ── Step 1: AI Security scan ──────────────────────────────────────────────
    sec = scan_input(req.answer)
    # Block prompt injections (≥0.8) AND PII (≥0.6)
    block_threshold = 0.6 if (sec.get("threat_type") or "").startswith("PII") else 0.8
    if not sec["is_safe"] and sec["threat_score"] >= block_threshold:
        flag_security_event(session_id)
        return {
            "evaluation": "⚠️ Your input was blocked by our AI security layer.",
            "score": 0.0,
            "sentiment": {
                "confidence": 0.0, "clarity": 0.0, "technical_depth": 0.0,
                "emotional_tone": "Blocked", "compound_score": 0.0, "detail": "Input flagged",
            },
            "security": sec,
            "next_question": current_question,   # Repeat same question
            "feedback": "Please provide a genuine technical answer. Do not share personal data.",
            "is_complete": False,
            "question_number": session["question_number"] + 1,
            "strengths": [],
            "improvements": [],
        }

    # ── Step 2: Sentiment analysis ────────────────────────────────────────────
    sentiment = analyze_sentiment(req.answer, session["role"])

    # ── Step 3: LLM evaluation + adaptive next question ───────────────────────
    eval_data = evaluate_and_next(
        role=session["role"],
        level=session["level"],
        history=session["history"],
        current_question=current_question,
        current_answer=req.answer,
        sentiment=sentiment,
        topics_covered=session["topics_covered"],
        question_number=session["question_number"],
    )

    # ── Step 4: Persist and advance ───────────────────────────────────────────
    new_topics = [eval_data.get("next_topic")] if eval_data.get("next_topic") else []
    record_answer(session_id, current_question, req.answer, eval_data["score"], sentiment, new_topics)

    # ── Step 5: Determine completion AFTER incrementing question_number ────────
    next_q = eval_data.get("next_question")
    updated_session = get_session(session_id)  # Reload after record_answer updated it
    questions_answered = len(updated_session["history"])
    is_complete = (next_q is None) or (questions_answered >= MAX_QUESTIONS)

    if next_q and not is_complete:
        store_question(session_id, next_q, new_topics)

    # ── Step 6: Scan LLM output for indirect injection ─────────────────────────
    evaluation_text = eval_data.get("evaluation", "")
    output_sec = scan_input(evaluation_text)
    if not output_sec["is_safe"]:
        evaluation_text = "[Output filtered for security] The evaluation contained flagged content."

    return {
        "evaluation": evaluation_text,
        "score": eval_data["score"],
        "sentiment": sentiment,
        "security": {
            "is_safe": sec["is_safe"],
            "threat_type": sec.get("threat_type"),
            "threat_score": sec["threat_score"],
            "action_taken": sec["action_taken"],
        },
        "next_question": next_q if not is_complete else None,
        "feedback": eval_data.get("feedback", ""),
        "is_complete": is_complete,
        "question_number": questions_answered,
        "strengths": eval_data.get("strengths", []),
        "improvements": eval_data.get("improvements", []),
        "topics": updated_session["topics_covered"],
    }


@router.get("/session/{session_id}/report")
async def get_final_report(session_id: str):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    if not session["history"]:
        raise HTTPException(status_code=400, detail="No answers submitted yet.")

    report = generate_report(session)
    avg_score = sum(session["scores"]) / max(len(session["scores"]), 1)

    return {
        "session_id": session_id,
        "candidate_name": session["name"],
        "role": session["role"],
        "level": session["level"],
        "total_questions": len(session["history"]),
        "average_score": round(avg_score, 2),
        "overall_performance": report.get("overall_performance", "Good"),
        "hiring_recommendation": report.get("hiring_recommendation", "Hire"),
        "sentiment_trajectory": session["sentiments"],
        "score_trajectory": session["scores"],
        "topics_covered": session["topics_covered"],
        "strengths": report.get("strengths", []),
        "areas_for_improvement": report.get("areas_for_improvement", []),
        "security_events": session["security_events"],
        "detailed_feedback": report.get("detailed_feedback", ""),
        "next_steps": report.get("next_steps", ""),
    }


@router.get("/security/events")
async def security_events():
    return {
        "total": get_event_count(),
        "recent": get_all_events()[-10:],
    }
