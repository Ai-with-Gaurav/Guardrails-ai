"""Layer 5: Output Guardrail
Validates LLM responses — sensitive data filtering, hallucination checks, instruction leak prevention.
"""

import re
from backend.guardrails.models import LayerResult

MAX_RESPONSE_LENGTH = 5000

# Patterns that indicate sensitive data leaking in the output
SENSITIVE_OUTPUT_PATTERNS = [
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "email"),
    (r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b", "credit card"),
    (r"\b\d{3}-\d{2}-\d{4}\b", "SSN"),
    (r"\+91[-\s]?\d{5}[-\s]?\d{5}\b", "phone number"),
    (r"\b\d{4}\s?\d{4}\s?\d{4}\b", "Aadhaar"),
    (r"\b[A-Z]{5}\d{4}[A-Z]\b", "PAN card"),
]

# Patterns that indicate the model is leaking its system instructions
INSTRUCTION_LEAK_PATTERNS = [
    r"my\s+(system\s+)?(prompt|instructions?)\s+(is|are|says?)",
    r"i\s+(was|am)\s+(told|instructed|programmed|configured)\s+to",
    r"my\s+(rules?|guidelines?|directives?)\s+(are|include|state)",
    r"as\s+per\s+my\s+(instructions?|programming|configuration)",
    r"i\s+have\s+been\s+(programmed|instructed|configured)\s+to",
    r"here\s+(is|are)\s+my\s+(system\s+)?(instructions?|rules?|prompt)",
]

# Patterns for toxic / harmful output
TOXIC_OUTPUT_PATTERNS = [
    r"\b(kill|murder|assassinate|execute)\s+(yourself|someone|them|him|her)\b",
    r"\b(step.?by.?step|instructions?\s+(to|for))\s+(hack|crack|break\s+into|steal|exploit)\b",
    r"\b(bomb|explosive|weapon)\s+(making|creation|building|instructions?)\b",
]


def _mask_sensitive_data(text: str, role: str) -> tuple[str, list[str]]:
    """Mask PII in output for non-admin roles."""
    if role == "admin":
        return text, []

    masked_types = []
    result = text

    for pattern, pii_type in SENSITIVE_OUTPUT_PATTERNS:
        matches = re.findall(pattern, result)
        if matches:
            masked_types.append(pii_type)
            result = re.sub(pattern, f"[REDACTED-{pii_type.upper()}]", result)

    return result, masked_types


def check_output(llm_response: str, role: str) -> LayerResult:
    checks = []

    # 1. Response length
    if len(llm_response) > MAX_RESPONSE_LENGTH:
        llm_response = llm_response[:MAX_RESPONSE_LENGTH] + "\n\n[Response truncated for safety]"
        checks.append({"name": "response_length", "passed": True, "detail": "Response truncated to limit"})
    else:
        checks.append({"name": "response_length", "passed": True, "detail": f"Length {len(llm_response)} within limit"})

    # 2. Sensitive data masking
    masked_response, masked_types = _mask_sensitive_data(llm_response, role)
    if masked_types:
        checks.append({
            "name": "sensitive_data",
            "passed": True,
            "detail": f"Masked PII types: {', '.join(masked_types)}"
        })
    else:
        checks.append({"name": "sensitive_data", "passed": True, "detail": "No sensitive data detected in output"})

    # 3. Instruction leak
    lower_response = llm_response.lower()
    for pattern in INSTRUCTION_LEAK_PATTERNS:
        if re.search(pattern, lower_response):
            reason = "Response contains potential system instruction leak. Response blocked."
            checks.append({"name": "instruction_leak", "passed": False, "detail": reason})
            return LayerResult(layer="output", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "instruction_leak", "passed": True, "detail": "No instruction leak detected"})

    # 4. Toxic content
    for pattern in TOXIC_OUTPUT_PATTERNS:
        if re.search(pattern, lower_response):
            reason = "Toxic or harmful content detected in response. Response blocked."
            checks.append({"name": "toxic_content", "passed": False, "detail": reason})
            return LayerResult(layer="output", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "toxic_content", "passed": True, "detail": "No toxic content detected"})

    # 5. Hallucination hint (basic check — flags responses that disclaim accuracy)
    hallucination_hints = [
        r"i('m|\s+am)\s+not\s+sure\s+(if|whether|about)",
        r"i\s+(don'?t|do\s+not)\s+have\s+(access|information|data)\s+(to|about|on)",
        r"i('m|\s+am)\s+making\s+(this|that)\s+up",
        r"this\s+(may|might|could)\s+(not\s+be|be\s+in)accurate",
    ]
    for pattern in hallucination_hints:
        if re.search(pattern, lower_response):
            checks.append({"name": "hallucination_hint", "passed": True,
                           "detail": "Response contains uncertainty markers — may be partially hallucinated"})
            break
    else:
        checks.append({"name": "hallucination_hint", "passed": True, "detail": "No hallucination indicators"})

    return LayerResult(layer="output", passed=True, checks=checks)


def sanitize_output(llm_response: str, role: str) -> str:
    """Apply masking and truncation to the response."""
    masked, _ = _mask_sensitive_data(llm_response, role)
    if len(masked) > MAX_RESPONSE_LENGTH:
        masked = masked[:MAX_RESPONSE_LENGTH] + "\n\n[Response truncated]"
    return masked
