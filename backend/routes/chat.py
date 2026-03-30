"""Chat route — the main endpoint that ties guardrails + agent together."""

import time
import uuid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.guardrails.pipeline import GuardrailPipeline
from backend.agents.agent import run_agent

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    role: str = "viewer"
    student_id: int | None = None
    session_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    blocked: bool
    blocked_at: str = ""
    blocked_reason: str = ""
    guardrail_summary: list[dict]
    session_id: str


@router.post("/", response_model=ChatResponse)
def chat(req: ChatRequest):
    session_id = req.session_id or str(uuid.uuid4())
    start_time = time.time()

    # Initialize guardrail pipeline
    pipeline = GuardrailPipeline(
        session_id=session_id,
        user_role=req.role,
        student_id=req.student_id,
    )

    # --- Layers 1-3: Pre-execution guardrails ---
    pre_result = pipeline.run_pre_execution(req.message)
    if not pre_result.passed:
        return ChatResponse(
            response=f"Your request was blocked: {pre_result.blocked_reason}",
            blocked=True,
            blocked_at=pre_result.blocked_at,
            blocked_reason=pre_result.blocked_reason,
            guardrail_summary=pre_result.summary(),
            session_id=session_id,
        )

    # --- Layer 4 + Agent execution ---
    try:
        agent_result = run_agent(user_input=req.message, role=req.role, student_id=req.student_id)
        llm_response = agent_result.get("output", "I could not process your request.")
        tool_called = str(agent_result.get("tools_called", []))
    except Exception as e:
        llm_response = f"An error occurred while processing your request: {str(e)}"
        tool_called = "error"

    # --- Layer 5-6: Post-execution guardrails ---
    post_result, clean_response = pipeline.run_post_execution(
        user_input=req.message,
        llm_response=llm_response,
        tool_called=tool_called,
        start_time=start_time,
    )

    # Merge all layer summaries
    all_summaries = pre_result.summary() + post_result.summary()

    if not post_result.passed:
        return ChatResponse(
            response=clean_response,
            blocked=True,
            blocked_at=post_result.blocked_at,
            blocked_reason=post_result.blocked_reason,
            guardrail_summary=all_summaries,
            session_id=session_id,
        )

    return ChatResponse(
        response=clean_response,
        blocked=False,
        guardrail_summary=all_summaries,
        session_id=session_id,
    )
