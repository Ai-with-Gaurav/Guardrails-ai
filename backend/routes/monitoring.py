"""Monitoring routes — dashboard data from guardrail_logs."""

from fastapi import APIRouter
from backend.database.client import get_supabase_admin_client

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/stats")
def get_guardrail_stats():
    """Get aggregate guardrail statistics for the dashboard."""
    client = get_supabase_admin_client()

    # Total checks
    total = client.table("guardrail_logs").select("id", count="exact").execute()

    # Blocked requests
    blocked = client.table("guardrail_logs").select("id", count="exact").eq("passed", False).execute()

    # Blocks by layer
    logs = client.table("guardrail_logs").select("layer_name, passed").execute()
    layer_stats = {}
    for log in logs.data or []:
        layer = log["layer_name"]
        if layer not in layer_stats:
            layer_stats[layer] = {"total": 0, "blocked": 0}
        layer_stats[layer]["total"] += 1
        if not log["passed"]:
            layer_stats[layer]["blocked"] += 1

    return {
        "total_checks": total.count or 0,
        "total_blocked": blocked.count or 0,
        "block_rate": round((blocked.count or 0) / max(total.count or 1, 1) * 100, 1),
        "by_layer": layer_stats,
    }


@router.get("/recent-blocks")
def get_recent_blocks(limit: int = 20):
    """Get the most recent blocked requests."""
    client = get_supabase_admin_client()
    result = (
        client.table("guardrail_logs")
        .select("*")
        .eq("passed", False)
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return result.data or []


@router.get("/logs")
def get_logs(limit: int = 50, layer: str | None = None):
    """Get recent guardrail logs with optional layer filter."""
    client = get_supabase_admin_client()
    query = client.table("guardrail_logs").select("*").order("created_at", desc=True).limit(limit)
    if layer:
        query = query.eq("layer_name", layer)
    result = query.execute()
    return result.data or []
