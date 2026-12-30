import json
from http.cookies import SimpleCookie
import secrets
from urllib.parse import urlsplit
from core import people, auth


def handle(handler, path, raw, download_url):
    headers = handler.headers
    origin = headers.get("Origin")
    if (
        headers.get_content_type() != "application/json"
        or headers.get("Sec-Fetch-Site") == "cross-site"
        or (origin and urlsplit(origin).netloc != headers.get("Host"))
    ):
        return handler._json({"error": "طلب غير مسموح"}, 403)
    try:
        user = auth.get_session(auth.extract_session_token(headers))
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("طلب غير صالح")
        extra = {"Cache-Control": "no-store"}
        if user and user.get("provider") == "local":
            cookies = SimpleCookie(headers.get("Cookie", ""))
            device = cookies.get("erth_device")
            device = device.value if device else secrets.token_urlsafe(32)
            user = dict(user, device=device)
            extra["Set-Cookie"] = (
                f"erth_device={device}; HttpOnly; SameSite=Strict; Path=/; Max-Age=31536000"
            )
        result = (
            people.dispatch(user, data)
            if path == "/api/people"
            else auth.mail_desktop(user, download_url)
        )
        if path == "/api/people":
            result["invite"] = download_url.removesuffix("/download")
        handler._send(200, json.dumps(result), extra_headers=extra)
    except ValueError as exc:
        handler._json(
            {"error": str(exc) if str(exc)[:1] >= "ء" else "طلب غير صالح"}, 400
        )
    except Exception:
        handler._json({"error": "تعذر تنفيذ الطلب. تحقق من إعدادات الخادم."}, 503)
