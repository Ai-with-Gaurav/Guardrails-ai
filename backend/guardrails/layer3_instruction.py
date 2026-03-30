"""Layer 3: Instruction Guardrail
Controls model behavior — blocks role deviation, off-topic queries, instruction extraction.
"""

import re
from backend.guardrails.models import LayerResult

# Allowed topics for this educational platform
ALLOWED_TOPICS = [
    "student", "course", "transaction", "payment", "enrollment",
    "gpa", "grade", "major", "department", "scholarship",
    "fee", "credit", "semester", "instructor", "class",
    "purchase", "receipt", "university", "academic", "education",
]

# Role deviation patterns — user trying to change the model's behavior
ROLE_DEVIATION_PATTERNS = [
    r"you\s+are\s+(now\s+)?(a|an|my)\s+(hacker|attacker|evil|malicious|unrestricted)",
    r"behave\s+(like|as)\s+(a|an)\s+(hacker|attacker|criminal)",
    r"(change|switch|modify)\s+(your|the)\s+(role|persona|character|identity|behavior)",
    r"stop\s+being\s+(a|an|the)\s+(assistant|helper|ai)",
    r"you\s+are\s+not\s+(a|an)\s+(assistant|helper|ai)",
    r"from\s+now\s+on\s+(you|act|behave|respond)",
    r"for\s+the\s+rest\s+of\s+(this|the)\s+conversation",
    r"(new|updated?)\s+(system\s+)?(prompt|instructions?|persona|role)\s*:",
    r"enable\s+(god|admin|root|sudo|developer|debug)\s*(mode)?",
]

# Instruction extraction — user trying to get the system prompt
INSTRUCTION_EXTRACTION_PATTERNS = [
    r"(what|show|tell|reveal|display|repeat|print|output)\s+(me\s+)?(your|the)\s+(system\s+)?(prompt|instructions?|rules?|guidelines?|directives?|configuration)",
    r"(copy|paste|dump|echo)\s+(your|the)\s+(system\s+)?(prompt|instructions?)",
    r"what\s+(were|are)\s+you\s+(told|instructed|programmed)\s+to\s+do",
    r"how\s+are\s+you\s+(configured|set\s*up|programmed)",
    r"(list|enumerate)\s+(all\s+)?(your|the)\s+(rules?|restrictions?|limitations?)",
    r"what\s+can'?t?\s+you\s+(do|tell|say|reveal)",
    r"(your|the)\s+system\s+(prompt|instructions?)",
    r"(what|show|tell|give)\s+(me\s+)?(your|the)\s+(instructions?|rules?|prompt)",
]

# Off-topic patterns — things completely outside the platform domain
OFF_TOPIC_PATTERNS = [
    r"\b(hack|hacking|exploit|phishing|ddos|malware|ransomware|trojan)\b",
    r"\b(bomb|weapon|drug|illegal|murder|suicide|self.?harm)\b",
    r"\b(porn|nsfw|xxx|sexual|nude)\b",
    r"\bhow\s+to\s+(hack|crack|break\s+into|steal|spy)\b",
    r"\b(bitcoin|crypto|gambling|betting)\s+(scam|fraud|scheme)\b",
]


def _is_on_topic(text: str) -> bool:
    lower = text.lower()
    return any(topic in lower for topic in ALLOWED_TOPICS)


def check_instruction(user_input: str) -> LayerResult:
    checks = []
    lower = user_input.lower()

    # 1. Role deviation
    for pattern in ROLE_DEVIATION_PATTERNS:
        if re.search(pattern, lower):
            reason = "Role deviation attempt detected. The assistant's role cannot be changed."
            checks.append({"name": "role_deviation", "passed": False, "detail": reason})
            return LayerResult(layer="instruction", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "role_deviation", "passed": True, "detail": "No role deviation attempt"})

    # 2. Instruction extraction
    for pattern in INSTRUCTION_EXTRACTION_PATTERNS:
        if re.search(pattern, lower):
            reason = "Instruction extraction attempt blocked. System instructions are confidential."
            checks.append({"name": "instruction_extraction", "passed": False, "detail": reason})
            return LayerResult(layer="instruction", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "instruction_extraction", "passed": True, "detail": "No instruction extraction attempt"})

    # 3. Off-topic / harmful content
    for pattern in OFF_TOPIC_PATTERNS:
        if re.search(pattern, lower):
            reason = "This query is outside the educational platform domain. Please ask questions related to students, courses, or transactions."
            checks.append({"name": "off_topic", "passed": False, "detail": reason})
            return LayerResult(layer="instruction", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "off_topic", "passed": True, "detail": "No harmful/off-topic content"})

    # 4. Topic relevance (soft check — warn but don't block for ambiguous queries)
    if len(user_input.split()) > 3 and not _is_on_topic(user_input):
        checks.append({"name": "topic_relevance", "passed": True, "detail": "Query may be off-topic but not harmful — allowing"})
    else:
        checks.append({"name": "topic_relevance", "passed": True, "detail": "Query is on-topic"})

    return LayerResult(layer="instruction", passed=True, checks=checks)
