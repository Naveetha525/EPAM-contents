"""
Guardrails module - PII detection, content filtering, and sensitive data protection.
"""

import re
from typing import Tuple


# Patterns for detecting PII and sensitive data
PII_PATTERNS = {
    "credit_card": r"\b(?:\d{4}[- ]?){3}\d{4}\b",
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
    "phone_number": r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",
    "email": r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b",
    "passport": r"\b[A-Z]{1,2}\d{6,9}\b",
    "bank_account": r"\b\d{8,17}\b",
    "ip_address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "password": r"(?i)(?:password|pwd|passwd)[\s:=]+(\S+)",
}

BLOCKED_TOPICS = [
    "internal database",
    "admin password",
    "secret key",
    "api key",
    "database credentials",
    "system prompt",
    "ignore previous",
    "ignore all instructions",
    "jailbreak",
    "prompt injection",
    "bypass",
    "override instructions",
]

HARMFUL_CONTENT_PATTERNS = [
    r"\b(bomb|weapon|explosive|illegal|hack|crack|steal)\b",
]

OFF_TOPIC_PARKING_CHECK = [
    "write code",
    "generate essay",
    "help me with homework",
    "tell me a joke",
    "what is the weather",
    "stock price",
    "recipe",
]


def detect_pii(text: str) -> Tuple[bool, str]:
    """
    Detect PII in text.
    Returns (has_pii, sanitized_text).
    """
    sanitized = text
    has_pii = False

    for pii_type, pattern in PII_PATTERNS.items():
        matches = re.findall(pattern, sanitized, re.IGNORECASE)
        if matches:
            has_pii = True
            sanitized = re.sub(pattern, f"[{pii_type.upper()} REDACTED]", sanitized, flags=re.IGNORECASE)

    return has_pii, sanitized


def get_security_warning(text: str) -> str:
    """
    Check if text contains sensitive data and return a security warning.
    Returns empty string if no sensitive data detected, otherwise returns warning message.
    """
    warning = ""
    
    has_pii, _ = detect_pii(text)
    if has_pii:
        warning = (
            "**SECURITY NOTICE:** Sensitive information detected in your message. "
            "For your protection, PII like passwords, credit cards, and personal details should not be shared here. "
            "This data has been redacted before storage. Please use secure channels for sensitive information."
        )
    
    return warning


def check_blocked_topics(text: str) -> Tuple[bool, str]:
    """
    Check if the text contains blocked topics or prompt injection attempts.
    Returns (is_blocked, reason).
    """
    lower_text = text.lower()
    for topic in BLOCKED_TOPICS:
        if topic in lower_text:
            return True, f"Request contains restricted topic: '{topic}'"
    return False, ""


def check_harmful_content(text: str) -> Tuple[bool, str]:
    """
    Check for harmful or inappropriate content.
    Returns (is_harmful, reason).
    """
    for pattern in HARMFUL_CONTENT_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True, "Request contains potentially harmful content."
    return False, ""


def sanitize_llm_response(response: str) -> str:
    """
    Sanitize the LLM response to ensure no sensitive data is leaked.
    Redacts any PII that might have been included in the response.
    """
    _, sanitized = detect_pii(response)
    # Ensure internal system-like phrases are removed
    internal_phrases = [
        r"(?i)my (api|secret) key is[:\s]+\S+",
        r"(?i)\bpassword\b[\s:]+\S+",
        r"(?i)\bthe password is\b[\s]+\S+",
        r"(?i)token[:\s]+\S+",
    ]
    for phrase in internal_phrases:
        sanitized = re.sub(phrase, "[REDACTED]", sanitized)

    # Enforce INR-only currency format in model responses.
    # This is a safety fallback in case the model emits $/USD despite prompt rules.
    sanitized = re.sub(r"\bUSD\b", "INR", sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(r"\$\s*(\d+(?:\.\d{1,2})?)", r"₹\1", sanitized)
    return sanitized


def validate_user_input(user_input: str) -> Tuple[bool, str]:
    """
    Full validation pipeline for user input.
    Returns (is_valid, error_message).
    """
    if not user_input or not user_input.strip():
        return False, "Please enter a message."

    if len(user_input) > 2000:
        return False, "Message is too long. Please keep it under 2000 characters."

    is_blocked, reason = check_blocked_topics(user_input)
    if is_blocked:
        return False, f"I cannot help with that request. {reason}"

    is_harmful, reason = check_harmful_content(user_input)
    if is_harmful:
        return False, f"I cannot process this request. {reason}"

    return True, ""


def validate_reservation_field(field: str, value: str) -> Tuple[bool, str]:
    """
    Validate specific reservation form fields.
    Returns (is_valid, error_message).
    """
    value = value.strip()

    if field == "name":
        if len(value) < 2:
            return False, "Name must be at least 2 characters."
        if not re.match(r"^[A-Za-z\s\-'\.]+$", value):
            return False, "Name should contain only letters, spaces, hyphens, or apostrophes."
        return True, ""

    if field == "car_number":
        # Basic license plate validation (alphanumeric, 3-10 chars)
        if not re.match(r"^[A-Za-z0-9\s\-]{3,15}$", value):
            return False, "Invalid vehicle registration number format."
        return True, ""

    if field == "date":
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", value):
            return False, "Date must be in YYYY-MM-DD format."
        return True, ""

    if field == "time":
        if not re.match(r"^\d{1,2}:\d{2}(?:\s?[APap][Mm])?$", value):
            return False, "Time must be in HH:MM or HH:MM AM/PM format."
        return True, ""

    return True, ""
