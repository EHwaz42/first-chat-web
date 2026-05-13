from fastapi import APIRouter, Request
from database import get_db
from auth import verify_password, create_token, get_current_user
from models import LoginRequest

router = APIRouter()


@router.post("/api/login")
async def login(body: LoginRequest):
    conn = get_db()
    row = conn.execute(
        "SELECT id, username, password_hash, role FROM users WHERE username = ?",
        (body.username,),
    ).fetchone()
    conn.close()

    if not row or not verify_password(body.password, row["password_hash"]):
        return {"ok": False, "error": "用户名或密码错误"}

    token = create_token(row["id"], row["username"], row["role"])
    return {
        "ok": True,
        "token": token,
        "username": row["username"],
        "role": row["role"],
    }


@router.get("/api/me")
async def me(request: Request):
    user = get_current_user(request)
    return {"ok": True, "username": user["username"], "role": user["role"]}
