"""Reviews: write, edit, delete, like, reply, report. Also serves uploaded photos."""
from urllib.parse import quote

from flask import (Blueprint, abort, current_app, flash, redirect, render_template, request, send_from_directory,
                   url_for)
from flask_login import current_user, login_required

from .. import reviews as svc
from .. import strikes
from ..extensions import db, limiter
from ..models import Phone, Review
from ..moderation import ModerationError
from ..nsfw import get_checker

bp = Blueprint("community", __name__)


def _checker():
    return current_app.config.get("IMAGE_CHECKER") or get_checker()


def _phone_or_404(slug):
    p = db.session.scalar(db.select(Phone).where(Phone.slug == slug))
    if p is None:
        abort(404)
    return p


def _review_or_404(review_id):
    r = db.session.get(Review, review_id)
    if r is None:
        abort(404)
    return r


def _back(review):
    return redirect(url_for("main.phone", slug=review.phone.slug, tab="reviews") + f"#review-{review.id}")


def _need_verified():
    if not current_user.email_verified:
        abort(403)


@bp.get("/uploads/<path:filename>")
def upload(filename):
    return send_from_directory(current_app.config["UPLOAD_DIR"], filename, max_age=3600)


@bp.post("/phones/<slug>/reviews")
@login_required
@limiter.limit("6 per hour")
def create(slug):
    _need_verified()
    p = _phone_or_404(slug)
    try:
        svc.create_review(current_user, p, request.form.get("body", ""),
                          {c: request.form.get(f"r_{c}") for c in svc.CATEGORIES},
                          request.files.getlist("images"), current_app.config["UPLOAD_DIR"], _checker())
        flash("Review posted.", "ok")
    except ModerationError as e:
        # show the error with the review form refilled instead of losing what the user typed
        from .main import phone_context

        ctx = phone_context(p, "reviews")
        ctx["form_error"] = str(e)
        ctx["draft"] = {"body": request.form.get("body", ""), **{c: request.form.get(f"r_{c}") for c in svc.CATEGORIES}}
        return render_template("phone.html", **ctx), 422
    return redirect(url_for("main.phone", slug=slug, tab="reviews"))


@bp.post("/reviews/<int:review_id>/edit")
@login_required
def edit(review_id):
    _need_verified()
    r = _review_or_404(review_id)
    try:
        svc.edit_review(current_user, r, request.form.get("body", ""), {c: request.form.get(f"r_{c}") for c in svc.CATEGORIES})
        flash("Review updated.", "ok")
    except ModerationError as e:
        flash(str(e), "err")
    return _back(r)


@bp.post("/reviews/<int:review_id>/delete")
@login_required
def delete(review_id):
    r = _review_or_404(review_id)
    slug = r.phone.slug
    try:
        svc.delete_review(current_user, r, current_app.config["UPLOAD_DIR"])
        flash("Review deleted.", "ok")
    except ModerationError as e:
        flash(str(e), "err")
    return redirect(url_for("main.phone", slug=slug, tab="reviews"))


@bp.post("/reviews/<int:review_id>/like")
@login_required
def like(review_id):
    _need_verified()
    r = _review_or_404(review_id)
    try:
        svc.toggle_like(current_user, r)
    except ModerationError as e:
        flash(str(e), "err")
    return _back(r)


@bp.post("/reviews/<int:review_id>/reply")
@login_required
@limiter.limit("20 per hour")
def reply(review_id):
    _need_verified()
    r = _review_or_404(review_id)
    try:
        svc.add_reply(current_user, r, request.form.get("body", ""))
    except ModerationError as e:
        flash(str(e), "err")
    return _back(r)


@bp.post("/reviews/<int:review_id>/report")
@login_required
@limiter.limit("20 per hour")
def report(review_id):
    _need_verified()
    r = _review_or_404(review_id)
    try:
        strikes.report_review(current_user, r, request.form.get("reason", ""))
        flash("Thanks, the admin will look at it.", "ok")
    except ValueError as e:
        flash(str(e), "err")
    return _back(r)
