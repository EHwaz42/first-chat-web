import os
import uuid
from fastapi import APIRouter, Request, UploadFile, File, Form

from database import get_db
from auth import get_current_user
from models import CreateUserRequest, ApiConfigUpdate

router = APIRouter()
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "uploads")


def admin_only(request: Request):
    user = get_current_user(request)
    if user["role"] != "admin":
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return user


# ── User management ──────────────────────────────────────────

@router.get("/api/admin/users")
async def list_users(request: Request):
    admin_only(request)
    conn = get_db()
    rows = conn.execute(
        "SELECT id, username, role, created_at FROM users ORDER BY id"
    ).fetchall()
    conn.close()
    return {"ok": True, "users": [dict(r) for r in rows]}


@router.post("/api/admin/users")
async def create_user(body: CreateUserRequest, request: Request):
    admin_only(request)
    from auth import hash_password

    conn = get_db()
    existing = conn.execute(
        "SELECT id FROM users WHERE username = ?", (body.username,)
    ).fetchone()
    if existing:
        conn.close()
        return {"ok": False, "error": "用户名已存在"}

    conn.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (body.username, hash_password(body.password), body.role),
    )
    conn.commit()
    conn.close()
    return {"ok": True, "message": "用户创建成功"}


@router.delete("/api/admin/users/{user_id}")
async def delete_user(user_id: int, request: Request):
    admin = admin_only(request)

    conn = get_db()
    target = conn.execute("SELECT id, role FROM users WHERE id = ?", (user_id,)).fetchone()
    if not target:
        conn.close()
        return {"ok": False, "error": "用户不存在"}
    if target["id"] == admin["user_id"]:
        conn.close()
        return {"ok": False, "error": "不能删除自己"}

    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    return {"ok": True, "message": "用户已删除"}


# ── File management ──────────────────────────────────────────

@router.get("/api/admin/files")
async def list_files(request: Request):
    admin_only(request)
    conn = get_db()
    rows = conn.execute(
        "SELECT f.id, f.filename, f.original_name, f.file_size, f.mime_type, "
        "u.username as uploaded_by, f.created_at "
        "FROM files f LEFT JOIN users u ON f.uploaded_by = u.id ORDER BY f.id DESC"
    ).fetchall()
    conn.close()
    return {"ok": True, "files": [dict(r) for r in rows]}


@router.post("/api/admin/upload")
async def upload_file(request: Request, file: UploadFile = File(...)):
    admin = admin_only(request)

    ext = os.path.splitext(file.filename or "file")[1]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, stored_name)

    # Chunked write to avoid loading large files entirely into memory
    import shutil
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f, length=1024 * 1024)
    file_size = os.path.getsize(file_path)

    conn = get_db()
    conn.execute(
        "INSERT INTO files (filename, original_name, file_path, file_size, mime_type, uploaded_by) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (stored_name, file.filename, file_path, file_size,
         file.content_type or "application/octet-stream", admin["user_id"]),
    )
    conn.commit()
    conn.close()
    return {"ok": True, "message": "文件上传成功"}


@router.delete("/api/admin/files/{file_id}")
async def delete_file(file_id: int, request: Request):
    admin_only(request)

    conn = get_db()
    row = conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
    if not row:
        conn.close()
        return {"ok": False, "error": "文件不存在"}

    # Remove physical file
    try:
        os.remove(row["file_path"])
    except OSError:
        pass

    conn.execute("DELETE FROM files WHERE id = ?", (file_id,))
    conn.commit()
    conn.close()
    return {"ok": True, "message": "文件已删除"}


# ── API Config ───────────────────────────────────────────────

@router.get("/api/admin/api-config")
async def get_api_config(request: Request):
    admin_only(request)
    conn = get_db()
    row = conn.execute(
        "SELECT provider, api_key, api_base_url, model_name FROM api_config ORDER BY id LIMIT 1"
    ).fetchone()
    conn.close()
    return {"ok": True, "config": dict(row)}


@router.put("/api/admin/api-config")
async def update_api_config(body: ApiConfigUpdate, request: Request):
    admin_only(request)
    conn = get_db()
    conn.execute("DELETE FROM api_config")
    conn.execute(
        "INSERT INTO api_config (provider, api_key, api_base_url, model_name) VALUES (?, ?, ?, ?)",
        (body.provider, body.api_key, body.api_base_url, body.model_name),
    )
    conn.commit()
    conn.close()
    return {"ok": True, "message": "API配置已更新"}
