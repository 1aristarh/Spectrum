"""IP hashing and ban enforcement. Raw IP addresses are never stored, only a salted hash."""
import hashlib
import hmac

from flask import abort, current_app, request
from flask_login import current_user

from .extensions import db
from .models import IpBan


def hash_ip(ip, salt=None):
    salt = salt or current_app.config["IP_HASH_SALT"]
    return hmac.new(salt.encode(), (ip or "").encode(), hashlib.sha256).hexdigest()


def current_ip_hash():
    # remote_addr only: X-Forwarded-For can be forged unless a trusted proxy sets it (configure ProxyFix when deployed)
    return hash_ip(request.remote_addr or "")


def is_ip_banned(ip_hash):
    return db.session.scalar(db.select(IpBan.id).where(IpBan.ip_hash == ip_hash)) is not None


def init_app(app):
    @app.before_request
    def enforce_bans():
        if request.endpoint == "static":
            return
        if is_ip_banned(current_ip_hash()) or (current_user.is_authenticated and current_user.is_banned):
            abort(403)
