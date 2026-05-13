import json
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
import httpx

from database import get_db
from auth import get_current_user
from models import ChatRequest

router = APIRouter()

TEXT_EXTENSIONS = {
    ".txt", ".csv", ".json", ".log", ".py", ".js", ".ts", ".md", ".yaml", ".yml",
    ".xml", ".html", ".css", ".scss", ".sh", ".bash", ".sql", ".ini", ".cfg",
    ".toml", ".rs", ".go", ".java", ".c", ".cpp", ".h", ".rb", ".php", ".conf",
}


def get_ai_config():
    conn = get_db()
    row = conn.execute(
        "SELECT provider, api_key, api_base_url, model_name FROM api_config ORDER BY id LIMIT 1"
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def build_file_context():
    conn = get_db()
    rows = conn.execute(
        "SELECT id, original_name, filename, file_size, mime_type FROM files ORDER BY id"
    ).fetchall()
    conn.close()
    files = [dict(r) for r in rows]
    if not files:
        return "当前没有可用文件。"
    lines = ["当前可用文件列表："]
    for f in files:
        size_kb = f["file_size"] / 1024
        lines.append(f"  - ID:{f['id']} | {f['original_name']} ({size_kb:.1f} KB)")
    return "\n".join(lines)


def normalize_api_config(config: dict) -> dict:
    """Auto-fix common API URL mistakes."""
    url = config["api_base_url"].rstrip("/")

    # Auto-add /v1 for known providers that need it
    if config["provider"] == "openai":
        needs_v1_providers = [
            "api.deepseek.com", "api.openai.com", "api.moonshot.cn",
            "dashscope.aliyuncs.com", "api.siliconflow.cn",
        ]
        from urllib.parse import urlparse
        host = urlparse(url).netloc
        if host in needs_v1_providers and not url.endswith("/v1"):
            url += "/v1"

    return {**config, "api_base_url": url}


@router.post("/api/chat")
async def chat(body: ChatRequest, request: Request):
    user = get_current_user(request)
    if user["role"] not in ("user", "admin"):
        from fastapi import HTTPException
        raise HTTPException(status_code=403)

    config = get_ai_config()
    if not config:
        return {"ok": False, "error": "AI API 未配置，请联系管理员在后台设置 API 接口"}

    config = normalize_api_config(config)

    if not config["api_key"] and config["provider"] == "openai":
        return {"ok": False, "error": "API Key 未配置，请联系管理员设置"}

    file_context = build_file_context()

    system_prompt = (
        "你是一个智能文件助手。用户会向你询问需要什么文件，你需要根据当前可用的文件列表，"
        "推荐合适的文件给用户。\n\n"
        f"{file_context}\n\n"
        "回复规则：\n"
        "1. 如果用户询问某类文件，从列表中匹配并推荐文件。"
        "推荐文件时，必须使用格式 `[文件:ID] 文件名` 列出每个推荐的文件，"
        "例如：'我推荐以下文件：\n[文件:3] report.csv\n[文件:5] data.xlsx'\n"
        "2. 如果找不到匹配文件，诚实告知用户\n"
        "3. 告诉用户可以点击文件列表中的下载按钮获取文件\n"
        "4. 用中文回复，友好简洁"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": body.message},
    ]

    # Save user message
    conn = get_db()
    conn.execute(
        "INSERT INTO chat_history (user_id, role, content) VALUES (?, ?, ?)",
        (user["user_id"], "user", body.message),
    )

    try:
        if config["provider"] == "ollama":
            reply = await chat_ollama(config, messages)
        else:
            reply = await chat_openai(config, messages)
    except Exception as e:
        conn.close()
        return {"ok": False, "error": f"AI API 调用失败: {str(e)}"}

    conn.execute(
        "INSERT INTO chat_history (user_id, role, content) VALUES (?, ?, ?)",
        (user["user_id"], "assistant", reply),
    )
    conn.commit()
    conn.close()

    return {"ok": True, "reply": reply}


async def chat_openai(config: dict, messages: list) -> str:
    url = f"{config['api_base_url']}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if config["api_key"]:
        headers["Authorization"] = f"Bearer {config['api_key']}"

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            url,
            headers=headers,
            json={
                "model": config["model_name"],
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 2000,
            },
        )
        if not resp.is_success:
            detail = ""
            try:
                err = resp.json()
                detail = err.get("error", {}).get("message", "") or err.get("message", "")
            except Exception:
                detail = resp.text[:200]
            raise Exception(f"[HTTP {resp.status_code}] {detail}" if detail else f"HTTP {resp.status_code}: {resp.reason_phrase}")
        data = resp.json()
        return data["choices"][0]["message"]["content"]


async def chat_ollama(config: dict, messages: list) -> str:
    url = f"{config['api_base_url']}/api/chat"
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            url,
            json={
                "model": config["model_name"],
                "messages": messages,
                "stream": False,
            },
        )
        if not resp.is_success:
            detail = ""
            try:
                detail = resp.json().get("error", "")
            except Exception:
                detail = resp.text[:200]
            raise Exception(f"[HTTP {resp.status_code}] {detail}" if detail else f"HTTP {resp.status_code}: {resp.reason_phrase}")
        data = resp.json()
        return data["message"]["content"]


@router.get("/api/chat/history")
async def chat_history(request: Request):
    user = get_current_user(request)
    conn = get_db()
    rows = conn.execute(
        "SELECT role, content, created_at FROM chat_history WHERE user_id = ? ORDER BY id",
        (user["user_id"],),
    ).fetchall()
    conn.close()
    return {"ok": True, "messages": [dict(r) for r in rows]}
