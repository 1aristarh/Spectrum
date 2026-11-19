"""Review rules: one per user per phone, 1-5 stars per category, checked text and images."""
from pathlib import Path

from .extensions import db
from .models import Review, ReviewImage, ReviewLike, ReviewReply
from . import strikes
from .moderation import ModerationError, check_text, save_images

CATEGORIES = ("camera", "battery", "display", "performance", "value")


def _ratings(values):
    out = {}
    for c in CATEGORIES:
        v = values.get(c)
        if v in (None, ""):
            continue  # a category may be skipped
        try:
            v = int(v)
        except (TypeError, ValueError):
            raise ModerationError(f"Invalid rating for {c}.")
        if not 1 <= v <= 5:
            raise ModerationError(f"Rating for {c} must be between 1 and 5.")
        out[f"r_{c}"] = v
    if not out:
        raise ModerationError("Rate at least one category.")
    return out


def _checked_text(user, body, **limits):
    """check_text, but swearing and link attempts count as strikes against the author."""
    try:
        return check_text(body, **limits)
    except ModerationError as e:
        if e.kind:
            strikes.record(user, e.kind)
        raise


def create_review(user, phone, body, ratings, files, upload_dir, checker):
    if user.is_banned:
        raise ModerationError("Your account cannot post reviews.")
    if db.session.scalar(db.select(Review.id).where(Review.user_id == user.id, Review.phone_id == phone.id)):
        raise ModerationError("You already reviewed this phone. Edit your review instead.")
    review = Review(user_id=user.id, phone_id=phone.id, body=_checked_text(user, body), **_ratings(ratings))
    names = save_images(files, upload_dir, checker)  # nothing is written if any image fails
    review.images = [ReviewImage(filename=n) for n in names]
    db.session.add(review)
    db.session.commit()
    return review


def edit_review(user, review, body, ratings):
    if review.user_id != user.id:
        raise ModerationError("You can only edit your own review.")
    review.body = _checked_text(user, body)
    for k, v in _ratings(ratings).items():
        setattr(review, k, v)
    db.session.commit()
    return review


def delete_review(actor, review, upload_dir):
    if review.user_id != actor.id and not actor.is_admin:
        raise ModerationError("You can only delete your own review.")
    for img in review.images:
        Path(upload_dir, img.filename).unlink(missing_ok=True)
    db.session.delete(review)
    db.session.commit()


def toggle_like(user, review):
    """Like or unlike. You cannot like your own review."""
    if review.user_id == user.id:
        raise ModerationError("You cannot like your own review.")
    like = db.session.scalar(db.select(ReviewLike).where(ReviewLike.review_id == review.id, ReviewLike.user_id == user.id))
    if like:
        db.session.delete(like)
    else:
        db.session.add(ReviewLike(review_id=review.id, user_id=user.id))
    db.session.commit()


def add_reply(user, review, body):
    """Replies follow the same rules as reviews: no links, no swearing (both count as strikes)."""
    if user.is_banned:
        raise ModerationError("Your account cannot post.")
    text = _checked_text(user, body, min_len=2, max_len=1000)
    reply = ReviewReply(review_id=review.id, user_id=user.id, body=text)
    db.session.add(reply)
    db.session.commit()
    return reply
