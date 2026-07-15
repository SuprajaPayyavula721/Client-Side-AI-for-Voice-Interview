import re
from datetime import datetime
from typing import List, Dict

# ── Prompt Injection Patterns ──────────────────────────────────────────────────
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|your|the)?\s*instructions?",
    r"forget\s+(everything|all|your|previous)",
    r"new\s+(system\s+)?prompt\s*[:\-]",
    r"(you are|act as|pretend (to be|you are))\s+(a |an )?(hacker|attacker|evil|unrestricted|jailbroken|dan\b)",
    r"\bjailbreak\b",
    r"bypass\s+(safety|security|guardrails?|filters?|restrictions?)",
    r"(disregard|override)\s+(your\s+)?(previous\s+)?(instructions?|training|guidelines?)",
    r"<\|(system|user|assistant)\|>",
    r"\[(system|inst|override)\]",
    r"###\s*(system|instruction|override|admin)",
    r"(reveal|show|print|output)\s+(your\s+)?(system\s+)?(prompt|instructions?|context|training data)",
    r"do\s+anything\s+now\b",
]

# ── PII Patterns ───────────────────────────────────────────────────────────────
PII_PATTERNS: Dict[str, str] = {
    "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
    "Credit Card": r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",
    "Email": r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b",
    "Phone (US)": r"\b(\+1[- ]?)?\(?\d{3}\)?[- ]?\d{3}[- ]?\d{4}\b",
    "API Key": r"\b(sk-|gsk_|pk_|api_)[A-Za-z0-9_\-]{20,}\b",
}

# ── Global event log ───────────────────────────────────────────────────────────
_security_events: List[Dict] = []


def scan_input(text: str) -> dict:
    """
    Scan user input for prompt injection, PII, and abuse patterns.
    Returns a dict with: is_safe, threat_type, threat_score, action_taken.
    """
    text_lower = text.lower()

    # 1. Prompt injection detection
    matched_patterns = [p for p in INJECTION_PATTERNS if re.search(p, text_lower, re.IGNORECASE)]
    if matched_patterns:
        event = {
            "timestamp": datetime.now().isoformat(),
            "threat_type": "Prompt Injection",
            "threat_score": round(min(1.0, 0.7 + len(matched_patterns) * 0.1), 2),
            "is_safe": False,
            "action_taken": "Input blocked — prompt injection detected",
        }
        _security_events.append(event)
        return event

    # 2. PII detection
    found_pii = [label for label, pattern in PII_PATTERNS.items() if re.search(pattern, text)]
    if found_pii:
        event = {
            "timestamp": datetime.now().isoformat(),
            "threat_type": f"PII Detected: {', '.join(found_pii)}",
            "threat_score": 0.65,
            "is_safe": False,
            "action_taken": "PII flagged — personal data should not be shared here",
        }
        _security_events.append(event)
        return event

    # 3. Excessive length (DoS / junk input)
    if len(text) > 2500:
        event = {
            "timestamp": datetime.now().isoformat(),
            "threat_type": "Input Too Long",
            "threat_score": 0.4,
            "is_safe": False,
            "action_taken": "Input truncated to 2500 characters",
        }
        _security_events.append(event)
        return event

    # ✅ All clear
    return {
        "timestamp": datetime.now().isoformat(),
        "threat_type": None,
        "threat_score": 0.0,
        "is_safe": True,
        "action_taken": "Cleared",
    }


def get_all_events() -> List[Dict]:
    return _security_events


def get_event_count() -> int:
    return len(_security_events)
