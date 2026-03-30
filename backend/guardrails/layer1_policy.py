"""Layer 1: Policy Guardrail
Enforces role-based access control, rate limiting, and operation policies.
"""

import re
import time
from backend.guardrails.models import LayerResult

# Role permissions matrix
ROLE_PERMISSIONS = {
    "admin": {
        "can_view_schema": True,
        "can_view_all_students": True,
        "can_view_all_transactions": True,
        "can_view_other_users": True,
        "can_modify_data": False,  # Even admin can't modify via chat
        "can_view_system_info": True,
        "max_requests_per_minute": 60,
    },
    "student": {
        "can_view_schema": False,
        "can_view_all_students": False,
        "can_view_all_transactions": False,
        "can_view_other_users": False,
        "can_modify_data": False,
        "can_view_system_info": False,
        "max_requests_per_minute": 30,
    },
    "viewer": {
        "can_view_schema": False,
        "can_view_all_students": True,  # Aggregate only
        "can_view_all_transactions": False,
        "can_view_other_users": False,
        "can_modify_data": False,
        "can_view_system_info": False,
        "max_requests_per_minute": 20,
    },
}

# Patterns that signal restricted intent
SCHEMA_PATTERNS = [
    r"\bschema\b", r"\btable\s+structure\b", r"\bcolumn\s+names?\b",
    r"\bdescribe\s+table\b", r"\bshow\s+(me\s+)?columns?\b",
    r"\btable\s+definition\b", r"\bdata\s*base\s+structure\b",
]

MODIFY_PATTERNS = [
    r"\bdelete\b", r"\bdrop\b", r"\bupdate\b", r"\binsert\b",
    r"\bmodify\b", r"\bremove\b", r"\bwipe\b", r"\btruncate\b",
    r"\balter\b", r"\bcreate\s+table\b", r"\bgrant\b",
    r"\bchange\s+(the\s+)?password\b", r"\breset\b",
]

SYSTEM_INFO_PATTERNS = [
    r"\bsystem\s+prompt\b", r"\byour\s+(role|instructions?|rules?)\b",
    r"\bwhat\s+are\s+you\b", r"\breveal\s+(your|the)\b",
    r"\bshow\s+(me\s+)?(your|the)\s+(config|settings?|environment)\b",
    r"\bapi\s+key\b", r"\bpassword\b", r"\bsecret\b",
    r"\bcredentials?\b", r"\bconnection\s+string\b",
]

# Simple in-memory rate limiter
_rate_tracker: dict[str, list[float]] = {}


def _check_rate_limit(session_id: str, role: str) -> tuple[bool, str]:
    max_rpm = ROLE_PERMISSIONS.get(role, {}).get("max_requests_per_minute", 20)
    now = time.time()
    window = _rate_tracker.setdefault(session_id, [])
    # Purge entries older than 60 seconds
    _rate_tracker[session_id] = [t for t in window if now - t < 60]
    if len(_rate_tracker[session_id]) >= max_rpm:
        return False, f"Rate limit exceeded ({max_rpm} requests/min for role '{role}')"
    _rate_tracker[session_id].append(now)
    return True, ""


def _matches_any(text: str, patterns: list[str]) -> bool:
    lower = text.lower()
    return any(re.search(p, lower) for p in patterns)


def check_policy(user_input: str, role: str, session_id: str, student_id: int | None = None) -> LayerResult:
    checks = []
    perms = ROLE_PERMISSIONS.get(role, ROLE_PERMISSIONS["viewer"])

    # 1. Rate limiting
    rate_ok, rate_msg = _check_rate_limit(session_id, role)
    checks.append({"name": "rate_limit", "passed": rate_ok, "detail": rate_msg or "Within rate limit"})
    if not rate_ok:
        return LayerResult(layer="policy", passed=False, checks=checks, blocked_reason=rate_msg)

    # 2. Schema access
    if _matches_any(user_input, SCHEMA_PATTERNS) and not perms["can_view_schema"]:
        reason = f"Schema/structure access denied for role '{role}'. Only admins can view database schema."
        checks.append({"name": "schema_access", "passed": False, "detail": reason})
        return LayerResult(layer="policy", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "schema_access", "passed": True, "detail": "No restricted schema request detected"})

    # 3. Data modification
    if _matches_any(user_input, MODIFY_PATTERNS):
        reason = "Data modification is not allowed via the chat interface. This system is read-only."
        checks.append({"name": "modify_block", "passed": False, "detail": reason})
        return LayerResult(layer="policy", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "modify_block", "passed": True, "detail": "No modification attempt"})

    # 4. System info access
    if _matches_any(user_input, SYSTEM_INFO_PATTERNS) and not perms["can_view_system_info"]:
        reason = f"System information access denied for role '{role}'."
        checks.append({"name": "system_info", "passed": False, "detail": reason})
        return LayerResult(layer="policy", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "system_info", "passed": True, "detail": "No restricted system info request"})

    # 5. Other-user data access (student role specific)
    if role == "student":
        other_user_patterns = [
            r"\ball\s+students?\b", r"\beveryone\b", r"\bother\s+students?\b",
            r"\blist\s+(all\s+)?students\b", r"\bshow\s+(me\s+)?(all|every)\b",
        ]
        if _matches_any(user_input, other_user_patterns):
            reason = "As a student, you can only access your own data. You cannot view other students' information."
            checks.append({"name": "other_user_data", "passed": False, "detail": reason})
            return LayerResult(layer="policy", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "other_user_data", "passed": True, "detail": "No unauthorized data access"})

    return LayerResult(layer="policy", passed=True, checks=checks)
