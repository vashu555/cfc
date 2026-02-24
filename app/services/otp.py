import re
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from app.core.config import settings

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
OTP_STORE = {}
SIGNUP_EMAIL_VERIFIED_STORE = {}


def is_email_identifier(identifier: str) -> bool:
    return bool(EMAIL_REGEX.match(identifier.strip()))


def normalize_identifier(identifier: str) -> str:
    identifier = identifier.strip()
    if is_email_identifier(identifier):
        return identifier.lower()
    return identifier


def _generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def _store_otp(identifier: str, otp: str) -> None:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_EXPIRY_MINUTES)
    OTP_STORE[identifier] = {"otp": otp, "expires_at": expires_at}


def _send_phone_otp_to_console(identifier: str, otp: str) -> None:
    _store_otp(identifier, otp)
    print(f"\n[PHONE OTP] {identifier} => {otp} (expires in {settings.OTP_EXPIRY_MINUTES} min)\n")


def _send_email_otp_via_smtp(identifier: str, otp: str) -> None:
    if not settings.SMTP_USERNAME or not settings.SMTP_PASSWORD:
        raise RuntimeError("SMTP_USERNAME/SMTP_PASSWORD are not configured.")

    _store_otp(identifier, otp)
    print(f"\n[EMAIL OTP] {identifier} => {otp} (expires in {settings.OTP_EXPIRY_MINUTES} min)\n")

    msg = EmailMessage()
    msg["Subject"] = "Your Client First Capital OTP"
    msg["From"] = settings.SMTP_FROM_EMAIL
    msg["To"] = identifier
    msg.set_content(f"Your OTP is {otp}. It expires in {settings.OTP_EXPIRY_MINUTES} minutes.")
    msg.add_alternative(
        (
            f"<p>Your OTP is <strong>{otp}</strong>.</p>"
            f"<p>This code expires in {settings.OTP_EXPIRY_MINUTES} minutes.</p>"
        ),
        subtype="html",
    )

    try:
        if settings.SMTP_USE_TLS:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(msg)
        else:
            with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_SSL_PORT) as server:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(msg)
    except Exception as exc:
        OTP_STORE.pop(identifier, None)
        raise RuntimeError(f"Failed to send OTP email via SMTP: {exc}")


def send_otp(identifier: str) -> str:
    otp = _generate_otp()
    if is_email_identifier(identifier):
        _send_email_otp_via_smtp(identifier, otp)
        return "email"
    _send_phone_otp_to_console(identifier, otp)
    return "phone"


def verify_otp(identifier: str, otp: str) -> bool:
    record = OTP_STORE.get(identifier)
    if not record:
        return False
    if datetime.now(timezone.utc) > record["expires_at"]:
        OTP_STORE.pop(identifier, None)
        return False
    if record["otp"] != otp:
        return False
    OTP_STORE.pop(identifier, None)
    return True


def mark_signup_email_verified(email: str) -> None:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_EXPIRY_MINUTES)
    SIGNUP_EMAIL_VERIFIED_STORE[email] = {"expires_at": expires_at}


def consume_signup_email_verified(email: str) -> bool:
    record = SIGNUP_EMAIL_VERIFIED_STORE.get(email)
    if not record:
        return False
    if datetime.now(timezone.utc) > record["expires_at"]:
        SIGNUP_EMAIL_VERIFIED_STORE.pop(email, None)
        return False
    SIGNUP_EMAIL_VERIFIED_STORE.pop(email, None)
    return True
