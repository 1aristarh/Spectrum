"""Admin panel (own address, admin accounts only). It works on people, never on review text."""
from functools import wraps

import click
from flask import (Blueprint, abort, current_app, flash, redirect, render_template, request, url_for)
from flask_login import current_user

from .. import admin_actions as act
from .. import posts as post_svc
from ..extensions import db
from ..models import AdminLog, Post, User
from ..moderation import ModerationError
from ..nsfw import get_checker

bp = Blueprint("admin", __name__)
FILTERS = (("attention", "Needs attention"), ("flagged", "Flagged"), ("reported", "Reported"),
           ("warned", "Warned"), ("banned", "Banned"))


def admin_required(view):
    @wraps(view)
    def wrapper(*a, **kw):
        if not current_user.is_authenticated:
            return redirect(url_for("accounts.signin", next=request.path))
        if not current_user.is_admin:
            abort(404)  # normal users should not even learn that the panel exists
        return view(*a, **kw)

    return wrapper


def _back():
    return redirect(request.referrer or url_for("admin.users"))


def _user_or_404(user_id):
    u = db.session.get(User, user_id)
    if u is None:
        abort(404)
    return u


@bp.get("/")
@admin_required
def index():
    return redirect(url_for("admin.users"))


@bp.get("/users")
@admin_required
def users():
    kind = request.args.get("f", "attention")
    kind = kind if kind in act.ATTENTION_KINDS else "attention"
    q = request.args.get("q", "").strip()
    rows = act.find_any_user(q) if len(q.lstrip("@")) >= 2 else act.users_needing_attention(kind)
    counts = {k: len(act.users_needing_attention(k)) for k, _ in FILTERS}
    breakdown = {u.id: act.report_breakdown(u) for u in rows}
    return render_template("admin/users.html", rows=rows, kind=kind, q=q, counts=counts, filters=FILTERS,
                           breakdown=breakdown)


def _do(fn, ok):
    try:
        fn()
        flash(ok, "ok")
    except (ValueError, PermissionError, ModerationError) as e:
        flash(str(e), "err")
    return _back()


@bp.post("/users/<int:user_id>/warn")
@admin_required
def warn(user_id):
    u = _user_or_404(user_id)
    msg = request.form.get("message", "").strip()
    if not msg:
        flash("Write the warning text first.", "err")
        return _back()
    return _do(lambda: act.warn_user(current_user, u, msg[:500]), f"Warning sent to {u.username}.")


@bp.post("/users/<int:user_id>/flag")
@admin_required
def flag(user_id):
    u = _user_or_404(user_id)
    on = request.form.get("on", "1") == "1"
    return _do(lambda: act.flag_user(current_user, u, request.form.get("note", "").strip()[:300], flagged=on),
               f"{u.username} {'flagged' if on else 'unflagged'}.")


@bp.post("/users/<int:user_id>/ban")
@admin_required
def ban(user_id):
    u = _user_or_404(user_id)
    return _do(lambda: act.ban_user(current_user, u, request.form.get("reason", "").strip()[:300]), f"{u.username} banned.")


@bp.post("/users/<int:user_id>/unban")
@admin_required
def unban(user_id):
    u = _user_or_404(user_id)
    return _do(lambda: act.unban_user(current_user, u), f"{u.username} unbanned.")


@bp.post("/users/<int:user_id>/dismiss")
@admin_required
def dismiss(user_id):
    u = _user_or_404(user_id)
    return _do(lambda: act.dismiss_reports(current_user, u), f"Reports on {u.username} dismissed.")


# ---------------------------------------------------------------- front-page posts
@bp.get("/posts")
@admin_required
def posts():
    items = db.session.scalars(db.select(Post).order_by(Post.created_at.desc()).limit(30)).all()
    return render_template("admin/posts.html", items=items)


@bp.post("/posts")
@admin_required
def post_create():
    checker = current_app.config.get("IMAGE_CHECKER") or get_checker()
    try:
        post_svc.create_post(current_user, request.form.get("title"), request.form.get("body"),
                             request.files.get("image") if request.files.get("image") and request.files["image"].filename else None,
                             current_app.config["UPLOAD_DIR"], checker)
        flash("Published to the front page.", "ok")
    except ModerationError as e:
        flash(str(e), "err")
    return redirect(url_for("admin.posts"))


@bp.post("/posts/<int:post_id>/delete")
@admin_required
def post_delete(post_id):
    p = db.session.get(Post, post_id)
    if p is None:
        abort(404)
    post_svc.delete_post(current_user, p, current_app.config["UPLOAD_DIR"])
    flash("Post deleted.", "ok")
    return redirect(url_for("admin.posts"))


@bp.post("/posts/preview")
@admin_required
def post_preview():
    return post_svc.render_md(request.form.get("body", ""))  # already sanitised


@bp.get("/log")
@admin_required
def log():
    entries = db.session.scalars(db.select(AdminLog).order_by(AdminLog.created_at.desc(), AdminLog.id.desc()).limit(200)).all()
    return render_template("admin/log.html", entries=entries)


# ---------------------------------------------------------------- CLI: the first admin is made here, never through the web
@click.command("create-admin")
@click.argument("username")
@click.argument("email")
@click.password_option()
def create_admin(username, email, password):
    """Create an admin account, or promote the existing account with this email."""
    u = db.session.scalar(db.select(User).where(db.func.lower(User.email) == email.lower()))
    if u is None:
        u = User(email=email.lower(), username=username)
        db.session.add(u)
    u.set_password(password)
    u.is_admin = u.email_verified = True
    db.session.commit()
    click.echo(f"Admin ready: {u.username} <{u.email}>")
