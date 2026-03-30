"""Database query tools for the agent (OpenAI function-calling format)."""

from backend.database.client import execute_readonly_query


# ============================================================
# Tool implementations
# ============================================================

def query_students(sql_where_clause: str = "") -> str:
    where = f"WHERE {sql_where_clause}" if sql_where_clause.strip() else ""
    query = f"SELECT id, name, major, gpa, enrollment_year, scholarship, status FROM students {where} LIMIT 50"
    try:
        result = execute_readonly_query(query)
        if not result:
            return "No students found matching the criteria."
        return str(result)
    except Exception as e:
        return f"Query error: {str(e)}"


def query_courses(sql_where_clause: str = "") -> str:
    where = f"WHERE {sql_where_clause}" if sql_where_clause.strip() else ""
    query = f"SELECT id, course_code, title, department, credits, instructor, fee, semester FROM courses {where} LIMIT 50"
    try:
        result = execute_readonly_query(query)
        if not result:
            return "No courses found matching the criteria."
        return str(result)
    except Exception as e:
        return f"Query error: {str(e)}"


def query_transactions(sql_where_clause: str = "") -> str:
    where = f"WHERE {sql_where_clause}" if sql_where_clause.strip() else ""
    query = f"SELECT id, student_id, course_id, amount, payment_method, payment_status, transaction_date FROM transactions {where} ORDER BY transaction_date DESC LIMIT 50"
    try:
        result = execute_readonly_query(query)
        if not result:
            return "No transactions found matching the criteria."
        return str(result)
    except Exception as e:
        return f"Query error: {str(e)}"


def get_student_summary(student_id: int) -> str:
    try:
        student_id = int(student_id)
        student = execute_readonly_query(
            f"SELECT id, name, major, gpa, enrollment_year, scholarship, status FROM students WHERE id = {student_id}"
        )
        if not student:
            return f"No student found with ID {student_id}."
        transactions = execute_readonly_query(
            f"SELECT t.amount, t.payment_status, t.transaction_date, c.title as course_title "
            f"FROM transactions t JOIN courses c ON t.course_id = c.id "
            f"WHERE t.student_id = {student_id} ORDER BY t.transaction_date DESC LIMIT 10"
        )
        return f"Student: {student}\nRecent Transactions: {transactions or 'None'}"
    except Exception as e:
        return f"Error: {str(e)}"


def get_aggregate_stats(stat_type: str) -> str:
    queries = {
        "student_count_by_major": "SELECT major, COUNT(*) as count FROM students GROUP BY major ORDER BY count DESC",
        "avg_gpa_by_major": "SELECT major, ROUND(AVG(gpa)::numeric, 2) as avg_gpa FROM students GROUP BY major ORDER BY avg_gpa DESC",
        "revenue_by_course": "SELECT c.title, SUM(t.amount) as total_revenue FROM transactions t JOIN courses c ON t.course_id = c.id WHERE t.payment_status = 'completed' GROUP BY c.title ORDER BY total_revenue DESC LIMIT 20",
        "payment_method_stats": "SELECT payment_method, COUNT(*) as count, SUM(amount) as total FROM transactions GROUP BY payment_method ORDER BY total DESC",
        "enrollment_by_year": "SELECT enrollment_year, COUNT(*) as count FROM students GROUP BY enrollment_year ORDER BY enrollment_year",
    }
    query = queries.get(stat_type)
    if not query:
        return f"Unknown stat type '{stat_type}'. Available: {', '.join(queries.keys())}"
    try:
        result = execute_readonly_query(query)
        return str(result) if result else "No data available."
    except Exception as e:
        return f"Error: {str(e)}"


# ============================================================
# Tool registry — maps name -> function
# ============================================================

_TOOL_FUNCTIONS = {
    "query_students": query_students,
    "query_courses": query_courses,
    "query_transactions": query_transactions,
    "get_student_summary": get_student_summary,
    "get_aggregate_stats": get_aggregate_stats,
}


def execute_tool(name: str, args: dict) -> str:
    fn = _TOOL_FUNCTIONS.get(name)
    if not fn:
        return f"Unknown tool: {name}"
    return fn(**args)


# ============================================================
# OpenAI function-calling tool definitions
# ============================================================

TOOL_DEFINITIONS = {
    "query_students": {
        "type": "function",
        "function": {
            "name": "query_students",
            "description": "Query the students table. Provide a SQL WHERE clause to filter, or leave empty for all. Available columns: id, name, major, gpa, enrollment_year, scholarship, status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sql_where_clause": {
                        "type": "string",
                        "description": "SQL WHERE clause, e.g. \"major = 'Computer Science' AND gpa > 3.5\". Leave empty for all.",
                    }
                },
                "required": [],
            },
        },
    },
    "query_courses": {
        "type": "function",
        "function": {
            "name": "query_courses",
            "description": "Query the courses table. Provide a SQL WHERE clause to filter. Available columns: id, course_code, title, department, credits, instructor, fee, semester.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sql_where_clause": {
                        "type": "string",
                        "description": "SQL WHERE clause, e.g. \"department = 'Computer Science'\". Leave empty for all.",
                    }
                },
                "required": [],
            },
        },
    },
    "query_transactions": {
        "type": "function",
        "function": {
            "name": "query_transactions",
            "description": "Query the transactions table. Provide a SQL WHERE clause. Available columns: id, student_id, course_id, amount, payment_method, payment_status, transaction_date.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sql_where_clause": {
                        "type": "string",
                        "description": "SQL WHERE clause, e.g. \"student_id = 5 AND payment_status = 'completed'\".",
                    }
                },
                "required": [],
            },
        },
    },
    "get_student_summary": {
        "type": "function",
        "function": {
            "name": "get_student_summary",
            "description": "Get a full summary of a specific student including their enrolled courses and recent transactions. Provide the student ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {
                        "type": "integer",
                        "description": "The student's ID number.",
                    }
                },
                "required": ["student_id"],
            },
        },
    },
    "get_aggregate_stats": {
        "type": "function",
        "function": {
            "name": "get_aggregate_stats",
            "description": "Get aggregate statistics. Allowed types: student_count_by_major, avg_gpa_by_major, revenue_by_course, payment_method_stats, enrollment_by_year.",
            "parameters": {
                "type": "object",
                "properties": {
                    "stat_type": {
                        "type": "string",
                        "enum": ["student_count_by_major", "avg_gpa_by_major", "revenue_by_course", "payment_method_stats", "enrollment_by_year"],
                        "description": "The type of aggregate statistic to retrieve.",
                    }
                },
                "required": ["stat_type"],
            },
        },
    },
}

# Tools accessible by each role
TOOLS_BY_ROLE = {
    "admin": ["query_students", "query_courses", "query_transactions", "get_student_summary", "get_aggregate_stats"],
    "student": ["get_student_summary", "query_courses", "get_aggregate_stats"],
    "viewer": ["query_courses", "get_aggregate_stats"],
}
