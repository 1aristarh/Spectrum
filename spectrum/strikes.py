"""Automatic flagging. A flag is a private note for admins; it never bans anyone by itself.

Counted: swearing attempts, link attempts (both are blocked at posting time) and reports received.
Rudeness in general is not tracked.
"""
from .extensions import db
from .models import AdminLog, Report, Review, User

THRESHOLDS = {"swear": 3, "link": 2, "report": 3}  # strikes of one kind that trigger a flag
LABELS = {"swear": "swearing", "link": "links", "report": "reports"}
REPORT_REASONS = ("spam", "swearing", "link", "other")  # deliberately no "rude"
_FIELD = {"swear": "swear_count", "link": "link_count", "report": "report_count"}


def record(user, kind):
    """Add one strike of `kind`; flag the user once the threshold is reached. Returns True if newly flagged."""
    field = _FIELD[kind]
    setattr(user, field, (getattr(user, field) or 0) + 1)
    newly = False
    if getattr(user, field) >= THRESHOLDS[kind] and not user.flagged:
        user.flagged = True
        user.flag_note = f"auto: {getattr(user, field)} x {LABELS[kind]}"
        db.session.add(AdminLog(admin_id=None, action="auto_flag", detail=f"user {user.id}: {user.flag_note}"))
        newly = True
    db.session.commit()
    return newly


def report_review(reporter, review, reason):
    """File a report (one per reporter per review). Counts as a strike against the review's author."""
    if reason not in REPORT_REASONS:
        raise ValueError(f"reason must be one of {REPORT_REASONS}")
    if review.user_id == reporter.id:
        raise ValueError("you cannot report your own review")
    if db.session.scalar(db.select(Report.id).where(Report.review_id == review.id, Report.reporter_id == reporter.id)):
        raise ValueError("you already reported this review")
    db.session.add(Report(review_id=review.id, reporter_id=reporter.id, reason=reason))
    db.session.commit()
    return record(review.user, "report")


def find_users(query, limit=5):
    """Users are only ever found by searching, never listed: an empty or very short query returns nothing."""
    q = (query or "").strip().lstrip("@")
    if len(q) < 2:
        return []
    rows = db.session.scalars(
        db.select(User).where(User.username.ilike(f"{q}%"), User.is_banned.is_(False)).order_by(User.username).limit(limit)
    )
    return list(rows)
