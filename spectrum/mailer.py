"""Sending the 6-digit codes. With no MAIL_SERVER configured (local development) the message is only logged."""
import hashlib
import hmac
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from flask import current_app

from .extensions import db
from .models import EmailCode

CODE_TTL = timedelta(minutes=15)
MAX_ATTEMPTS = 5


def send(to, subject, body):
    cfg = current_app.config
    if cfg.get("TESTING"):
        cfg.setdefault("MAIL_OUTBOX", []).append({"to": to, "subject": subject, "body": body})
        return
    if not cfg.get("MAIL_SERVER"):
        current_app.logger.warning("MAIL_SERVER not set; would send to %s: %s | %s", to, subject, body)
        return
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = cfg["MAIL_FROM"], to, subject
    msg.set_content(body)
    with smtplib.SMTP(cfg["MAIL_SERVER"], cfg["MAIL_PORT"], timeout=20) as s:
        s.starttls()
        if cfg.get("MAIL_USERNAME"):
            s.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"])
        s.send_message(msg)


def _hash(code):
    return hmac.new(current_app.config["SECRET_KEY"].encode(), code.encode(), hashlib.sha256).hexdigest()


def issue_code(user, purpose):
    """Create a fresh code (older ones for the same purpose are dropped) and email it."""
    db.session.execute(db.delete(EmailCode).where(EmailCode.user_id == user.id, EmailCode.purpose == purpose))
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.session.add(EmailCode(user_id=user.id, purpose=purpose, code_hash=_hash(code),
                             expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + CODE_TTL))
    db.session.commit()
    what = "confirm your email" if purpose == "verify" else "reset your password"
    send(user.email, f"Your Spectrum code: {code}", f"Use this code to {what}: {code}\nIt expires in 15 minutes.")
    return code


def check_code(user, purpose, code):
    """True once, for a correct unexpired code. Wrong guesses are counted; too many burn the code."""
    row = db.session.scalar(db.select(EmailCode).where(EmailCode.user_id == user.id, EmailCode.purpose == purpose))
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if row is None or row.expires_at < now or row.attempts >= MAX_ATTEMPTS:
        return False
    if not hmac.compare_digest(row.code_hash, _hash((code or "").strip())):
        row.attempts += 1
        db.session.commit()
        return False
    db.session.delete(row)
    db.session.commit()
    return True
