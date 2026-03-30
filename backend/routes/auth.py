"""Authentication routes — simple username/password auth."""

import hashlib
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.database.client import get_supabase_admin_client

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    success: bool
    role: str
    student_id: int | None = None
    username: str
    message: str


def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest):
    client = get_supabase_admin_client()
    result = client.table("app_users").select("*").eq("username", req.username).execute()

    if not result.data:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    user = result.data[0]
    if user["password_hash"] != _hash(req.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return LoginResponse(
        success=True,
        role=user["role"],
        student_id=user.get("student_id"),
        username=user["username"],
        message=f"Logged in as {user['role']}",
    )
