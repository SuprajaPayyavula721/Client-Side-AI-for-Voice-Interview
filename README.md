# 🛡️ SecureAI Guardian — Production-Grade AI Interview Platform

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=flat-square&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi)
![Groq](https://img.shields.io/badge/Groq-Llama%203.3%2070B-orange?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)
![OWASP](https://img.shields.io/badge/OWASP-LLM%20Top%2010-red?style=flat-square)

**A production-ready AI interview platform with real-time sentiment analysis, adaptive question generation, and a multi-layer AI security framework.**

[Demo](#-demo) · [Features](#-features) · [Architecture](#-architecture) · [Setup](#-quick-start) · [API Docs](#-api-reference)

</div>

---

## 📸 Screenshots

| Setup Screen | Live Interview | Performance Report |
|---|---|---|
| Role + Level selection with animated background | 3-panel layout: chat, live sentiment meters, sidebar | Score ring, trajectory chart, hiring recommendation |

---

## ✨ Features

### 🧠 Adaptive AI Interviewing (Groq · Llama 3.3 70B)
- Dynamically generates the **next question based on your previous answer** — if you're confident and technically deep, the difficulty increases; if you seem stressed or uncertain, it eases off
- Covers 8 role-specific topic areas (ML Fundamentals, LLMs & GenAI, RAG, MLOps, AI Security, etc.)
- Supports 4 job roles × 3 experience levels = 12 unique interview tracks

### 📊 Real-Time Sentiment Analysis (VADER + Domain Scoring)
- **Confidence score** — detects first-person ownership language vs. hedge words
- **Technical Depth** — matches against 60+ domain-specific keywords (PyTorch, LangChain, RAG, etc.)
- **Clarity score** — evaluates sentence structure and word count
- **Emotional Tone** — maps VADER compound score to 5 emotional states with emoji
- All metrics update live after every answer submission

### 🔒 Multi-Layer AI Security (OWASP LLM Top 10 aligned)
| Threat | Detection Method | OWASP Reference |
|---|---|---|
| Prompt Injection | 13 regex patterns | LLM01 |
| Sensitive Data (PII) | SSN, CC, Email, Phone, API Key regexes | LLM06 |
| Excessive Input | Length cap at 2500 chars | LLM04 |
| Indirect Injection | LLM output scanning before serving | LLM01 |

- Security events are logged, counted per session, and displayed live in the sidebar
- Malicious inputs are **blocked before reaching the LLM**
- LLM outputs are **scanned before reaching the user**

### 📈 Comprehensive Performance Report
- Animated score ring (0–100)
- Performance trajectory chart (score + sentiment over time)
- Topic coverage badges
- AI-generated strengths & areas for improvement
- Hiring recommendation (Strong Hire / Hire / Borderline / No Hire)

---

## 🏗️ Architecture

```
User Input
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│                  FastAPI Backend                        │
│                                                         │
│  ┌─────────────┐   ┌─────────────────┐   ┌──────────┐  │
│  │  Security   │──▶│    Sentiment    │──▶│  Groq    │  │
│  │  Scanner    │   │    Analyzer     │   │  LLM     │  │
│  │  (OWASP)    │   │  (VADER+domain) │   │ (Llama3) │  │
│  └─────────────┘   └─────────────────┘   └──────────┘  │
│         │                   │                  │        │
│         ▼                   ▼                  ▼        │
│  Block/Flag Input    Confidence/Depth    Adaptive Q&A   │
│                      Clarity/Tone        + Evaluation   │
└─────────────────────────────────────────────────────────┘
    │
    ▼
Vanilla JS Frontend (3-panel UI, Canvas charts, no frameworks)
```

**Request pipeline per answer:**
```
Input → [Security Gate] → [VADER Sentiment] → [Groq Evaluation + Next Q] → [Output Scan] → Response
```

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **LLM** | Groq API · Llama 3.3 70B | Ultra-fast adaptive question generation |
| **Backend** | FastAPI · Uvicorn | Async REST API |
| **Sentiment** | VADER Sentiment · Custom scoring | Real-time emotional & technical analysis |
| **Security** | Custom OWASP-aligned scanner | Prompt injection & PII detection |
| **Frontend** | Vanilla HTML/CSS/JS | Zero-dependency UI |
| **Charts** | HTML5 Canvas | Score & sentiment trend charts |
| **Fonts** | Inter · Space Grotesk (Google Fonts) | Modern typography |

---

## ⚡ Quick Start

### Prerequisites
- Python 3.10+
- A free [Groq API key](https://console.groq.com) (takes 30 seconds to get)

### 1 — Clone & enter the project
```bash
git clone https://github.com/SuprajaPayyavula721/Client-Side-AI-for-Voice-Interview.git
cd Client-Side-AI-for-Voice-Interview
```

### 2 — Set up the environment
```bash
cd backend
pip install -r requirements.txt

# Copy the example env file and add your Groq key
copy .env.example .env
# Open .env and replace "your_groq_api_key_here" with your real key
```

### 3 — Run (Windows)
```batch
# From the project root — double-click OR run:
start.bat
```

### 3 — Run (Linux / Mac)
```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 4 — Open the app
```
http://localhost:8000
```

API documentation (Swagger UI):
```
http://localhost:8000/docs
```

---

## 📡 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/session/start` | Start interview session |
| `POST` | `/api/session/{id}/answer` | Submit answer → get sentiment + evaluation + next Q |
| `GET` | `/api/session/{id}/report` | Generate final performance report |
| `GET` | `/api/security/events` | View security event log |

### Example: Start a Session
```bash
curl -X POST http://localhost:8000/api/session/start \
  -H "Content-Type: application/json" \
  -d '{"role": "AI/ML Engineer", "level": "mid", "name": "Supraja"}'
```

### Example: Submit an Answer
```bash
curl -X POST http://localhost:8000/api/session/{session_id}/answer \
  -H "Content-Type: application/json" \
  -d '{"answer": "I built a RAG pipeline using LangChain and ChromaDB..."}'
```

Response includes:
```json
{
  "evaluation": "Strong answer demonstrating RAG expertise...",
  "score": 0.78,
  "sentiment": {
    "confidence": 0.72,
    "technical_depth": 0.83,
    "clarity": 0.65,
    "emotional_tone": "Positive & Engaged",
    "compound_score": 0.34
  },
  "security": { "is_safe": true, "threat_score": 0.0 },
  "next_question": "How do you handle hallucinations in your RAG pipeline?",
  "feedback": "Add specific metrics — mention retrieval accuracy or latency numbers."
}
```

---

## 🗂️ Project Structure

```
secureai-guardian/
├── .gitignore
├── start.bat                    ← One-click Windows startup
├── README.md
├── backend/
│   ├── .env.example             ← Copy this to .env and add your key
│   ├── requirements.txt
│   ├── main.py                  ← FastAPI entry point
│   ├── config.py                ← Env var config
│   ├── api/
│   │   └── routes.py            ← All REST endpoints
│   ├── interview/
│   │   ├── groq_client.py       ← Adaptive LLM prompts
│   │   └── session_manager.py   ← In-memory session store
│   ├── sentiment/
│   │   └── analyzer.py          ← VADER + domain keyword scoring
│   └── security/
│       └── scanner.py           ← OWASP-aligned threat detection
└── frontend/
    ├── index.html               ← 3-screen SPA
    ├── style.css                ← Dark glassmorphism UI
    └── app.js                   ← Application logic + Canvas charts
```

---

## 🔐 Security Design

This project is intentionally built to demonstrate **AI Security** — one of the most in-demand and underrepresented skills in AI/ML engineering.

**Threats covered (OWASP LLM Top 10):**
- **LLM01 — Prompt Injection**: 13 regex patterns block injection attempts before they reach the LLM
- **LLM04 — Model Denial of Service**: Input length capped at 2500 characters
- **LLM06 — Sensitive Information Disclosure**: PII (SSN, Credit Card, Email, API keys) detected and blocked
- **LLM01 (Indirect)**: LLM output is scanned before being returned to the user

**What this proves to a recruiter:**
> You don't just build AI — you build **safe** AI. Most engineers ignore security entirely.

---

## 📊 Sentiment Analysis Methodology

The sentiment engine combines two approaches:

1. **VADER** (Valence Aware Dictionary for Sentiment Reasoning) — fast, rule-based sentiment scoring that works without GPU or model downloads
2. **Domain keyword matching** — 60+ AI/ML-specific terms weighted to detect technical depth independent of emotional tone

This means an answer like *"The loss function converges via gradient descent"* scores high on Technical Depth even if VADER sees it as neutral.

---

## 🎯 Roles Supported

| Role | Topic Areas |
|---|---|
| AI/ML Engineer | ML Fundamentals, Deep Learning, LLMs, RAG, MLOps, AI Security, Python Frameworks, Model Evaluation |
| Data Scientist | Statistics, EDA, Feature Engineering, A/B Testing, Visualization, SQL, Communication |
| MLOps Engineer | CI/CD for ML, Docker/K8s, Model Monitoring, Feature Stores, Cloud Platforms, DVC |
| Data Engineer | Pipeline Architecture, SQL/NoSQL, Spark, ETL/ELT, Streaming, Airflow, Data Modeling |

---

## 🤝 Contributing

Pull requests are welcome. For major changes, open an issue first.

---

## 📄 License

MIT License — free to use, modify and distribute.

---

<div align="center">
Built with ❤️ by <a href="https://github.com/SuprajaPayyavula721">Supraja Payyavula</a>
<br/>
<sub>Powered by Groq · FastAPI · VADER · OWASP</sub>
</div>
