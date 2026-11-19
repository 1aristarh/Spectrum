"""Moderation actions an admin can take. Every action is written to the admin log."""
from .extensions import db
from .models import AdminLog, IpBan, Report, Review, User, Warning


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


ATTENTION_KINDS = ("attention", "flagged", "reported", "warned", "banned")


def users_needing_attention(kind="attention"):
    """The admin's working list: only people who are flagged, reported or warned (banned ones under their own filter).

    Clean users never appear here; the admin finds them through search like everyone else.
    """
    if kind not in ATTENTION_KINDS:
        raise ValueError(f"kind must be one of {ATTENTION_KINDS}")
    warned = db.select(Warning.user_id).distinct()
    cond = {
        "flagged": (User.flagged.is_(True)) & (User.is_banned.is_(False)),
        "reported": (User.report_count > 0) & (User.is_banned.is_(False)),
        "warned": User.id.in_(warned) & (User.is_banned.is_(False)),
        "banned": User.is_banned.is_(True),
    }
    cond["attention"] = (cond["flagged"]) | (cond["reported"]) | (cond["warned"])
    return list(db.session.scalars(
        db.select(User).where(cond[kind]).order_by(User.report_count.desc(), User.swear_count.desc(), User.username)))


def dismiss_reports(admin, user):
    """Admin looked at the reports and found nothing: clear the report count and close the reports."""
    _require_admin(admin)
    for rep in db.session.scalars(db.select(Report).join(Review, Report.review_id == Review.id).where(Review.user_id == user.id)):
        rep.resolved = True
    user.report_count = 0
    _log(admin, "dismiss_reports", f"user {user.id}")
    db.session.commit()


def find_any_user(query, limit=20):
    """Admin search: finds anyone (also banned and clean users) by name prefix, 2+ characters."""
    q = (query or "").strip().lstrip("@")
    if len(q) < 2:
        return []
    return list(db.session.scalars(
        db.select(User).where(User.username.ilike(f"{q}%")).order_by(User.username).limit(limit)))


def report_breakdown(user):
    """{reason: count} of open reports against this user's reviews. The admin never sees review text."""
    rows = db.session.execute(
        db.select(Report.reason, db.func.count(Report.id)).join(Review, Report.review_id == Review.id)
        .where(Review.user_id == user.id, Report.resolved.is_(False)).group_by(Report.reason)).all()
    return {reason: n for reason, n in rows}
