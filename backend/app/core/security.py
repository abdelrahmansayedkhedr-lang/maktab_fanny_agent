# -*- coding: utf-8 -*-
"""Security helpers: hashing, token generation, constant-time compare, error format."""
import hashlib
import hmac
import secrets
import string
import uuid
from fastapi.responses import JSONResponse


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def verify_hash(value: str, expected_hex: str) -> bool:
    return hmac.compare_digest(sha256_hex(value), expected_hex)


def generate_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def generate_pairing_code(groups: int = 2, group_len: int = 4) -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "-".join(
        "".join(secrets.choice(alphabet) for _ in range(group_len))
        for _ in range(groups)
    )


def error_response(
    status_code: int,
    code: str,
    message_ar: str,
    message_en: str,
    details: dict | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "ok": False,
            "error": {
                "code": code,
                "message_ar": message_ar,
                "message_en": message_en,
                "details": details or {},
            },
            "request_id": f"req_{uuid.uuid4().hex[:12]}",
        },
    )
