# -*- coding: utf-8 -*-
"""Encrypted secret storage using Fernet for LLM API keys."""
import os
from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken

from app.config import DATA_DIR, settings

_KEY_FILE = DATA_DIR / ".master.key"
_FERNET: Fernet | None = None


def _get_fernet() -> Fernet:
    global _FERNET
    if _FERNET is not None:
        return _FERNET
    raw_key = settings.master_key.strip()
    if raw_key:
        key_bytes = raw_key.encode("utf-8")
    elif _KEY_FILE.exists():
        key_bytes = _KEY_FILE.read_bytes().strip()
    else:
        key_bytes = Fernet.generate_key()
        _KEY_FILE.write_bytes(key_bytes)
        try:
            os.chmod(_KEY_FILE, 0o600)
        except OSError:
            pass
    _FERNET = Fernet(key_bytes)
    return _FERNET


def encrypt_secret(plaintext: str) -> str:
    if not plaintext:
        return ""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    if not ciphertext:
        return ""
    try:
        return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return ""


def mask_secret(plaintext: str) -> str:
    if not plaintext:
        return ""
    if len(plaintext) <= 6:
        return "••••"
    return "••••" + plaintext[-4:]
