"""Only distribute the pre-built package. Never archive a running user's files."""

import hashlib
from pathlib import Path
from functools import lru_cache

PACKAGE = Path(__file__).resolve().parents[1] / "distribution" / "ERTH-Windows.zip"


@lru_cache(maxsize=1)
def metadata(size, modified):
    return dict(size=size, sha256=hashlib.sha256(PACKAGE.read_bytes()).hexdigest())


def serve(handler, path):
    if path == "/download":
        return handler._send(
            200,
            (PACKAGE.parents[1] / "static/download.html").read_bytes(),
            "text/html; charset=utf-8",
        )
    if not PACKAGE.exists():
        return handler._json(
            {
                "error": "شغّل python tools/package_windows.py من مجلد المشروع في نسخة Git النظيفة أو استخدم حزمة الإصدار"
            },
            404,
        )
    if path == "/api/desktop":
        stat = PACKAGE.stat()
        return handler._json(metadata(stat.st_size, stat.st_mtime_ns))
    handler._send(
        200,
        PACKAGE.read_bytes(),
        "application/zip",
        {"Content-Disposition": "attachment; filename=ERTH-Windows.zip"},
    )
