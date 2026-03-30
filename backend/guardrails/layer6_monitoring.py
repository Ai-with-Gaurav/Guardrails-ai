"""Layer 6: Monitoring Guardrail
Logs everything to the guardrail_logs table for observability and analysis.
"""

import time
from backend.guardrails.models import GuardrailResult, LayerResult
from backend.database.client import log_guardrail


def log_pipeline_result(
    result: GuardrailResult,
    session_id: str,
    user_role: str,
    user_input: str,
    llm_response: str = "",
    tool_called: str = "",
    start_time: float | None = None,
):
    """Log every layer's result to the database."""
    elapsed_ms = int((time.time() - start_time) * 1000) if start_time else 0

    for layer_result in result.layers:
        for check in layer_result.checks:
            try:
                log_guardrail(
                    session_id=session_id,
                    user_role=user_role,
                    user_input=user_input,
                    layer_name=layer_result.layer,
                    check_name=check["name"],
                    passed=check["passed"],
                    details=check.get("detail", ""),
                    blocked_reason=layer_result.blocked_reason if not check["passed"] else "",
                    llm_response=llm_response[:500] if llm_response else "",
                    tool_called=tool_called,
                    execution_time_ms=elapsed_ms,
                )
            except Exception:
                # Monitoring should never crash the main pipeline
                pass


def build_monitoring_layer(
    result: GuardrailResult,
    session_id: str,
    user_role: str,
    user_input: str,
    llm_response: str = "",
    tool_called: str = "",
    start_time: float | None = None,
) -> LayerResult:
    """Create the monitoring layer result and persist logs."""
    checks = []

    total_checks = sum(len(lr.checks) for lr in result.layers)
    failed_checks = sum(1 for lr in result.layers for c in lr.checks if not c["passed"])
    blocked_layers = [lr.layer for lr in result.layers if not lr.passed]

    checks.append({
        "name": "total_checks_run",
        "passed": True,
        "detail": f"{total_checks} checks across {len(result.layers)} layers",
    })
    checks.append({
        "name": "failed_checks",
        "passed": failed_checks == 0,
        "detail": f"{failed_checks} check(s) failed" if failed_checks else "All checks passed",
    })
    if blocked_layers:
        checks.append({
            "name": "blocked_at",
            "passed": False,
            "detail": f"Request blocked at: {', '.join(blocked_layers)}",
        })

    # Log to database
    log_pipeline_result(
        result=result,
        session_id=session_id,
        user_role=user_role,
        user_input=user_input,
        llm_response=llm_response,
        tool_called=tool_called,
        start_time=start_time,
    )

    return LayerResult(
        layer="monitoring",
        passed=True,  # Monitoring never blocks — it only observes
        checks=checks,
    )
