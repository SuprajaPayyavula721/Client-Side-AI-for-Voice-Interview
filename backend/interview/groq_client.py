"""
Groq LLM client — handles:
  1. First question generation
  2. Adaptive answer evaluation + next question (sentiment-driven)
  3. Final session report generation
"""

import json
from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL, MAX_QUESTIONS

client = Groq(api_key=GROQ_API_KEY)

# ── Domain topic maps ──────────────────────────────────────────────────────────
ROLE_TOPICS: dict = {
    "AI/ML Engineer": [
        "Machine Learning Fundamentals", "Deep Learning & Neural Networks",
        "LLMs & Generative AI", "RAG & Vector Databases",
        "MLOps & Production Deployment", "AI Security & Ethics",
        "Python & Frameworks (PyTorch/TF)", "Model Evaluation & Metrics",
    ],
    "Data Scientist": [
        "Statistical Analysis & Probability", "Data Wrangling & EDA",
        "Supervised & Unsupervised ML", "Feature Engineering",
        "Experiment Design & A/B Testing", "Data Visualization",
        "SQL & Business Analytics", "Communication of Insights",
    ],
    "MLOps Engineer": [
        "CI/CD for ML Pipelines", "Docker & Kubernetes",
        "Model Monitoring & Drift Detection", "Feature Stores",
        "Experiment Tracking (MLflow/W&B)", "Cloud Platforms (AWS/GCP/Azure)",
        "Data Versioning (DVC)", "Infrastructure as Code",
    ],
    "Data Engineer": [
        "Data Pipeline Architecture", "SQL & NoSQL Databases",
        "Apache Spark & Distributed Computing", "ETL/ELT Design",
        "Cloud Data Warehouses (Snowflake/BigQuery)", "Streaming (Kafka/Flink)",
        "Data Modeling", "Workflow Orchestration (Airflow)",
    ],
}


# ── Helper: safe JSON extraction ───────────────────────────────────────────────
def _extract_json(text: str) -> dict:
    """Extract JSON from LLM output that may include markdown fences."""
    for fence in ("```json", "```"):
        if fence in text:
            parts = text.split(fence)
            if len(parts) >= 3:
                text = parts[1].strip().rstrip("`").strip()
                break
    start, end = text.find("{"), text.rfind("}") + 1
    if start >= 0 and end > start:
        text = text[start:end]
    return json.loads(text)


# ── 1. Generate the very first question ───────────────────────────────────────
def generate_first_question(role: str, level: str, name: str) -> tuple[str, list]:
    topics = ROLE_TOPICS.get(role, ROLE_TOPICS["AI/ML Engineer"])
    opening_topics = ", ".join(topics[:3])

    difficulty_guide = {
        "junior": "broad, foundational — assume 0–1 year of experience",
        "mid":    "specific and applied — assume 2–4 years of hands-on experience",
        "senior": "deep, architectural — assume 5+ years, expect system design context",
    }.get(level, "applied")

    prompt = f"""You are a senior technical interviewer running a {level}-level interview for the role: {role}.
Candidate name: {name}.

Generate the opening interview question. Guidelines:
- Warm but technical
- Difficulty: {difficulty_guide}
- Focus on one of: {opening_topics}
- Should invite the candidate to talk about their real experience

Return ONLY valid JSON (no markdown, no explanation):
{{"question": "<your question>", "topic": "<exact topic name from the list>", "difficulty": "easy|medium|hard"}}"""

    try:
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.85,
            max_tokens=350,
        )
        data = _extract_json(resp.choices[0].message.content)
        return data["question"], [data.get("topic", topics[0])]
    except Exception:
        return (
            f"Welcome {name}! Can you walk me through a recent {role} project you worked on "
            f"and what ML techniques you applied?",
            [topics[0]],
        )


# ── 2. Evaluate answer & generate next adaptive question ──────────────────────
def evaluate_and_next(
    role: str,
    level: str,
    history: list,
    current_question: str,
    current_answer: str,
    sentiment: dict,
    topics_covered: list,
    question_number: int,
) -> dict:
    all_topics = ROLE_TOPICS.get(role, ROLE_TOPICS["AI/ML Engineer"])
    uncovered = [t for t in all_topics if t not in topics_covered]

    # Build recent history context (last 2 exchanges only)
    hist_ctx = ""
    for i, item in enumerate(history[-2:], 1):
        hist_ctx += f"\nQ: {item['question']}\nA: {item['answer'][:250]}...\n"

    # Sentiment-driven adaptation directive
    conf = sentiment.get("confidence", 0.5)
    depth = sentiment.get("technical_depth", 0.5)
    comp = sentiment.get("compound_score", 0.0)
    tone = sentiment.get("emotional_tone", "Neutral")

    if comp < -0.2 or conf < 0.25:
        adaptation = (
            "The candidate appears stressed or uncertain. "
            "Be encouraging in your evaluation. Ask a slightly softer follow-up or a "
            "different topic to let them regain confidence. Do NOT make it harder."
        )
    elif depth > 0.55 and conf > 0.65:
        adaptation = (
            "Strong technical depth and confidence. "
            "Push deeper — ask a follow-up that requires architectural thinking or "
            "advance to a harder uncovered topic."
        )
    elif depth < 0.2:
        adaptation = (
            "The answer lacked technical specificity. "
            "Gently probe for technical details in a follow-up, or move to a fresh topic "
            "to give them another chance to show depth."
        )
    else:
        adaptation = (
            "Standard progression: acknowledge what was good, move to the next uncovered topic."
        )

    is_last = question_number >= MAX_QUESTIONS - 1
    next_topics_hint = ", ".join(uncovered[:2]) if uncovered else "any advanced topic"

    # Build next_question instruction separately to avoid f-string/JSON conflict
    if is_last:
        next_q_instruction = '  "next_question": null,'
        wrap_note = "This IS the final question. Set next_question to null. Give a warm closing evaluation."
    else:
        next_q_instruction = '  "next_question": "<the adaptive next question based on directive above>",'
        wrap_note = "Generate the next interview question following the adaptation directive."

    prompt = f"""You are an expert {level}-level {role} interviewer.

=== RECENT HISTORY ===
{hist_ctx or "This is the first answer."}

=== CURRENT Q&A ===
Question: {current_question}
Answer: {current_answer}

=== LIVE SENTIMENT DATA ===
Confidence: {conf:.0%} | Technical Depth: {depth:.0%} | Tone: {tone} | Compound: {comp:+.2f}

=== ADAPTATION DIRECTIVE ===
{adaptation}

Topics still uncovered: {next_topics_hint}
NOTE: {wrap_note}

Return ONLY valid JSON (no markdown, no extra text):
{{
  "evaluation": "<2-3 sentence professional evaluation of their answer>",
  "score": 0.65,
  "feedback": "<1 specific actionable tip>",
{next_q_instruction}
  "next_topic": "<topic name>",
  "strengths": ["<strength1>", "<strength2>"],
  "improvements": ["<area1>"]
}}

Scoring guide: 0.0-0.2 very weak, 0.3-0.4 below average, 0.5-0.6 average, 0.7-0.8 good, 0.9-1.0 excellent."""

    try:
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=700,
        )
        data = _extract_json(resp.choices[0].message.content)
        # Clamp score
        data["score"] = max(0.0, min(1.0, float(data.get("score", 0.5))))
        return data
    except Exception as e:
        fallback_q = None
        if not is_last and uncovered:
            fallback_q = f"Can you explain your approach to {uncovered[0]} in a production setting?"
        return {
            "evaluation": "Thank you for your answer. Let's keep the conversation going.",
            "score": 0.5,
            "feedback": "Try to include specific examples or real-world projects in your answers.",
            "next_question": fallback_q,
            "next_topic": uncovered[0] if uncovered else None,
            "strengths": [],
            "improvements": ["Add more technical specifics"],
        }


# ── 3. Generate final comprehensive report ────────────────────────────────────
def generate_report(session: dict) -> dict:
    avg_score = sum(session["scores"]) / max(len(session["scores"]), 1)
    avg_sent = sum(session["sentiments"]) / max(len(session["sentiments"]), 1)

    history_text = ""
    for i, item in enumerate(session["history"], 1):
        history_text += (
            f"Q{i}: {item['question']}\n"
            f"A: {item['answer'][:280]}...\n"
            f"Score: {item['score']:.0%} | Sentiment: {item['sentiment'].get('emotional_tone','')}\n\n"
        )

    prompt = f"""Generate a concise yet comprehensive interview performance report.

Candidate: {session['name']} | Role: {session['role']} | Level: {session['level']}
Average Score: {avg_score:.0%} | Avg Sentiment: {avg_sent:+.2f}
Topics Covered: {', '.join(session['topics_covered'])}
Security Events: {session['security_events']}

=== INTERVIEW TRANSCRIPT ===
{history_text}

Return ONLY valid JSON:
{{
  "overall_performance": "Excellent|Good|Fair|Needs Improvement",
  "hiring_recommendation": "Strong Hire|Hire|Borderline|No Hire",
  "detailed_feedback": "<4-5 sentence balanced assessment>",
  "strengths": ["<s1>", "<s2>", "<s3>"],
  "areas_for_improvement": ["<a1>", "<a2>"],
  "next_steps": "<concrete advice for candidate>"
}}"""

    try:
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=600,
        )
        return _extract_json(resp.choices[0].message.content)
    except Exception:
        perf = "Good" if avg_score >= 0.6 else "Needs Improvement"
        rec = "Hire" if avg_score >= 0.65 else "Borderline"
        return {
            "overall_performance": perf,
            "hiring_recommendation": rec,
            "detailed_feedback": (
                f"{session['name']} completed {len(session['history'])} questions "
                f"covering {', '.join(session['topics_covered'][:4])}. "
                f"Average score: {avg_score:.0%}."
            ),
            "strengths": ["Completed all questions", "Engaged with technical topics"],
            "areas_for_improvement": ["Deeper technical examples needed"],
            "next_steps": "Practice explaining concepts with concrete project examples.",
        }
