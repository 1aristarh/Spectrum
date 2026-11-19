"""Moderation actions an admin can take. Every action is written to the admin log."""
from .extensions import db
from .models import AdminLog, IpBan, Warning


def _log(admin, action, detail):
    db.session.add(AdminLog(admin_id=admin.id, action=action, detail=detail[:300]))


def _require_admin(admin):
    if not admin.is_admin:
        raise PermissionError("admin only")


def ban_user(admin, user, reason=""):
    """Permanent ban of the account and of the IP hash it signed up from (if known)."""
    _require_admin(admin)
    if user.is_admin:
        raise ValueError("cannot ban an admin")
    user.is_banned = True
    if user.ip_hash and not db.session.scalar(db.select(IpBan.id).where(IpBan.ip_hash == user.ip_hash)):
        db.session.add(IpBan(ip_hash=user.ip_hash, reason=reason[:300]))
    _log(admin, "ban", f"user {user.id}: {reason}")
    db.session.commit()


def ban_ip_hash(admin, ip_hash, reason=""):
    _require_admin(admin)
    if not db.session.scalar(db.select(IpBan.id).where(IpBan.ip_hash == ip_hash)):
        db.session.add(IpBan(ip_hash=ip_hash, reason=reason[:300]))
    _log(admin, "ban_ip", reason)
    db.session.commit()


def unban_user(admin, user):
    _require_admin(admin)
    user.is_banned = False
    if user.ip_hash:
        db.session.execute(db.delete(IpBan).where(IpBan.ip_hash == user.ip_hash))
    _log(admin, "unban", f"user {user.id}")
    db.session.commit()


def warn_user(admin, user, message):
    """Warnings have no limit and are shown to the user."""
    _require_admin(admin)
    db.session.add(Warning(user_id=user.id, message=message))
    _log(admin, "warn", f"user {user.id}: {message}")
    db.session.commit()


def flag_user(admin, user, note, flagged=True):
    """Flags are internal notes: users never see them."""
    _require_admin(admin)
    user.flagged, user.flag_note = flagged, note
    _log(admin, "flag" if flagged else "unflag", f"user {user.id}: {note}")
    db.session.commit()
