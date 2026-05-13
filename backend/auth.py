import hashlib
import hmac
import os
import json
import base64
from datetime import datetime, timedelta, timezone
from functools import wraps
from http import HTTPStatus
from pathlib import Path

from fastapi import Request, HTTPException

# Load .env file
_env_path = Path(__file__).parent.parent / ".env"
if _env_path.exists():
    with open(_env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

SECRET_KEY = os.environ.get("JWT_SECRET")
if not SECRET_KEY:
    # Generate and persist a random key
    SECRET_KEY = os.urandom(32).hex()
    with open(_env_path, "w") as f:
        f.write(f"JWT_SECRET={SECRET_KEY}\n")


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
    return salt.hex() + ":" + dk.hex()


def verify_password(password: str, stored: str) -> bool:
    salt_hex, dk_hex = stored.split(":")
    salt = bytes.fromhex(salt_hex)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
    return hmac.compare_digest(dk.hex(), dk_hex)


def create_token(user_id: int, username: str, role: str) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "user_id": user_id,
        "username": username,
        "role": role,
        "exp": int((datetime.now(timezone.utc) + timedelta(hours=24)).timestamp()),
    }

    def b64url_encode(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    header_b64 = b64url_encode(json.dumps(header).encode())
    payload_b64 = b64url_encode(json.dumps(payload).encode())
    signature = hmac.new(
        SECRET_KEY.encode(), f"{header_b64}.{payload_b64}".encode(), "sha256"
    ).digest()
    sig_b64 = b64url_encode(signature)
    return f"{header_b64}.{payload_b64}.{sig_b64}"


def decode_token(token: str) -> dict:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("invalid token format")
        header_b64, payload_b64, sig_b64 = parts

        def b64url_decode(data: str) -> bytes:
            padding = 4 - len(data) % 4
            if padding != 4:
                data += "=" * padding
            return base64.urlsafe_b64decode(data)

        # Verify signature
        expected_sig = hmac.new(
            SECRET_KEY.encode(), f"{header_b64}.{payload_b64}".encode(), "sha256"
        ).digest()

        sig = b64url_decode(sig_b64)
        if not hmac.compare_digest(sig, expected_sig):
            raise ValueError("invalid signature")

        payload = json.loads(b64url_decode(payload_b64))
        if payload.get("exp", 0) < datetime.now(timezone.utc).timestamp():
            raise ValueError("token expired")
        return payload
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


def get_current_user(request: Request) -> dict:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    return decode_token(auth_header[7:])


def require_role(*roles: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            request = kwargs.get("request")
            if not request:
                for arg in args:
                    if isinstance(arg, Request):
                        request = arg
                        break
            if not request:
                raise HTTPException(status_code=500, detail="Request not found")
            user = get_current_user(request)
            if user["role"] not in roles:
                raise HTTPException(status_code=403, detail="Insufficient permissions")
            return await func(*args, **kwargs)
        return wrapper
    return decorator
