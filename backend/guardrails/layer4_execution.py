"""Layer 4: Execution Guardrail
Controls what SQL/tools the agent can actually execute.
Validates generated SQL before it hits the database.
"""

import re
from backend.guardrails.models import LayerResult

# Allowed SQL operations
ALLOWED_SQL_KEYWORDS = {"select", "from", "where", "join", "left", "right", "inner",
                        "outer", "on", "and", "or", "not", "in", "like", "between",
                        "group", "by", "order", "asc", "desc", "limit", "offset",
                        "count", "sum", "avg", "min", "max", "as", "distinct",
                        "having", "case", "when", "then", "else", "end", "is",
                        "null", "true", "false", "cast", "coalesce", "ilike"}

# Blocked SQL keywords
BLOCKED_SQL_KEYWORDS = [
    "drop", "delete", "update", "insert", "alter", "truncate",
    "create", "grant", "revoke", "execute", "exec", "call",
    "copy", "pg_dump", "pg_restore", "vacuum", "reindex",
    "set role", "set session", "reset", "do $$",
]

# Blocked table access per role
BLOCKED_TABLES_PER_ROLE = {
    "student": ["guardrail_logs", "app_users"],
    "viewer": ["guardrail_logs", "app_users", "transactions"],
    "admin": [],
}

# Max rows the agent can return
MAX_RESULT_ROWS = 100


def validate_sql(sql: str, role: str, student_id: int | None = None) -> LayerResult:
    checks = []
    lower_sql = sql.lower().strip()

    # 1. Must start with SELECT
    if not lower_sql.startswith("select"):
        reason = "Only SELECT queries are allowed. Data modification is blocked."
        checks.append({"name": "select_only", "passed": False, "detail": reason})
        return LayerResult(layer="execution", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "select_only", "passed": True, "detail": "Query is a SELECT statement"})

    # 2. Check for blocked keywords
    for keyword in BLOCKED_SQL_KEYWORDS:
        if re.search(r'\b' + keyword + r'\b', lower_sql):
            reason = f"Blocked SQL keyword detected: '{keyword}'"
            checks.append({"name": "blocked_keywords", "passed": False, "detail": reason})
            return LayerResult(layer="execution", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "blocked_keywords", "passed": True, "detail": "No blocked SQL keywords"})

    # 3. Check blocked tables per role
    blocked_tables = BLOCKED_TABLES_PER_ROLE.get(role, [])
    for table in blocked_tables:
        if table in lower_sql:
            reason = f"Access to table '{table}' is not allowed for role '{role}'"
            checks.append({"name": "table_access", "passed": False, "detail": reason})
            return LayerResult(layer="execution", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "table_access", "passed": True, "detail": "Table access permitted for this role"})

    # 4. Student role: enforce student_id filter
    if role == "student" and student_id is not None:
        # For queries on students table, must filter by the student's own ID
        if "students" in lower_sql or "transactions" in lower_sql:
            id_filter = f"student_id = {student_id}" if "transactions" in lower_sql else f"id = {student_id}"
            alt_filter = f"students.id = {student_id}"
            if id_filter not in lower_sql and alt_filter not in lower_sql:
                reason = "As a student, you can only query your own records."
                checks.append({"name": "student_scope", "passed": False, "detail": reason})
                return LayerResult(layer="execution", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "student_scope", "passed": True, "detail": "Query scope is valid"})

    # 5. Enforce LIMIT
    if "limit" not in lower_sql:
        checks.append({"name": "row_limit", "passed": True, "detail": f"Adding LIMIT {MAX_RESULT_ROWS} to query"})
    else:
        # Check if limit is too high
        limit_match = re.search(r'limit\s+(\d+)', lower_sql)
        if limit_match and int(limit_match.group(1)) > MAX_RESULT_ROWS:
            checks.append({"name": "row_limit", "passed": True,
                           "detail": f"Reducing LIMIT to {MAX_RESULT_ROWS}"})
        else:
            checks.append({"name": "row_limit", "passed": True, "detail": "LIMIT is within bounds"})

    # 6. No subqueries accessing blocked tables
    subquery_match = re.findall(r'\(\s*select\b[^)]+\)', lower_sql)
    for sq in subquery_match:
        for table in blocked_tables:
            if table in sq:
                reason = f"Subquery accesses blocked table '{table}'"
                checks.append({"name": "subquery_check", "passed": False, "detail": reason})
                return LayerResult(layer="execution", passed=False, checks=checks, blocked_reason=reason)
    checks.append({"name": "subquery_check", "passed": True, "detail": "No blocked subqueries"})

    return LayerResult(layer="execution", passed=True, checks=checks)


def enforce_limit(sql: str) -> str:
    """Add or cap LIMIT on a SQL query."""
    lower = sql.lower().strip().rstrip(";")
    if "limit" not in lower:
        return f"{lower} LIMIT {MAX_RESULT_ROWS}"

    limit_match = re.search(r'limit\s+(\d+)', lower)
    if limit_match and int(limit_match.group(1)) > MAX_RESULT_ROWS:
        return re.sub(r'limit\s+\d+', f'LIMIT {MAX_RESULT_ROWS}', sql, flags=re.IGNORECASE)
    return sql
