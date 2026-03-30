"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routes.auth import router as auth_router
from backend.routes.chat import router as chat_router
from backend.routes.monitoring import router as monitoring_router

app = FastAPI(
    title="University Database Agent - Guardrails AI",
    description="Agentic chat system with 6-layer guardrails",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(monitoring_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "guardrails-ai"}
