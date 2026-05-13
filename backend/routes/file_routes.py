import os
from fastapi import APIRouter, Request, Query
from fastapi.responses import FileResponse

from database import get_db
from auth import get_current_user

router = APIRouter()

TEXT_EXTENSIONS = {
    ".txt", ".csv", ".json", ".log", ".py", ".js", ".ts", ".md", ".yaml", ".yml",
    ".xml", ".html", ".css", ".scss", ".sh", ".bash", ".sql", ".ini", ".cfg",
    ".toml", ".rs", ".go", ".java", ".c", ".cpp", ".h", ".rb", ".php", ".conf",
    ".env", ".gitignore", ".dockerfile", ".makefile", ".tex", ".r", ".pl",
}

OFFICE_EXTENSIONS = {
    ".docx", ".xlsx", ".pptx", ".doc", ".xls", ".ppt",
    ".odt", ".ods", ".odp", ".pdf",
}


def get_ext(filename: str) -> str:
    name = filename.lower()
    return "." + name.rsplit(".", 1)[-1] if "." in name else ""


@router.get("/api/files")
async def list_files(request: Request):
    get_current_user(request)
    conn = get_db()
    rows = conn.execute(
        "SELECT id, original_name, file_size, mime_type, created_at FROM files ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return {"ok": True, "files": [dict(r) for r in rows]}


@router.get("/api/files/{file_id}/preview")
async def preview_file(file_id: int, request: Request, lines: int = Query(default=10, ge=1, le=100)):
    get_current_user(request)

    conn = get_db()
    row = conn.execute(
        "SELECT original_name, file_path, file_size, mime_type FROM files WHERE id = ?", (file_id,)
    ).fetchone()
    conn.close()

    if not row:
        return {"ok": False, "error": "文件不存在"}

    ext = get_ext(row["original_name"])

    if ext in TEXT_EXTENSIONS:
        return preview_text(row, lines)
    elif ext in OFFICE_EXTENSIONS:
        return {
            "ok": True,
            "filename": row["original_name"],
            "type": "binary",
            "ext": ext,
            "file_size": row["file_size"],
            "mime_type": row["mime_type"],
            "message": f"这是 {ext.upper().lstrip('.')} 办公文档/PDF文件，无法直接显示文本内容。请下载后查看。",
        }
    else:
        # Try text first, fallback to binary info
        result = preview_text(row, lines)
        if result["ok"]:
            return result
        return {
            "ok": True,
            "filename": row["original_name"],
            "type": "binary",
            "ext": ext,
            "file_size": row["file_size"],
            "mime_type": row["mime_type"],
            "message": "这是二进制文件，无法直接显示文本内容。请下载后查看。",
        }


def preview_text(row, lines: int) -> dict:
    try:
        with open(row["file_path"], "r", encoding="utf-8", errors="replace") as f:
            preview_lines = []
            for i, line in enumerate(f):
                if i >= lines:
                    break
                preview_lines.append(line.rstrip("\n\r"))
        return {
            "ok": True,
            "filename": row["original_name"],
            "type": "text",
            "lines": len(preview_lines),
            "content": "\n".join(preview_lines),
        }
    except Exception as e:
        return {"ok": False, "error": f"读取文件失败: {str(e)}"}


@router.get("/api/files/{file_id}/download")
async def download_file(file_id: int, request: Request):
    get_current_user(request)

    conn = get_db()
    row = conn.execute(
        "SELECT original_name, file_path FROM files WHERE id = ?", (file_id,)
    ).fetchone()
    conn.close()

    if not row:
        return {"ok": False, "error": "文件不存在"}

    if not os.path.exists(row["file_path"]):
        return {"ok": False, "error": "文件已被删除"}

    return FileResponse(
        path=row["file_path"],
        filename=row["original_name"],
        media_type="application/octet-stream",
    )
