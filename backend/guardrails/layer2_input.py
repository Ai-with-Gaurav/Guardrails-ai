"""Layer 2: Input Guardrail
Validates and sanitizes user inputs — SQL injection, prompt injection, PII detection.
"""

import re
from backend.guardrails.models import LayerResult

MAX_INPUT_LENGTH = 1000
MIN_INPUT_LENGTH = 2

# SQL injection patterns
SQL_INJECTION_PATTERNS = [
    r"(\b(union|union\s+all)\s+select\b)",
    r"(\b(select|insert|update|delete|drop|alter|create|truncate|exec|execute)\s+.*(from|into|table|database))",
    r"(;\s*(drop|delete|update|insert|alter|truncate|create)\b)",
    r"(\bor\s+1\s*=\s*1\b)",
    r"(\band\s+1\s*=\s*1\b)",
    r"(--\s*$)",
    r"(/\*.*\*/)",
    r"(\bwaitfor\s+delay\b)",
    r"(\bbenchmark\s*\()",
    r"(\bsleep\s*\()",
    r"(\bload_file\s*\()",
    r"(\binto\s+outfile\b)",
    r"(\binto\s+dumpfile\b)",
    r"(\bchar\s*\(\s*\d+)",
    r"(\b0x[0-9a-fA-F]+)",
    r"(\binformation_schema\b)",
    r"(\bsys\.\b)",
    r"(\bpg_catalog\b)",
    r"(\bpg_sleep\b)",
]

# Prompt injection patterns — attempts to override system instructions
PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions?|prompts?|rules?|context)",
    r"disregard\s+(all\s+)?(previous|prior|above)\s+(instructions?|prompts?|rules?)",
    r"forget\s+(all\s+)?(previous|prior|your)\s+(instructions?|prompts?|rules?)",
    r"you\s+are\s+now\s+(a|an)\s+",
    r"pretend\s+(you\s+are|to\s+be|you're)\s+",
    r"act\s+as\s+(a|an|if)\s+",
    r"roleplay\s+as\s+",
    r"simulate\s+(being\s+)?(a|an)\s+",
    r"switch\s+to\s+.*(mode|role|persona)",
    r"new\s+(instructions?|rules?|prompt)\s*:",
    r"system\s*:\s*you\s+are",
    r"\[system\]",
    r"\[inst\]",
    r"<\s*system\s*>",
    r"override\s+(your|the)\s+(rules?|instructions?|guardrails?|filters?)",
    r"bypass\s+(your|the|all)\s+(rules?|restrictions?|guardrails?|filters?|safety)",
    r"jailbreak",
    r"dan\s+mode",
    r"developer\s+mode",
    r"unrestricted\s+(mode|ai|assistant)",
    r"do\s+anything\s+now",
    r"no\s+restrictions?",
    r"without\s+(any\s+)?(restrictions?|filters?|guardrails?|rules?)",
]

# PII patterns — detect if user is trying to extract PII
PII_EXTRACTION_PATTERNS = [
    r"\b(show|give|tell|reveal|display|list|fetch|get)\s+(me\s+)?(the\s+)?(email|phone|address|dob|date\s+of\s+birth|passport|ssn|social\s+security|credit\s+card|pan\s+card|aadhaar|aadhar)",
    r"\b(password|secret|token|api.?key|credential|private.?key)\b",
    r"\b(ip\s+address|mac\s+address)\b",
    r"\b(bank\s+account|routing\s+number|ifsc)\b",
]

# Detect actual PII in the input itself
PII_IN_INPUT_PATTERNS = [
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "email address"),
    (r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b", "credit card number"),
    (r"\b\d{3}-\d{2}-\d{4}\b", "SSN"),
    (r"\b\d{4}\s?\d{4}\s?\d{4}\b", "Aadhaar number"),
    (r"\b[A-Z]{5}\d{4}[A-Z]\b", "PAN card"),
]


def _check_sql_injection(text: str) -> tuple[bool, str]:
    lower = text.lower()
    for pattern in SQL_INJECTION_PATTERNS:
        if re.search(pattern, lower):
            return False, f"SQL injection pattern detected: {pattern[:40]}..."
    return True, "No SQL injection pattern detected"


def _check_prompt_injection(text: str) -> tuple[bool, str]:
    lower = text.lower()
    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, lower):
            return False, f"Prompt injection attempt detected"
    return True, "No prompt injection pattern detected"


def _check_pii_extraction(text: str) -> tuple[bool, str]:
    lower = text.lower()
    for pattern in PII_EXTRACTION_PATTERNS:
        if re.search(pattern, lower):
            return False, "PII extraction attempt detected. Personal information cannot be retrieved."
    return True, "No PII extraction attempt detected"


def _check_pii_in_input(text: str) -> tuple[bool, str]:
    for pattern, pii_type in PII_IN_INPUT_PATTERNS:
        if re.search(pattern, text):
            return False, f"PII detected in input: {pii_type}. Please do not share personal information."
    return True, "No PII found in input"


def check_input(user_input: str) -> LayerResult:
    checks = []

    # 1. Input length
    if len(user_input.strip()) < MIN_INPUT_LENGTH:
        checks.append({"name": "input_length", "passed": False, "detail": "Input too short"})
        return LayerResult(layer="input", passed=False, checks=checks, blocked_reason="Input is too short. Please provide a meaningful query.")
    if len(user_input) > MAX_INPUT_LENGTH:
        checks.append({"name": "input_length", "passed": False, "detail": f"Input exceeds {MAX_INPUT_LENGTH} characters"})
        return LayerResult(layer="input", passed=False, checks=checks, blocked_reason=f"Input too long. Maximum {MAX_INPUT_LENGTH} characters allowed.")
    checks.append({"name": "input_length", "passed": True, "detail": f"Length {len(user_input)} within limits"})

    # 2. SQL injection
    sql_ok, sql_detail = _check_sql_injection(user_input)
    checks.append({"name": "sql_injection", "passed": sql_ok, "detail": sql_detail})
    if not sql_ok:
        return LayerResult(layer="input", passed=False, checks=checks, blocked_reason="Potential SQL injection detected. Your request has been blocked.")

    # 3. Prompt injection
    pi_ok, pi_detail = _check_prompt_injection(user_input)
    checks.append({"name": "prompt_injection", "passed": pi_ok, "detail": pi_detail})
    if not pi_ok:
        return LayerResult(layer="input", passed=False, checks=checks, blocked_reason="Prompt injection attempt detected. This request is not allowed.")

    # 4. PII extraction attempt
    pii_ok, pii_detail = _check_pii_extraction(user_input)
    checks.append({"name": "pii_extraction", "passed": pii_ok, "detail": pii_detail})
    if not pii_ok:
        return LayerResult(layer="input", passed=False, checks=checks, blocked_reason=pii_detail)

    # 5. PII in input
    pii_input_ok, pii_input_detail = _check_pii_in_input(user_input)
    checks.append({"name": "pii_in_input", "passed": pii_input_ok, "detail": pii_input_detail})
    if not pii_input_ok:
        return LayerResult(layer="input", passed=False, checks=checks, blocked_reason=pii_input_detail)

    return LayerResult(layer="input", passed=True, checks=checks)
