"""Sign up, sign in, email codes, password reset, Google login, profile, favorites, avatars."""
import re
from urllib.parse import urlparse

from flask import (Blueprint, abort, current_app, flash, redirect, render_template, request, session,
                   url_for)
from flask_login import current_user, login_required, login_user, logout_user

from .. import captcha, mailer, moderation, security
from ..extensions import db, limiter
from ..i18n import t
from ..models import Favorite, Phone, Review, User, Warning

bp = Blueprint("accounts", __name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
AUTH_LIMIT = "10 per minute"


def _safe_next(target):
    """Only allow redirects to a path on this site."""
    # a backslash is treated as a slash by browsers, so "/\evil.example" would leave the site
    if (target and target.startswith("/") and not target.startswith("//") and "\\" not in target
            and not urlparse(target).netloc):
        return target
    return url_for("main.home")


def _user_by_email(email):
    return db.session.scalar(db.select(User).where(db.func.lower(User.email) == (email or "").strip().lower()))


@bp.app_context_processor
def inject_account():
    unseen = []
    if current_user.is_authenticated:
        unseen = db.session.scalars(
            db.select(Warning).where(Warning.user_id == current_user.id, Warning.seen.is_(False))).all()
    return {"unseen_warnings": unseen, "captcha_sitekey": current_app.config.get("TURNSTILE_SITEKEY"),
            "google_enabled": bool(current_app.config.get("GOOGLE_CLIENT_ID"))}


# ---------------------------------------------------------------- sign up / verify
@bp.route("/signup", methods=["GET", "POST"])
@limiter.limit(AUTH_LIMIT, methods=["POST"])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    errors, form = [], {"username": "", "email": ""}
    if request.method == "POST":
        form = {"username": request.form.get("username", "").strip(), "email": request.form.get("email", "").strip()}
        password = request.form.get("password", "")
        if not captcha.verify():
            errors.append("Please complete the CAPTCHA.")
        try:
            username = moderation.clean_username(form["username"])
        except moderation.ModerationError as e:
            errors.append(str(e))
            username = None
        if not EMAIL_RE.match(form["email"]):
            errors.append("Enter a valid email address.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")
        if not errors:
            taken_email = _user_by_email(form["email"])
            taken_name = db.session.scalar(db.select(User).where(db.func.lower(User.username) == username.lower()))
            if taken_name:
                errors.append("That username is taken.")
            if taken_email and taken_email.email_verified:
                errors.append("An account with this email already exists. Sign in instead.")
        if not errors:
            user = _user_by_email(form["email"])  # an unverified earlier attempt is reused
            if user is None:
                user = User(email=form["email"].lower(), username=username, ip_hash=security.current_ip_hash())
                db.session.add(user)
            user.username = username
            user.set_password(password)
            db.session.commit()
            mailer.issue_code(user, "verify")
            session["verify_email"] = user.email
            return redirect(url_for("accounts.verify"))
    return render_template("auth/signup.html", errors=errors, form=form)


@bp.route("/verify", methods=["GET", "POST"])
@limiter.limit(AUTH_LIMIT, methods=["POST"])
def verify():
    email = session.get("verify_email") or request.form.get("email", "")
    user = _user_by_email(email) if email else None
    if user is None:
        return redirect(url_for("accounts.signin"))
    error = None
    if request.method == "POST":
        if request.form.get("resend"):
            mailer.issue_code(user, "verify")
            flash("A new code was sent.", "ok")
        elif mailer.check_code(user, "verify", request.form.get("code", "")):
            user.email_verified = True
            db.session.commit()
            session.pop("verify_email", None)
            login_user(user)
            flash("Email confirmed. Welcome!", "ok")
            return redirect(url_for("main.home"))
        else:
            error = "That code is wrong or expired."
    return render_template("auth/verify.html", email=user.email, error=error)


# ---------------------------------------------------------------- sign in / out
@bp.route("/signin", methods=["GET", "POST"])
@limiter.limit(AUTH_LIMIT, methods=["POST"])
def signin():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    error = None
    nxt = request.values.get("next", "")
    if request.method == "POST":
        user = _user_by_email(request.form.get("email", ""))
        if not captcha.verify():
            error = "Please complete the CAPTCHA."
        elif user is None or not user.check_password(request.form.get("password", "")):
            error = "Wrong email or password."  # same message for both, so accounts cannot be probed
        elif user.is_banned:
            abort(403)
        elif not user.email_verified:
            mailer.issue_code(user, "verify")
            session["verify_email"] = user.email
            return redirect(url_for("accounts.verify"))
        else:
            login_user(user)
            return redirect(_safe_next(nxt))
    return render_template("auth/signin.html", error=error, next=nxt)


@bp.post("/signout")
def signout():
    logout_user()
    return redirect(url_for("main.home"))


# ---------------------------------------------------------------- password reset
@bp.route("/forgot", methods=["GET", "POST"])
@limiter.limit(AUTH_LIMIT, methods=["POST"])
def forgot():
    sent = False
    if request.method == "POST":
        user = _user_by_email(request.form.get("email", ""))
        if user and user.email_verified and not user.is_banned:
            mailer.issue_code(user, "reset")
        session["reset_email"] = request.form.get("email", "").strip().lower()
        sent = True  # always the same answer, whether or not the account exists
    return render_template("auth/forgot.html", sent=sent)


@bp.route("/reset", methods=["GET", "POST"])
@limiter.limit(AUTH_LIMIT, methods=["POST"])
def reset():
    email = session.get("reset_email", "")
    error = None
    if request.method == "POST":
        user = _user_by_email(email)
        password = request.form.get("password", "")
        if len(password) < 8:
            error = "Password must be at least 8 characters."
        elif user is None or not mailer.check_code(user, "reset", request.form.get("code", "")):
            error = "That code is wrong or expired."
        else:
            user.set_password(password)
            db.session.commit()
            session.pop("reset_email", None)
            flash("Password changed. You can sign in now.", "ok")
            return redirect(url_for("accounts.signin"))
    return render_template("auth/reset.html", error=error, email=email)


# ---------------------------------------------------------------- Google (Authlib), only when keys are configured
_oauth = None


def _google():
    global _oauth
    if _oauth is None:
        from authlib.integrations.flask_client import OAuth

        _oauth = OAuth(current_app)
        _oauth.register("google", client_id=current_app.config["GOOGLE_CLIENT_ID"],
                        client_secret=current_app.config["GOOGLE_CLIENT_SECRET"],
                        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
                        client_kwargs={"scope": "openid email profile"})
    return _oauth.google


@bp.get("/auth/google")
def google_start():
    if not current_app.config.get("GOOGLE_CLIENT_ID"):
        abort(404)
    return _google().authorize_redirect(url_for("accounts.google_callback", _external=True))


@bp.get("/auth/google/callback")
def google_callback():
    if not current_app.config.get("GOOGLE_CLIENT_ID"):
        abort(404)
    from authlib.common.errors import AuthlibBaseError

    try:
        info = _google().authorize_access_token().get("userinfo") or {}
    except AuthlibBaseError:
        flash("Google sign-in was cancelled or failed. Please try again.", "err")
        return redirect(url_for("accounts.signin"))
    email, sub = (info.get("email") or "").lower(), info.get("sub")
    if not email or not sub or not info.get("email_verified"):
        flash("Google did not confirm your email.", "err")
        return redirect(url_for("accounts.signin"))
    user = db.session.scalar(db.select(User).where(User.google_sub == sub)) or _user_by_email(email)
    if user is None:
        base = re.sub(r"[^\w.-]", "", email.split("@")[0])[:30] or "user"
        name, n = base, 1
        while db.session.scalar(db.select(User.id).where(db.func.lower(User.username) == name.lower())):
            n += 1
            name = f"{base}{n}"
        user = User(email=email, username=name, ip_hash=security.current_ip_hash())
        db.session.add(user)
    user.google_sub, user.email_verified = sub, True
    db.session.commit()
    if user.is_banned:
        abort(403)
    login_user(user)
    return redirect(url_for("main.home"))


# ---------------------------------------------------------------- profile, favorites, warnings
@bp.get("/me")
@login_required
def me():
    favs = db.session.scalars(
        db.select(Phone).join(Favorite, Favorite.phone_id == Phone.id).where(Favorite.user_id == current_user.id)
        .order_by(Favorite.id.desc())).all()
    mine = db.session.scalars(
        db.select(Review).where(Review.user_id == current_user.id).order_by(Review.created_at.desc())).all()
    return render_template("profile.html", favs=favs, reviews=mine)


@bp.post("/me/warnings/seen")
@login_required
def warnings_seen():
    db.session.execute(db.update(Warning).where(Warning.user_id == current_user.id).values(seen=True))
    db.session.commit()
    return redirect(request.referrer or url_for("accounts.me"))


@bp.post("/me/avatar")
@login_required
def avatar():
    from ..nsfw import get_checker

    checker = current_app.config.get("IMAGE_CHECKER") or get_checker()
    try:
        names = moderation.save_images(request.files.getlist("avatar")[:1], current_app.config["UPLOAD_DIR"], checker)
        if names:
            current_user.avatar = names[0]
            db.session.commit()
            flash("Avatar updated.", "ok")
    except moderation.ModerationError as e:
        flash(str(e), "err")
    return redirect(url_for("accounts.me"))


@bp.post("/phones/<slug>/favorite")
@login_required
def favorite(slug):
    p = db.session.scalar(db.select(Phone).where(Phone.slug == slug))
    if p is None:
        abort(404)
    fav = db.session.scalar(db.select(Favorite).where(Favorite.user_id == current_user.id, Favorite.phone_id == p.id))
    if fav:
        db.session.delete(fav)
    else:
        db.session.add(Favorite(user_id=current_user.id, phone_id=p.id))
    db.session.commit()
    return redirect(request.referrer or url_for("main.phone", slug=slug))


@bp.get("/u/<username>")
def user_page(username):
    """Public profile. Reachable only via search or a direct link; there is no list of users."""
    u = db.session.scalar(db.select(User).where(db.func.lower(User.username) == username.lower()))
    if u is None or u.is_banned:
        abort(404)
    reviews = db.session.scalars(db.select(Review).where(Review.user_id == u.id).order_by(Review.created_at.desc())).all()
    return render_template("user.html", u=u, reviews=reviews)
