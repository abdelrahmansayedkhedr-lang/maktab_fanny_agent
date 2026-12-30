# -*- coding: utf-8 -*-
"""Authentication endpoints: Email OTP/Magic Link (DB-backed) + Google OAuth status."""
import re
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.security import error_response, generate_otp, generate_token, sha256_hex, verify_hash
from app.db.models import PendingOTP, User, UserSession
from app.db.session import get_db

router = APIRouter(prefix="/auth", tags=["auth"])
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
COOKIE_NAME = "erth_session"


class EmailRequestBody(BaseModel):
    email: str


class EmailVerifyBody(BaseModel):
    email: str
    code: str


def _create_session(db: Session, user: User, response: Response) -> str:
    raw_token = generate_token(32)
    sess = UserSession(
        user_id=user.id,
        token_hash=sha256_hex(raw_token),
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=settings.session_ttl_seconds),
    )
    db.add(sess)
    db.commit()
    response.set_cookie(
        key=COOKIE_NAME,
        value=raw_token,
        httponly=True,
        samesite="lax",
        max_age=settings.session_ttl_seconds,
    )
    return raw_token


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    token = request.cookies.get(COOKIE_NAME) or request.headers.get("X-Erth-Session", "")
    if not token:
        return None
    sess = db.scalar(
        select(UserSession).where(UserSession.token_hash == sha256_hex(token))
    )
    if not sess:
        return None
    exp = sess.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        db.delete(sess)
        db.commit()
        return None
    return db.get(User, sess.user_id)


@router.post("/email/request")
def request_email_otp(body: EmailRequestBody, request: Request, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        return error_response(400, "INVALID_EMAIL", "يرجى إدخال بريد إلكتروني صحيح.", "Please enter a valid email address.")

    code = generate_otp()
    magic_token = generate_token(24)
    db.execute(delete(PendingOTP).where(PendingOTP.email == email))
    otp = PendingOTP(
        email=email,
        code_hash=sha256_hex(f"{email}:{code}"),
        magic_hash=sha256_hex(magic_token),
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=settings.otp_ttl_seconds),
    )
    db.add(otp)
    db.commit()

    smtp_configured = bool(settings.smtp_host and (settings.smtp_from or settings.smtp_user))
    if smtp_configured:
        import smtplib
        from email.message import EmailMessage

        base = str(request.base_url).rstrip("/")
        link = f"{base}{settings.api_prefix}/auth/magic?token={magic_token}"
        msg = EmailMessage()
        msg["Subject"] = "رمز الدخول إلى ERTH"
        msg["From"] = settings.smtp_from or settings.smtp_user
        msg["To"] = email
        msg.set_content(f"رمز التحقق الخاص بك: {code}\nصالح لمدة 10 دقائق.\nأو افتح: {link}\n")
        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
                server.starttls()
                if settings.smtp_user and settings.smtp_pass:
                    server.login(settings.smtp_user, settings.smtp_pass)
                server.send_message(msg)
            return {
                "ok": True,
                "smtp_sent": True,
                "email": email,
                "expires_in": settings.otp_ttl_seconds,
                "message_ar": "تم إرسال رمز التحقق (6 أرقام) إلى بريدك الإلكتروني.",
            }
        except Exception as exc:
            return error_response(502, "SMTP_FAILED", f"فشل إرسال البريد عبر SMTP: {exc}", f"SMTP send failed: {exc}")

    return {
        "ok": True,
        "smtp_sent": False,
        "email": email,
        "local_code": code,
        "expires_in": settings.otp_ttl_seconds,
        "message_ar": "وضع التحقق المحلي: إعدادات SMTP غير مضبوطة في .env، استخدم الكود الظاهر لتسجيل الدخول محليًا.",
    }


@router.post("/email/verify")
def verify_email_otp(body: EmailVerifyBody, response: Response, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    code = body.code.strip()
    otp = db.scalar(select(PendingOTP).where(PendingOTP.email == email))
    if not otp:
        return error_response(400, "OTP_NOT_FOUND", "لا يوجد طلب تحقق نشط لهذا البريد.", "No active verification request.")
    exp = otp.expires_at if otp.expires_at.tzinfo else otp.expires_at.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        db.delete(otp)
        db.commit()
        return error_response(400, "OTP_EXPIRED", "انتهت صلاحية رمز التحقق.", "Verification code expired.")
    if otp.attempts >= 5:
        db.delete(otp)
        db.commit()
        return error_response(429, "TOO_MANY_ATTEMPTS", "تجاوزت عدد المحاولات المسموحة.", "Too many attempts.")
    if not verify_hash(f"{email}:{code}", otp.code_hash):
        otp.attempts += 1
        db.commit()
        return error_response(400, "INVALID_OTP", "رمز التحقق غير صحيح.", "Invalid verification code.")

    db.delete(otp)
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        user = User(email=email, name=email.split("@")[0], provider="email")
        db.add(user)
        db.flush()
    _create_session(db, user, response)
    return {
        "ok": True,
        "user": {"id": user.id, "email": user.email, "name": user.name, "provider": user.provider},
    }


@router.get("/me")
def auth_me(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return {"ok": True, "authenticated": False, "user": None}
    return {
        "ok": True,
        "authenticated": True,
        "user": {"id": user.id, "email": user.email, "name": user.name, "provider": user.provider},
    }


@router.post("/logout")
def auth_logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME) or request.headers.get("X-Erth-Session", "")
    if token:
        db.execute(delete(UserSession).where(UserSession.token_hash == sha256_hex(token)))
        db.commit()
    response.delete_cookie(COOKIE_NAME)
    return {"ok": True}


@router.get("/google/status")
def google_oauth_status():
    configured = bool(settings.google_client_id and settings.google_client_secret)
    return {
        "ok": True,
        "configured": configured,
        "message_ar": (
            "Google OAuth 2.0 مفعّل وجاهز."
            if configured
            else "أضف GOOGLE_CLIENT_ID و GOOGLE_CLIENT_SECRET في backend/.env لتفعيل الدخول عبر Google."
        ),
    }
