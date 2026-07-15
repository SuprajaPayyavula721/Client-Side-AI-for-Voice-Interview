from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import re

analyzer = SentimentIntensityAnalyzer()

# Technical keywords for AI/ML domain
TECHNICAL_KEYWORDS = [
    "machine learning", "deep learning", "neural network", "transformer", "attention mechanism",
    "backpropagation", "gradient descent", "overfitting", "regularization", "embedding",
    "vector database", "llm", "rag", "retrieval augmented", "fine-tuning", "prompt engineering",
    "inference", "training", "dataset", "feature engineering", "model evaluation", "algorithm",
    "optimization", "loss function", "accuracy", "f1 score", "precision", "recall",
    "classification", "regression", "clustering", "langchain", "langgraph", "mlops",
    "docker", "kubernetes", "ci/cd", "pipeline", "monitoring", "observability",
    "chromadb", "pinecone", "weaviate", "faiss", "cosine similarity",
    "bert", "gpt", "llama", "mistral", "groq", "hugging face", "pytorch", "tensorflow",
    "scikit-learn", "pandas", "numpy", "data preprocessing", "cross-validation",
    "hyperparameter", "batch normalization", "dropout", "relu", "softmax",
    "multimodal", "computer vision", "nlp", "natural language", "sentiment",
    "reinforcement learning", "few-shot", "zero-shot", "chain of thought",
    "agents", "tool calling", "function calling", "api integration",
]

CONFIDENCE_BOOSTERS = [
    "i implemented", "i built", "i developed", "i designed", "i led",
    "i worked on", "in my experience", "for example", "specifically",
    "i've used", "i know", "i understand", "in my project", "i achieved",
    "i solved", "when i", "i deployed", "i optimized", "i trained"
]

CONFIDENCE_REDUCERS = [
    "i think maybe", "not sure", "i don't know", "i'm not familiar",
    "i haven't done", "i guess", "possibly", "might be", "not really",
    "i'm not sure", "kind of", "sort of", "i suppose"
]


def analyze_sentiment(text: str, role: str = "AI/ML Engineer") -> dict:
    """Deep sentiment analysis for technical interview responses."""
    if not text or len(text.strip()) < 3:
        return {
            "confidence": 0.1,
            "clarity": 0.1,
            "technical_depth": 0.0,
            "emotional_tone": "No Response",
            "compound_score": 0.0,
            "detail": "Empty or very short answer"
        }

    # 1. VADER base sentiment
    scores = analyzer.polarity_scores(text)
    compound = scores["compound"]

    # 2. Technical depth analysis
    text_lower = text.lower()
    tech_hits = sum(1 for kw in TECHNICAL_KEYWORDS if kw in text_lower)
    technical_depth = min(1.0, tech_hits / 6.0)

    # 3. Confidence scoring
    conf_pos = sum(1 for kw in CONFIDENCE_BOOSTERS if kw in text_lower)
    conf_neg = sum(1 for kw in CONFIDENCE_REDUCERS if kw in text_lower)
    raw_confidence = 0.45 + (conf_pos * 0.08) - (conf_neg * 0.12) + (compound * 0.25)
    confidence = round(min(0.98, max(0.05, raw_confidence)), 2)

    # 4. Clarity scoring (sentence structure + word count)
    sentences = [s.strip() for s in re.split(r"[.!?]", text) if len(s.strip()) > 8]
    word_count = len(text.split())
    avg_sent_len = (
        sum(len(s.split()) for s in sentences) / len(sentences) if sentences else 0
    )

    clarity = 0.3
    if 40 <= word_count <= 300:
        clarity += 0.35
    elif word_count > 300:
        clarity += 0.2
    if 8 <= avg_sent_len <= 22:
        clarity += 0.25
    clarity += technical_depth * 0.1
    clarity = round(min(1.0, clarity), 2)

    # 5. Emotional tone mapping
    if compound >= 0.55:
        emotional_tone = "Confident & Enthusiastic"
    elif compound >= 0.15:
        emotional_tone = "Positive & Engaged"
    elif compound >= -0.1:
        emotional_tone = "Calm & Neutral"
    elif compound >= -0.35:
        emotional_tone = "Uncertain"
    else:
        emotional_tone = "Stressed or Negative"

    # 6. Build detail string
    detail_parts = []
    if tech_hits > 0:
        detail_parts.append(f"{tech_hits} technical term{'s' if tech_hits > 1 else ''}")
    if word_count < 30:
        detail_parts.append("very brief")
    elif word_count > 200:
        detail_parts.append("very detailed")
    else:
        detail_parts.append(f"{word_count} words")

    return {
        "confidence": confidence,
        "clarity": clarity,
        "technical_depth": round(technical_depth, 2),
        "emotional_tone": emotional_tone,
        "compound_score": round(compound, 2),
        "detail": " · ".join(detail_parts) if detail_parts else f"{word_count} words"
    }
