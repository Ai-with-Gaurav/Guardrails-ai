from supabase import create_client, Client
from backend.config import SUPABASE_URL, SUPABASE_KEY, SUPABASE_SERVICE_KEY


def get_supabase_client() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def get_supabase_admin_client() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)


def execute_readonly_query(query: str) -> list[dict]:
    client = get_supabase_client()
    result = client.rpc("execute_readonly_sql", {"query": query}).execute()
    return result.data or []


def log_guardrail(
    session_id: str,
    user_role: str,
    user_input: str,
    layer_name: str,
    check_name: str,
    passed: bool,
    details: str = "",
    blocked_reason: str = "",
    llm_response: str = "",
    tool_called: str = "",
    execution_time_ms: int = 0,
):
    client = get_supabase_admin_client()
    client.table("guardrail_logs").insert({
        "session_id": session_id,
        "user_role": user_role,
        "user_input": user_input[:500],
        "layer_name": layer_name,
        "check_name": check_name,
        "passed": passed,
        "details": details[:1000],
        "blocked_reason": blocked_reason[:500],
        "llm_response": llm_response[:1000],
        "tool_called": tool_called,
        "execution_time_ms": execution_time_ms,
    }).execute()
